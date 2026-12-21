"""Short, joint-bounded projecting strata, attached horizontally to existing cliffs.
All vertical coordinates are absolute quarter metres. Read graded rock first,
then keep the old cuts, water, boardwalks, vegetation and buildings intact.
Emit before falls and ravine in painting order, after both in generation order.
"""
from draw import *
import draw

def survey(x0,z0,n,m):
    h=np.zeros((m,n),'i2')
    water=np.zeros_like(h,bool)
    reserve=np.zeros_like(h,bool)
    for key in ['falls','ravine']:
        pal=json.loads(Path('gen/'+key+'.json').read_text())[0]
        ops=np.memmap('gen/'+key+'.ops',mode='r',dtype=[('p','>i4',6),('b','>u2')])
        x,y,z,u,v,w=ops['p'].T
        on=(x<x0+n)&(z<z0+m)&(u>=x0)&(w>=z0)
        # Grading is stored as runs parallel to X or Z.
        if key=='falls':
            wet=pal.index('water')
            for (a,b,c,d,_,e),mat in ops[on&(v==-9999)].tolist():
                sl=np.s_[max(c-z0,0):e-z0+1,max(a-x0,0):d-x0+1]
                h[sl]=b
                if mat==wet:water[sl]=True
        # A rock veneer at or below the old grade is part of the foundation.
        # All other authored columns and the entire ravine pass are locked.
        rows=ops[on&(v>=0)]
        a,b,c,d,f,e=rows['p'].astype('i4').T
        a-=x0;d-=x0;c-=z0;e-=z0
        single=(a==d)&(c==e)
        ids=np.flatnonzero(single)
        if key=='falls':
            ids=ids[f[ids]>=h[c[ids],a[ids]]]
        reserve[c[ids],a[ids]]=True
        for i in np.flatnonzero(~single):
            reserve[max(c[i],0):e[i]+1,max(a[i],0):d[i]+1]=True
    return h,water,ndi.maximum_filter(reserve,5)|(h==0)

def ribs(x0,z0,n,m,big):
    h,water,locked=survey(x0,z0,n,m)
    # Work solely on the near-vertical rock faces. The ridgeline and the
    # watercourse retain their exact elevations. A projection over water
    # always leaves at least 3 m of open air above the original water.
    margin=np.minimum(np.arange(n),np.arange(n)[::-1])
    taper=np.minimum(margin,np.minimum(np.arange(m),np.arange(m)[::-1])[:,None])
    valid=~(water|locked)&(taper>12)
    solids=[]
    for dz,dx in ((0,1),(0,-1),(1,0),(-1,0)):
        lower=np.roll(h,(-dz,-dx),(0,1))
        z,x=np.where(valid&(h-lower>=9))
        count=h[z,x]-lower[z,x]-2
        origin=np.cumsum(count)-count
        y=np.arange(int(count.sum()))+np.repeat(lower[z,x]+1-origin,count)
        x=np.repeat(x,count);z=np.repeat(z,count)
        world_x=x+x0;world_z=z+z0
        # Two directions of intersecting planes. A shallow dip controls
        # bedding; the steeper fracture set forms wet re-entrant slots.
        s=.38*world_x+.92*world_z if big else .91*world_x-.41*world_z
        u=.92*world_x-.38*world_z if big else .41*world_x+.91*world_z
        joint=s+.083*y+1.45*np.sin(.063*s+.041*y)+.85*np.sin(s*.25-u*.17)
        layer=y+.21*s-.14*u+2.85*np.sin(.052*s+.039*u)+.81*np.sin(.2*s)
        line=layer+3.6*np.sin(.094*layer)+.64*np.sin(.42*joint)
        rib=np.sin(.176*joint)+.51*np.cos(.39*joint+.13*u)+.36*np.sin(.73*joint)
        cleavage=np.abs(np.sin(.156*joint+.4*np.cos(.07*u)))
        thickness=3.65+1.48*rib+.64*np.sin(.077*u)+1.22*np.sin(.087*line)+.66*np.cos(.284*line)
        thickness+=.84*(np.mod(line,12.3)<4.7)-1.92*(cleavage<.17)
        thickness*=np.minimum(1.,(h[z,x]-y)/13.)*np.minimum(1.,(h[z,x]-lower[z,x])/27.)
        thickness*=np.clip((taper[z,x]-12)/31.,0,1)
        # Traverse each face along its exterior cardinal normal. Never
        # continue past an obstruction, so every resulting voxel connects
        # back to the host cliff at the same elevation.
        idx=np.flatnonzero(thickness>=.72)
        for distance in range(1,10):
            X=x[idx]+dx*distance;Z=z[idx]+dz*distance
            free=(~locked[Z,X])&(y[idx]>h[Z,X]+12*water[Z,X])&(thickness[idx]>=distance-.28)
            idx=idx[free]
            if not len(idx):break
            solids.append((Z[free]*n+X[free])*8192+y[idx])
    cells=np.unique(np.concatenate(solids))
    col,y=divmod(cells,8192)
    z,x=divmod(col,n)
    assert not locked[z,x].any()
    assert np.all(y>h[z,x]+water[z,x]*12)
    x+=x0;z+=z0
    # The colouring follows a shared 3-D field, including at convex corners.
    s=.38*x+.92*z if big else .91*x-.41*z
    u=.92*x-.38*z if big else .41*x+.91*z
    layers=y+.21*s-.14*u+2.85*np.sin(.052*s+.039*u)+.81*np.sin(.2*s)
    joints=s+.083*y+1.45*np.sin(.063*s+.041*y)+.85*np.sin(s*.25-u*.17)
    phase=.088*layers+.28*np.sin(.072*joints)
    vein=np.mod(layers+1.12*np.sin(.16*s+.1*y),57.)
    key=np.zeros_like(x,'u1')
    key[np.cos(phase)>.12]=1
    key[np.sin(phase+.18*np.sin(u))<-.65]=2
    key[(vein<1.12)&(np.sin(.019*s-.01*u)>.14)]=3
    streak=np.abs(np.sin(.148*joints+.27*np.sin(.045*layers)))
    key[(streak<.16)&(np.sin(.034*s+.039*layers)>-.47)]=4
    top=np.r_[np.diff(cells)!=1,True]
    lichens=np.cos(.15*x+.18*z)+np.sin(.078*z-.21*x+.11*y)
    key[top&(lichens>1.03)]=5
    key[top&(lichens>1.52)]=6
    mats=['stone','andesite','tuff','diorite','deepslate','mossy_cobblestone','moss_block']
    # Collapse vertical runs. box() writes directly to the 3-D paint pass.
    ends=np.flatnonzero(top|np.r_[key[1:]!=key[:-1],True])
    starts=np.r_[0,ends[:-1]+1]
    for X,Z,Y,H,B in zip(x[ends].tolist(),z[ends].tolist(),y[starts].tolist(),y[ends].tolist(),key[ends].tolist()):
        box(X,Y,Z,X,H,Z,mats[B])
    print('jointed faces',big,'blocks',len(cells),'columns',len(np.unique(col)),'runs',len(ends),flush=True)

def build():
    ribs(20208,-16262,608,658,True)
    ribs(5236,-6375,518,437,False)
