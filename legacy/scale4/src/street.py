"""Planting and small, human-scale objects around Kuling, in quarter metres."""
from draw import *
from town import _Frame, _traverse
from scipy.spatial import cKDTree

OAK='oak_leaves:persistent=true'
GREEN='azalea_leaves:persistent=true'
SHADE='dark_oak_leaves:persistent=true'
DEEP='spruce_leaves:persistent=true'
BLOSSOM='flowering_azalea_leaves:persistent=true'
IRON='polished_blackstone'
GLOW='ochre_froglight'
TIMBER='stripped_dark_oak_wood'
WOOD='stripped_spruce_wood'
COPPER='waxed_cut_copper'
PATINA='waxed_oxidized_cut_copper'
ASH='polished_andesite'
STONES=('stone_bricks','andesite','tuff_bricks','stone','mossy_stone_bricks','polished_tuff')
IVORY='smooth_sandstone'
ICE='light_blue_wool'
VIOLET='purple_wool'
ROSE='pink_wool'
SNOW='white_wool'
BLUES=(ICE,ICE,ICE,SNOW,'blue_wool',VIOLET)
PINKS=(ROSE,ROSE,SNOW,'magenta_wool',ROSE)
BUDS=(SNOW,SNOW,'yellow_wool',SNOW)
rng=random.Random(725)

def brush(x,y,z,r,h,leaf):
    # Low and irregular on the outside, with broken highlights at the edge.
    for i in range(-r,r+1):
        for j in range(-r,r+1):
            d=(i*i+j*j)/((r+.3)**2)
            if d>rng.uniform(.83,1.1): continue
            t=round(h*math.sqrt(max(0,1-d)))
            box(x+i,y-t//2,z+j,x+i,y+t,z+j,leaf)

def posy(a,u,v,y,tones=BLUES,size=3):
    x,z=a.at(u,v)
    brush(x,a.h+y,z,size,max(1,size-1),rng.choice([SHADE,GREEN,OAK]))
    for k in range(3 if size<4 else 6):
        phi=k*2.4+x
        i=x+round(.73*size*math.cos(phi))
        j=z+round(.73*size*math.sin(phi))
        c=rng.choice(tones)
        h=a.h+y+size-rng.randint(0,1)
        put(i,h-1,j,GREEN)
        put(i,h,j,c)
        if (k+x)%3:
            put(i+1,h,j,c)
            put(i,h,j+1,c if k%2 else SNOW)
            put(i,h+1,j,c)

def border(a,u,v,U,V,y=0,tone=BLUES):
    # Rough stone edging with pale coping. Fit to either side of a path.
    u,U=sorted((u,U)); v,V=sorted((v,V))
    a.b(u,y+1,v,U,y+2,V,'stone_bricks')
    a.b(u,y+2,v,U,y+2,V,'polished_andesite_slab')
    a.b(u+1,y+2,v+1,U-1,y+2,V-1,'moss_block')
    for i in range(u+2,U,5):
        for j in range(v+2,V,5):
            if (i+j)%4:
                posy(a,i,j,y+3,tone,rng.choice([2,3,3]))
            else:
                x,z=a.at(i,j)
                brush(x,a.h+y+3,z,3,2,BLOSSOM)

def lantern(a,x,z,y=0):
    # Garden lamp with a flared copper cap.
    b=a.b
    b(x-1,y+1,z-1,x+1,y+2,z+1,ASH)
    b(x,y+3,z,x,y+12,z,IRON)
    for t in (3,10): b(x-1,y+t,z,x+1,y+t,z,IRON)
    b(x-1,y+12,z-1,x+1,y+12,z+1,IRON)
    b(x-1,y+13,z-1,x+1,y+15,z+1,GLOW)
    for i in (-1,1):
        for j in (-1,1): b(x+i,y+13,z+j,x+i,y+15,z+j,IRON)
    b(x-2,y+16,z-2,x+2,y+16,z+2,'dark_prismarine_slab')
    b(x-1,y+16,z-1,x+1,y+17,z+1,PATINA)
    a.p(x,y+18,z,COPPER)

def tea(a,u,v,cloth=None):
    # Tea for two, ceramic cups and a small vermilion pot.
    b=a.b
    b(u-3,0,v-2,u+3,0,v+2,ASH)
    for i in (-2,2):
        b(u+i,1,v,u+i,2,v,TIMBER)
        b(u+i,1,v-1,u+i,1,v+1,TIMBER)
    b(u-3,3,v-2,u+3,3,v+2,'spruce_slab')
    b(u-2,3,v-1,u+2,3,v+1,WOOD)
    a.p(u+1,4,v,'red_terracotta')
    for s in (-1,1):
        a.p(u+2*s,4,v+s,'smooth_quartz_slab')
        x=u+s*5
        b(x-1,2,v-1,x+1,2,v+1,'spruce_planks')
        for j in (-1,1):
            b(x+s,1,v+j,x+s,4,v+j,TIMBER)
            a.p(x-s,1,v+j,TIMBER)
        b(x+s,4,v-1,x+s,4,v+1,WOOD)
    if not cloth: return
    b(u,1,v,u,14,v,TIMBER)
    for i in range(-7,8):
        for j in range(-7,8):
            d=max(abs(i),abs(j),.71*(abs(i)+abs(j)))
            if d>7.2: continue
            y=14-round(d*.57)
            m=cloth if round(math.atan2(j,i)*4/math.pi)%2 else SNOW
            a.p(u+i,y,v+j,m)
            if d>=6.8: a.p(u+i,y-1,v+j,m)
    a.p(u,15,v,COPPER)

def market(a,u,v,cloth,goods):
    # A little sloping canvas stall with counter, stacked crates and wheels.
    b=a.b
    b(u-6,2,v-2,u+6,3,v+2,WOOD)
    b(u-7,3,v-2,u+7,3,v+2,TIMBER)
    for s in (-1,1):
        for j in (-2,2):
            x=u+6*s
            b(x,1,v+j,x,10-j//2,v+j,TIMBER)
            b(u+s*5,1,v+j,u+s*4,1,v+j,IRON)
            a.p(x,3,v+j+j//2,COPPER)
    for i in range(-8,9):
        m=cloth if ((i+8)//2)%2==0 else SNOW
        for j in range(-3,4):
            a.p(u+i,11-j//2,v+j,m)
        a.p(u+i,9,v+3,m)
        if i%2==0:a.p(u+i,8,v+3,m)
    for k,x in enumerate([u-4,u,u+4]):
        b(x-1,4,v-1,x+1,4,v+2,'oak_planks')
        b(x-1,5,v-1,x+1,5,v+1,goods[k])
        b(x-1,6,v,x,6,v,goods[k])
        a.p(x,5,v+2,IVORY)

def postal(a):
    # Pillar postbox and a green delivery cycle, on opposite sides of the door.
    b=a.b
    u=15;v=6
    b(u-2,1,v-2,u+2,1,v+2,ASH)
    b(u-1,2,v-1,u+1,6,v+1,'green_concrete')
    b(u-1,5,v+1,u+1,5,v+1,IRON)
    a.p(u,4,v+1,IVORY)
    b(u-2,7,v-1,u+2,7,v+1,PATINA)
    b(u-1,7,v-2,u+1,7,v+2,PATINA)
    b(u-1,8,v-1,u+1,8,v+1,'green_concrete')
    x=-17
    for i in (-4,4):
        for dx,dz in [(2,0),(1,1),(0,2),(-1,1),(-2,0),(-1,-1),(0,-2),(1,-1)]:
            a.p(x+i+dx,3+dz,v,IRON)
        a.p(x+i,3,v,ASH)
    for i,y,I,Y in ((-4,3,0,2),(-4,3,-1,5),(-1,5,0,2),(0,2,3,5),(-1,5,3,5),(3,5,4,3)):
        a.lap(x+i,y,v,x+I,Y,v,'green_concrete')
    b(x-2,6,v,x,6,v,TIMBER)
    b(x+3,6,v-1,x+3,6,v+1,IRON)
    b(x-6,6,v-1,x-4,7,v+1,PATINA)
    a.p(x-5,8,v,IVORY)

def shops(route):
    # Keep each display to the window bays, the central doors remain clear.
    for k,s,w in [(2405,1,30),(2818,-1,26),(2117,1,28),(1209,-1,32),(1636,1,32),(2584,1,35)]:
        a=route(k,s,39)
        for t in (-1,1):
            i=t*(w-13)
            a.land(i-6,4,i+6,8,0,'smooth_stone')
            tea(a,i,6)
            border(a,t*(w-5),4,t*(w-1),8,tone=PINKS if t>0 else BLUES)
    a=route(2428,-1,39)
    for t in (-1,1):
        a.land(t*17-7,4,t*17+7,8,0,'smooth_stone')
        border(a,t*26,4,t*30,8,tone=BUDS)
    postal(a)
    for k,s,cloth,goods in [
        (1790,1,'green_wool',('pumpkin','honeycomb_block','red_terracotta')),
        (3142,-1,'red_wool',('bookshelf','bookshelf','bookshelf')),
        (3291,-1,'cyan_wool',(ROSE,BLOSSOM,SNOW)),
        (2511,-1,'cyan_wool',('honeycomb_block','pumpkin','red_wool'))]:
        a=route(k,s,39)
        a.land(11,4,25,8,0,'smooth_stone')
        market(a,18,6,cloth,goods)
    # Gap in the facades between the tea shop and the bend.
    a=route(2450,1,34)
    a.land(-8,-4,8,4,0,'smooth_stone')
    market(a,0,0,'green_wool',('pumpkin','honeycomb_block','red_wool'))
    a=route(2477,1,39)
    border(a,-5,4,2,8,tone=PINKS)

def plane(a,tall,sidewalk=True):
    # Crooked scaffold branches bend away from the shopfront and over the street.
    x,z,h=a.x,a.z,a.h
    r=rng.randint(-2,2)
    main=a.at(r,2)
    wood=rng.choice(['dark_oak_wood','oak_wood','spruce_wood'])
    def limb(p,y,q,Y,radius=0):
        for i,j in [(0,0),(1,0),(0,1),(1,1),(-1,0),(0,-1)][:1 if radius==0 else 4 if radius==1 else 6]:
            line(p[0]+i,h+y,p[1]+j,q[0]+i,h+Y,q[1]+j,wood)
    limb((x,z),0,(x,z),10,2)
    limb((x,z),9,main,16,2)
    for k in range(9):
        phi=2.4*k+x
        d=rng.randint(8,13) if k<7 else rng.randint(2,6)
        u=round(d*math.cos(phi))
        v=round(6+d*math.sin(phi))
        yy=tall-rng.randint(6,12) if k<7 else tall-3
        tip=a.at(u,v)
        elbow=a.at((u+r)//2,round(v*.6))
        limb(main,15,elbow,yy-5,1)
        limb(elbow,yy-5,tip,yy,1)
        for i in range(3):
            U=u+rng.randint(-4,4); V=v+rng.randint(-2,4)
            R=rng.randint(4,7)
            if sidewalk: V=max(-10+R,V)
            top=a.at(U,V)
            H=yy+rng.randint(-2,3)
            limb(tip,yy,top,H)
            brush(top[0],h+H,top[1],R,rng.randint(3,5),
                  rng.choice([SHADE,SHADE,OAK,GREEN]) if k<7 else rng.choice([OAK,GREEN,'birch_leaves:persistent=true']))

def paving():
    # The shop terraces taper into the raw hillside. Recover the original
    # pavement profile, feathering it into the first step of each shop.
    data=np.memmap('gen/town.ops',mode='r',dtype=[('pos','>i4',(6,)),('b','>u2')])
    mats=json.load(open('gen/town.json'))[0]
    x0,z0=-1060,-19394
    sz=(1240,3250)
    road=np.zeros(sz,'i2')
    surface=np.zeros(sz,'i2')
    doorstep=np.zeros(sz,'i2')
    changed=np.zeros(sz,bool)
    ops=data['pos']
    end=np.flatnonzero(ops[:,4]==-9998)[0]
    x,y,z=ops[:end,:3].astype(int).T
    road[z-z0,x-x0]=y
    surface[z-z0,x-x0]=data['b'][:end]
    pick=(ops[:,4]==-9999)&(ops[:,2]>z0)&(ops[:,2]<z0+sz[0])
    pick[:end]=False
    for row in data[pick]:
        x,y,z,u,_,v=map(int,row['pos'])
        loc=np.s_[z-z0:v-z0+1,x-x0:u-x0+1]
        what=mats[row['b']]
        if what=='stone_bricks':doorstep[loc]=y-1
        changed[loc]=what==ASH
    dist,nearest=ndi.distance_transform_edt(doorstep==0,return_indices=True)
    for j,i in zip(*np.where(changed & (road!=0) & (doorstep==0))):
        d=dist[j,i]
        delta=int(doorstep[nearest[0,j,i],nearest[1,j,i]]-road[j,i])
        weight=max(0,min(1,(10-d)/7))
        floor(x0+i,z0+j,int(road[j,i])+round(delta*weight),mats[surface[j,i]])

def avenue():
    X,Z,H=_traverse(next(p for tags,p in ways if tags.get('name')=='牯岭街')[::-1])
    def route(k,s,d):
        i=max(0,k-36);j=min(len(X)-1,k+36)
        t=math.atan2(Z[j]-Z[i],X[j]-X[i])+(math.pi if s<0 else 0)
        return _Frame(X[k]+d*math.sin(t),int(H[k])+1,Z[k]-d*math.cos(t),t)
    paving()
    shops(route)
    # Register the original lamp, bench and canopy footprints, allowing a
    # continuous walking strip on the inside of the kerbside beds.
    old=[(2286,-1),(2380,1),(2537,-1),(2793,1),(2880,-1),(3005,1),
         (3215,-1),(3350,1),(1817,1),(1201,-1),(1020,-1)]
    poles=list(range(735,3590,89))
    cross=[810,1420,1828,2271,2575,2870,3342,3440]
    centres=cKDTree(np.column_stack((X,Z)))
    # Follow the varying pavement height under each individual planting.
    n=0
    for s in (1,-1):
        reserved=[(p-6,p+6) for p in poles]
        reserved.extend([(p-15,p+15) for p in cross])
        reserved.extend([(k-10,k+10) for k,t in old if t==s])
        for k in poles:
            if k<=1080:continue
            a=route(k,s,21)
            reserved.append((k+18*s-11,k+18*s+11))
            if k%3==0: reserved.append((k-13*s-9,k-13*s+9))
            for i in (13,18,23):
                posy(a,i,-2,3,(BLUES,PINKS,BUDS)[(k//89)%3],2)
        if s==1:reserved.extend([(3078,3155),(2362,2393)])
        # Pair the foreground tree with an opening opposite the tea shop.
        def open_at(k):return all(not (l-5<=k<=r+5) for l,r in reserved)
        for k in ([2391,2468] if s<0 else [2457])+list(range(747,3570,6)):
            if not open_at(k):continue
            a=route(k,s,21)
            if not 19.5<=centres.query((a.x,a.z))[0]<=22: continue
            if abs(int(H[k-6])-int(H[k+6]))>2:continue
            reserved.append((k-27,k+27))
            for i in range(-6,7):
                for j in range(-3,4):
                    x,z=a.at(i,j)
                    if abs(i)+abs(j)>8: continue
                    y=int(H[k+s*i])+1
                    floor(x,z,y,'rooted_dirt')
                    put(x,y+1,z,ASH if max(abs(i)/6,abs(j)/3)==1 else 'moss_block')
            plane(a,rng.randint(34,43))
            for i in (-4,4):
                posy(a,i,0,2,rng.choice([PINKS,BLUES,BLUES,BUDS]),2)
            n+=1
    print('new street trees',n)
    # A few short flights of festoon lights over the bend.
    for k in (2337,2426,2515,2604):
        left=route(k,1,21);right=route(k,-1,21)
        last=None
        for i in range(43):
            t=i/42
            x=round((1-t)*left.x+t*right.x)
            z=round((1-t)*left.z+t*right.z)
            y=left.h+23-round(16*t*(1-t))
            p=x,y,z
            if last:line(*last,*p,IRON)
            last=p
            if i in (8,14,21,28,34):
                put(x,y-1,z,COPPER)
                put(x,y-2,z,GLOW)

def villa():
    a=_Frame(1579,4260,-16509,1.090)
    # Plant loose drifts just beyond the gravel, leaving the two intersections open.
    for s in (-1,1):
        for v in range(57,111,6):
            u=round(-23*math.sin((v-52)/44))-1+s*(13+rng.randrange(3))
            if s<0 and v>96:continue
            if s>0 and v>89 and v<106:continue
            posy(a,u,v,2,BLUES if v<78 else PINKS,rng.randint(3,4))
        for v in (53,80,104):
            u=round(-23*math.sin((v-52)/44))-1+s*11
            lantern(a,u,v)
        # Low masonry garden wall with dressed piers framing the path.
        for i in range(35,78):
            for j in (1,3):
                a.b(s*i,j,132,s*i,j+1,134,rng.choice(STONES) if i%4==0 else 'stone_bricks')
            a.b(s*i,5,132,s*i,5,134,'polished_andesite_slab')
            if (i-35)%14==0:
                a.b(s*i-1,1,131,s*i+1,6,135,'tuff_bricks')
                a.b(s*i-2,7,131,s*i+2,7,135,ASH)
                a.p(s*i,8,133,GLOW)
        for i in range(38,74,6):
            posy(a,s*i,130,3,BUDS,3)
    for u,v in [(-53,66),(-50,78),(-49,90),(19,74),(12,83),(28,96),(67,95),(34,102)]:
        x,z=a.at(u,v)
        brush(x,a.h+2,z,5,3,BLOSSOM)
        posy(a,u-3,v+3,2,BLUES,4)
    tea(a,43,96,'green_wool')

def hall():
    a=_Frame(-1086,3990,-14111,-.737)
    for s in (-1,1):
        # Recessed gardens along the edges of the formal forecourt.
        border(a,s*17,124,s*32,130,tone=BUDS)
        border(a,s*47,121,s*65,127,tone=PINKS)
        border(a,s*70,93,s*80,119,tone=BLUES)
        for v in (91,116):
            lantern(a,s*67,v)
        for i in (16,23,30):
            posy(a,s*i,134,2,BUDS,4)
        for v in range(63,131,9):
            x,z=a.at(s*87,v)
            brush(x,a.h+3,z,6,rng.randint(3,5),rng.choice([SHADE,GREEN,OAK]))
            posy(a,s*83,v,2,PINKS,3)

def station():
    a=_Frame(-1207,4440,-19932)
    for s in (-1,1):
        border(a,s*39,74,s*55,80,tone=BLUES)
        border(a,s*83,73,s*102,79,tone=PINKS)
        border(a,s*134,59,s*142,78,tone=BLUES)
        border(a,s*30,55,s*45,60,tone=BUDS)
        market(a,s*92,58,'cyan_wool',('honeycomb_block','pumpkin','red_wool'))
        tea(a,s*132,49,'green_wool')
        for u in (53,146):
            x,z=a.at(s*u,85)
            plane(_Frame(x,a.h,z,math.pi),38,False)
    a=_Frame(-1533,4494,-20080,-math.atan2(484,536))
    for s in [-1,1]:
        for i in range(42,58,5):posy(a,i*s,93,3,BLUES,2)
        lantern(a,33*s,99)
        border(a,27*s,95,37*s,99,tone=PINKS)

def build():
    rng.seed(725)
    avenue()
    villa()
    hall()
    station()
