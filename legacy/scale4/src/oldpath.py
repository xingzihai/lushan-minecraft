"""Additional planting and stonework on the four foothill walks. Grid spacing 25 cm."""
from draw import *
from math import sin, cos, pi, hypot, radians
from functools import lru_cache

MOSS='moss_block'
MOSSY='mossy_stone_bricks'
TILE='deepslate_tiles'
CAP='deepslate_tile_slab'
EDGE='polished_tuff'
STONE='polished_andesite'
BRICK='stone_bricks'
TEA='azalea_leaves:persistent=true'
BLOOM='flowering_azalea_leaves:persistent=true'
PINK='cherry_leaves:persistent=true'
OAK='oak_leaves:persistent=true'
PINE='spruce_leaves:persistent=true'
BIRCH='birch_leaves:persistent=true'
WOOD='dark_oak_wood'
WARM='ochre_froglight'
GRASS='grass_block'
FLOOR={STONE,BRICK,'smooth_stone'}
HERBS={'lily_of_the_valley','short_grass','white_tulip','fern','pink_tulip','dandelion','cornflower'}
R=random.Random(42954)

class Walk:
    # Read only the current court from the previous pass. Never build through
    # old roofs, stone lamps or garden sculpture, even under overlapping trees.
    def __init__(self, cx,cz,low,radius,ops,materials,spawn,angle=0):
        self.cx,self.cz,self.low=cx,cz,low
        self.s=sin(radians(angle))
        self.t=math.tan(radians(angle)/2)
        self.spawn=spawn
        self.r=radius
        self.old=['air']+materials
        self.out={}
        n=2*radius+1
        self.h=np.zeros((n,n),dtype='i2')
        self.m=np.zeros((n,n),dtype='u1')
        self.v=np.zeros((n,n,110),dtype='u1')
        for x,y,z,u,b,w,k in ops[(abs(ops[:,0]-cx)<=radius)&(abs(ops[:,2]-cz)<=radius)].tolist():
            x+=radius-cx;u+=radius-cx;z+=radius-cz;w+=radius-cz
            if b==-9999:
                self.h[z:w+1,x:u+1]=y
                self.m[z:w+1,x:u+1]=k+1
            elif b>=low and y<low+110:
                self.v[z:w+1,x:u+1,max(0,y-low):b-low+1]=k+1

    @lru_cache(None)
    def grid(self,x,z):
        if self.s:
            x+=round(z*self.t)
            z-=round(x*self.s)
            x+=round(z*self.t)
        return z+self.r,x+self.r

    def height(self,x,z):
        return int(self.h[self.grid(x,z)])

    def ground(self,x,z):
        return self.old[self.m[self.grid(x,z)]]

    def original(self,x,y,z):
        i,j=self.grid(x,z)
        assert self.low<=y<self.low+110,(x,y,z,self.cx)
        b=self.old[self.v[i,j,y-self.low]]
        return b if b!='air' else self.old[self.m[i,j]] if y==self.h[i,j] else 'air'

    def p(self,x,y,z,b,write=False,trim=False):
        i,j=self.grid(x,z)
        if y<self.h[i,j] or not self.h[i,j]:return
        if y<self.h[i,j]+11 and y>self.h[i,j] and self.ground(x,z) in FLOOR and not write:return
        a=self.original(x,y,z)
        if not write and a!='air' and a not in HERBS and not (a==GRASS and y==self.h[i,j]):return
        X,Z=j+self.cx-self.r,i+self.cz-self.r
        if abs(X-self.spawn['x'])<=3 and abs(Z-self.spawn['z'])<=3:return
        key=(X,Z,y)
        if key not in self.out or write or trim:
            self.out[key]=b

    def stem(self,x,y,z,top,b,write=False):
        for h in range(y,top+1):self.p(x,h,z,b,write)

    def line(self,a,b,mat,thick=False):
        dx,dy,dz=[j-i for i,j in zip(a,b)]
        n=max(abs(dx),abs(dy),abs(dz),1)
        for j in range(n+1):
            x,y,z=[i+round(d*j/n) for i,d in zip(a,(dx,dy,dz))]
            self.p(x,y,z,mat)
            if thick:
                for u,v in ((1,0),(0,1),(1,1)):self.p(x+u,y,z+v,mat)

    def tuft(self,x,y,z,rx,ry,rz,mat):
        for i in range(-rx,rx+1):
            for j in range(-rz,rz+1):
                d=(i/(rx+.35))**2+(j/(rz+.35))**2
                if d>1.2:continue
                for k in range(-ry,ry+1):
                    if d+(k/(ry+.35))**2<.80+.38*R.random():
                        self.p(x+i,y+k,z+j,mat)

    def emit(self):
        # Vertical runs are unaffected by Donglin's rotated plan.
        last=None
        for (x,z,y),b in sorted(self.out.items()):
            if last and (x,z,b)==last and y==top+1:
                top=y
                continue
            if last:box(a,start,c,a,top,c,m)
            last=(a,c,m)=(x,z,b)
            start=top=y
        if last:box(a,start,c,a,top,c,m)
        print('walk',self.spawn['key'],len(self.out))
        self.grid.cache_clear()

def garden(c,x,z,r=7,floral=False,rock=0):
    # One broken edge of damp soil, three low, offset leaf fans and a stone.
    h=c.height(x,z)
    if not h:return
    if rock:
        for i in range(-r,r+1):
            for j in range(-r,r+1):
                d=hypot(i/(rock*.59),j/(rock*.45))
                if d>1.1:continue
                Y=h+round(rock*(1-.29*d-.45*d**3)+i*.29+sin(j)*.56)
                c.stem(x+i,h-1,z+j,Y,R.choice(['tuff','tuff','andesite','stone']))
                c.p(x+i,Y+1,z+j,R.choice(['moss_carpet',MOSS,'moss_carpet','polished_andesite_slab']))
    for i in range(5):
        a=R.random()*pi*2
        dx,dz=round(.62*r*cos(a)),round(.62*r*sin(a))
        q=R.randint(2,max(2,r//2))
        c.tuft(x+dx,h+1,z+dz,q,q//2,max(2,q-1),R.choice([OAK,TEA,TEA,BLOOM if floral else BIRCH]))
        if floral and i%2:
            c.tuft(x+dx,h+q//2+1,z+dz,2,1,2,BLOOM)
    for i in range(-r-2,r+3):
        for j in range(-r-2,r+3):
            dx,dz=x+i,z+j
            if hypot(i,j)>r+R.uniform(-1.5,2.5) or c.ground(dx,dz)!=GRASS:continue
            y=c.height(dx,dz)
            c.p(dx,y,dz,MOSS if R.random()<.75 else 'podzol')
            if R.random()<.33:c.p(dx,y+1,dz,R.choice(['fern','fern','short_grass','moss_carpet','white_tulip']))

def bamboo(c,x,z,n=9):
    h=c.height(x,z)
    garden(c,x,z,8)
    # Diameter of the mature culms is one quarter metre. Very short
    # alternating leaf sprays let the white wall show through the stand.
    for i in range(n):
        a=2.4*i
        dx=x+round(6*cos(a)*math.sqrt(i/n))
        dz=z+round(6*sin(a)*math.sqrt(i/n))
        t=R.randrange(21,42)
        if c.ground(dx,dz)!=GRASS:continue
        h=c.height(dx,dz)
        for k in range(1,t+1):
            c.p(dx,h+k,dz,'green_terracotta' if (k+i)%6 else 'green_wool')
        for k in range(t,t//3,-R.randrange(4,8)):
            a+=2.6
            u,v=round(3*cos(a)),round(3*sin(a))
            c.line((dx,h+k,dz),(dx+u,h+k+2,dz+v),OAK)
            c.tuft(dx+u,h+k+2,dz+v,2 if abs(u)>1 else 1,1,2 if abs(v)>1 else 1,R.choice([BIRCH,OAK,TEA]))

def bough(c,x,z,dx,dz,mat,ht=22):
    # A leaning old trunk and several broken, flat sprays. dx,dz is the
    # direction of the longest limb, which hangs over the path or the brook.
    h=c.height(x,z)
    wood='cherry_wood' if mat==PINK else WOOD
    def pt(u,y,v=0):
        return x+round(u*dx-v*dz),h+round(y),z+round(u*dz+v*dx)
    root,fork,knee=pt(0,0),pt(.13,ht*.47),pt(.5,ht*.78)
    for a,b in [(root,pt(-.04,4)),(pt(-.04,4),fork),(fork,knee)]:
        c.line(a,b,wood,True)
    for i in range(6):
        a=i*1.05
        c.line(pt(0,4),(x+round(4*cos(a)),h+1,z+round(4*sin(a))),wood)
    for start,u,v,t in [(knee,1,.03,1),(knee,.72,.32,1.1),(knee,.59,-.27,1.18),
                        (fork,-.23,.32,1.25),(fork,-.39,-.07,1.02),(fork,.18,-.56,.87),
                        (fork,.04,.16,1.54)]:
        tip=pt(u,t*ht,v)
        mid=pt(.7*u+.02,ht*(t-.12),v*.52)
        c.line(start,mid,wood)
        c.line(mid,tip,wood)
        a,b,d=tip
        for j in range(4):
            m=a+R.randint(-4,4);n=d+R.randint(-4,4)
            y=b+R.randint(-1,3)
            c.line(tip,(m,y,n),wood)
            c.tuft(m,y,n,R.randrange(3,6),R.randint(1,2),R.randrange(3,5),mat)
            if mat==TEA:
                for k in range(4):
                    # Suspended willow sprays, kept clear above the walkway.
                    p,q=m+R.randint(-2,2),n+R.randint(-2,2)
                    c.stem(p,y-R.randint(4,13),q,y,R.choice([TEA,OAK]))
    garden(c,x,z,6,True)

def paving(c,x,z0,z1,r):
    # Wide, worn flagstone courses, dark borders and chipped outer bricks.
    for z in range(z0,z1+1):
        bands=R.choices([STONE,'smooth_stone','andesite'],[6,2,2],k=6) if z==z0 or z%3==0 else bands
        for i in range(-r,r+1):
            X=x+i
            y=c.height(X,z)
            if c.original(X,y,z) not in FLOOR:continue
            d=r-abs(i)
            if d==0:b=R.choice([MOSSY,BRICK,'cracked_stone_bricks',BRICK])
            elif d==1:b=EDGE
            elif d==2:b='smooth_stone' if z%9 else 'chiseled_stone_bricks'
            else:b=bands[(i+r+3*(z//3%2))//7]
            c.p(X,y,z,b,True)

def lantern(c,x,z):
    h=c.height(x,z)
    # Cut the new shrubbery back around a lantern without touching the old masonry.
    def lay(i,y,j,b):
        c.p(i,h+y,j,b,trim=True)
    for u in range(-2,3):
        for v in range(-2,3):
            i,j=x+u,z+v
            d=max(abs(u),abs(v))
            for y in range(min(c.height(i,j)-h+1,1),2):
                lay(i,y,j,EDGE if d==2 else BRICK)
            if d==0:
                for y in range(2,5):lay(i,y,j,'chiseled_stone_bricks')
            if d<=1:
                lay(i,5,j,STONE)
                for y in range(6,9):lay(i,y,j,EDGE if u and v else WARM)
                lay(i,10,j,CAP if d else TILE)
            lay(i,9,j,TILE if d<=1 else CAP)
    lay(x,11,z,'polished_blackstone_wall')

def moon(c,x):
    # The transverse walk passes through the bottom chord of a circular
    # opening, so the whole middle ten blocks are clear down to pavement.
    for j in range(-16,17):
        z=13+j
        top=23-(abs(j)//6)*2
        for i in range(-2,3):
            X=x+i
            for k in range(1,top+1):
                d=hypot(j,k-8)
                if d<=9.85:continue
                if d<11.5:b=EDGE if d<10.9 else BRICK
                elif abs(i)==2:continue
                elif k<4:b=R.choice([BRICK,MOSSY,'cracked_stone_bricks'])
                else:b='white_concrete'
                c.p(X,442+k,z,b,True)
            c.p(X,443+top,z,TILE,True)
            if not i:c.p(X,444+top,z,'polished_blackstone_bricks',True)
            if abs(i)==2:c.p(X+(1 if i>0 else -1),443+top,z,CAP,True)
    # Lanterns on the two outer piers.
    for i in [-4,4]:
        for j in [-13,13]:lantern(c,x+i,13+j)

def lattice(c,x,z):
    # Ink-grey octagonal tracery, open to the planting behind the wall.
    for u in range(-6,7):
        for k in range(-4,5):
            d=max(abs(u),abs(k)*1.22,(abs(u)+abs(k))*.78)
            if d>5.65:continue
            for i in range(-1,2):
                b=EDGE if d>=4.4 else WOOD if i==0 and (abs(k)+abs(u)==3 or not k or not u) else 'air'
                c.p(x+u,448+k,z+i,b,True)

def brook(c):
    # Broken cobble shelves recede into the water under both banks. Individual
    # rocks sit at different levels above the current, rooted in the bed.
    for sign in [-1,1]:
        for x in range(-222,257):
            if min(abs(x-q) for q in (-154,0,165))<14:continue
            z=153+round(3*sin(x*.05)+4*sin(x*.037))+sign*(16+round(3*sin(x*.075)))
            if R.random()<.25:
                r=R.choice([1,1,2,3,4])
                for i in range(-r,r+1):
                    for j in range(-r,r+1):
                        Y=round(436+r-.33*i-.4*j*sign-.9*hypot(i,j))
                        if Y<436:continue
                        X,Z=x+i,z+j*sign
                        if c.height(X,Z)>=442:continue
                        c.stem(X,433,Z,Y,R.choice(['tuff','stone','mossy_cobblestone','andesite']),True)
                        if R.random()<.4:c.p(X,Y+1,Z,'moss_carpet')
            if R.random()<.12 and c.ground(x,z-2*sign)=='water':
                c.p(x,437,z-2*sign,'lily_pad')
            if x%11==0 and c.ground(x,z+sign*7)==GRASS:
                garden(c,x,z+sign*7,R.randrange(4,8),x%3==0,R.choice([0,3,4]))
    # Small carved caps on the existing parapet piers.
    for x in [-154,0,165]:
        for j in range(-32,33):
            y=442+round(5*(1-(j/32)**2))
            for s in [-1,1]:
                if j%7==0 or abs(j)==32:
                    for dx in [-1,0,1]:
                        for dz in [-1,0,1]:
                            c.p(x+10*s+dx,y+6,153+j+dz,'polished_andesite_slab' if dz or dx else 'chiseled_stone_bricks',True)
                    c.p(x+10*s,y+7,153+j,'smooth_stone_slab')
                if abs(j)>8:
                    for k in range(437,y):
                        if c.original(x+10*s,k,153+j)==BRICK and R.random()<.4:
                            c.p(x+10*s,k,153+j,R.choice([MOSSY,'cracked_stone_bricks',EDGE]),True)
            for i in range(-8,9):
                b=EDGE if abs(i)==8 else 'smooth_stone' if abs(i)==7 else STONE
                if abs(i)<7 and j%5==0:b='andesite'
                c.p(x+i,y,153+j,b,True)

def academy(c):
    for x in [-154,0,165]:
        paving(c,x,112,120,9)
        paving(c,x,186,224,9)
        paving(c,x,1,69,9)
    brook(c)
    # The large close branches sit high enough to frame the inscription,
    # the lower shoots trail away from the centre of the bridge.
    bough(c,-21,196,19,-13,PINK,23)
    bough(c,26,181,3,-19,TEA,19)
    bough(c,-34,171,6,-15,TEA,20)
    bough(c,35,132,10,16,PINK,15)
    bough(c,-37,126,-7,17,PINE,19)
    bough(c,114,179,12,-14,TEA,20)
    bough(c,-103,129,4,21,PINK,17)
    bough(c,-181,133,12,15,TEA,18)
    for x in [-154,0,165]:
        for s in [-1,1]:
            garden(c,x+s*17,193,6,True,4)
            garden(c,x+s*19,121,6,True,5)
            garden(c,x+s*20,113,5,False)
    for x in [-206,-112,-63,64,111,221]:
        lattice(c,x,91)
    for s in [-1,1]:
        moon(c,s*77)
        # Give each gate a different interior view through its round opening.
        bamboo(c,s*64,31,11)
        bamboo(c,s*94,34,7)
        bamboo(c,s*57,101)
        bamboo(c,s*118,101,7)
        bamboo(c,s*91,-59,8)
        garden(c,s*21,31,6,True,5)
        garden(c,s*27,52,8,True)
        garden(c,s*42,68,8,False,6)
        garden(c,s*61,52,7,True,8)
        garden(c,s*91,23,5,True,5)
        garden(c,s*64,23,5,True,3)
        garden(c,s*56,1,6,False,5)
        for z in [100,107,118,126]:garden(c,s*70,z,6,z!=107,3 if z==107 else 0)
        for z in [-99,-64,-52,-18,35,66]:
            garden(c,(-154 if s<0 else 165)+20*s,z,7,True,5 if z==-18 else 0)
        for x in range(49,129,12):garden(c,s*x,96,6,R.random()<.3)
    bough(c,-41,24,6,-17,PINK,15)
    bough(c,34,24,-7,-17,PINE,19)
    bough(c,-112,56,-18,-14,PINK,18)
    bough(c,111,49,19,8,PINE,20)
    # A paired branch under the near side of a moon gate, above head height.
    bough(c,91,26,-1,-16,PINK,16)
    bough(c,-92,26,-2,-16,PINE,17)
    # Keep the original footings of the two white deer fully visible.
    for s in [-1,1]:
        for j in range(23,63,8):
            garden(c,s*18,j,4,True)

def pagoda(c):
    paving(c,0,42,234,10)
    # Low mats of flowering shrubs along the straight approach, tapering
    # towards the pagoda. The stone centre stays clear from threshold to stair.
    for s in [-1,1]:
        for j in (63,75,102,141,154,192,220,236):
            garden(c,s*20,j,8,j%3!=0,5 if j in (75,154,220) else 0)
        for j in [86,168,228]:
            bamboo(c,s*38,j,10)
        for j in [137,161,191,228]:
            garden(c,s*32,j,9,True,7 if j!=161 else 0)
        for j in [86,100,136,171,180,224]:
            garden(c,s*16,j,5,j%2==0)
        for j in [91,178,218]:
            lantern(c,s*15,j)
        for j in [-54,-18,12,62,92]:
            garden(c,s*76,j,7,True,R.choice([0,5,7]))
    # Silhouetted pine on one side, flowering bough on the other.
    bough(c,-24,187,14,-6,PINE,22)
    bough(c,27,164,-12,3,PINK,19)
    bough(c,31,95,-15,8,PINE,20)
    bough(c,-28,61,13,8,PINK,16)
    for x in [101,179]:
        bamboo(c,x,72,14)
        garden(c,x,101,10,True,8)
        garden(c,x,-55,9,True,6)
    for s in [-1,1]:
        for z in [-62,-21,2,77,105]:
            garden(c,140+s*15,z,7,True,5 if s==1 else 0)
    bough(c,125,81,12,-17,PINK,18)
    bough(c,114,-32,15,7,PINE,19)

def xiufeng(c):
    paving(c,-66,-3,168,8)
    paving(c,-66,213,249,8)
    # Moss and fern shelves echo the stepped terrain, climbing to red eaves.
    for s in [-1,1]:
        for z in range(14,46,6):
            garden(c,-66+s*18,z,7,z%3==0,R.randint(3,7))
        for z in [68,80,95,112,122,157,219,245]:
            garden(c,-66+s*19,z,6,True,R.choice([4,5,0]))
        for z in [39,71,122]:
            lantern(c,-66+s*13,z)
        bamboo(c,-66+s*53,98,11)
        bamboo(c,-66+s*60,217,9)
        for z in range(-73,-167,-10):
            garden(c,-66+s*17,z,7,z%3==0,R.randint(5,9))
        for z in [-90,-123,-151]:
            lantern(c,-66+s*12,z)
        for x in [84,101,113,251]:
            garden(c,x,137+s*12,7,True,6)
        for x in [-148,-123,-96,-33,-10,18,45,71]:
            garden(c,x,137+s*11,6,True,4 if s<0 else 0)
    bough(c,-87,79,10,-14,PINE,21)
    bough(c,-46,62,-10,-15,PINK,20)
    bough(c,-143,68,18,-8,PINK,24)
    bough(c,107,151,18,-4,TEA,21)
    bough(c,110,119,15,-14,PINK,22)
    bough(c,228,201,-16,-9,TEA,18)
    bough(c,253,117,-18,4,TEA,21)
    for x,z in [(148,63),(193,53),(241,77),(125,179),(144,207),(205,222),(240,197)]:
        garden(c,x,z,10,True,8)
    for x in (-152,-121,-20,26,67,109,253):
        lantern(c,x,126)
    bamboo(c,66,167)
    bamboo(c,-145,113)

def donglin(c):
    for start,stop in [(-245,-191),(-171,-76),(-57,-22),(1,130),(241,468)]:
        paving(c,0,start,stop,14)
    for s in [-1,1]:
        # Varied banks under old cedars. Avoid the transverse walks and
        # preserve the space for the bell and drum, ponds and incense vessel.
        for z in range(253,450,16):
            garden(c,s*35,z,9,z%3==0,R.choice([0,5,6]))
        for z in [271,311,388,423]:
            bamboo(c,s*49,z,7)
        for z in [-288,-279,-266,-250,-237,-223,-212,-203,-158,-145,-125,-113,-91,-80,-51,-31,2,15,125]:
            garden(c,s*27,z,9,True,5 if z%2 else 0)
        for z in [-225,-127,-36]:
            lantern(c,s*19,z)
        for z in [-270,-225,-131,-41]:
            bamboo(c,s*58,z,12)
        for z in [9,137]:
            garden(c,s*56,z,10,True,6)
        for z in [38,63,102,124]:
            garden(c,s*84,z,7,True,4)
        for x in range(32,74,10):
            garden(c,s*x,19,5,True)
            garden(c,s*x,123,5,True)
        for x in [22,39,57]:
            garden(c,s*x,-49,9,False,7)
    bough(c,34,-145,-18,-7,PINE,25)
    bough(c,-33,-135,20,-3,PINK,22)
    bough(c,-39,-221,22,4,PINE,24)
    bough(c,39,-251,-18,5,PINK,20)
    bough(c,-48,11,6,22,TEA,20)
    bough(c,41,128,-6,-20,TEA,21)
    bough(c,43,8,-13,20,PINK,17)
    bough(c,-39,131,-4,-23,TEA,17)

def build():
    R.seed(42954)
    mats,spawns,_=json.load(open('gen/temples.json'))
    a=np.fromfile('gen/temples.ops',dtype=[('q','>i4',6),('m','>u2')])
    ops=np.column_stack([a['q'],a['m']]).astype('i4')
    for f,cx,cz,low,extent,angle in [
        (academy,23828,4771,420,310,0),
        (donglin,-11811,-31541,435,534,14),
        (pagoda,-13621,-31837,400,301,0),
        (xiufeng,2575,25180,314,301,0)]:
        spawn=next(s for s in spawns if s['key']==f.__name__)
        c=Walk(cx,cz,low,extent,ops,mats,spawn,angle)
        f(c)
        c.emit()
        del c
