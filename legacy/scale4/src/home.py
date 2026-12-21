"""Meilu. Preserve the original local frame, roof lines and masonry.
The OSM point locates the villa; rooms and furnishings are interpretations,
not a survey. Local +v points out to the garden.
"""
from town import _Frame, CREAM, WALNUT, CEDAR, WHITE, METAL, GLOW, AIR, DARK, LEAF,HEDGE,BRASS,COPPER
import math
from random import Random
a=_Frame(1579,4260,-16509,1.090)
b,p=a.b,a.p
S='spruce_planks'
O='oak_planks'
Q='chiseled_quartz_block'
M='mangrove_planks'
R='red_terracotta'
T='dark_prismarine'
J='waxed_weathered_cut_copper'
W='white_terracotta'
F='flowering_azalea_leaves:persistent=true'
D='stripped_dark_oak_wood'

def porch():
    # A copper standing seam follows each slope to the hip, with a
    # concealed drip edge and four downpipes. Keep the old gable silhouette.
    for x in range(-44,45,5):
        for j in range(-31,38):
            t=min(j+32,38-j)
            if abs(x)>46-round(t*.68) or (j>=19 and abs(x)<=16):continue
            y=40+round(.48*t)
            p(x,y,j,J)
    for side in [-1,1]:
        for z in range(-26,33,5):
            for t in range(1,round(min(z+32,38-z)*.68)):
                p(side*(48-t),40+round(t*.48/.68),z,J)
        for z in [-32,38]:
            b(side*47,39,z,side*(16 if z==38 else 0),39,z,T)
        for z in [-28,33]:
            b(side*45,1,z,side*45,39,z,J)
            for k in (2,8,17,25,33,38):p(side*45,k,z,'warped_planks')
            b(side*46,1,z,side*47,1,z,J)
            b(side*46,0,z-1,side*48,0,z+1,'mossy_cobblestone')
        for i in range(1,16):
            y=53-round(i*.76)
            p(i*side,y-3,37,'cut_sandstone')
        for x in [4,8,12]:
            b(side*x,40,37,side*x,40+max(0,7-round(x*.65)),37,WHITE)
        # Both brick stacks have ventilated caps and dark throats.
        x=side*25
        b(x-3,64,-4,x+3,64,3,'cut_sandstone')
        for v in (-2,1):
            b(x-1,62,v-1,x+1,65,v+1,'bricks')
            b(x,64,v,x,65,v,'blackstone')
    b(-15,39,37,15,40,37,'smooth_sandstone')
    for i in range(-12,13,3):p(i,39,38,Q)
    for y in (6,22):
        for u in range(-42,43,14):
            # Carved column collars, dentils and contrasting square rosettes.
            b(u-2,y+3,30,u+2,y+3,34,'smooth_sandstone')
            b(u-2,y+13,30,u+2,y+13,34,'smooth_sandstone')
            b(u-1,y+4,31,u+1,y+4,33,'quartz_pillar')
            b(u-1,y+12,31,u+1,y+12,33,Q)
            p(u,y+14,35,Q)
            for s in [-1,1]:
                for i in range(1,5):
                    b(u+s*i,y+9+i,32,u+s*i,y+13,33,WHITE)
        b(-44,y+15,35,44,y+15,35,'smooth_sandstone')
        for u in range(-43,44,3):p(u,y+14,34,'quartz_block')
        for i in (-35,-21,-11,11,21,35):
            # Splayed outer reveals. Keep the glazed sashes and planted sills.
            for d in [-1,1]:
                b(i+d*4,y+3,21,i+d*4,y+13,21,WALNUT)
            b(i-4,y+13,21,i+4,y+13,21,D)
            for h in (3,6):
                b(i-3,y+h,20,i+3,y+h,20,WHITE)
        for i in (-35,-21,-7,7,21,35):
            b(i-1,y+9,27,i+1,y+9,29,'waxed_cut_copper')
            b(i-1,y+12,27,i+1,y+12,29,D)
        for x in [-5,5]:
            b(x,y+1,21,x,y+12,21,D)
            p(x,y+12,22,BRASS)
        # Rear safety rail guards the open upper door.
        if y==22:
            b(-6,22,-29,6,22,-27,'polished_andesite')
            b(-6,26,-29,6,26,-29,D)
            for x in range(-6,7,2):b(x,23,-29,x,25,-29,WHITE)
        # Small two-tone loggia floor, clear deck at stair head.
        for i in range(-41,42):
            for v in range(22,31):
                p(i,y,v,'polished_diorite' if (i+v)%5 else 'smooth_stone')
    # Low landing apron on the back side, formerly a bare 1.5 m drop.
    for i in range(6):
        j=-28-2*i
        b(-6,1,j-1,6,6-i,j,'stone_bricks')
        b(-6,6-i,j-1,6,6-i,j,'polished_andesite')

def garden():
    # Asymmetrical banks below both sides of the veranda and by the curved path.
    rng=Random(96807)
    for x,z,r in [(-51,22,5),(-48,30,5),(-50,35,4),(-54,73,4),(-49,70,3),
                  (49,15,4),(51,21,5),(53,26,4),(36,55,3),(42,53,3),
                  (-15,65,3),(11,72,5),(7,70,4),(-39,85,3),(-40,88,4)]:
        for i in range(-r-2,r+3):
            for j in range(-r-2,r+3):
                d=math.hypot(i,j)
                u,v=x+i,z+j
                k=round(-23*math.sin((v-52)/44))-1
                if v>=36 and abs(k-u)<9:continue
                if abs(u)<46 and v<43:continue
                if d<=r+.3:
                    h=1+round((r-d)*.7+rng.random())
                    b(u,1,v,u,h,v,LEAF if (i+j)%4 else HEDGE)
                    if rng.random()<.34:p(u,h,v,F if rng.random()<.68 else 'pink_wool')
                elif d<r+1.8 and rng.random()<.45:p(u,1,v,rng.choice(['fern','moss_carpet','short_grass']))
    # The gravel alignment remains intact. Only a few courses catch the rain.
    for v in range(47,123):
        x=round(-23*math.sin((v-52)/44))-1
        for d in (-1,1):
            p(x+6*d,0,v,'andesite' if v%5==0 else 'polished_andesite')
            if 63<v<88 and v%3!=0:p(x+7*d,0,v,'mossy_cobblestone')
    for side in (-1,1):
        for u,z in [(side*20,46),(side*38,29),(side*15,24)]:
            y=0 if z>34 else 6
            b(u-1,y+1,z-1,u+1,y+2,z+1,'terracotta')
            b(u-1,y+2,z-1,u+1,y+2,z+1,'bricks')
            b(u-1,y+3,z-1,u+1,y+4,z+1,LEAF)
            for i,j in [(0,0),(1,0),(-1,0),(0,1),(0,-1)]:p(u+i,y+5,z+j,F)
    # Stepping stones to the side wing.
    for u in range(47,58):
        for v in range(2,12):
            if u+v>=55:p(u,0,v,'gravel')
    for v in range(10,50):
        u=54-round(.004*(v-10)**2)
        b(u-2,0,v,u+2,0,v,'gravel' if v%4 else 'andesite')

def interior():
    # Wainscot, hooked mouldings, flush runner and cased openings.
    for h in (6,22):
        for s in (-1,1):
            b(8*s,h+13,-25,9*s,h+14,18,'smooth_sandstone')
            b(8*s,h+15,-25,9*s,h+15,18,D)
            for v,V in [(-25,-22),(-13,-8),(1,6),(15,18)]:
                b(8*s,h+1,v,9*s,h+4,V,'spruce_planks')
                b(8*s,h+1,v,9*s,h+1,V,D)
                b(8*s,h+5,v,9*s,h+5,V,D)
                for j in (v,V):b(8*s,h+1,j,9*s,h+12,j,WALNUT)
            for j in (-21,-7,7):
                b(8*s,h+10,j,10*s,h+10,j+7,D)
                b(8*s,h+12,j,10*s,h+12,j+7,D)
                for q in range(8):
                    p(s*9,h+11,j+q,'brown_stained_glass' if q%3 else BRASS)
            for i in (14,29,39):
                u=s*i
                b(u,h+1,17,u,h+13,18,'green_terracotta')
                b(u,h+13,16,u,h+13,17,'green_wool')
            for j in (-11,4):
                b(7*s,h+8,j,7*s,h+10,j,BRASS)
                b(6*s,h+9,j,6*s,h+10,j,GLOW)
                p(6*s,h+11,j,D)
        for u in range(-5,6):
            for j in range(-24,19):
                border=abs(u)==5 or j in (-24,18)
                motif=abs(u)+abs((j+4)%8-4)==3
                p(u,h,j,D if border else 'yellow_terracotta' if motif else 'red_wool' if abs(u)<4 else R)
        for i in (-37,-17,17,37):
            b(i,h+14,-25,i,h+15,18,S)
        # A framed miniature mountain vista on the partition facing the corridor.
        for z in (-11,3):
            for j in range(-2,3):
                b(-8,h+6,z+j,-8,h+10,z+j,'blue_terracotta')
                b(-8,h+6,z+j,-8,h+6+[1,2,1,0,2][j+2],z+j,T)
                p(-8,h+6,z+j,'cyan_terracotta')
            p(-8,h+9,z+1,'yellow_terracotta')
    # Preserve the old ground-floor seating group and tea table.
    b(-28,10,0,-26,10,0,'white_carpet')
    p(-25,10,2,'smooth_quartz_slab')
    p(-25,10,-1,'smooth_quartz_slab')
    for i in (-33,-19):
        b(i-1,7,-8,i+1,9,-6,D);b(i-1,10,-8,i+1,10,-6,O)
        p(i,11,-7,BRASS);p(i,12,-7,GLOW);p(i,13,-7,'cut_sandstone_slab')
    # A low upright piano and a separate piano stool.
    b(-31,7,-21,-21,12,-19,METAL)
    b(-31,10,-18,-21,10,-18,WHITE)
    for i in (-30,-29,-27,-25,-24,-22):p(i,11,-18,'polished_blackstone_slab')
    b(-31,13,-21,-21,13,-19,'polished_blackstone_slab')
    b(-28,12,-19,-24,13,-19,'white_terracotta')
    b(-28,7,-15,-24,8,-14,D);b(-28,9,-15,-24,9,-14,'brown_carpet')
    # Upstairs, a writing room in the west and a bedroom to the east.
    # Clear just the duplicated furniture. The chairs downstairs stay untouched.
    b(-37,23,-9,-15,29,13,AIR)
    b(21,23,-1,29,28,11,AIR)
    for i in range(-35,-16):
        for j in range(-8,10):
            p(i,22,j,'yellow_terracotta' if abs(i+26) in (7,9) or j in (-8,-6,7,9) else 'green_terracotta')
    for i in (-31,-21):
        b(i-1,23,-1,i+1,25,2,D)
        for j in (23,25):p(i,j,3,BRASS)
    b(-33,26,-2,-19,26,3,S)
    b(-29,26,-1,-23,26,1,'green_wool')
    b(-28,27,0,-26,27,1,'white_carpet')
    b(-23,27,0,-22,27,1,'red_carpet')
    b(-31,27,1,-31,28,1,BRASS)
    b(-32,29,0,-30,29,2,GLOW)
    b(-32,30,0,-30,30,2,'cut_sandstone_slab')
    b(-28,23,-6,-24,24,-4,D)
    b(-28,25,-6,-24,25,-3,'brown_wool')
    b(-28,26,-6,-24,29,-6,D)
    for i in (-28,-24):b(i,26,-5,i,27,-3,D)
    # Floral arrangement on a side cabinet.
    b(-40,23,7,-37,26,13,S)
    b(-40,27,7,-37,27,13,'smooth_sandstone')
    b(-39,28,10,-38,29,11,'blue_terracotta')
    b(-39,30,10,-38,30,11,F)
    for i in (-39,-38):p(i,31,10,'white_wool')
    # Framed bed, folded coverlet and bedside lamps.
    b(20,23,5,28,24,15,D)
    b(20,25,5,28,25,14,'white_wool')
    b(20,25,15,28,28,15,S)
    b(20,25,4,28,26,4,S)
    b(21,26,5,27,26,10,'light_blue_wool')
    b(21,27,9,27,27,10,'blue_wool')
    for i in (22,26):b(i-1,26,12,i+1,26,13,'white_wool')
    for i in (16,32):
        b(i-1,23,12,i+1,25,14,D)
        b(i-1,26,12,i+1,26,14,O)
        p(i,27,13,BRASS);p(i,28,13,GLOW);p(i,29,13,'cut_sandstone_slab')
    b(37,23,4,40,33,14,D)
    for j in (6,11):
        b(37,24,j-1,37,32,j+2,S)
        p(36,27,j+1,BRASS)
    # Recut a fully climbable 2 m flight. Upper opening extends over
    # the second stair riser, away from landing and brass handrail.
    b(25,7,-22,33,29,-4,AIR)
    b(25,22,-22,33,22,-19,S)
    for j in range(16):
        h=7+j;z=-19+j
        b(26,7,z,32,h,z,S)
        b(27,h,z,31,h,z,'red_wool')
        for i in (25,33):
            b(i,7,z,i,h+1,z,WALNUT)
            if j%2==1:b(i,h+1,z,i,h+3,z,BRASS)
            b(i,h+4,z,i,h+4,z,D)
    for i in (25,33):
        b(i,22,-18,i,26,-18,WALNUT)
        b(i,22,-17,i,26,-4,D)
        for j in range(-17,-4,2):b(i,23,j,i,25,j,BRASS)
    a.rail(25,33,-19,23,D)

def studio():
    # Reuse the one-storey garden annexe as a small landscape studio.
    # No claim that these furnishings occupied these rooms historically.
    b(44,6,-41,73,6,-8,O)
    for x in (48,56,64,72):
        b(x,26,-41,x,28,-8,D)
        for j in (-37,-14):
            b(x,22,j,x,26,j,BRASS)
            b(x-1,20,j-1,x+1,22,j+1,GLOW)
            b(x-1,19,j-1,x+1,19,j+1,'cut_sandstone_slab')
    for x in range(45,71):
        for j in (-38,-12):p(x,6,j,WALNUT)
    # Walnut display panel set in from the back wall. Receding planes
    # of blue ridges, a sunlit bank of mist and a pair of silhouetted pines.
    b(43,7,-39,69,23,-38,D)
    b(44,9,-37,68,22,-37,BRASS)
    b(45,10,-37,67,21,-37,'white_terracotta')
    for i in range(21):
        x=46+i
        n=round(13+2*math.sin(i*.55)+2*math.sin(i*.3)**2)
        b(x,11,-37,x,n,-37,'light_blue_wool')
        k=round(12+2*math.sin(i*.75+1.43))
        if k>10:b(x,11,-37,x,k,-37,'cyan_terracotta')
        p(x,11,-37,'green_terracotta')
    p(62,19,-37,'orange_terracotta')
    for x,h in [(48,5),(50,3),(65,2)]:
        b(x,11,-37,x,11+h,-37,WALNUT)
        b(x-1,11+h,-37,x+1,11+h,-37,T)
        p(x,12+h,-37,T)
    # Easel, half-painted study and pigment jars.
    for x in (49,55):b(x,7,-29,x,17,-29,S)
    b(52,7,-31,52,14,-30,S)
    b(48,9,-28,56,9,-27,D)
    b(49,10,-28,55,16,-28,'smooth_sandstone')
    for j,h in enumerate((2,3,1,1,3,4,3)):
        b(49+j,10,-28,49+j,9+h,-28,'blue_terracotta')
        p(49+j,10,-28,'green_terracotta')
    p(51,15,-28,'red_terracotta')
    b(51,7,-24,53,8,-22,S)
    b(51,9,-24,53,9,-22,'brown_carpet')
    for x in (45,48):
        for z in (-25,-21):
            b(x,7,z,x,9,z,WALNUT)
    b(44,10,-26,49,10,-20,S)
    b(44,11,-24,46,11,-22,'white_carpet')
    for j,t in enumerate(('red_wool','blue_wool','green_wool','yellow_wool')):
        p(48,11,-25+j,t)
    # Low drawer bank and paper shelves.
    b(68,7,-34,73,11,-14,D)
    for z in (-31,-25,-19):
        b(68,7,z-2,68,10,z+2,S)
        p(67,9,z,BRASS)
        b(69,12,z-1,72,12,z+2,'smooth_sandstone')
        p(71,13,z,GLOW)
    for i in range(44,74):b(i,28,-41,i,28,-8,'spruce_planks')
    # A discrete turn round the corner leaves the old rose bed intact.
    for j in range(47,52):
        for i in range(15,50):p(i,0,j,'gravel' if j in range(48,51) else 'andesite')
    for z in range(1,49):
        x=54-round(.004*(z-10)**2)
        for i in range(x-3,x+4):
            if z<=38:b(i,1,z,i,8,z,AIR)
            p(i,0,z,'gravel' if z%4 else 'andesite')
def build():
    porch()
    garden()
    interior()
    studio()
