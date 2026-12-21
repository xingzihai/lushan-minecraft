"""Western Lushan at four blocks per metre. Absolute vertical datum in quarter-metres."""
from draw import *
from math import sin,cos,pi,hypot,sqrt,atan2,ceil,exp
import random

R=random.Random(70513)
A='andesite'; S='stone'; PAV='polished_andesite'; WALL='stone_bricks'
LEAF='spruce_leaves:persistent=true'; GREEN='oak_leaves:persistent=true'
BARK='spruce_wood'; RED='red_concrete'; DARK='dark_oak_planks'; IRON='polished_blackstone'
GREY='deepslate_tiles'
def _shape(s):
    s=max(0.,min(1.,s))
    return s*s*(3-2*s)
# Read the same road-shaped height field that will actually be exported.
# Otherwise even an eased tie-in ends on a slightly different DEM and the
# join turns into a vertical step. This pass runs after Terrain is compiled.
import draw, subprocess, tempfile
_SCENES=[(-4682,-17570,340,310),(-6356,-15790,250,250),
         (-9384,-13525,365,262),(-10647,-11653,546,392),(-4760,-10149,359,214)]
def _sample():
    src="""import java.io.*;
import lu.Terrain;
class WestDEM {
  public static void main(String[] args) throws Exception {
    var c=new Terrain.Column();
    var out=new DataOutputStream(new BufferedOutputStream(System.out));
    for(int k=0;k<args.length;k+=4){
      int x=Integer.parseInt(args[k]),z=Integer.parseInt(args[k+1]);
      int a=Integer.parseInt(args[k+2]),b=Integer.parseInt(args[k+3]);
      for(int v=z-b;v<=z+b;v++)for(int u=x-a;u<=x+a;u++){
        c.sample(u,v,true);out.writeShort(c.y);out.writeShort(c.b);
      }
    }
    out.flush();
  }
}"""
    with tempfile.TemporaryDirectory() as tmp:
        fn=Path(tmp)/'WestDEM.java'
        fn.write_text(src)
        args=[str(v) for region in _SCENES for v in region]
        raw=subprocess.check_output(['java','-Xmx690m','-XX:ActiveProcessorCount=2',
                                     '-cp','build:build/mod',str(fn),*args])
    start=0
    for x,z,w,h in _SCENES:
        n=(w*2+1)*(h*2+1)*2
        grid=np.frombuffer(raw,'>i2',count=n,offset=start).reshape((h*2+1,w*2+1,2))
        yield grid
        start+=2*n
    assert start==len(raw)

def _field(x,z,rx,rz):
    i,j=x-X0,z-Z0
    return ground[j-rz:j+rz+1,i-rx:i+rx+1].tolist()

def _base(x,z):
    return int(ground[z-Z0,x-X0])

def floor(x,z,y,b):
    j,i=z-Z0,x-X0
    ground[j,i]=y
    surface[j,i]=b
    draw.floor(x,z,y,b)

def grade(x,z,xx,zz,y,b='grass_block'):
    section=np.s_[z-Z0:zz-Z0+1,x-X0:xx-X0+1]
    ground[section]=y
    surface[section]=b
    fixed[section]=True
    draw.grade(x,z,xx,zz,y,b)

def _shoulders():
    # Solve the cut and fill together. Use a descending envelope from the
    # paving, keeping both ends of each ramp and the full width of every
    # tread immutable. Leave the river, its walls and natural cliffs intact.
    zz,xx=np.where(fixed)
    area=np.s_[zz.min()-50:zz.max()+51,xx.min()-50:xx.max()+51]
    lock=fixed[area]
    native=ground[area].astype('f')
    lo=np.where(lock,native,-1e5)
    hi=np.where(lock,native,1e5)
    # A steeper retaining bank is permitted on the outer edge of a cut.
    kernel=ndi.generate_binary_structure(2,1)
    for k in range(40):
        rise=1.0 if k<5 else 1.25 if k<15 else 1.75
        lo=np.maximum(lo,ndi.maximum_filter(lo,footprint=kernel)-rise)
        hi=np.minimum(hi,ndi.minimum_filter(hi,footprint=kernel)+rise)
        lo[lock]=hi[lock]=native[lock]
    # Two fixed pads can be closer together than the preferred grade.
    conflict=lo>hi
    hi[conflict]=lo[conflict]=(lo[conflict]+hi[conflict])*.5
    y=np.clip(native,lo,hi)
    for k in range(4):
        y=np.clip(.5*y+.5*ndi.uniform_filter(y,3),lo,hi)
        y[lock]=native[lock]
    # Only touch the banks, avoiding smoothing of nearby intentional crags.
    mask=ndi.binary_dilation((native<lo)|(native>hi),iterations=2)
    y=np.rint(y).astype('i4')
    for j,i in zip(*np.where(mask & ~lock & (y!=native))):
        v,u=j+area[0].start,i+area[1].start
        b=surface[v,u]
        if b=='water' or (b is None and original[v,u]==19):continue
        x,z=u+X0,v+Z0
        if abs(y[j,i]-native[j,i])>6:
            b=_rock(int(x),int(y[j,i]),int(z),True)
        elif b is None:
            b='moss_block' if (x*7+z*3)%17<4 else 'grass_block'
        floor(x,z,int(y[j,i]),b)
def _rock(x,y,z,wet=False):
    p=int(y+0.31*x+0.12*z+2*sin(z*.066)+.7*cos(x*.49))%32
    v=(x*94583 ^ z*367 ^ y*3147)%41
    if wet and v<9:return 'mossy_cobblestone'
    if p==0 and v%4:return 'diorite'
    if 4<p<9 or v in (1,3,5):return 'tuff'
    if p<15 or v<5:return A
    return S
def _outcrop(x,y,z,rx,ry,rz,wet=False):
    for i in range(-rx,rx+1):
        for j in range(-rz,rz+1):
            d=(i/rx)**2+(j/rz)**2+sin((j+z)*.42)*.11+sin((i+x)*.37)*.085
            if d>=1:continue
            h=round(ry*(1-d)**.34)
            b=y+round(i*.13+j*.04)
            box(x+i,b-h-1,z+j,x+i,b+h,z+j,_rock(x+i,b+h,z+j,wet))
            if wet and R.random()<.5:put(x+i,b+h+1,z+j,'moss_block')
def _limb(x1,y1,z1,x2,y2,z2,r1,r2,b=BARK):
    """Tapered woody limbs with rounded cross-sections."""
    n=max(1,round(max(abs(x2-x1),abs(y2-y1),abs(z2-z1))))
    for i in range(n+1):
        t=i/n
        x=round(x1+(x2-x1)*t);z=round(z1+(z2-z1)*t);y=round(y1+(y2-y1)*t)
        r=(1-t)*r1+t*r2
        if r<.9:
            put(x,y,z,b); continue
        for k in range(-int(r),int(r)+1):
            d=int(sqrt(max(0,r*r-k*k)))
            if abs(y2-y1)>=max(abs(x2-x1),abs(z2-z1)):box(x-d,y,z+k,x+d,y,z+k,b)
            elif abs(x2-x1)>abs(z2-z1):box(x,y-d,z+k,x,y+d,z+k,b)
            else:box(x+k,y-d,z,x+k,y+d,z,b)
def _leaves(x,y,z,a,h,b,palette=(LEAF,),porous=.13,emit=put):
    x,y,z=round(x),round(y),round(z)
    for i in range(-a,a+1):
        for j in range(-b,b+1):
            v=1-(i/a)**2-(j/b)**2+.075*sin(j*.93+x)+.11*sin(i*.86-z)+R.uniform(-.22,.13)
            if v<=0:continue
            n=round(h*sqrt(v))
            k=y+round(sin(j*.6)*.55+cos(i*.8)*.7)
            for l in range(-n,n+1):
                if R.random()>porous:emit(x+i,k+l,z+j,R.choice(palette))
def _pine(x,y,z,h,heading=3.5):
    # Asymmetric flat crowns over contorted boughs on the exposed crags.
    u=cos(heading);v=sin(heading)
    def xy(t):
        d=h*(.32*t+.08*sin(6*t))
        return round(x+d*u+sin(t*8)*2),round(y+t*h),round(z+d*v+cos(t*8)*2)
    limbs=[]
    for idx in range(9):
        a=xy(idx/9);b=xy((idx+1)/9)
        limbs.append((*a,*b,(9-idx)*.29+.55,(8-idx)*.29+.55))
        if idx<3:continue
        angle=heading+((.18+idx*.95)*pi)%4.8-2.35
        l=h*(.22+R.random()*.18)*(1.5-idx/11)
        bx=a[0]+l*cos(angle);by=a[1]+h*.1;bz=a[2]+l*sin(angle)
        limbs.append((*a,bx,by,bz,1.55,.5))
        for f in (-1,1):
            cx=bx+f*l*.27*sin(angle);cz=bz-f*l*.27*cos(angle)
            limbs.append((bx,by,bz,cx,by+3,cz,.9,.4))
            _leaves(cx,by+4,cz,R.randint(5,9),R.randint(2,3),R.randint(5,8),(LEAF,LEAF,'dark_oak_leaves:persistent=true'),.08)
    _leaves(*xy(1),9,4,8,(LEAF,),.06)
    for arg in limbs:_limb(*arg)
    for i in range(5):
        px=x+round(8*cos(i*1.22));pz=z+round(8*sin(i*1.22))
        _limb(x,y+3,z,px,y-3,pz,2,.3)
    _limb(x,y-9,z,*xy(.14),3,2)
def _flower(x,y,z,r=4):
    # Keep the same bloom pattern but lay it over the finished bank.
    def record(i,h,j,b):
        if h>y:blooms.append((i,h-y,j,b))
    _leaves(x,y+1,z,r,2,r,(GREEN,'flowering_azalea_leaves:persistent=true','azalea_leaves:persistent=true'),.05,record)
    for _ in range(r*2):
        a=R.randint(1,r);t=R.random()*6.28
        i=round(x+a*cos(t));j=round(z+a*sin(t));k=y+(4 if a<=r-2 else 3)
        record(i,k-1,j,GREEN)
        record(i,k,j,R.choice(['pink_wool','red_wool','magenta_wool','flowering_azalea_leaves:persistent=true']))
def _lamp(x,y,z):
    box(x-1,y+1,z-1,x+1,y+1,z+1,WALL)
    box(x,y+2,z,x,y+5,z,'polished_basalt')
    box(x-1,y+5,z-1,x+1,y+5,z+1,IRON)
    put(x,y+6,z,'shroomlight')
    for dx in (-1,1):
        for dz in (-1,1):box(x+dx,y+6,z+dz,x+dx,y+7,z+dz,'polished_blackstone_wall')
    put(x,y+7,z,'ochre_froglight')
    box(x-2,y+8,z-2,x+2,y+8,z+2,'deepslate_tile_slab')
    box(x-1,y+8,z-1,x+1,y+8,z+1,GREY)
    put(x,y+9,z,IRON)
def _post(x,y,z):
    box(x-1,y,z-1,x+1,y+1,z+1,WALL)
    box(x,y+2,z,x+1,y+4,z+1,PAV)
    box(x-1,y+5,z-1,x+1,y+5,z+1,'smooth_stone_slab')
def _walk(points,w=5,rail=0):
    """Small grade-following ashlar stairs. Points ordered (x,topY,z)."""
    prev=None
    step=0
    for (x,y,z),(xx,yy,zz) in zip(points,points[1:]):
        n=max(abs(xx-x),abs(zz-z),1)
        length=hypot(xx-x,zz-z)
        for j in range(n+1):
            X=round(x+(xx-x)*j/n);Y=round(y+(yy-y)*j/n);Z=round(z+(zz-z)*j/n)
            for i in range(-w,w+1):
                dx=round((zz-z)*i/length);dz=round((x-xx)*i/length)
                b='smooth_stone' if abs(i)>=w-1 else R.choice((A,A,'stone_bricks',PAV))
                grade(X+dx,Z+dz,X+dx+1,Z+dz+1,Y,b)
                path[Z+dz-Z0:Z+dz-Z0+2,X+dx-X0:X+dx-X0+2]=True
            if rail and step%13==0:
                q=(X+round((zz-z)*w*rail/length),Y,Z+round((x-xx)*w*rail/length))
                _post(*q)
                if prev:
                    for dh in (2,4):
                        line(q[0],q[1]+dh,q[2],prev[0],prev[1]+dh,prev[2],PAV)
                prev=q
            step+=1
def _lettering(x,y,z,text,mat,west=False):
    # Hand-cut glyphs. Rasterised fonts lose horizontal strokes at this scale.
    glyphs={
        '仙':["...#....#....","...#....#....","..##....#....","..#..#..#..#.",
             ".##..#..#..#.",".##..#..#..#.","#.#..#..#..#.","..#..#..#..#.",
             "..#..#..#..#.","..#..#..#..#.","..#..#..#..#.","..#..#######.","..#..#.....#."],
        '人':["......#......","......#......","......#......","......#......",
             "......#......",".....###.....",".....#.#.....","....##.##....",
             "....#...#....","...##...##...","..##.....##..",".##.......##.","##.........##"],
        '洞':[".#...........","..#.#########","....#.......#","#...#.#####.#",
             ".#..#.......#","....#.#####.#","...##.#...#.#","..#.#.#...#.#",
             "..#.#.#####.#",".#..#.......#","##..#.......#",".#..#.......#",".#..#.....###"],
        '天':[".#######.","....#....","....#....","#########","....#....","...#.#...","..#...#..",".#.....#.","#.......#"],
        '池':[".#....#..","..#.#.#..","....#.###","#..####.#",".#.##.#.#","..#.#.###",".#..#.#..","##..#...#",".#..#####"],
        '寺':["....#....",".#######.","....#....","#########","......#..","#########","..#...#..","...#..#..",".....##.."],
        '黄':["..#...#..","#########","..#...#..","#########",".#..#..#.",".#######.",".#..#..#.",".#######.",".##...##."],
        '龙':["...#..#..","...#...#.","#########","...#.#...","...#.#..#","..#..#.#.","..#..##..",".#..##..#","#..#.####"],
    }
    for idx,char in enumerate(text):
        bitmap=glyphs[char]
        for j,row in enumerate(bitmap):
            for i,c in enumerate(row):
                if c!='#':continue
                u=(idx-1)*(19 if west else 11)+i-len(row)//2
                v=len(bitmap)//2-j
                if west:put(x,y+v,z+u,mat)
                else:put(x+u,y+v,z,mat)
def _hung_lamp(x,y,z):
    box(x,y-2,z,x,y,z,'chain')
    box(x-1,y-6,z-1,x+1,y-3,z+1,'red_stained_glass')
    box(x,y-6,z,x,y-3,z,'shroomlight')
    for j in (-7,-3):box(x-1,y+j,z-1,x+1,y+j,z+1,'orange_terracotta')
    box(x,y-9,z,x,y-8,z,'red_nether_brick_wall')
def _incense(x,y,z):
    for u in [-3,3]:
        for v in [-2,2]:box(x+u,y+1,z+v,x+u,y+3,z+v,'weathered_copper')
    box(x-4,y+3,z-3,x+4,y+6,z+3,'oxidized_copper')
    box(x-5,y+7,z-4,x+5,y+7,z+4,'weathered_copper')
    box(x-4,y+7,z-3,x+4,y+7,z+3,'soul_sand')
    for u in [-2,0,2]:
        box(x+u,y+8,z,x+u,y+11,z,'red_nether_brick_wall')
        put(x+u,y+12,z,'ochre_froglight')
    for u in [-6,6]:box(x+u,y+5,z-1,x+u,y+9,z+1,'oxidized_copper')
def _temple(x,y,z,name,gold=False):
    # Hall with stone plinth, vermilion pillars, lattice windows, dougong
    # brackets and hip-and-gable tile courses, facing south.
    clear(x-88,z-72,x+88,z+120)
    w,d=62,45
    rz=133;rx=133
    a=_field(x,z+20,rx,rz)
    for i in range(-rx,rx+1):
        for j in range(-rz,rz+1):
            t=_shape(max(abs(i)-65,abs(j)-69)/(59 if gold else 39))
            if t>=1:continue
            h=round(y+(a[j+rz][i+rx]-y)*t)
            b='grass_block'
            if abs(i)<=w and -d<=j+20<=79:b=R.choice([PAV,A,PAV,'smooth_stone','stone'])
            floor(x+i,z+20+j,h,b)
    box(x-54,y+1,z-34,x+54,y+4,z+34,WALL)
    box(x-54,y+5,z-34,x+54,y+5,z+34,'smooth_stone')
    for k in range(5):
        box(x-16,y+1,z+35+k,x+16,y+5-k,z+35+k,'polished_andesite')
    box(x-47,y+6,z-28,x+47,y+6,z+25,'spruce_planks')
    for s in (-1,1):
        # side walls and high side casements
        box(x+47*s,y+6,z-27,x+48*s,y+28,z+20,'yellow_terracotta' if gold else 'smooth_sandstone')
        for v in (-19,-7,5,15):
            box(x+47*s,y+11,z+v-4,x+48*s,y+22,z+v+4,'brown_stained_glass')
            for k in range(-4,5,2):
                box(x+48*s,y+11,z+v+k,x+48*s,y+22,z+v+k,'mangrove_planks')
        for v in (-28,-17,-6,5,16,28):
            box(x+48*s-1,y+6,z+v-1,x+48*s+1,y+26,z+v+1,'red_terracotta')
        # courtyard flank wall with capped roof
        box(x+61*s,y+1,z-41,x+62*s,y+11,z+78,'yellow_terracotta' if gold else 'smooth_sandstone')
        box(x+60*s,y+1,z-41,x+62*s,y+3,z+78,WALL)
        box(x+59*s,y+12,z-42,x+63*s,y+12,z+78,GREY)
        box(x+60*s,y+13,z-42,x+62*s,y+13,z+78,GREY)
        box(x+14*s,y+1,z+78,x+62*s,y+8,z+79,'smooth_sandstone')
        box(x+14*s,y+9,z+77,x+63*s,y+9,z+80,GREY)
        for v in (43,70):_lamp(x+21*s,y,z+v)
        _pine(x+46*s,y,z+59,39,3.5 if s>0 else 6.1)
    box(x-47,y+6,z-27,x+47,y+28,z-26,'smooth_sandstone')
    box(x-61,y+1,z-42,x+61,y+10,z-41,'yellow_terracotta')
    box(x-62,y+11,z-43,x+62,y+11,z-40,GREY)
    for u in (-40,-24,24,40):
        box(x+u-7,y+6,z+19,x+u+7,y+24,z+20,'red_terracotta')
        box(x+u-6,y+11,z+19,x+u+6,y+21,z+20,'tinted_glass')
        for i in range(-6,7,3):box(x+u+i,y+11,z+20,x+u+i,y+21,z+20,'mangrove_planks')
        for i in (11,15,19,21):box(x+u-6,y+i,z+20,x+u+6,y+i,z+20,'mangrove_planks')
    for j in (-27,28):
        for u in [-48,-32,-16,16,32,48]:
            box(x+u-2,y+6,z+j-2,x+u+2,y+7,z+j+2,'chiseled_stone_bricks')
            box(x+u-1,y+8,z+j-1,x+u+1,y+27,z+j+1,'red_concrete')
            for l,c in enumerate(('dark_prismarine','red_terracotta','warped_planks','yellow_terracotta')):
                box(x+u-2-l,y+24+l,z+j-2,x+u+2+l,y+24+l,z+j+2,c)
                box(x+u-1,y+24+l,z+j-2-l,x+u+1,y+24+l,z+j+2+l,c)
        box(x-53,y+27,z+j-1,x+53,y+29,z+j+1,'mangrove_planks')
        box(x-53,y+26,z+j-2,x+53,y+26,z+j+2,'dark_prismarine')
    for u in (-40,-24,24,40):_hung_lamp(x+u,y+28,z+32)
    box(x-48,y+29,z-28,x+48,y+29,z+28,DARK)
    for u in [-36,-12,12,36]:
        for v in [-14,10]:_hung_lamp(x+u,y+28,z+v)
    box(x-18,y+19,z+30,x+18,y+30,z+31,'yellow_terracotta')
    box(x-17,y+20,z+32,x+17,y+29,z+32,'black_concrete')
    _lettering(x,y+25,z+33,name,'gold_block')
    _incense(x,y,z+57)
    # Statuary with halo, lotus base and altar
    for u in [-25,0,25]:
        q=x+u
        box(q-9,y+7,z-23,q+9,y+9,z-7,'chiseled_polished_blackstone')
        box(q-7,y+10,z-21,q+7,y+10,z-9,'red_terracotta')
        for i in range(-8,9):
            k=round(sqrt(64-i*i));box(q+i,y+19-k,z-22,q+i,y+19+k,z-22,'yellow_terracotta')
        box(q-5,y+11,z-18,q+5,y+13,z-11,'raw_gold_block')
        box(q-3,y+14,z-17,q+3,y+20,z-13,'gold_block')
        box(q-2,y+21,z-17,q+2,y+24,z-13,'raw_gold_block')
        box(q-2,y+25,z-17,q+2,y+25,z-13,'polished_blackstone')
        for sign in [-1,1]:
            box(q+sign*4,y+14,z-15,q+sign*5,y+18,z-12,'gold_block')
            box(q+sign*7,y+10,z-8,q+sign*7,y+13,z-8,'red_concrete')
            put(q+sign*7,y+14,z-8,'ochre_froglight')
    # Curvilinear profiles, articulated eaves and gilded ridge ends.
    for i in range(-56,57):
        for j in range(-35,36):
            k=35-abs(j)
            if abs(i)>=48:k=min(35-abs(j),56-abs(i))
            u=(max(0,abs(i)-43)/13)**2
            lift=round(u*(1+5*(abs(j)/35)**3))
            h=y+30+round(.21*k+.009*k*k)+lift
            if abs(i)==48 and abs(j)<27:
                top=y+30+round(.21*(35-abs(j))+.009*(35-abs(j))**2)
                box(x+i,y+30,z+j,x+i,top,z+j,'yellow_terracotta')
            b='dark_prismarine' if gold else GREY
            box(x+i,h-1,z+j,x+i,h,z+j,b)
            if i%3==0 and abs(i)<48:
                put(x+i,h+1,z+j,'dark_prismarine_slab' if gold else 'deepslate_tile_slab')
            if abs(j)==35 or abs(i)==56:
                put(x+i,h-1,z+j,IRON)
                if (i+j)%3==0:put(x+i,h-2,z+j,'mangrove_planks')
    box(x-49,y+49,z-1,x+49,y+51,z+1,IRON)
    for u in [-1,1]:
        for i in range(7):
            m=round(i*i/7)
            box(x+u*(44+i),y+50+m,z-1,x+u*(44+i),y+52+m,z+1,IRON)
        box(x+u*50,y+58,z,x+u*50,y+59,z,'raw_gold_block')

def _valley():
    # Jinxiugu: cliff path, the broken span of Tianqiao and drifts of azalea.
    x,z=-4682,-17570
    f=_field(x,z,270,270)
    west_rim,east_rim=_base(x-160,z+135),_base(x+252,z-7)
    clear(x-189,z-203,x+205,z+134)
    shrubs=[];trees=[]
    for i in range(-255,256):
        j0=round(23+17*sin(.044*i)+5*sin(.094*i)+1.8*sin(.34*i))
        for j in range(-249,142):
            w=_shape((255-abs(i))/95)*_shape((249+j)/65)*_shape((141-j)/53)
            if w<.02:continue
            y0=f[270+j][270+i]
            r=j-j0
            # irregular scar cut by successive foliation planes
            d=-min(65,43+16*sin(.05*i)+7*sin(.062*j-.075*i)+4*sin(.18*i)) if r<0 else min(28,(r*.46+19))
            y=round(y0+w*d)
            if -63<=i<=63 and j>=-6:
                q=_shape((63-abs(i))/23)*_shape((91-j)/25)
                y=round(y+(3876-y)*q)
            if -111<i<-24 and j<-29:
                q=_shape(min(113+i,-22-i,-29-j,j+174)/32)
                y=round(y+q*(40+27*sin(.047*i)+14*sin(.093*j)))
            stone=r<12 and r>-93 or (-60<=i<=40 and j<88)
            mat=_rock(x+i,y,z+j) if stone else ('moss_block' if (i+j)%8==0 else 'grass_block')
            floor(x+i,z+j,y,mat)
            if abs(i)>51 and j in range(-175,100) and r>12 and R.random()<.003:
                shrubs.append((x+i,y,z+j))
            if x+i in (-4820,-4748,-4602,-4558,-4500) and j==-86:trees.append((x+i,y,z+j))
            if r==-1 and i%13==0 and abs(i)>56:
                # Broken vertical flutes on the face
                m=round(25+17*sin(i*.12))
                for a in range(-4,5):
                    for l in range(0,m):
                        if abs(a)<3+sin(l*.15):
                            box(x+i+a,y+l,z+j,x+i+a,y+l,z+j+4,_rock(x+i,y+l,z+j))
    for a,b,c in shrubs:_flower(a,b,c,R.randint(3,5))
    for a,b,c in trees:_pine(a,b,c,R.randint(25,47),4.4)
    # Narrow cantilevered rock slab jutting north from the cliff.
    for j in range(-104,24):
        mid=round(-3+.12*j+3*sin(j*.07))
        w=round(14+2*sin(.18*j)+7*_shape((j+95)/62))
        for i in range(mid-w,mid+w+1):
            if j<-100+sin(i*.32)*2+(i-mid)**2*.035: continue
            y=3876+round(j*.027)+round(sin(.12*j+.28*i)*.6)
            h=round(9+12*_shape((j+94)/85)+3*sin(.18*j)+5*cos(.07*j+.06*i))
            h=max(6,h-round(5*(abs(i-mid)/w)**3))
            for l in range(h):
                put(x+i,y-l,z+j,_rock(x+i,y-l,z+j,wet=l>h-3))
    _walk([(x-160,west_rim,z+135),(x-110,3896,z+113),(x-55,3879,z+91),(x-1,3876,z+66),(x+51,3886,z+76),(x+127,3917,z+69),(x+202,3921,z+25),(x+252,east_rim,z-7)],5,-1)
    _walk([(x-1,3876,z+67),(x-3,3876,z+4)],6)
    for u,v in [(-34,8),(29,18),(27,56),(-40,42)]:_flower(x+u,3876,z+v,5)
    _pine(x+18,3876,z+5,46,5.42)
    for j in (-11,3,17,31,45,59):
        for s in (-1,1):
            a=x-2+s*11
            _post(a,3876,z+j)
            if j>-11:
                for h in [3878,3880]:line(a,h,z+j,a,h,z+j-14,PAV)
    for a in (-14,9):_lamp(x+a,3876,z+54)
    grade(x-13,z+34,x+9,z+49,3876,PAV)
    tp('valley','锦绣谷',x-3,3877,z+40,179,3,'穿过石栏，两侧杜鹃映着伸出峭壁的天桥。')

def _cave():
    x,z=-6356,-15790;y=3821
    clear(x-142,z-151,x+95,z+158)
    f=_field(x,z,195,204)
    # Foshouyan precipitous overhang and a limestone grotto entered from the west.
    for j in range(-200,201):
        edge=round(-15+4*sin(.073*j)+9*sin(.046*j+.22)+2*sin(j*.31))
        if abs(j)<39:edge=-15
        for i in range(-190,176):
            q=_shape(min(191+i,176-i,200-abs(j))/61)
            if q<.01:continue
            orig=f[j+204][i+195]
            r=i-edge
            if r<0:
                h=round(y+.41*min(0,i+88)+.28*max(0,j-76)+min(0,j+61)*.46)
                mat=PAV if i>-82 and abs(j)<62 else 'grass_block'
                if mat==PAV:
                    mat=R.choice((A,A,PAV,WALL,'smooth_stone'))
                if i<-64 and j<-18:h-=round(_shape((-64-i)/22)*_shape((-j-18)/30)*23)
                if r>-24 and abs(j)>49:
                    h+=int((24+r)*.74+sin(.25*j)*4)
                    mat=_rock(x+i,h,z+j,True)
            else:
                h=round(max(y+56,orig+8)+sin(i*.055+j*.088)*5+8*cos(j*.12)+5*sin(.29*j+.35*i))
                h+=round(15*_shape((52-r)/44))
                mat='grass_block' if r>18 else _rock(x+i,h,z+j)
            Y=round(orig*(1-q)+q*h)
            floor(x+i,z+j,Y,mat)
        if -124<j<123:
            for i in range(edge-6,edge):
                if abs(j)<36:continue
                k=int((i-edge+7)*6+13*sin(j*.08)+7*cos(j*.26))
                off=round(.25*max(0,j-65)+.39*min(0,j+50))
                if k>0:
                    for h in range(k):put(x+i,y+off+h,z+j,_rock(x+i,y+h,z+j,True))
    # Wide low entrance, narrowing to a barrel-vaulted natural rock chamber.
    for i in range(-16,58):
        w=round(37-.15*(i+16)+3*sin(.18*i)+1.5*cos(.061*i))
        for j in range(-w,w+1):
            t=abs(j)/w
            h=round(37*(max(.0,1-t*t)**.48)*_shape((61-i)/17)+2*sin(j*.35)+1.2*cos(.42*i+j*.09))
            if h<2:continue
            box(x+i,y+1,z+j,x+i,y+h,z+j,'air')
            put(x+i,y,z+j,R.choice([PAV,A,WALL,'polished_diorite']))
            put(x+i,y+h+1,z+j,_rock(x+i,y+h,z+j,True))
            if h>20 and R.random()<.012:box(x+i,y+h-2,z+j,x+i,y+h,z+j,'pointed_dripstone:vertical_direction=down,thickness=tip')
    for j in range(-77,78):
        for i in range(-5,7):
            h=round(22+6*cos(.12*j)+4*sin(j*.26)+8*max(0,i)/6)
            k=max(42,round(50+8*sin(.102*j)+2*cos(.52*j)))
            for dx in range(-21,-14):
                if dx==-21 and abs(j)<29 and 41<=k+i<=55:continue
                put(x+dx,y+k+i,z+j,_rock(x+dx,y+k+i,z+j))
        if abs(j)>32 and j%2==0:
            for l in range(R.randrange(1,23)):
                put(x-21,y+int(48+7*sin(j*.102))-l,z+j,GREEN)
    # Inscribed stone lintel.
    box(x-22,y+40,z-31,x-15,y+56,z+31,A)
    box(x-23,y+41,z-30,x-23,y+55,z+30,'smooth_stone')
    _lettering(x-24,y+48,z,'仙人洞','red_concrete',True)
    # Inset west-facing shrine. Circular nimbus, gilded figure, altar candles.
    box(x+20,y+1,z-18,x+42,y+2,z+18,'polished_blackstone_bricks')
    box(x+17,y+1,z-9,x+19,y+1,z+9,WALL)
    box(x+39,y+3,z-17,x+40,y+24,z+17,'mangrove_planks')
    for j in range(-10,11):
        r=int(sqrt(100-j*j));box(x+38,y+14-r,z+j,x+38,y+14+r,z+j,'yellow_terracotta')
    for j in [-15,-9,9,15]:
        box(x+21,y+3,z+j-1,x+23,y+23,z+j+1,'red_concrete')
        box(x+19,y+3,z+j-1,x+23,y+4,z+j+1,'chiseled_stone_bricks')
        box(x+19,y+22,z+j-2,x+25,y+23,z+j+2,'dark_prismarine')
        if abs(j)==15:_hung_lamp(x+17,y+22,z+j)
    box(x+17,y+23,z-19,x+42,y+24,z+19,DARK)
    for i in range(14,40):
        a=round((14-abs(27-i))*.42)
        box(x+i,y+24+a,z-21,x+i,y+25+a,z+21,GREY)
    box(x+16,y+20,z-12,x+17,y+24,z+12,IRON)
    box(x+28,y+3,z-7,x+37,y+5,z+7,'gilded_blackstone')
    box(x+30,y+6,z-5,x+36,y+8,z+5,'gold_block')
    box(x+31,y+9,z-3,x+36,y+14,z+3,'gold_block')
    box(x+31,y+15,z-2,x+35,y+18,z+2,'raw_gold_block')
    box(x+31,y+19,z-2,x+35,y+20,z+2,IRON)
    box(x+32,y+21,z-1,x+34,y+22,z+1,IRON)
    for j in [-6,6]:
        box(x+27,y+6,z+j,x+27,y+11,z+j,RED)
        put(x+27,y+12,z+j,'ochre_froglight')
        put(x+36,y+7,z+j,'shroomlight')
    for j in (-22,22):
        for i in (-9,8,31):_lamp(x+i,y,z+j)
    # 滴泉 and a tiny reflective pool within the north niche.
    for i in range(-7,10):
        for j in range(-26,-13):
            if (i/8.4)**2+((j+19)/6.1)**2<1:
                box(x+i,y-3,z+j,x+i,y,z+j,'water')
                if i==0:put(x+i,y-4,z+j,'sea_lantern')
    box(x+1,y+1,z-19,x+1,y+30,z-19,'water:level=8')
    for j in [-37,38]:
        for i in [-75,-50,-29]:
            _lamp(x+i,y,z+j)
    _pine(x-41,y,z+45,46,2.6)
    _pine(x-13,y+79,z-53,36,3.5)
    _pine(x-79,y,z-3,36,4.2)
    for j in [-72,-60,63,77]:
        _outcrop(x-39,y+4,z+j,13,12,11,True)
    for i,j in [(-71,44),(-58,58),(-31,30),(-60,-25),(-34,-42)]:
        _flower(x+i,y,z+j,5)
    # Terrace along the cliff edge and her two approach stairs.
    _walk([(x-78,_base(x-78,z-148),z-148),(x-66,3791,z-113),(x-57,3821,z-60),(x-53,3821,z-36),(x-52,3821,z+53),(x-70,3834,z+93),(x-108,3853,z+123),(x-166,_base(x-166,z+177),z+177)],6,1)
    grade(x-77,z-10,x-44,z+10,y,WALL)
    tp('cave','仙人洞',x-64,y+1,z,-90,-24,'穿过岩檐下的洞口，左侧是滴泉，前方是石室。')

def _cliff():
    x,z=-9384,-13525;y=3544
    _temple(x+66,y,z+44,'天池寺')
    clear(x-241,z-132,x+2,z+135)
    f=_field(x,z,311,202)
    for j in range(-199,200):
        edge=round(-68+13*sin(.051*j)+4*sin(j*.23))
        for i in range(-305,-24):
            origin=f[j+202][i+311]
            t=_shape(min(i+305,-24-i,199-abs(j))/62)
            if (-63<i<-22 and abs(j)<55) or (-72<i<=-63 and abs(j)<15):
                floor(x+i,z+j,y, A if abs(j)<20 else 'grass_block')
                continue
            if t<.01:continue
            r=i-edge
            if r<0:
                d=(74+30*cos(.018*j)+18*sin(.075*i+.042*j)+9*sin(j*.154))*(1-_shape((-r-65)/155))
                h=round(origin-t*d)
                mat=_rock(x+i,h,z+j, j%9==0) if r>-122 else 'grass_block'
            else:
                h=round(y+min(0,origin-y)*.45+2*(sin(j*.14+i*.25)+cos(j*.25-i*.11)))
                h=round(origin+t*(h-origin))
                mat=_rock(x+i,h,z+j)
            floor(x+i,z+j,h,mat)
        if 17<abs(j)<140 and j%7<4:
            length=round(18+10*sin(j*.34)+9*cos(j*.08))
            for l in range(length):
                k=y-39-l
                box(x+edge-1,k,z+j,x+edge+8,k,z+j,_rock(x+edge-1,k,z+j))
    # Dragon Head: deeply undercut weathered slab and a hooked tongue.
    for i in range(-137,-51):
        half=round(10+12*_shape((i+135)/79)+1.4*cos(.27*i))
        center=round(5*sin(i*.03))
        for j in range(center-half,center+half+1):
            if i<-133+.05*(j-center)**2:continue
            top=y+round(.045*(-i-69)+sin(j*.3+i*.19)*.75)
            thick=round(8+18*_shape((i+132)/74)+4*sin(i*.16)+3*cos(.23*j))
            for k in range(max(5,thick)):
                put(x+i,top-k,z+j,_rock(x+i,top-k,z+j))
    _outcrop(x-129,y+1,z-4,10,4,8)
    _outcrop(x-72,y+1,z-24,17,9,10,True)
    _pine(x-69,y+10,z-24,46,3.46)
    _pine(x-37,y,z+31,38,2.5)
    for i,j in [(-43,-25),(-45,19),(-60,18)]:_flower(x+i,y,z+j,4)
    _walk([(x-6,y,z+120),(x-28,y,z+90),(x-29,y,z+10),(x-56,y,z+1)],5)
    _walk([(x-47,y,z+1),(x-46,y,z-28),(x-12,3541,z-95),(x+10,_base(x+10,z-131),z-131)],5)
    for i in (-64,-50,-36):
        for j in [-10,10]:
            _post(x+i,y,z+j)
            if i>-60:
                for k in [2,4]:line(x+i-14,y+k,z+j,x+i,y+k,z+j,PAV)
    grade(x-60,z-7,x-41,z+7,y,WALL)
    tp('cliff','龙首崖',x-44,y+1,z+4,108,-4,'斜松下的石舌伸向西面，回望能见天池寺。')

def _bridge():
    x,z=-10647,-11653
    # OSM span and stream alignment; profile adjusted for a continuous descent.
    x1,z1,x2,z2=-10732,-11835,-10569,-11477
    dx=x2-x1;dz=z2-z1;span=hypot(dx,dz)
    y=2616
    def pt(t,h,offset=0):
        return (round(x1+t*dx+offset*dz/span),round(h),round(z1+t*dz-offset*dx/span))
    def deck(t):return y-round(6*4*t*(1-t))
    def cord(t):return y+58-round(43*(1-4*(t-.5)**2))
    clear(x-138,z-222,x+134,z+212)
    f=_field(x,z,488,373)
    for i in range(-482,482):
        m=round(np.interp(i,[-482,-351,5,105,340,482],[240,192,51,68,-128,-194])+7*sin(i*.052))
        # Return the channel to the actual stream at both ends. The drop
        # below the suspension deck keeps the original central pool.
        reach=_shape((482-abs(i))/97)
        m=round(m*reach+(237 if i<0 else -155)*(1-reach))
        water=round(np.interp(i,[-482,-351,-170,25,125,250,340,482],[2410,2411,2420,2431,2460,2498,2524,2551]))
        w=round(4+reach*(9+4*sin(i*.048)+5*cos(i*.026)))
        for d in range(-117,118):
            j=m+d
            if abs(j)>370:continue
            origin=f[j+373][i+488]
            t=_shape((118-abs(d))/70)*_shape((482-abs(i))/105)
            if t<=0:continue
            r=abs(d)-w
            if r<=0 and (abs(i)<465 or d<4):
                floor(x+i,z+j,water,'water')
                if (i*17+j*11)%157==0:put(x+i,water,z+j,'light_blue_stained_glass')
                continue
            h=water+round(0.6*r+max(0,r-19)*1.31+sin(d*.13+i*.063)*4+sin(i*.24+d*.11)*3)
            h=round(h*t+origin*(1-t));h=max(round(water+1+(min(water+1,origin)-water-1)*(1-reach)),h)
            floor(x+i,z+j,h,_rock(x+i,h,z+j,True))
        if i%16==0:
            d=R.choice([-1,1])*(w-R.randint(0,8))
            _outcrop(x+i,water,z+m+d,R.randint(3,10),R.randint(2,6),R.randint(4,7),True)
    # Clear a swath for the deck, with stone abutments at the two cliff heads.
    for s in range(round(span)+1):
        t=s/span
        for d in range(-23,24):
            xx,_,zz=pt(t,y,d)
            if s>=14 and s<span-14:
                if 20<zz-z<111:continue
                h=f[zz-z+373][xx-x+488]
                if h>y-27:
                    floor(xx,zz,min(h,deck(t)-min(29,round(8+min(s,span-s)*.48))),_rock(xx,h,zz))
    for t in (0,1):
        xx,_,zz=pt(t,y)
        at=1 if t==0 else -1
        # battered stone bridge heads
        for j in range(-20,12):
            for i in range(-24,25):
                u,v,w=pt(t+j*at/span,y,i)
                grade(u,w,u+1,w+1,y,PAV if abs(i)<10 else WALL)
        for sign in [-1,1]:
            u,_,w=pt(t,y,sign*11)
            box(u-4,y-12,w-4,u+4,y+4,w+4,'chiseled_stone_bricks')
            box(u-3,y+5,w-3,u+3,y+55,w+3,'red_terracotta')
            box(u-2,y+6,w-4,u+2,y+56,w+4,RED)
            for h in [6,28,49,56]:
                box(u-4,y+h,w-4,u+4,y+h+1,w+4,'gray_concrete')
            box(u-2,y+58,w-2,u+2,y+59,w+2,'iron_block')
            put(u,y+60,w,'red_stained_glass')
            put(u,y+61,w,'redstone_block')
            a,_,b=pt(t-38*at/span,y,sign*16)
            h=round((_base(a,b)+y)/2)
            grade(a-5,b-5,a+5,b+5,h,WALL)
            box(a-4,h,b-4,a+4,h+6,b+4,'polished_andesite')
            _limb(u,y+58,w,a,h+4,b,1.2,.9,'gray_concrete')
        for k in range(-16,17):
            u,_,v=pt(t,y,k)
            box(u-2,y+41,v-2,u+2,y+45,v+2,RED)
            box(u-2,y+52,v-2,u+2,y+55,v+2,RED)
            if abs(k)%5==0:box(u-1,y+46,v-1,u+1,y+51,v+1,'red_terracotta')
        for i in [-1,1]:
            for j in range(3):
                line(*pt(t,y+30+j,i*11),*pt(t,y+41+j,0),RED)
            _hung_lamp(*pt(t,y+35,i*7))
        for i in [-1,1]:
            _lamp(*pt(t-at*12/span,y,i*14))
    # Parallel main cables and steel suspenders, catenary approximated by a parabola.
    for i in range(dz+1):
        t=i/dz
        h=deck(t)
        a=round(x1+(x2-x1)*t)
        for r in range(-7,8):
            put(a+r,h,z1+i,'spruce_planks' if i%9 else 'stripped_spruce_log:axis=x')
            put(a+r,h-1,z1+i,'dark_oak_planks')
            if abs(r) in (5,6,7):put(a+r,h-2,z1+i,'gray_concrete')
            if abs(r)==7:
                put(a+r,h+1,z1+i,'blackstone')
                put(a+r,h+5,z1+i,'mangrove_planks')
                if i%6==0:box(a+r,h+1,z1+i,a+r,h+5,z1+i,'iron_block')
                else:box(a+r,h+2,z1+i,a+r,h+4,z1+i,'iron_bars:north=true,south=true')
        if i%9==0:
            box(a-11,h-2,z1+i,a+11,h-1,z1+i+1,'gray_concrete')
    for side in (-1,1):
        for i in range(44):
            t=i/44.0;t1=(i+1)/44.0
            a,b,c=pt(t,cord(t),side*10)
            d,e,fz=pt(t1,cord(t1),side*10)
            _limb(a,b,c,d,e,fz,1.1,1.1,'gray_concrete')
            if i:
                na,nb,nc=pt(t,deck(t)-1,side*10)
                box(na-1,nb,nc-1,na+1,nb+1,nc+1,'gray_concrete')
                box(na,nb,nc,na,b,nc,'chain')
                box(na-1,b-1,nc,na+1,b+1,nc,'black_concrete')
                line(na,nb,nc,*pt(t,deck(t)-1,side*5),'gray_concrete')
                if i%4==0:
                    box(na-1,nb+7,nc-1,na+1,nb+8,nc+1,'red_stained_glass')
                    put(na,nb+7,nc,'shroomlight')
            if i%2==0:
                line(*pt(t,deck(t)-2,side*6),*pt(t1,deck(t1)-5,side*6),'gray_concrete')
            else:
                line(*pt(t,deck(t)-5,side*6),*pt(t1,deck(t1)-2,side*6),'gray_concrete')
    # Approaches follow the waypoints to the existing stone trails.
    _walk([(x-255,_base(x-255,z-145),z-145),(x-190,_base(x-190,z-172),z-172),(x-127,2620,z-169),(x1,2616,z1)],5)
    _walk([(x2,y,z2),(x+130,2622,z+158),(x+216,2641,z+153),(x+280,_base(x+280,z+112),z+112)],5)
    grade(x1-8,z1-9,x1+2,z1+1,y,PAV)
    tp('bridge','石门涧悬索桥',x1-3,y+1,z1-6,-24,3,'沿悬索桥向东南走，到桥心可俯看谷底的将军河。')

def _elder(x,y,z,h,ginkgo=False):
    wood='dark_oak_wood' if ginkgo else 'spruce_wood'
    # Twisted buttress roots and a tapering corrugated trunk.
    for i in range(13):
        a=i*2*pi/13
        r=R.randint(14,24)
        u=round(x+r*.39*cos(a));v=round(z+r*.39*sin(a))
        _limb(x,y+14,z,u,y+4,v,3,2.5,wood)
        _limb(u,y+4,v,round(x+r*cos(a+.23)),y-2,round(z+r*sin(a+.23)),2.5,.8,wood)
    def pos(t):return (round(x+t*7*sin(t*5.5)),round(y+t*h),round(z+t*6*cos(t*9)))
    branches=[]
    if ginkgo:
        col=('yellow_terracotta','yellow_terracotta','yellow_wool','yellow_wool','yellow_concrete','orange_terracotta','yellow_stained_glass')
        for i in range(17):
            t=R.uniform(.23,.72)
            a=i*pi*.764
            r=R.uniform(19,36)*(1-t*.5)
            b=pos(t)
            end=(x+r*cos(a),y+h*min(.96,t+.335),z+r*sin(a))
            branches.append((*b,*end,2.6,1.1,wood))
            for j in range(7):
                u,v,w=end
                rr=R.uniform(6,18)
                at=a+R.uniform(-1.57,1.57)
                t2=j/7
                p=(u+rr*cos(at),v+R.randint(5,21)-j*5,w+rr*sin(at))
                m=tuple(end[q]* (1-t2*.56)+b[q]*t2*.56 for q in range(3))
                branches.append((*m,*p,1.25,.25,wood))
                _leaves(*p,8,R.randint(5,9),7,col,.23)
    else:
        col=(LEAF,LEAF,'dark_oak_leaves:persistent=true',GREEN)
        for i in range(64):
            t=.22+.75*i/64
            a=i*2.39996
            r=R.uniform(19,39)*sqrt(1-t+.02)
            b=pos(t)
            m=(b[0]+cos(a)*r*.55,b[1]+R.randint(-1,6),b[2]+sin(a)*r*.55)
            p=(b[0]+cos(a)*r,b[1]+R.randint(-5,4),b[2]+sin(a)*r)
            branches.append((*b,*m,1.72,.95,wood))
            branches.append((*m,*p,.95,.3,wood))
            for j in range(4):
                u,v,w=p
                ang=a+(-1 if j%2 else 1)*R.uniform(.4,1.27)
                rr=R.randint(2,9)
                p2=(u+cos(ang)*rr-j*r*.19*cos(a),v+R.randint(-2,3),w+sin(ang)*rr-j*r*.19*sin(a))
                branches.append((*m,*p2,.72,.32,wood))
                _leaves(*p2,R.randint(5,8),R.randint(2,5),R.randint(5,8),col,.17)
    for b in branches:_limb(*b)
    for j in range(16):
        r=5.8-j*.31
        _limb(*pos(j/16),*pos((j+1)/16),r,r-.31,wood)
    for j in range(10):
        a=j*2*pi/10
        r=5+R.uniform(-.7,.7)
        _limb(x+r*cos(a),y,z+r*sin(a),x+3*cos(a-.4),y+39,z+3*sin(a-.4),1.25,.7,'stripped_dark_oak_wood')
    _leaves(*pos(1),8,9,7,col)
    # Stone curb and timber railing protecting each root zone.
    last=None
    for i in range(21):
        a=pi*i/10
        u=x+round(24*cos(a));v=z+round(24*sin(a))
        box(u-1,y,v-1,u+1,y+1,v+1,A)
        box(u,y+1,v,u,y+5,v,'stripped_spruce_log')
        if last:
            for k in [2,4]:line(u,y+k,v,last[0],y+k,last[1],DARK)
        last=(u,v)
def _trees():
    x,z=-4760,-10149;y=3633
    _temple(x+180,3648,z-34,'黄龙寺',True)
    clear(x-151,z-125,x+109,z+153)
    # The grove blends into the temple terrace, not into a second copy
    # of the original hillside. Keep the last 5 blocks of this transition.
    f=_field(x,z,160,161)
    pos=[(-81,-13,155,False),(-8,-42,132,True),(60,-6,162,False)]
    for j in range(-126,138):
        for i in range(-148,118):
            d=min(hypot(i-c,j-d) for c,d,*_ in pos)
            h=f[j+161][i+160]
            t=1-_shape(max(0,abs(i+15)-90,abs(j+12)-70)/43)
            if not t:continue
            v=round(h+(y-h)*t)
            b='grass_block'
            if d<24:b=R.choice(['podzol','podzol','rooted_dirt','moss_block'])
            elif d<29:b='mossy_cobblestone'
            elif (j>20 and j<68 and abs(i)<111) or d<37:b=R.choice([PAV,A,WALL,'gravel'])
            floor(x+i,z+j,v,b)
    for u,v,h,is_ginkgo in pos:_elder(x+u,y,z+v,h,is_ginkgo)
    _walk([(x-269,_base(x-269,z+90),z+90),(x-124,3622,z+84),(x-64,3635,z+82),(x+27,3640,z+93),(x+103,3648,z+79),(x+180,3648,z+47)],6)
    _walk([(x-5,3633,z+45),(x-5,3640,z+88)],5)
    _walk([(x+15,3633,z+47),(x+78,3635,z+49),(x+120,3648,z+66),(x+169,3648,z+49)],5)
    for j in (-97,-52,41,80):_lamp(x+j,y,z+30)
    for u,v in [(-105,21),(-71,17),(-46,-14),(84,24),(12,15),(-71,-46)]:
        _flower(x+u,y,z+v)
    grade(x-25,z+87,x+5,z+99,3640,PAV)
    tp('trees','三宝树',x-9,3641,z+94,180,-24,'院前两株柳杉环抱一株银杏，向东可沿石阶到黄龙寺。')
def build():
    global X0,Z0,ground,original,surface,fixed,path,blooms
    R.seed(70513)
    for fn,(x,z,w,h),grid in zip((_valley,_cave,_cliff,_bridge,_trees),_SCENES,_sample(), strict=True):
        X0,Z0=x-w,z-h
        ground=grid[:,:,0].astype('i4')
        original=grid[:,:,1]
        surface=np.full(ground.shape,None,dtype=object)
        fixed=np.zeros(ground.shape,bool)
        path=np.zeros_like(fixed)
        blooms=[]
        fn()
        _shoulders()
        for i,dy,j,b in blooms:
            if not fixed[j-Z0,i-X0]:put(i,_base(i,j)+dy,j,b)
        # Prevent rock fluting and foliage from crossing the tread.
        # Bridge tower, cables and planking are modelled separately.
        if fn!=_bridge:
            for v,u in zip(*np.where(ndi.distance_transform_edt(path)>2.85)):
                h=int(ground[v,u])
                box(u+X0,h+1,v+Z0,u+X0,h+9,v+Z0,'air')
