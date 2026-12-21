"""Shade and fern banks in the breaks of the old Dalin avenue.
Only add above the previous grading. Run after dalin and verandas, assemble
before them to keep every earlier artistic placement authoritative.
"""
from dalin import point,UN,VN,H,X,Z
import numpy as np, json, random, math
from draw import put
from pathlib import Path
from scipy.spatial import cKDTree
from scipy.ndimage import maximum_filter

A=3600
B=18550
def plots():
    # Local survey: elevations on the narrow engineered berms, objects
    # occupying the lower 13 blocks, and protected man-made plots.
    ground=np.zeros((2000,3700),np.int16)
    busy=np.zeros_like(ground,dtype=bool)
    house=busy.copy()
    green={'grass_block','rooted_dirt','podzol','moss_block'}
    for name in ('dalin','suburbs','verandas','lakes','waterside'):
        d=np.memmap('gen/'+name+'.ops',mode='r',dtype=[('p','>i4',(6,)),('b','>u2')])
        mats=json.loads(Path('gen/'+name+'.json').read_text())[0]
        x,y,z,u,v,t=d['p'].T
        take=(x>=-A)&(u<100)&(z>=-B)&(t<2000-B)
        if name=='dalin':
            keep=take&(v==-9999)&np.isin(d['b'],[i for i,m in enumerate(mats) if m in green])
            ground[z[keep]+B,x[keep]+A]=y[keep]
            take&=(v>0)&(y<=ground[np.clip(z+B,0,1999),np.clip(x+A,0,3699)]+13)
        for x,y,z,u,v,t in d['p'][take].tolist():
            if name!='dalin':
                house[z+B:t+1+B,x+A:u+1+A]=True
            elif v>0:
                busy[z+B:t+1+B,x+A:u+1+A]=True
    return ground,busy,house

def build():
    rand=random.Random(937538)
    R=rand.randint
    ground,busy,house=plots()
    free=(ground>0)&~busy&~house
    # Only place trunks in real breaks of the avenue. The shore-facing
    # side, verandas and approaches to the pavilion stay open.
    tree_ok=free & ~maximum_filter(house,size=9)
    walk=cKDTree(np.c_[X,Z])
    leaf=lambda name:name+'_leaves:persistent=true'
    ferns=0;rosettes=0;stools=0;trees=[];spots=[]
    def wood(s,d,v):
        nonlocal trees
        x,g,z=point(s,d*v); y=int(ground[z+B,x+A])
        if not tree_ok[z+B,x+A] or abs(y-g)>5:return False
        if sum(free[z+B-1:z+B+2,x+A-1:x+A+2].flat)<6:return False
        if any((x-u)**2+(z-w)**2<18**2 for u,w in spots):return False
        hand=rand.choice([-1,1])
        # Choose how much of the road to roof over. The cedar slope
        # carries the longest leaning trees; light breaks at both ends.
        span=R(20,29) if 1500<s<2190 else R(11,19)
        ht=R(31,43)
        b=rand.choice(['oak_wood','dark_oak_wood','dark_oak_wood'])
        hue=leaf(rand.choice(['dark_oak','oak','oak','azalea']))
        crown={}; timber={}
        def at(u,h,r):
            return round(x+hand*VN[s]*u-d*UN[s]*r),g+h,round(z-hand*UN[s]*u-d*VN[s]*r)
        def limb(o,end,wide=0):
            n=max(1,*[abs(a-b) for a,b in zip(o,end)])*2
            for i in range(n+1):
                a,h,c=[round(u+(v-u)*i/n) for u,v in zip(o,end)]
                for j,k in [(0,0),(0,1),(1,0),(0,-1),(-1,0)][:1+4*wide]:
                    timber[a+j,h,c+k]=b
        def puff(o,w,r,hue):
            a,h,c=o
            for i in range(-w,w+1):
                for j in range(-w,w+1):
                    t=1-(i*i+j*j)/w**2+rand.uniform(-.14,.14)
                    if t<0:continue
                    m=round(math.sqrt(t)*r)
                    for l in range(-m,m+1):
                        if abs(l)==m and R(0,8)==0:continue
                        crown[a+i,h+l,c+j]=hue
        knee=at(2,12,2);crotch=at(-1,19,6)
        limb((x,y+1,z),knee,1);limb(knee,crotch,1)
        for i in range(5):
            theta=1.257*i+rand.random()
            a=x+round(math.cos(theta)*R(4,7));c=z+round(math.sin(theta)*R(4,7))
            floor=int(ground[c+B,a+A])
            if free[c+B,a+A] and abs(floor-y)<=4:
                limb((x,y+R(4,7),z),(a,floor+1,c))
        # Angular, subdividing boughs; distinct low wing over the walk.
        for u,h,r in [(R(2,9),R(23,28),span),(-12,ht-5,span//2),(9,ht,7),(-5,ht+2,-4)]:
            elbow=at(u//2,(h+18)//2,round(5+(r-5)*.62))
            limb(crotch,elbow,int(r==span))
            for step in (-1,1):
                tip=at(u+step*R(3,6),h+R(-1,2),r+R(-4,4))
                limb(elbow,tip)
                puff(tip,R(6,8),R(3,5),hue)
                cap=tip[0]+R(-3,3),tip[1]+4,tip[2]+R(-3,3)
                puff(cap,R(4,6),3,hue if R(0,4) else leaf('azalea'))
        crown.update(timber)
        # Reject low boughs over the whole carriageway, not just its centre.
        low=[p for p in crown if p[1]<g+22]
        dist,idx=walk.query([(a,c) for a,h,c in low])
        if np.any((dist<13.6)&(np.array([h for a,h,c in low])<=H[idx]+14)):return False
        for (a,h,c),mat in crown.items():
            if h>ground[c+B,a+A]:put(a,h,c,mat)
        spots.append((x,z));trees.append((s,d))
        return True
    for lo,hi,spacing in [(728,920,64),(1210,1345,50),(1510,1775,24),(1840,1930,37),(1990,2170,29),(3200,3390,50),(3470,3680,34),(3870,4060,55),(4270,4410,47)]:
        for s in range(lo,hi,spacing):
            for d in ([-1,1] if s<2450 else [-1]):
                if s<1450 and d>0:continue
                for _ in range(32):
                    if wood(s+R(-11,11),d,R(21,31)):break
    # Nested colonies follow moist strips in the existing grass,
    # leaving the sunnier intervening stretches clear.
    for d in [-1,1]:
        for start,end in [(530,810),(1050,1250),(1360,1790),(1850,2190),(2510,2940),(3080,3430),(3490,3650),(3760,4450)]:
            if d>0 and start>2450:continue
            s=start+R(1,14)
            while s<end:
                v=R(16,28);n=R(5,20)
                for j in range(n):
                    q=s+j; w=v+round(3*math.sin(j*.3))
                    for _ in range(6):
                        a,g,c=point(q+R(-3,3),d*(w+R(-4,4)))
                        if not free[c+B,a+A]:continue
                        h=int(ground[c+B,a+A])
                        if abs(g-h)>9 or walk.query((a,c))[0]<14:continue
                        free[c+B,a+A]=False
                        mat=rand.choice(['fern']*6+['moss_carpet']*3+['short_grass'])
                        if 1350<q<2200 and R(0,12)==0:mat='lily_of_the_valley'
                        put(a,h+1,c,mat);ferns+=1
                    if j%4:continue
                    a,g,c=point(q,d*(w+3));h=int(ground[c+B,a+A])
                    if not free[c+B,a+A] or abs(g-h)>6:continue
                    if walk.query((a,c))[0]<19:continue
                    free[c+B,a+A]=False
                    # Arching fronds above tiny woody stools.
                    put(a,h+1,c,'oak_wood');put(a,h+2,c,leaf('azalea'))
                    for i in range(6):
                        theta=i*1.047+rand.uniform(-.2,.2)
                        for r in range(1,R(3,5)):
                            u=a+round(r*math.sin(theta));t=c+round(r*math.cos(theta))
                            if not ground[t+B,u+A] or house[t+B,u+A] or busy[t+B,u+A]:break
                            b=h+[2,3,3,2,1][r]
                            if b<=ground[t+B,u+A]:break
                            put(u,b,t,leaf('azalea' if r<3 else 'oak'))
                            free[t+B,u+A]=False
                    stools+=1
                s+=n+R(8,31)
    print('Dalin: trees',len(trees),trees,'ground layer',ferns,'stools',stools)
