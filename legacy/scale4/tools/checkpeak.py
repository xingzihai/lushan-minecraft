"""Verify each trail and junction from the final Anvil data, including
the last two metres on the existing Three Peaks approach."""
from read4 import block
from peakpath import layout,ROUTES
import math
import numpy as np
from collections import Counter
def verify():
    g=np.fromfile('gen/peakpath.ops',dtype='>i4,>i4,>i4,>i4,>i4,>i4,>u2').view(np.recarray)
    g=g[g.f4==-9999]
    floor={(int(x),int(z)):int(y) for x,y,z in zip(g.f0,g.f1,g.f2)}
    from peakpath import STAIRS
    pavement=set(STAIRS+['stone','tuff','mossy_cobblestone','polished_diorite'])
    road,walks=layout()
    cols=set()
    for walk in walks:
        for x,z in walk:
            for a in range(-2,3):
                for b in range(-2,3):
                    if a*a+b*b<=4:cols.add((x+a,z+b))
    errors=[]
    seen=Counter()
    for x,z in sorted(cols):
        # The old three-peak approach has one grass shoulder at the outside
        # of its bend. It must still be walkable and clear.
        allowed=pavement | {'grass_block'} if (x,z)==(14746,-8422) else pavement
        y=floor.get((x,z))
        if y is None:
            assert x>=14746
            y=next((t for t in range(5327,5322,-1) if block(x,t,z,True) in allowed),None)
            if y is None:
                errors.append(('seam',x,z))
                continue
            floor[x,z]=y
        mat=block(x,y,z,True)
        seen[mat]+=1
        if mat not in allowed:errors.append(('floor',x,y,z,mat))
        for h in range(1,10):
            b=block(x,y+h,z,True)
            if b!='air':errors.append(('clearance',x,y+h,z,b))
    for x,z in cols:
        for col in [(x,z+1),(x+1,z)]:
            if col in cols and (x,z) in floor and col in floor and abs(floor[x,z]-floor[col])>1:
                errors.append(('step',x,z,col,floor[x,z],floor[col]))
    length=sum(math.hypot(u-x,v-z) for path in ROUTES for (x,z,_),(u,v,_) in zip(path,path[1:]))/4
    print('Five Peaks plan length m %.2f'%length,'centre columns',len(set().union(*walks)),'corridor columns',len(cols),'clearance 9','issues',len(errors))
    print(seen)
    if errors:print(errors[:35])
    assert not errors
if __name__=='__main__':verify()
