"""Lake walks, at four blocks to a metre. Additions to the existing lakes pass.

Use the finished grading from lakes.ops to fit the planting to the paths.
No grading changes to surveyed paths, dam, bridge, or pavilion foundations.
"""
from draw import *
from math import sin,cos,tau,pi,hypot,sqrt,atan2
from lakes import _orb,_branch,_box,_column,_pendant

R=random.Random(17402)
pick,rand,ri=R.choice,R.random,R.randint
stone='polished_andesite'
tile='deepslate_tiles'
wood='stripped_dark_oak_wood'
log='dark_oak_wood'
red='stripped_mangrove_log'
jade='dark_prismarine'
grass='grass_block'
moss='moss_block'
leaf=':persistent=true'
green='azalea_leaves'+leaf
bloom='flowering_azalea_leaves'+leaf
willow='birch_leaves'+leaf
cherry='cherry_leaves'+leaf
frost='smooth_quartz'
pink='pink_wool'
cream='white_wool'
sun='ochre_froglight'
ground={}
busy=set()
def survey():
    # Retain the last grading operation in each column. Exclude low art,
    # notably rockeries, benches, lower trunks, walls, and column bases.
    ground.clear();busy.clear()
    palette=json.loads(Path('gen/lakes.json').read_text())[0]
    for x,y,z,u,h,v,b in struct.iter_unpack('>6iH',Path('gen/lakes.ops').read_bytes()):
        if h==-9998:continue
        if h==-9999:
            for a in range(x,u+1):
                for c in range(z,v+1):ground[a,c]=(y,palette[b])
        elif (palette[b] in ['cherry_wood','oak_wood','spruce_wood',wood,log,stone,'tuff',red,
                            'stone','stone_bricks','mossy_cobblestone',frost,green,bloom]):
            for a in range(x,u+1):
                for c in range(z,v+1):
                    if y<=ground.get((a,c),(0,))[0]+7:busy.add((a,c))

def globe(x,y,z,r,h,d,b):
    _orb(round(x),round(y),round(z),r,h,d,b)

def flowers(x,z,rx,rz,kind=0):
    """Elliptical drifts break into lower, ragged edges at the flagstones."""
    seed=rand()*tau
    for i in range(-rx,rx+1):
        for j in range(-rz,rz+1):
            p=x+i,z+j
            y,b=ground.get(p,(0,None))
            if b!=grass or p in busy:continue
            d=hypot(i/rx,j/rz)+.13*sin(seed+i*.83+j*.29)+rand()*.23
            if d>1.05:continue
            busy.add(p)
            a,c=p
            if d>.81:
                if rand()<.7:put(a,y+1,c,pick(['fern','white_tulip','allium','pink_tulip','azure_bluet']))
                continue
            amt=round((1.1-d)*2.6+.5*rand())
            box(a,y+1,c,a,y+amt,c,green if rand()<.72 else bloom)
            if rand()<.52:
                color=pick([[cherry,cherry,bloom,pink],[cream,cherry,'white_carpet',green],
                            [bloom,bloom,'magenta_wool',cherry],[green,green,bloom,'moss_carpet']][kind])
                put(a,y+amt+1,c,color)

def willow_tree(x,y,z,heading,size=1):
    """A pollarded willow with crooked knees, broad fans and trailing shoots."""
    bark='oak_wood'
    ca,sa=cos(heading),sin(heading)
    def p(u,h,v):
        return (round(x+size*(u*ca-v*sa)),round(y+size*h),round(z+size*(u*sa+v*ca)))
    def branch(a,b,w):
        _branch(*p(*a),*p(*b),w,bark)
    base=(0,0,0);fork=(2,12,1)
    _column(x,y-3,z,y+3,1,bark)
    branch(base,(-1,6,0),2);branch((-1,6,0),fork,2)
    for j in range(5):
        a=j*tau/5
        branch((0,4,0),(4*cos(a),-1,4*sin(a)),1)
    for j,(u,h,v) in enumerate([(19,21,-6),(11,25,8),(4,20,-11),(-6,22,-5),(-4,24,8),
                                   (3,31,0),(10,29,-4),(20,18,4),(12,20,-14),(6,18,14)]):
        kink=(u*.43+1,h*.74,v*.55)
        branch(fork,kink,1);branch(kink,(u,h,v),0)
        for k in range(3):
            a=k*tau/3+j*.79
            U,H,V=u+4*cos(a),h+ri(-2,1),v+4*sin(a)
            branch((u,h,v),(U,H,V),0)
            X,Y,Z=p(U,H,V)
            globe(X,Y,Z,4,3,4,willow if k else green)
            for n in range(5):
                b=a+R.uniform(-1.4,1.4)
                q=(U+3.3*cos(b),H,V+3.3*sin(b))
                length=R.uniform(.33,.84)*H
                if U>10 and n<2:length=H+R.uniform(-4,3)
                # Wind draws the loose strands slightly outward near the tips.
                prev=p(*q)
                for s in [.18,.53,.78,1]:
                    cur=p(q[0]+(1.8+cos(b))*s,q[1]-length*s,q[2]+1.8*s*sin(b))
                    line(*prev,*cur,green if n==4 else willow)
                    prev=cur

def flowering_tree(x,y,z,side,scale=1):
    """Peach boughs open away from the axis of the gate."""
    bark='cherry_wood'
    def p(u,h,v):return round(x+u*side*scale),round(y+h*scale),round(z+v*scale)
    def stem(a,b,w):_branch(*p(*a),*p(*b),w,bark)
    stem((0,-2,0),(1,6,-1),2)
    stem((1,6,-1),(-2,13,1),1)
    for i,(u,h,v) in enumerate([(-6,23,6),(1,27,2),(8,18,-4),(-6,19,-5),
                                 (5,23,10),(15,16,9),(-12,19,12),(0,17,-10),(7,27,-2)]):
        m=(-1+u*.49,h*.72,v*.58)
        stem((-2,13,1) if h>=20 else (1,6,-1),m,1)
        stem(m,(u,h,v),0)
        for j in range(4):
            a=i+j*tau/4
            w=(u+4*cos(a),h+ri(-2,2),v+4*sin(a))
            stem((u,h,v),w,0)
            X,Y,Z=p(*w)
            r=max(2,round(ri(4,6)*scale))
            globe(X,Y,Z,r,max(2,r//2),r,cherry)
            if rand()<.48:globe(X+side*r*.7,Y-2,Z,2,1,2,cherry)

def lotus_bed(x,z,y,rx,rz):
    """Waterlilies in loose rafts. Cupped petals sit above split circular pads."""
    taken=[]
    for k in range(rx*rz//4):
        u,v=ri(-rx,rx),ri(-rz,rz)
        if hypot(u/rx,v/rz)>.84+rand()*.21:continue
        a=x+u;c=z+v
        if any(hypot(a-i,c-j)<r+1 for i,j,r in taken):continue
        if rand()<.42:
            put(a,y+1,c,'lily_pad')
            continue
        r=pick([1,2,2,3]);taken.append((a,c,r))
        orient=tau*rand()
        for i in range(-r,r+1):
            for j in range(-r,r+1):
                if hypot(i,j)>r+.16 or (i or j) and cos(orient-atan2(j,i))>.94:continue
                put(a+i,y+1,c+j,'moss_carpet')
        if r>=2 and rand()<.42:
            col=pick([pink,cream,pink])
            put(a,y+1,c,green)
            for i,j in [(-1,0),(0,1),(1,0),(0,-1)]:
                put(a+i,y+2,c+j,col)
                put(a+i,y+1,c+j,green)
            put(a,y+2,c,'yellow_wool')
            if r==3:
                for i,j in [(1,1),(1,-1),(-1,1),(-1,-1)]:
                    put(a+i,y+2,c+j,cherry if col==pink else cream)

def reeds(x,z,y,r=6):
    """Small gravel shoal, iris blades and brown seed heads in the shallows."""
    for i in range(-r,r+1):
        for j in range(-r,r+1):
            d=hypot(i,j*1.27)/r+.15*sin(i+j*.4)+.28*rand()
            if d>1:continue
            a,c=x+i,z+j
            box(a,y-4,c,a,y-1,c,'clay')
            if d<.6:put(a,y,c,pick([moss,'andesite',moss,'coarse_dirt']))
            if rand()<.4:
                h=ri(2,6)
                line(a,y,c,a,y+h,c,pick(['green_terracotta','green_wool',moss]))
                if h>=5 and rand()<.58:put(a,y+h+1,c,'brown_wool')
            elif d<.58 and rand()<.75:put(a,y+1,c,pick(['fern','allium','cornflower','short_grass']))

def ground_light(x,y,z):
    _box(x,y,z,2,'mossy_stone_bricks')
    _box(x,y+1,z,1,stone)
    put(x,y+2,z,'chiseled_stone_bricks')
    _box(x,y+3,z,1,'polished_tuff')
    _column(x,y+4,z,y+5,1,sun)
    for i in [-1,1]:
        for j in [-1,1]:line(x+i,y+4,z+j,x+i,y+5,z+j,log)
    _box(x,y+6,z,2,'deepslate_tile_slab:type=top')
    _box(x,y+7,z,1,'polished_blackstone_slab')
    put(x,y+7,z,'polished_blackstone')
    put(x,y+8,z,'polished_blackstone_slab')

def tea(x,y,z):
    # Low stone table with timber stools, tea tray and porcelain bowls.
    _column(x,y+1,z,y+2,1,'polished_tuff')
    _box(x,y+3,z,4,'polished_diorite',3)
    for i in [-4,4]:
        for j in [-3,3]:put(x+i,y+3,z+j,'air')
    _box(x-1,y+4,z,2,'brown_carpet',1)
    put(x-1,y+4,z,'white_terracotta')
    put(x-1,y+5,z,'smooth_quartz_slab')
    put(x+2,y+4,z+1,'smooth_quartz_slab')
    put(x-3,y+4,z-2,'smooth_quartz_slab')
    put(x+3,y+4,z-2,'lantern')
    for i,j in [(-7,0),(7,0),(0,-6),(0,6)]:
        _box(x+i,y+1,z+j,1,wood)
        _box(x+i,y+2,z+j,1,'spruce_planks')
        _box(x+i,y+3,z+j,1,'brown_carpet')

def island():
    # Two different silhouettes frame the pavilion from the last bridge turn.
    willow_tree(-3702,4072,-16781,-.57,.86)
    flowering_tree(-3734,4072,-16746,-1,.83)
    for x,z,y in [(-3729,-16753,4072),(-3720,-16778,4072),(-3795,-16777,4072),
                  (-3900,-16825,4072),(-3945,-16861,4072)]:
        ground_light(x,y,z)
    for i,(x,z,w,d) in enumerate([
        (-3710,-16770,7,4),(-3723,-16774,11,6),(-3736,-16758,8,5),
        (-3720,-16752,9,5),(-3718,-16781,5,7),(-3738,-16807,11,7),
        (-3785,-16810,8,4),(-3798,-16777,11,5),(-3815,-16805,9,4),
        (-3835,-16784,9,5),(-3846,-16815,11,7),(-3860,-16794,5,4),
        (-3864,-16820,8,5),(-3889,-16798,7,5),(-3897,-16828,6,9),
        (-3916,-16837,12,6),(-3924,-16843,6,5),(-3930,-16827,5,6),
        (-3947,-16834,6,5),(-3955,-16869,8,5),(-3973,-16857,6,4)]):
        flowers(x,z,w,d,i%4)
    # Flush stepping stones lead off the walk to a table between pine and cherry.
    for i in range(-12,13):
        for j in range(-10,17):
            a,c=-3883+i,-16832+j
            if ground.get((a,c))!=(4072,grass) or (a,c) in busy:continue
            if hypot(i,j*1.2)<11.6+rand() or abs(i-2*sin(j/5))<3.4 and j>0:
                put(a,4072,c,pick([stone,'andesite','smooth_stone',stone]) if rand()>.09 else moss)
    tea(-3883,4072,-16832)
    for x,z,w,d in [(-3708,-16744,9,5),(-3680,-16774,13,8),(-3698,-16718,13,9),
                    (-3675,-16686,15,10),(-3640,-16644,18,12),(-3611,-16625,7,9),
                    (-3623,-16714,12,8),(-3664,-16778,7,6),(-3808,-16743,13,7),
                    (-3848,-16751,21,7),(-3913,-16766,17,11),(-3944,-16802,10,8),
                    (-3974,-16821,14,8),(-4012,-16847,16,8),(-3714,-16859,17,8),
                    (-3830,-16889,12,12)]:
        lotus_bed(x,z,4068,w,d)
    for x,z,r in [(-3717,-16739,5),(-3695,-16788,6),(-3701,-16807,5),
                  (-3748,-16735,6),(-3811,-16760,4),(-3876,-16770,5),(-3944,-16808,6),
                  (-3657,-16676,5),(-3598,-16627,5),(-3591,-16664,4)]:
        reeds(x,z,4068,r)
    # Silk lanterns at the bridgehead, on brackets independent of the rails.
    for x,z,d in [(-3719,-16750,1),(-3707,-16769,-1)]:
        _column(x,4071,z,4074,1,stone)
        _column(x,4075,z,4089,0,wood)
        line(x,4086,z,x+d*3,4089,z,wood)
        line(x-d,4089,z,x+d*5,4089,z,log)
        put(x,4090,z,'polished_blackstone_slab')
        _pendant(x+d*4,4088,z,1)

def gallery(sign):
    """Two tiled wings lean into the existing round-window wall."""
    y=4075
    def pt(u,h,v):return -4701+sign*u,y+h,-16435+v
    def cube(u,h,v,a,b,c,mat):box(*pt(u,h,v),*pt(a,b,c),mat)
    grade(*(-4701+sign*31,-16433,-4701+sign*65,-16420),y,stone)
    cube(31,0,2,65,0,14,'spruce_planks')
    for i in [32,43,54,65]:
        for j in [3,13]:
            cube(i-1,1,j-1,i+1,1,j+1,'polished_diorite')
            cube(i,2,j,i,12,j,red)
            cube(i-1,11,j,i+1,11,j,jade)
            cube(i-2,12,j,i+2,12,j,'warped_planks')
        cube(i,13,2,i,13,15,log)
    for j in [3,13]:
        cube(31,13,j,66,13,j,wood)
        cube(31,14,j,66,14,j,jade)
    for i in [37,60]:
        cube(i-3,2,4,i+3,2,6,wood)
        for k in [-2,2]:cube(i+k,1,5,i+k,1,5,log)
        cube(i-3,3,4,i+3,4,4,'spruce_planks')
        _pendant(*pt(i,14,15))
    for u in range(29,69):
        for v in range(0,18):
            t=abs(v-8.5)/8.5
            h=15+round(4*(1-t)**1.65+3*t*t*(abs(u-48.5)/19.5)**6)
            put(*pt(u,h-1,v),wood)
            put(*pt(u,h,v),tile)
            if v==8 or u in [29,68]:put(*pt(u,h+1,v),'polished_blackstone')
            elif u%3==0:put(*pt(u,h+1,v),'deepslate_tile_slab')
            if v==17:put(*pt(u,h-2,v),jade if u%3 else red)
    # The transverse entry strip doubles as a threshold between gallery and gate.
    for u in range(9,32):
        for v in range(6,12):
            x,h,z=pt(u,0,v)
            if ground.get((x,z))==(y,grass):put(x,h,z,stone if v in [6,11] else 'smooth_stone')

def garden():
    for d in [-1,1]:
        gallery(d)
        x=-4701+d*28
        z=-16400 if d==-1 else -16404
        flowering_tree(x,ground[x,z][0],z,d,.92 if d==1 else 1)
        for i,(u,v,w,r) in enumerate([(15,49,6,6),(21,45,9,5),(14,32,6,7),(26,33,8,8),
              (22,18,9,5),(40,24,13,6),(61,24,8,6),(16,-9,7,5),(28,-13,11,6),
              (47,-8,12,6),(14,-35,6,7),(17,-44,8,6),(26,-62,8,7),(21,-78,7,5)]):
            flowers(-4701+d*u,-16435+v,w,r,(i+(d>0))%4)
    # Weave banks of colour along the gate road and the western loop.
    loop=[(-4498,-16431),(-4585,-16458),(-4652,-16507),(-4701,-16490),
          (-4810,-16450),(-4860,-16487),(-4890,-16478),(-4950,-16450),
          (-5022,-16460),(-5086,-16521),(-5054,-16584),(-5007,-16624),
          (-4918,-16666),(-4794,-16651),(-4701,-16628),(-4625,-16594),(-4594,-16512)]
    for (x,z),(a,b) in zip(loop,loop[1:]):
        length=hypot(a-x,b-z)
        for k in range(9,round(length),19):
            off=pick([-1,1])*ri(11,16)
            u=x+round(((a-x)*k-(b-z)*off)/length)
            v=z+round(((b-z)*k+(a-x)*off)/length)
            flowers(u,v,ri(6,11),ri(5,8),ri(0,3))
    # Place small lanterns in the gaps between the long banks of flowers.
    for x,z in [(-4538,-16458),(-4596,-16481),(-4665,-16488),(-4752,-16489),
                (-4799,-16442),(-4847,-16492),(-4924,-16449),(-5034,-16454),
                (-5044,-16578),(-4979,-16623),(-4891,-16652),(-4774,-16635),(-4682,-16606)]:
        bed=[ground.get((x+i,z+j)) for i in range(-2,3) for j in range(-2,3)]
        if all(v and v[1]==grass and abs(v[0]-bed[12][0])<=1 for v in bed):
            ground_light(x,bed[12][0],z)
    for d in [-1,1]:
        for j in [-16524,-16500,-16488]:
            flowers(-4890+d*17,j,9,7,ri(0,3))
    willow_tree(-4943,4033,-16516,pi,.88)
    willow_tree(-5023,4033,-16493,-.98,.9)
    for x,z in [(-4971,-16489),(-4995,-16507),(-5041,-16526),(-5005,-16556)]:
        lotus_bed(x,z,4032,12,7)
    for x,z in [(-4954,-16501),(-4977,-16575),(-5038,-16511)]:
        reeds(x,z,4032,4)

def promenade():
    # Keep long views of the lake between a few low planted stretches.
    for x in range(-4420,-3655,12):
        bank=[z for z in range(-16590,-16390) if ground.get((x,z),(0,None))[1]==grass]
        if not bank:continue
        side=pick([min,max])
        flowers(x,side(bank),ri(7,13),ri(4,6),ri(0,3))
    for x,z in [(-3794,-16532),(-3912,-16544),(-4092,-16581),(-4360,-16493)]:
        reeds(x,z,4068,5)
        lotus_bed(x+12,z-12,4068,14,9)
    # A distant bank of waterlilies with small gaps of open water below the dam.
    for x,z,w,d in [(-2696,-10274,11,7),(-2687,-10299,12,8),(-2655,-10315,16,9),
                     (-2620,-10331,9,9),(-2604,-10353,12,7),(-2522,-10404,16,9),
                     (-2495,-10403,13,7),(-2428,-10475,10,8),(-2699,-10216,10,9)]:
        lotus_bed(x,z,3936,w,d)
    for x,z in [(-2692,-10288),(-2643,-10312),(-2600,-10339),(-2496,-10416),
                (-2698,-10248),(-2704,-10204),(-2738,-10186)]:
        reeds(x,z,3936,6)
    willow_tree(-2752,3946,-10181,.84,.8)
    flowering_tree(-2724,3951,-10289,1,.79)
    flowers(-2731,-10297,9,6,1)
    flowers(-2724,-10290,6,8,3)
    for x,z in [(-2791,-10210),(-2785,-10248),(-2766,-10176),(-2784,-10188)]:
        flowers(x,z,9,8,ri(0,3))

def build():
    R.seed(17402)
    survey()
    island();garden();promenade()
