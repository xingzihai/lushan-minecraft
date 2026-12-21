"""Refinement of the existing Hexi Rd 504 auditorium, preserving its OSM
footprint, original doors, windows, gallery, stairs and site elevations.
The woodwork, furnishing and lighting interpret a mid-century assembly
room. No claim is made about seating plans on a particular date.
"""
from town import _Frame
from math import sin,cos,pi,sqrt

ivory='smooth_sandstone'
iv2='smooth_quartz'
cream='white_terracotta'
gold='waxed_cut_copper'
brass='yellow_terracotta'
light='ochre_froglight'
dark='stripped_dark_oak_wood'
oak='stripped_spruce_wood'
red='red_wool'
wine='red_nether_bricks'
rust='red_terracotta'
stone='polished_andesite'
iron='polished_blackstone'
paper='white_carpet'
metal='waxed_weathered_cut_copper'
frame=_Frame(-1086,3990,-14111,-.737)
b=frame.b
p=frame.p
def court():
    # Paving bands and shallow brass inlays stop short of the existing beds.
    for s in (-1,1):
        for i in (13,28):
            b(s*i,0,92,s*(i+1),0,123,stone)
        for z in (94,108,121):
            for x in range(-5,6):
                for v in range(-5,6):
                    d=abs(x)+abs(v)
                    if d in (1,4,5):
                        p(s*(21+x),0,z+v,
                          'polished_diorite' if d==4 else ('tuff_bricks' if d==5 else stone))
        # Stone tubs for clipped camellias in front of the portico.
        for x,z in [(39,70),(31,113)]:
            x=x*s
            for i,j in ((1,1),(2,2),(3,2),(4,3)):
                for u in range(-j,j+1):
                    for v in range(-j,j+1):
                        if u*u+v*v<=j*j+1:
                            p(x+u,i,z+v,ivory if i!=3 else 'chiseled_quartz_block')
            b(x-1,4,z-1,x+1,4,z+1,'rooted_dirt')
            b(x,5,z,x,9,z,'oak_wood')
            for i in range(-4,5):
                for j in range(-4,5):
                    h=13-i*i-j*j
                    if h>0:
                        r=round(sqrt(h)*.72)
                        b(x+i,9-r,z+j,x+i,9+r,z+j,'azalea_leaves:persistent=true')
                        if (i*53-j*41+x*z)%11==1:
                            p(x+i,10+r,z+j,'flowering_azalea_leaves:persistent=true')
        # Bottom-lit baluster posts and twin narrow caprails.
        for k in range(8):
            v=74+k*2
            b(s*35,12-k,v,s*35,14-k,v,ivory)
            b(s*35,15-k,v,s*35,15-k,v+1,stone)
        for v,y in ((73,8),(89,0)):
            x=s*35
            b(x-2,y+1,v-1,x+2,y+6,v+1,'polished_diorite')
            b(x-2,y+7,v-1,x+2,y+7,v+1,ivory)
            b(x-1,y+8,v-1,x+1,y+9,v+1,light)
            b(x-1,y+10,v-1,x+1,y+10,v+1,iron)
    # Two flanking diamonds of dark granite lead to the entrance.
    for s in (-1,1):
        for i in range(-5,6):
            for j in range(-5,6):
                q=abs(i)+abs(j)
                if q in (2,4,5):
                    p(s*20+i,8,60+j,stone if q<5 else 'polished_diorite')

def exterior():
    for s in (-1,1):
        # Leaded circular fanlights share the old arches' radius.
        for u in (44,62):
            x=s*u
            for i in range(-6,7):
                k=round(sqrt(max(0,36-i*i)))
                b(x+i,37+k,53,x+i,38+k,54,ivory)
                if i%2==0:p(x+i,38+k,54,'polished_diorite')
            b(x-1,42,53,x+1,44,55,'chiseled_quartz_block')
            b(x-7,12,53,x+7,13,55,'polished_diorite')
            for i in (-4,4):b(x+i,10,53,x+i,11,54,ivory)
        # Raised hip tiles follow existing roof pitches exactly.
        for j in range(-56,57):
            t=56-abs(j); x=s*(79-round(t*.72)); y=54+round(t*.48)
            if j>38 and abs(x)<40:continue
            b(x-1,y,j,x+1,y+1,j,'red_terracotta')
            p(x,y+2,j,'bricks')
        # Brown-red standing seams over the original tile courses.
        for i in range(4,78,6):
            for j in range(-56,57):
                t=56-abs(j)
                if i>=78-round(t*.72) or i<39 and j>38: continue
                p(s*i,55+round(t*.48),j,'red_terracotta')
        # Rain heads, straps and slate splash blocks at the wing ends.
        for j in (-50,50):
            b(78*s,2,j,78*s,52,j,metal)
            for h in range(4,49,10):b(78*s,h,j-1,78*s,h,j+1,iron)
            b(77*s,50,j-1,79*s,52,j+1,metal)
            b(78*s,2,j,81*s,2,j,metal)
            b(78*s,1,j-1,83*s,1,j+1,stone)
        # Portico relief and archivolt keys.
        for x in (10,30):
            b(s*x-3,15,71,s*x+3,15,72,iv2)
            b(s*x-3,26,71,s*x+3,26,72,iv2)
        for i in range(6,33,4):
            b(i*s,58,73,i*s+1,58,73,ivory)
    b(-39,82,0,39,83,0,'red_terracotta')
    for i in range(-38,39):
        top=58+round(.34*(38-abs(i)))
        if abs(i)<35:p(i,top-2,73,ivory)
    # A low fan-shaped vent in the shadow of the entrance gable.
    for i in range(-7,8):
        h=round(.67*sqrt(49-i*i))
        b(i,59,73,i,59+h,73,'gray_stained_glass')
        if i%3==0:b(i,59,73,i,59+h,73,stone)
        p(i,60+h,73,'polished_diorite')
    b(-9,58,73,9,58,74,ivory)
    for x in (-20,0,20):
        b(x-1,36,73,x+1,39,74,ivory)
        b(x,37,75,x,38,75,'chiseled_quartz_block')
        # Clear a full ten-block door recess, preserving open side leaves.
        b(x-3,9,50,x+3,18,53,'air')
        b(x-4,19,51,x+4,19,53,dark)
        for i in (-6,6):
            b(x+i,9,53,x+i,21,54,dark)
            b(x+i,10,54,x+i,11,54,oak)
            b(x+i,12,54,x+i,13,54,gold)
        b(x-6,22,52,x+6,22,54,ivory)
    # Warm transom lights concealed above the threshold.
    for x in (-20,0,20):
        b(x-2,22,51,x+2,22,51,light)
        b(x-2,21,51,x+2,21,51,'white_stained_glass')

def plaster():
    # Panelled side walls and pairs of sconces, clear of all tall windows.
    for side in (-1,1):
        x=side*73
        b(x,9,-30,x,12,49,dark)
        for j in range(-28,49,5):b(x,10,j,x,11,j+3,oak)
        b(x,13,-30,x,13,49,oak)
        for j in (-30,-10,10,30,49):
            b(72*side,13,j-2,x,46,j+2,ivory)
            b(72*side,14,j-1,72*side,43,j+1,'quartz_pillar')
            for y in (13,42,45):b(71*side,y,j-3,x,y+1,j+3,iv2)
            b(70*side,19,j,72*side,19,j,gold)
            b(70*side,20,j-1,71*side,22,j+1,light)
            b(70*side,23,j-1,71*side,23,j+1,gold)
        for j in (-20,0,20,40):
            for d in (-1,1):
                for y in range(14,43):
                    off=max(0,round((y-22)*.19))
                    b(72*side,y,j+6*d,73*side,y,j+(6-off)*d,rust if y!=23 else brass)
                    p(71*side,y,j+(6-off)*d,red)
            b(72*side,43,j-7,73*side,44,j+7,dark)
    # Coffered plaster ceiling with small recessed pendants and medallions.
    for x in (-70,-42,-14,14,42,70):
        b(x-1,47,-44,x+1,49,49,ivory)
        b(x,46,-44,x,46,49,iv2)
    for z in (-42,-20,3,26,49):
        b(-72,47,z-1,72,49,z+1,ivory)
        b(-72,46,z,72,46,z,iv2)
    for x in (-57,-27,0,27,57):
        for z in (-30,-9,15,37):
            for u in range(-7,8):
                for v in range(-7,8):
                    q=u*u+v*v
                    if q<=50:p(x+u,49,z+v,cream if q<=31 else iv2)
                    if 12<=q<=22:p(x+u,48,z+v,ivory)
            # Old brass centre retained. Add a scalloped diffuser below.
            for i in range(-3,4):
                for j in range(-3,4):
                    d=i*i+j*j
                    if 5<=d<=11:
                        p(x+i,38,z+j,gold)
                        p(x+i,39,z+j,'yellow_stained_glass')
            p(x,37,z,gold)

def platform():
    # Box pleats, a three-swag velvet valance and brass fringe.
    for x in range(-51,52):
        j=-45+round(1.7*sin(x*.89))
        b(x,13,-49,x,42,j,(rust,red,red,'red_concrete',red,rust,wine)[x%7])
        t=(x+17)%34-17
        y=37+round(5*(t/17)**2)
        b(x,y,-42,x,46,-41,(red,rust,red,red)[x%4])
        p(x,y,-40,brass)
        p(x,y-1,-40,'yellow_wool' if x%3==0 else gold)
        if abs(t)==17:b(x,34,-40,x,44,-40,wine)
    for s in (-1,1):
        for y in range(13,44):
            edge=round(52-6*abs((y-23)/20)**1.5)
            for x in range(edge,68):
                z=-31+round(1.1*sin(x*.94))
                b(s*x,y,-34,s*x,y,z,(red,'red_concrete',rust,wine,red,red)[x%6] if not 23<=y<=24 else brass)
        # Two carved bookends of the stage and a stepped cornice.
        b(68*s,9,-35,70*s,46,-29,dark)
        for y in (13,15,43,45):b(67*s,y,-34,71*s,y,-28,oak)
        for x in range(16,65):
            b(s*x,9,-29,s*x,12,-29,dark if x%8==0 else oak)
            if x%8==4:p(s*x,11,-29,gold)
        for x in (18,36,54):
            b(s*x-1,10,-29,s*x+1,10,-29,light)
    for x in (-34,-21,-8,8,21,34):
        # Lacquered writing desks with cloth, folded notes, porcelain cup,
        # shaded reading lamp and a brass footrest.
        b(x-5,13,-32,x+5,15,-32,dark)
        b(x-4,14,-32,x+4,14,-32,oak)
        b(x-6,16,-36,x+6,16,-32,rust)
        b(x-6,16,-32,x+6,16,-32,red)
        b(x-2,17,-35,x+2,17,-33,'air')
        b(x-2,17,-35,x+1,17,-34,paper)
        b(x-4,17,-34,x-4,17,-34,iv2)
        b(x+4,17,-33,x+4,18,-33,gold)
        b(x+3,19,-33,x+5,19,-33,light)
        b(x+3,20,-33,x+5,20,-33,'dark_prismarine')
    for z in range(-17,41,7):
        for s in (-1,1):
            for u in (9,15,21,27,40,46,52,58):
                x=s*u
                b(x-1,9,z,x+1,9,z+2,'air')
                b(x-1,12,z+3,x+1,12,z+3,oak)
                for j in (-2,2):p(x+j,12,z+2,gold)
                if u in (9,27,40,58):
                    p(x,9,z+1,light)
    # Subtle floor bounce light, hidden under the carpet runners.
    for x in (-66,-33,0,33,66):
        for z in range(-21,44,9):
            b(x-1,8,z,x+1,8,z,light)
    b(-4,9,44,4,9,47,'red_carpet')
    for h in range(3):
        b(-12,12-h,-28+h,12,12-h,-28+h,'red_carpet')

def build():
    court()
    exterior()
    enamel()
    plaster()
    platform()

def enamel():
    """Pixel strokes for the same name on the earlier plaque. Each glyph is
    set into two courses of the wall so the oblique voxel grid does not
    leave letters floating one block off the fascia."""
    strokes=[
      ['...#...','....#..','.######','.#..#..','.#.....','.#.####','.#.#..#','.#.####','.#.#...','.#.#...','#.#....'],
      ['...#...','...#...','...#...','...#...','#..#..#','#..#..#','#..#..#','#..#..#','#..#..#','#######','#.....#'],
      ['...#...','..#.#..','.#...#.','#.....#','.#####.','.......','#######','..#....','.#..#..','######.','......#'],
      ['#...#..','.#...#.','...#..#','...#..#','##.#..#','.#..#.#','.#..##.','.#..#..','.###.#.','.#.#..#','..#...#'],
      ['#......','#.#####','#.#...#','#.#...#','#.#...#','#.#####','#.#...#','#.#...#','#.#...#','#.#####','#......'],
      ['.....#.','.#...#.','.#...#.','.#.#.#.','####.##','.#.#.#.','.#.#.#.','.#.#.#.','.###.#.','##.#.#.','..#####']]
    b(-34,43,72,34,55,73,iv2)
    b(-35,43,74,35,55,74,'air')
    # Local grid rotation leaves occasional voxels fully hidden. Compose on
    # the ordered list of visible faces so every vertical stroke survives.
    columns=[]
    for x in range(-34,35):
        for X,Z in frame.cells(x,73):
            if any(round(-frame.si*(X+i-frame.x)+frame.co*(Z+j-frame.z))>73 for i,j in [(1,0),(0,1)]):
                columns.append(x)
                break
    start=(len(columns)-47)//2
    for j,glyph in enumerate(strokes):
        for v,r in enumerate(glyph):
            for i,c in enumerate(r):
                if c=='#':
                    x=columns[start+8*j+i]
                    b(x,54-v,72,x,54-v,73,'red_concrete')
