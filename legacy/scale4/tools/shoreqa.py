"""Read actual two-layer lake surfaces, floor runs and plantings.
Set PYTHONPATH=src. Use --before on the Linshen baseline instead.
"""
from pathlib import Path
import hashlib,sys,json,numpy as np
from scipy.ndimage import label
import read4 as mc
from shorelife import basins,protect

# Computed by reading the two complete Linshen lake polygons. Masks also
# capture every legacy pier, island and disconnected decorative pocket.
LINSHEN={
 4068:"81df8d80212cd80dc4a3d71112b39a41fbce65c4dd12b8f93d92689ac43b24ef",
 3936:"c0cde7581e687a44a687ff694c49756d38edfd5360115558ea8147827ee2d495",
}
def surface_checks(before=False):
    target=np.memmap('gen/shorelife.ops',dtype=[('p','>i4',(6,)),('m','>u2')],mode='r')
    names=json.loads(Path('gen/shorelife.json').read_text())[0]
    if before:mc.root=Path('../forest/out/Lushan4')
    water=mc.blocks.index('water')
    natural={mc.blocks.index(a) for a in ('air','gravel','clay','andesite','water','stone','grass_block','short_grass','fern','moss_carpet')}
    ids=np.array([mc.blocks.index(m) if m in mc.blocks else 255 for m in names])
    for X,Z,y,s in basins():
        h,w=s.shape
        xx,yy,zz,uu,vv,ww=target['p'].T
        rows=(yy>y-36)&(vv<y+20)
        guard=protect(X,Z,s.shape)
        # Collate expected Y, surface above the local bed and bank.
        deck=np.full(s.shape,-64,dtype='i1')
        mat=np.zeros_like(deck,'u1')
        for a,b,c,d,e,f,t in zip(*(r[rows].tolist() for r in (xx,yy,zz,uu,vv,ww,target['m']))):
            a-=X;c-=Z;d-=X;f-=Z
            assert c==f and 0<=a<=d<w and 0<=c<h
            deck[c,a:d+1]=e-y
            mat[c,a:d+1]=ids[t]
        wet=(s>0)&~guard
        dry=(s<0)&(deck!=-64)
        assert np.all(deck[wet]!=-64) and not np.any(guard&(deck!=-64))
        assert np.all((deck[wet]<=-2)|(deck[wet]==1))
        # Read all touched columns plus the original island and masonry.
        extent=(s>0)|dry
        occupied=np.zeros(s.shape,bool)
        bad=[]
        collisions={}
        for j in range(Z//16,(Z+h+15)//16):
          for i in range(X//16,(X+w+15)//16):
            a=i*16-X;b=j*16-Z
            u=slice(max(0,b),b+16);v=slice(max(0,a),a+16)
            if not extent[u,v].any():continue
            mask=deck[u,v]!=-64
            l,k=np.nonzero(mask)
            need=deck[u,v][l,k].astype(int)+y
            zz0=max(0,-b);xx0=max(0,-a)
            q,r=extent[u,v].shape
            water_grid=occupied[u,v]
            # Read at least one complete section; include every topmost operation
            # on the two shorelines. Negative coordinates keep floor arithmetic.
            for sy,c in mc.slices(i,j,True,y-34,y+14):
                if sy<=y<sy+16:
                    water_grid[:]=((c if isinstance(c,int) else c[y-sy,zz0:zz0+q,xx0:xx0+r])==water)
                if not mask.any():continue
                parts=(need>=sy)&(need<sy+16)
                if not parts.any():continue
                cols=k[parts];rr=l[parts]
                want=mat[u,v][rr,cols]
                seen=np.full_like(want,c) if isinstance(c,int) else c[need[parts]-sy,zz0+rr,xx0+cols]
                if before:
                    for m in np.unique(seen):
                        if int(m) not in natural:collisions[mc.blocks[m]]=collisions.get(mc.blocks[m],0)+int(np.sum(seen==m))
                elif not np.all(seen==want):
                    for n in np.flatnonzero(seen!=want):bad.append((X+a+cols[n],Z+b+rr[n],mc.blocks[want[n]],mc.blocks[seen[n]]))
        digest=hashlib.sha256(np.packbits(occupied&(s>0)).tobytes()).hexdigest()
        print("OSM footprint",y,digest,"Linshen match",digest==LINSHEN[y],flush=True)
        assert digest==LINSHEN[y],("water footprint changed",y,digest)
        bodies,n=label(occupied&(s>0))
        largest=np.bincount(bodies.ravel())[1:].max()
        print('level',y,'lake sources',(occupied&(s>0)).sum(),'largest water body',largest,'protected lake plot sources',(occupied&guard&(s>0)).sum(),'bed',wet.sum(),'bank',dry.sum(),'missing surface',int((wet&~occupied).sum()),'details mismatched',len(bad),bad[:5],collisions,flush=True)
        assert not (wet&~occupied).any() and not bad

if __name__=='__main__':surface_checks('--before' in sys.argv)
