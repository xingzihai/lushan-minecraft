"""Western gorge wall pass. The input is the unmodified prebuilt ground of
the Ridge edition (prior to explicit architecture and planted vegetation).
These are additive shapes, never excavations or replacement ground planes.
"""
from draw import box,put
import numpy as np
from pathlib import Path
import json
from scipy import ndimage as ndi
from assemble import rects

REGIONS=((2,-4682,-17570,260,255),(16,-6356,-15790,195,205),
         (17,-9384,-13525,315,205),(18,-10647,-11653,488,374))
PALETTE=('stone','andesite','tuff','smooth_basalt','diorite',
         'mossy_cobblestone','moss_block','cobblestone')
CROSS=ndi.generate_binary_structure(2,1)

def _guard(cx,cz,rx,rz,ops):
    """Guard occupied columns and access to the cantilevered viewpoints."""
    h,w=rz*2+1,rx*2+1
    X=cx-rx; Z=cz-rz
    keep=np.zeros((h,w),bool)
    body=np.zeros_like(keep)
    for data,rock in ops:
        x,y,z,u,v,t,b=data
        ok=(x<X+w)&(u>=X)&(z<Z+h)&(t>=Z)
        valid=ok&(v>=0)&~rock[b]
        single=(x==u)&(z==t)
        for field,sel in ((keep,valid),(body,ok&(v==-9999))):
            p=sel&single
            field[z[p]-Z,x[p]-X]=True
            for i in np.nonzero(sel&~single)[0]:
                field[max(0,z[i]-Z):t[i]-Z+1,max(0,x[i]-X):u[i]-X+1]=True
    return keep,body

def _lith(x,y,z,area):
    # Folded, gently dipping beds with two oblique sets of fractures.
    # The colour and the dimensions of the ribs share a foliation field.
    fault=x*.51+z*.85+.079*y+1.4*np.sin(.123*x-.097*z)
    joint=x*.83-z*.46-.17*y+1.3*np.cos(.136*z+.073*y)
    band=(y+x*.29+z*.15+2*np.sin(.051*z+.042*x)
          +.7*np.sin(.09*y+.062*x)+2.8*np.floor(fault/19))%42
    grain=(x*43571 ^ y*587 ^ z*7129)%67
    shade=np.where(band<18,0,np.where(band<27,1,np.where(band<32,2,0)))
    shade=np.where(band<1.05,4,shade)
    shade=np.where((fault%19<1.28)|(joint%26<1.3),3,shade)
    shade=np.where((grain<6)&(shade==0),1,shade)
    damp=np.cos(.11*x+.097*z)+.4*np.sin(.061*y-.24*z)
    shade=np.where((damp>(.72 if area in (16,18) else 1.18))&(band>30)&(grain<43),5,shade)
    return shade,band,fault,joint

def _wall(region,cx,cz,rx,rz,ops):
    _,x0,z0,x1,z1=rects[region]
    source=Path('../ridge/inspect/s%d.bin'%region)
    raw=np.memmap(source,mode='r',dtype='<i2',shape=(z1-z0+1,x1-x0+1,4))
    x0=cx-rx-x0; z0=cz-rz-z0
    data=raw[z0:z0+2*rz+1,x0:x0+2*rx+1]
    base,_,original,mat=[a.astype('i') for a in np.moveaxis(data,2,0)]
    z,x=np.mgrid[-rz:rz+1,-rx:rx+1]
    X=x+cx; Z=z+cz
    keep,inside=_guard(cx,cz,rx,rz,ops)
    # Keep the approaches, engraved lintel, ravine water and vertical
    # clearances along the entire suspension deck.
    if region==2:
        keep |= ((abs(x)<35)&(z>-115)) | (z>85)
    if region==16:
        keep |= ((abs(z)<57)&(x>=-95)&(x<74))
    if region==17:
        keep |= ((abs(z)<=30)&(x>-148)) | (x>=-32)
    if region==18:
        keep |= (abs((x+85)*358-(z+182)*163)<26*394)
    keep |= ~np.isin(mat,[1,4,5,6,7,8,9,11,12,13,46]) | ~inside
    keep |= (abs(x)>rx-8)|(abs(z)>rz-8)
    dist=ndi.distance_transform_edt(~keep)
    allow=dist>3.5
    rock=np.isin(mat,[1,4,5,6,7,8,9,46])
    rise=ndi.maximum_filter(original,footprint=CROSS)-original
    # Toe deposits. Their average slope follows the surrounding relief.
    # Never raise a high point, or add matter outside the sculpted seam.
    foot=ndi.maximum_filter(rise,size=27)
    shoulder=ndi.gaussian_filter(original.astype('f'),5.)
    rib=(.72+.24*np.cos(.29*X+.15*Z+.75*np.sin(.12*Z))
         +.16*np.sin(.13*X-.26*Z)+.09*np.cos(.57*Z+.34*X))
    g=np.maximum(0,shoulder-original)*rib
    g*=np.clip((foot-4)/10,0,1)*np.clip((dist-3.5)/6,0,1)
    g*=np.where(base<original, .44,1.)
    g=np.minimum(g,np.minimum(24,ndi.maximum_filter(original,7)-original))
    new=original+np.rint(g).astype('i')
    assert np.all((new==original)|allow)
    wet=region in (16,18)
    r,c=np.where(new>original)
    types=_lith(X[r,c],new[r,c],Z[r,c],region)[0]
    for j,i,k in zip(r.tolist(),c.tolist(),types.tolist()):
        xp,zp=int(X[j,i]),int(Z[j,i])
        b=int(original[j,i]);top=int(new[j,i])
        box(xp,b+1,zp,xp,top,zp,PALETTE[k])
        if (not rock[j,i] or (wet and (xp*23+zp*71)%13<3)) and top-b<6:
            put(xp,top,zp,'moss_block' if (xp+zp)%5 else 'mossy_cobblestone')
    toe=len(r)
    # Cladding at exposed stone including the unaltered uphill wall.
    side=ndi.minimum_filter(new,footprint=CROSS)
    dj=np.maximum(0,new-side)
    rr,cc=np.where((dj>=2)&rock&allow)
    counts=dj[rr,cc]
    v,u=np.repeat(rr,counts),np.repeat(cc,counts)
    seq=np.arange(len(v))-np.repeat(np.cumsum(counts)-counts,counts)
    xx,zz=X[v,u],Z[v,u]
    yy=new[v,u]-seq
    paint,_,_,_=_lith(xx,yy,zz,region)
    for p,q,s,k in zip(xx.tolist(),yy.tolist(),zz.tolist(),paint.tolist()):
        put(p,q,s,PALETTE[k])
    # Horizontal lips have a solid in-wall root at their own level.
    # Each successive voxel requires the previous one and a clear column.
    protrusions=0
    for dz,dx in [(0,1),(1,0),(0,-1),(-1,0)]:
        above=new[v,u]-yy
        depth=yy-new[v+dz,u+dx]
        use=(above>1)&(depth>2)&((depth+above)>8)
        ids=np.flatnonzero(use)
        shade,band,fault,joint=_lith(xx[ids],yy[ids],zz[ids],region)
        length=np.floor(.55+1.55*np.sin(np.pi*(fault%19)/19)**2+
                        1.34*np.sin(.106*joint+.143*fault)+
                        2.6*((band>12)&(band<18))+.72*np.cos(.11*yy[ids])).astype(int)
        length=np.where((joint%26<2)|(fault%19<1.9),0,length)
        for l in range(1,7):
            j=v[ids]+dz*l;i=u[ids]+dx*l
            length=np.where(allow[j,i]&(yy[ids]>new[j,i]+1),length,0)
            sel=length>=l
            for px,py,pz,k in zip(X[j[sel],i[sel]].tolist(),yy[ids[sel]].tolist(),
                                  Z[j[sel],i[sel]].tolist(),shade[sel].tolist()):
                put(px,py,pz,PALETTE[k])
            protrusions+=int(sel.sum())
    print(region,'talus columns',toe,'wall voxels',len(xx),'rib voxels',protrusions,'max toe',np.max(new-original))

def build():
    ops=[]
    for name in ['west','cloudwalk']:
        d=np.memmap('gen/'+name+'.ops',mode='r',dtype=[('q','>i4',6),('m','>u2')])
        pal=json.loads(Path('gen/'+name+'.json').read_text())[0]
        rock=np.array([b in PALETTE[:6] and name=='west' for b in pal])
        ops.append(([*d['q'].T,d['m']],rock))
    for r in REGIONS:_wall(*r,ops)
