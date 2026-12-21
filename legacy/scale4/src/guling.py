"""Guling. Further Art Deco and timber detailing for existing shop envelopes.
Records are captured from the original OSM chainage and lot selection in
town._town, before rendering. Shop names and interiors are scenic designs.
"""
import math, random, json
import numpy as np
from town import _Frame
from draw import put, box
# x,h,z,bearing,half-width,depth,style,levels,trade
LOTS=[
    (644, 4402, -18462, 0.005618056899893849, 30, 42, 2, 3, '云雾茶庄'),
    (818, 4396, -18490, -0.053555871590581124, 35, 39, 0, 3, '山城饭店'),
    (918, 4398, -18468, 0.4725212306962881, 24, 36, 4, 2, '庐山'),
    (671, 4401, -18387, 3.018266642780863, 32, 44, 6, 2, '庐山邮局'),
    (755, 4399, -18402, 2.978448037923417, 39, 40, 1, 3, '牯岭'),
    (1012, 4413, -18322, 3.601672038349056, 26, 40, 6, 2, '茶室'),
    (1150, 4415, -18295, 3.073583387958048, 35, 40, 3, 3, '九江银行'),
    (1342, 4411, -18326, 3.224819662556479, 29, 41, 0, 2, '新华书店'),
    (1473, 4408, -18285, 3.506910053373795, 28, 48, 6, 2, '花店'),
    (98, 4395, -18937, 0.7314659390865397, 32, 38, 5, 2, '庐山茶社'),
    (213, 4381, -18834, 0.7341927682321715, 38, 40, 2, 2, '山珍特产'),
    (160, 4381, -18776, 3.8757854218219645, 27, 44, 0, 2, '客栈'),
    (-392, 4377, -18753, -0.7031899122476596, 30, 50, 3, 3, '云庐'),
    (-299, 4390, -18851, -0.880478454026514, 33, 42, 1, 2, '山乡菜馆'),
    (-208, 4394, -18840, 2.2611141995633117, 32, 49, 0, 2, '茶馆'),
    (431, 4390, -18587, 0.8268895372237781, 28, 38, 4, 2, '茶庄'),
    (-530, 4373, -18678, -0.11676496771104565, 24, 36, 7, 2, ''),
    (-449, 4372, -18705, -0.6108771491528467, 20, 36, 6, 2, ''),
    (-253, 4396, -18907, -0.8804784540264818, 21, 42, 2, 2, ''),
    (-214, 4398, -18954, -0.8748393221229614, 28, 37, 4, 3, ''),
    (45, 4397, -18984, 0.7313733101437351, 26, 37, 4, 3, ''),
    (363, 4378, -18670, 0.8818605736197402, 20, 37, 1, 2, ''),
    (486, 4397, -18535, 0.7342806942716638, 26, 42, 5, 2, ''),
    (550, 4401, -18484, 0.3898969378988252, 25, 40, 2, 3, ''),
    (723, 4399, -18475, -0.17068316276710366, 24, 43, 4, 2, ''),
    (972, 4405, -18437, 0.5333021827294149, 27, 39, 2, 2, ''),
    (1119, 4415, -18373, 0.0807721197930561, 31, 45, 4, 3, ''),
    (1198, 4414, -18384, -0.2583979325415488, 24, 39, 7, 2, ''),
    (1267, 4412, -18401, -0.14619001472584808, 20, 45, 4, 2, ''),
    (1318, 4411, -18404, -0.0018312190708693083, 22, 44, 3, 3, ''),
    (1375, 4410, -18399, 0.18034613318262047, 24, 44, 0, 2, ''),
    (1432, 4410, -18384, 0.32238983308664704, 26, 38, 5, 2, ''),
    (1488, 4408, -18363, 0.36682810761168066, 21, 35, 1, 2, ''),
    (1553, 4405, -18341, 0.23401698584516042, 26, 42, 1, 2, ''),
    (-521, 4373, -18601, 3.0248276858787473, 24, 45, 5, 2, ''),
    (-461, 4371, -18614, 2.8306710960895085, 28, 42, 3, 3, ''),
    (-395, 4372, -18649, 2.481807819163201, 22, 41, 2, 2, ''),
    (-346, 4376, -18690, 2.438537244413174, 29, 40, 4, 2, ''),
    (-295, 4381, -18735, 2.3440363628557632, 25, 45, 0, 2, ''),
    (-248, 4388, -18790, 2.261114988457462, 21, 38, 7, 2, ''),
    (-160, 4398, -18897, 2.2621357715559602, 23, 40, 0, 2, ''),
    (-21, 4397, -18939, 3.8723484652996887, 21, 40, 4, 3, ''),
    (34, 4396, -18889, 3.873058592676333, 28, 40, 1, 2, ''),
    (90, 4392, -18839, 3.873058592676295, 23, 34, 2, 3, ''),
    (299, 4377, -18625, 4.024591808857431, 21, 44, 2, 2, ''),
    (337, 4384, -18578, 4.034596722845722, 25, 36, 6, 2, ''),
    (384, 4392, -18523, 3.93849574977384, 29, 42, 1, 2, ''),
    (433, 4397, -18478, 3.8758738537809743, 27, 35, 4, 2, ''),
    (480, 4400, -18436, 3.7832109124970086, 27, 35, 5, 3, ''),
    (546, 4401, -18405, 3.4193478834256057, 25, 40, 5, 2, ''),
    (829, 4396, -18413, 3.122373124550187, 21, 37, 3, 2, ''),
    (912, 4402, -18381, 3.6748163951868134, 28, 41, 1, 2, ''),
    (1217, 4414, -18308, 2.8834689036608894, 24, 44, 2, 2, ''),
    (1412, 4410, -18309, 3.471481750139081, 21, 45, 1, 2, ''),
    (1548, 4404, -18262, 3.3357521965751724, 29, 40, 6, 2, ''),
]

WAL='dark_oak_planks'
OAK='stripped_spruce_wood'
PINE='spruce_planks'
IRON='polished_blackstone'
FAC='smooth_quartz'
ASH='polished_andesite'
WARM='ochre_froglight'
JADE='waxed_oxidized_cut_copper'
PINEGREEN='dark_prismarine'
LEAF='azalea_leaves:persistent=true'
BLOOM='flowering_azalea_leaves:persistent=true'
BRASS='waxed_cut_copper'
CHINA='white_concrete'
RED='mangrove_planks'
SLATE='deepslate_tiles'
AIR='air'
PALE='smooth_sandstone'
INK='stripped_dark_oak_wood'
MOSS='moss_block'
PAPER='white_terracotta'
POST='green_concrete'
WALNUT='brown_wool'
GOLD='gold_block'
LAMP='pearlescent_froglight'
TEXT='yellow_concrete'
TRADES={'云雾茶庄':0,'庐山邮局':1,'新华书店':2}
GARDEN=('pink_wool','white_wool','red_wool','magenta_wool','orange_wool')
r=random.Random(60579)

def eaves(a,w,d,style,levels,id,label):
    # Close the corner joints of the old cornice and vary roofline profiles.
    top=21+15*(levels-1)
    h=top+2
    timber=[WAL,IRON,WAL,'warped_planks',PINE,IRON,WAL,RED][style]
    trim=PALE if style in (1,5,7) else FAC
    stained=style in (3,4,6)
    ys=range(36,top+1,15)
    roof=('bricks',SLATE,'red_terracotta',JADE,'red_nether_bricks','bricks',PINEGREEN,'bricks')[style]
    ridge=-d//2
    peak=h+round((d//2+3)*.54)
    cut=round((d//2+3)*.73) if style in (2,6) and 2*w>d else 0
    for x in range(-w-2+cut,w+3-cut):
        a.p(x,peak+1,ridge,roof if x%7 else BRASS if stained else 'stone_bricks')
    # Stacked flue pots on the existing masonry chimney.
    if label or a.x>480:
        y=top+round(d*.27)+7
        for x in [-w+4,-w+7]:
            a.b(x,y+1,ridge-5,x+1,y+3,ridge-4,'bricks')
            a.b(x,y+4,ridge-5,x+1,y+4,ridge-4,IRON)
    if not cut:
        for side in [-1,1]:
            # Half-timbered gable, vent surrounded by a pale quoin.
            for j in range(-d+2,-1):
                high=round(min(j+d+3,3-j)*.54)
                a.p(side*(w+1),h+high-2,j,timber)
                if id%3!=2 and not (j-ridge)%9:
                    a.b(side*(w+1),h,j,side*(w+1),h+high-2,j,timber)
            for j in range(-3,4):
                u=3-max(0,abs(j)-1)
                a.b(side*(w+1),top+7-u,ridge+j,side*(w+1),top+7+u,ridge+j,trim)
                if abs(j)<3:
                    for k in range(1-u,u):a.p(side*(w+1),top+7+k,ridge+j,IRON if k%2 else OAK)
    a.b(-w,h-2,3,w,h-2,3,JADE if stained else IRON)
    for u in range(-w+4,w-3,5 if id%2 else 7):
        a.b(u,h-3,1,u,h-3,3,timber)
        a.p(u,h-4,1,timber)
    # Ornamental rainwater heads, iron straps and angled splash stones.
    for side in (-1,1):
        x=side*w
        a.b(x,3,2,x,top-1,2,JADE if stained else IRON)
        for y in range(5,top-2,11):a.p(x,y,2,BRASS)
        a.b(x-1,top-1,2,x+1,top-1,3,BRASS if stained else ASH)
        a.b(x,3,2,x,3,3,IRON)
        # Stone quoins, slim string course, window aprons and flower boxes.
        for yy in range(7,top-4,4):
            if (yy+1)%15>1:a.b(side*(w-1),yy,1,side*(w-3),yy+1,1,trim)
        a.b(side*(w-3),8,2,side*(w-3),16,2,trim)
    n=max(3,round((2*w-7)/11))
    xs=np.rint(np.linspace(-w+7,w-7,n)).astype(int).tolist()
    for fy in ys:
        for j,x in enumerate(xs):
            a.b(x-4,fy-2,1,x+4,fy-2,2,trim)
            a.b(x-1,fy-2,2,x+1,fy-1,2,ASH if id%3 else JADE)
            # Colourful shutters or partly drawn curtains behind the window.
            colour=('white_wool','yellow_wool','red_wool','light_blue_wool','cyan_wool')[(id+fy+j//2)%5]
            if (x+id)%5!=1 and not (fy==36 and label in TRADES):
                a.b(x-3,fy-10,-2,x-3+r.randrange(2),fy-4,-2,colour)
                a.b(x+3,fy-10,-2,x+3,fy-4,-2,colour)
                a.b(x-3,fy-4,-2,x+3,fy-4,-2,colour)
                if (j+id)%3!=0:
                    a.b(x-1,fy-4,-5,x+1,fy-3,-5,WARM)
                    a.b(x,fy-2,-5,x,fy-1,-5,timber)
            if (j+id+fy)%4==0:
                for side in (-1,1):
                    a.b(x+side*4,fy-10,1,x+side*4,fy-4,1,timber)
                    a.p(x+side*4,fy-7,1,BRASS)
            elif (j+id+fy)%4==1:
                a.b(x-3,fy-11,2,x+3,fy-11,3,BRASS if id%2 else RED)
                for t in range(-3,4):
                    a.p(x+t,fy-10,3,LEAF)
                    if r.random()>.43:a.p(x+t,fy-9,3,GARDEN[id%5])
            if (j+id+fy)%7==0:
                a.b(x-2,fy-11,2,x+2,fy-11,3,LEAF)
                for t in (-2,0,1):
                    a.b(x+t,fy-11-r.randrange(2,6),3,x+t,fy-11,3,LEAF)
                    a.p(x+t,fy-12,3,BLOOM)
    # Arched fanlights and metal canopies differentiated by building trade.
    if label:
        colour={'云雾茶庄':PINEGREEN,'庐山邮局':POST,'新华书店':RED,'九江银行':SLATE}.get(label,timber)
        for s in (-1,1):
            a.b(s*(w-5),16,3,s*(w-5),21,3,colour)
            a.p(s*(w-5),17,4,GOLD)
            a.p(s*(w-5),20,4,GOLD)
        a.b(-w+4,24,3,w-4,24,3,colour)
        a.b(-w+5,24,4,w-5,24,4,BRASS if id%2 else 'smooth_quartz_slab')
    for side in (-1,1):
        # Ground-floor stone jambs with cast metal caps. Keep the original
        # open pair of door leaves, display panes, awnings and all street props.
        x=6*side
        a.b(x,3,1,x,12,1,timber)
        for y in [3,11]:a.b(x-1,y,1,x+1,y,2,BRASS)
        for u in range(9,w-6,6):
            a.b(side*u,13,-3,side*u,14,-3,WARM)
            a.b(side*u,15,-3,side*u,15,-1,timber)
        if label not in TRADES:
            for u in range(10,w-6,5):
                a.p(side*u,7,-5,('bookshelf','blue_wool','honeycomb_block','mangrove_planks')[id%4])

def shade(a,x,y,z,size=1):
    # Rice paper pendant with dark caps and copper tassel.
    a.b(x,y+6,z,x,y+8,z,INK)
    for i in range(-size,size+1):
        for j in range(-size,size+1):
            if i*i+j*j>size*size+1:continue
            a.b(x+i,y+1,z+j,x+i,y+4,z+j,WARM)
            for h in (0,5):a.p(x+i,y+h,z+j,INK)
    a.p(x,y-1,z,BRASS)

def tea(a,x,y,z):
    # Four place setting, a celadon pot and matching stools.
    for s in (-1,1):
        for t in (-1,1):
            a.b(x+3*s,y+1,z+t,x+3*s,y+2,z+t,WAL)
            a.b(x+2*s,y+1,z+5*t,x+2*s+1,y+1,z+5*t,INK)
            a.b(x+2*s-1,y+2,z+4*t,x+2*s+1,y+2,z+6*t,OAK)
            a.p(x+2*s,y+4,z+t,'smooth_quartz_slab')
    a.b(x-4,y+3,z-2,x+4,y+3,z+2,PINE)
    a.b(x-1,y+4,z,x+1,y+4,z,JADE)
    a.p(x,y+5,z,BRASS)

def arch(a,x,y,z,side):
    # Moon window with timber surround in a side screen.
    for v in range(-7,8):
        for j in range(1,16):
            d=v*v+(j-8)**2
            a.p(x,y+j,z+v,INK if d>48 or d<36 and (j%4==0 or v%4==0) else BRASS if d>=36 else 'yellow_stained_glass')
    for v in (-6,6):a.b(x+side,y+1,z+v,x+side,y+17,z+v,OAK)

def shop(a,w,d,name):
    mode=TRADES[name]
    accent=(PINEGREEN,POST,RED)[mode]
    b=a.b
    # Replace generic market fixtures in these three shops only. Windows,
    # paired doors, walls and timber roof stay exactly in their old positions.
    b(-w+2,3,-d+2,w-2,20,-5,AIR)
    b(-w+2,22,-d+2,w-2,35,-2,AIR)
    for floorheight in [2,21]:
        for z in range(-d+1,0):
            b(-w+1,floorheight,z,w-1,floorheight,z,PINE if (z+d)%7 else OAK)
        for x in (-5,5,-w+3,w-3):b(x,floorheight,-d+1,x,floorheight,-2,WAL)
    for z in range(-d+5,-5,9):
        b(-w+2,19,z,w-2,20,z,INK)
        for x in (-w+3,w-3):
            b(x,3,z,x+1,20,z+1,WAL)
            for offset in range(3):
                b(x-(2-offset) if x>0 else x,18-offset,z,x if x>0 else x+2-offset,18-offset,z+1,WAL)
    for x in (-11,11):
        b(x,19,-d+1,x,20,-2,OAK)
    # Ivory-and-colour inlaid borders around a continuous central aisle.
    for v in range(-d+5,-2):
        for s in (-1,1):
            a.p(3*s,2,v,accent if v%4 else BRASS)
            a.p(2*s,2,v,'birch_planks')
    for y in [3,22]:
        for x in range(-w+3,w,8):
            if y==22 and x< -w+14:continue
            b(x,y+12,-d+2,x+1,y+13,-d+3,WARM)
            b(x,y+13,-d+1,x+1,y+13,-d+1,INK)
    # Back bar, tea tins / brass postal slots / bound volumes, illuminated
    # from underneath projecting rails. No chests or block entity dependencies.
    for x in range(-w+4,w-3):
        for j in (3,7,11,15):
            b(x,j,-d+1,x,j,-d+3,INK)
            if j==15:continue
            if (x+w)%6==0:
                b(x,j,-d+1,x,j+4,-d+3,WAL)
            elif mode==0:
                col=(PINEGREEN,RED,WALNUT,JADE,PAPER)[(x//3+j)%5]
                b(x,j+1,-d+2,x,j+2,-d+2,col)
                a.p(x,j+3,-d+2,BRASS)
            elif mode==1:
                b(x,j+1,-d+2,x,j+3,-d+2,OAK)
                if x%3==0:a.p(x,j+2,-d+3,GOLD)
            else:b(x,j+1,-d+2,x,j+3,-d+2,'bookshelf')
    for x in (-13,0,13):
        b(x-1,16,-d+3,x+1,16,-d+4,WARM)
    b(-17,3,-d+10,17,5,-d+6,WAL)
    b(-17,6,-d+10,17,6,-d+6,PALE)
    for j in range(-15,16,5):
        b(j-1,4,-d+11,j+1,5,-d+11,accent)
        a.p(j,4,-d+12,BRASS)
        if j!=0:
            b(j-1,7,-d+7,j+1,7,-d+9,(JADE,'white_terracotta','bookshelf')[mode])
            a.p(j,8,-d+8,BRASS if mode==0 else 'white_carpet')
    # Street windows with lit, distinct displays.
    for s in (-1,1):
        b(s*8,3,-5,s*(w-4),5,-3,INK)
        b(s*8,6,-5,s*(w-4),6,-3,PALE)
        for u in range(9,w-6,4):
            x=u*s
            if mode==0:
                b(x-1,7,-4,x+1,8,-3,JADE if u%3 else RED)
                b(x-1,9,-4,x+1,9,-3,BRASS)
                a.p(x,10,-4,GOLD)
            elif mode==1:
                b(x-1,7,-4,x+1,9,-3,PAPER)
                b(x,7,-4,x,9,-3,RED)
            else:
                b(x-1,7,-4,x+1,8,-3,'bookshelf')
                b(x-1,9,-4,x+1,9,-3,WAL)
        for z in (-10,-24):
            shade(a,8*s,13,z)
    if mode==0:
        tea(a,14,2,-18)
        arch(a,w-4,2,-19,-1)
        b(w-8,3,-26,w-7,4,-12,OAK)
    elif mode==1:
        # Sorting desk, parcels, upper brass pigeonholes.
        b(10,3,-21,21,5,-16,INK)
        b(10,6,-21,21,6,-16,OAK)
        for x in (12,17):
            b(x,7,-19,x+2,8,-17,PALE)
            b(x,7,-18,x+2,8,-18,RED)
        for z in (-13,-19,-25):
            b(w-5,3,z-2,w-4,8,z+2,OAK)
            b(w-6,9,z-2,w-4,9,z+2,BRASS)
    else:
        for z in (-12,-20):
            b(10,3,z-1,22,8,z+1,'bookshelf')
            b(10,9,z-1,22,9,z+1,OAK)
        b(-11,3,-23,-9,9,-13,'bookshelf')
        b(-11,10,-23,-9,10,-13,INK)
    # A six-wide internal stair with a generous head cut, hand rail and
    # landing. The upper tea room has a glazed bay onto the main street.
    x=-w+8
    b(x-4,21,-28,x+4,21,-16,AIR)
    for k in range(19):
        z=-10-k
        b(x-3,3,z,x+3,3+k,z,WAL)
        b(x-3,3+k,z,x+3,3+k,z,OAK if k%4 else 'birch_planks')
        b(x-3,4+k,z,x+3,14+k,z,AIR)
        for s in (-1,1):
            if k<2: continue
            b(x+4*s,3+k,z,x+4*s,7+k,z,INK)
            a.p(x+4*s,7+k,z,BRASS)
    for z in (-8,-21,-32):
        for X in (0,15):
            b(X,35,z,X,35,z,INK)
            b(X-1,32,z-1,X+1,34,z+1,WARM)
            b(X-1,31,z-1,X+1,31,z+1,WAL)
    for X in (-8,12):
        for z in ((-12,-29) if X>0 else (-15,)):tea(a,X,21,z)
    b(w-5,22,-d+4,w-3,24,-6,WAL)
    for z in range(-d+6,-6,6):
        b(w-5,25,z-1,w-3,27,z+1,LEAF)
        a.p(w-4,28,z,BLOOM)

def hillside():
    # Follow the built footprints and the existing garden grades, not the
    # unmodified DEM. Work only within the historic upper-street villa plots.
    raw=np.memmap('gen/suburbs.ops',mode='r',dtype=[('p','>i4',(6,)),('b','>u2')])
    materials=json.load(open('gen/suburbs.json'))[0]
    roofs=('bricks','red_terracotta','orange_terracotta',PINEGREEN,SLATE)
    p=raw['p']
    pads=np.where(p[:,4]==-9998)[0]
    nr=0
    for k,i in enumerate(pads[:-1]):
        x,_,z,u,_,v=map(int,p[i])
        if not (-900<x<u<2000 and -19460<z<v< -18500):continue
        w=(u-x)//2-14;d=(v-z)//2-14;y=int(p[i+1,1])
        if min(w,d)<15:continue
        x=(u+x)//2;z=(v+z)//2
        seg=p[i+1:pads[k+1]]
        # The older slanted roof has one exact full-width horizontal strip
        # per local depth. Re-use its material and height in the dormer cheeks.
        order=np.flatnonzero((seg[:,0]==x-w-3)&(seg[:,3]==x+w+3)&(seg[:,2]==z+d+3))
        if not len(order):continue
        j=order[0]+i+1
        old=materials[raw[j]['b']]
        if old not in roofs:continue
        H=int(p[j,1])-y
        if H not in (14,28,42):continue
        a=_Frame(x,y,z)
        nr+=1
        trim=WAL if k%3==0 else FAC
        ridge=round((d+3)*.61)+H+2
        a.b(-w-3,ridge,0,w+3,ridge,0,old)
        for e in [-1,1]:
            for v in range(-d-3,d+4):
                h=H+round((d+3-abs(v))*.61)
                a.p(e*(w+3),h,v,trim)
            a.b(-w-3,H,d*e+3*e,w+3,H,d*e+3*e,trim)
            a.b(e*(w+1),1,d,e*(w+1),H,d,ASH)
            # Dry-stack perimeter wall and hedge on the pre-existing flat plot.
            for l in range(10,w+2):
                a.b(e*l,1,d+5,e*l,2,d+6,'stone_bricks' if r.random()>.3 else ASH)
                a.p(e*l,3,d+6,'polished_andesite_slab')
                if (l+3*k)%9<7:
                    ht=r.randrange(3,6)
                    a.b(e*l,1,d+4,e*l,ht,d+4,LEAF)
                    if r.random()>.55:a.p(e*l,ht+1,d+4,BLOOM)
                if l%11==0:
                    a.b(e*l,1,d+6,e*l,4,d+6,ASH)
                    a.p(e*l,5,d+6,PALE)
            a.b(9*e,1,d+5,9*e,5,d+6,ASH)
            a.p(9*e,6,d+5,WARM)
            a.p(9*e,7,d+5,IRON)
            a.b(e*4,1,d+1,e*4,10,d+1,WAL)
            a.b(e*3,1,d-3,e*3,10,d,WAL)
            a.b(e*3,4,d-2,e*3,8,d-1,'cyan_stained_glass')
        a.b(-4,10,d+1,4,11,d+1,WAL)
        for c in range(-w+5,w-4,10):
            if abs(c)<=9:continue
            for j in range(0,H,14):
                a.b(c-3,j+11,d+1,c+3,j+11,d+1,trim)
                if (c+j+k)%3==0:
                    a.b(c-2,j+3,d+1,c+2,j+3,d+1,OAK)
                    a.b(c-2,j+4,d+1,c+2,j+4,d+1,BLOOM)
        if k%4!=2 and H!=14:
            for u in ([-w//2,w//2] if w>25 else [0]):
                y0=H+5
                for dx in range(-5,6):
                    peak=y0+10-round(.78*abs(dx))
                    a.b(u+dx,y0-1,d-5,u+dx,peak,d-4,PALE)
                    if abs(dx)==5:a.b(u+dx,y0,d-13,u+dx,peak,d-5,PALE)
                    a.b(u+dx,peak-1,d-14,u+dx,peak,d-2,old)
                    a.p(u+dx,peak-1,d-2,trim)
                a.win(u,y0,d-4,2,4,WAL,'light_blue_stained_glass')
    return nr

def build():
    r.seed(60579)
    for j,(x,y,z,bearing,w,d,style,levels,name) in enumerate(LOTS):
        a=_Frame(x,y,z,bearing)
        eaves(a,w,d,style,levels,j,name)
        if name in TRADES:shop(a,w,d,name)
    print('Guling old town',len(LOTS),'named',sum(bool(v[-1])for v in LOTS),'interiors',len(TRADES),'hillside',hillside())
