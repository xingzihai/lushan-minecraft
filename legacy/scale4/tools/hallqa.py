"""Inspect the final blocks of the meeting hall, including all three
approaches, aisles and the step up to the stage. The optional --overlay
mode is for development against the previous edition, before assembly."""
from pathlib import Path
import sys,json,math,numpy as np
import read4
from assemblyhall import frame
from collections import Counter

def test(overlay=False):
    if overlay:
        read4.root=Path('../forest/out/Lushan4')
        names=json.loads(Path('gen/assemblyhall.json').read_text())[0]
        overrides={}
        ops=np.memmap('gen/assemblyhall.ops',mode='r',dtype='>i4,>i4,>i4,>i4,>i4,>i4,>u2')
        for x,y,z,u,h,v,m in ops:
            assert x==u and z==v
            for k in range(y,h+1):overrides[x,k,z]=names[m]
    def block(x,y,z):
        if overlay and (x,y,z) in overrides:return overrides[x,y,z]
        return read4.block(x,y,z,True)
    routes=[[(8,139),(0,113),(0,61),(0,45),(0,-23),(0,-30)]]
    for s in (-1,1):
        routes.append([(s*20,94),(s*20,45),(s*33,45),(s*33,-23),(0,-23)])
        routes.append([(s*33,-23),(s*66,-23),(s*66,45),(s*33,45)])
    cells=set()
    for path in routes:
        for (u,v),(U,V) in zip(path,path[1:]):
            x,z=frame.at(u,v);X,Z=frame.at(U,V)
            n=int(math.ceil(3*math.hypot(X-x,Z-z)))
            for i in range(n+1):
                a=x+(X-x)*i/n;b=z+(Z-z)*i/n
                # width 2.4, centre of a block as the origin
                for r in range(math.floor(a-.7),math.floor(a+1.7)+1):
                    for t in range(math.floor(b-.7),math.floor(b+1.7)+1):
                        cells.add((r,t))
    seen=Counter();heights={};issues=[]
    for x,z in sorted(cells):
        v=round(-(x-frame.x)*frame.si+(z-frame.z)*frame.co)
        top=0 if v>=90 else min(8,1+(89-v)//2) if v>=74 else 8 if v>=-25 else min(12,-17-v)
        y=frame.h+top
        g=block(x,y,z)
        seen[g]+=1
        if g in ('air','water') or g.endswith('carpet'):issues.append(('ground',x,y,z,g,v))
        carpet=block(x,y+1,z).endswith('carpet')
        heights[x,z]=16*y+int(carpet)
        for j in range(1+int(carpet),10+int(carpet)):
            m=block(x,y+j,z)
            if m!='air':issues.append(('clearance',x,y+j,z,m,v));break
    for (x,z),h in heights.items():
        for w in [(x+1,z),(x,z+1)]:
            if abs(heights.get(w,h)-h)>32:issues.append(('step',x,z,h,w,heights[w]))
    print('Assembly Hall',len(routes),'paths',len(cells),'columns',len(issues),'issues',dict(seen))
    if issues:print(issues[:20])
    assert not issues
if __name__=='__main__':test('--overlay' in sys.argv)
