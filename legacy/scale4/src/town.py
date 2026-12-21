"""Kuling architecture at four blocks per metre. Local positive z faces the viewer.
Plan lengths and positions use OSM where available. Façades and interiors are artistic
reconstructions. All heights here are in quarter-metres above sea level.
"""
from draw import *
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import math
import random as _random
import numpy as np
from scipy import ndimage as ndi

DARK = 'dark_oak_planks'
WALNUT = 'stripped_dark_oak_log'
CEDAR = 'stripped_spruce_log'
CREAM = 'smooth_sandstone'
WHITE = 'smooth_quartz'
GLASS = 'light_blue_stained_glass'
FROST = 'cyan_stained_glass'
METAL = 'polished_blackstone'
DRESSED = 'polished_andesite'
PAVER = 'smooth_stone'
IRON = 'gray_concrete'
SLATE = 'deepslate_tiles'
MAROON = 'red_nether_bricks'
RUST = 'red_terracotta'
COPPER = 'waxed_oxidized_cut_copper'
BRASS = 'waxed_cut_copper'
GLOW = 'ochre_froglight'
LAWN = 'grass_block'
LEAF = 'azalea_leaves:persistent=true'
HEDGE = 'dark_oak_leaves:persistent=true'
RUBY = 'mangrove_planks'
LIME = 'verdant_froglight'
GOLD = 'yellow_terracotta'
AIR = 'air'
_rng = _random.Random(443827)

def _hill(x,z):
    """Vectorized bilinear DEM in the same reference as dem4."""
    xx,zz=np.broadcast_arrays(x,z)
    lo,la=LL(xx,zz)
    return np.rint(4*ndi.map_coordinates(dem, [(29.68-la)*3600,(lo-115.8)*3600],order=1)).astype(np.int32)

def _height(x,z):
    return int(dem4(int(round(x)),int(round(z))))

def _font(n):
    for f in ('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc','C:/Windows/Fonts/msyhbd.ttc','/System/Library/Fonts/PingFang.ttc'):
        if Path(f).exists():return ImageFont.truetype(f,n,index=2 if 'Noto' in f else 0)

class _Frame:
    """Rasterize each tilted rectangular voxel by inverse sampling on XZ.
    Caching the footprint avoids cracks between roofs, floorboards, and walls.
    """
    def __init__(self,x,h,z,a=0.):
        self.x=round(x); self.z=round(z); self.h=round(h)
        self.co=math.cos(a); self.si=math.sin(a); self.a=a
        self.cache={}

    def at(self,u,v):
        return self.x+round(self.co*u-self.si*v),self.z+round(self.si*u+self.co*v)

    def cells(self,u,v):
        memo=self.cache.get((u,v))
        if memo is not None:return memo
        c,s=self.co,self.si
        p=math.floor(c*u-s*v); q=math.floor(s*u+c*v)
        val=tuple((x+self.x,z+self.z) for x,z in ((p,q),(p+1,q),(p,q+1),(p+1,q+1)) if round(x*c+z*s)==u and round(-x*s+z*c)==v)
        self.cache[u,v]=val
        return val

    def p(self,u,y,v,b):
        for x,z in self.cells(u,v):
            put(x,self.h+y,z,b)

    def b(self,u,y,v,U,Y,V,b):
        if u>U:u,U=U,u
        if v>V:v,V=V,v
        if y>Y:y,Y=Y,y
        h,H=self.h+y,self.h+Y
        if self.a==0:
            box(self.x+u,h,self.z+v,self.x+U,H,self.z+V,b);return
        for j in range(v,V+1):
            for i in range(u,U+1):
                for x,z in self.cells(i,j):
                    if h==H:put(x,h,z,b)
                    else:box(x,h,z,x,H,z,b)

    def f(self,u,v,y,b):
        for x,z in self.cells(u,v):floor(x,z,self.h+y,b)

    def land(self,u,v,U,V,y=0,b=LAWN):
        for j in range(v,V+1):
            for i in range(u,U+1):
                self.f(i,j,y,b)

    def shaft(self,u,y,v,r,H,b,flute=False):
        for j in range(-r,r+1):
            for i in range(-r,r+1):
                if i*i+j*j>r*r+r//2:continue
                k=b if not flute or (i*j)%3 else 'quartz_pillar'
                self.b(u+i,y,v+j,u+i,H,v+j,k)

    def lap(self,u,y,v,U,Y,V,b):
        n=max(abs(U-u),abs(V-v),abs(Y-y),1)
        for k in range(n+1):
            self.p(u+round(k*(U-u)/n),y+round(k*(Y-y)/n),v+round(k*(V-v)/n),b)

    def text(self,u,y,v,s,n,b):
        """Raised lettering. Signs face the local positive z direction."""
        f=_font(n)
        if f is None:return
        x0,z0,x1,z1=f.getbbox(s)
        im=Image.new('L',(x1-x0,z1-z0))
        ImageDraw.Draw(im).text((-x0,-z0),s,font=f,fill=255)
        for j,i in zip(*np.where(np.asarray(im)>98)):
            x,z=self.at(u+int(i)-im.width//2,v)
            put(x,self.h+y+im.height-1-int(j),z,b)

    def rail(self,u,U,v,y,mat=WHITE,mode='rail'):
        self.b(u,y,v,U,y,v,mat)
        self.b(u,y+4,v,U,y+4,v,mat)
        for a in range(u,U+1,3):
            self.b(a,y+1,v,a,y+3,v,mat)
            if (a-u)%12==0:
                self.b(a,y,v-1,a+1,y+4,v,mat)
                self.b(a,y+5,v-1,a+1,y+5,v,'smooth_quartz_slab' if mat==WHITE else 'dark_oak_slab')

    def light(self,u,y,v,b=METAL):
        self.b(u-1,y,v-1,u+1,y,v+1,b)
        self.b(u-1,y+1,v-1,u+1,y+3,v+1,GLOW)
        self.b(u-1,y+4,v-1,u+1,y+4,v+1,b)
        self.p(u,y+5,v,BRASS)

    def bed(self,u,v,U,V,y=0,k=0):
        self.b(u,y+1,v,U,y+1,V,'bricks')
        self.b(u,y+2,v,U,y+2,V,CREAM)
        self.b(u+1,y+2,v+1,U-1,y+2,V-1,'rooted_dirt')
        colors=('red_wool','pink_wool','white_wool','yellow_wool','magenta_wool')
        for a in range(u+1,U):
            for j in range(v+1,V):
                self.p(a,y+3,j,LEAF if (a+j)%4 else HEDGE)
                if _rng.random()<.34:self.p(a,y+4,j,colors[(k+int(_rng.random()<.27))%len(colors)])

    def bench(self,u,v,y=0):
        for t in (-5,5):self.b(u+t,y+1,v-1,u+t,y+2,v+1,METAL)
        self.b(u-6,y+2,v-1,u+6,y+2,v+1,CEDAR)
        self.b(u-6,y+3,v-1,u+6,y+4,v-1,'spruce_planks')
        for t in (-6,6):self.b(u+t,y+2,v-1,u+t,y+3,v+1,METAL)

    def door(self,u,y,v,r=4,b=DARK):
        # Double, open doors with brass hardware and a glazed transom.
        self.b(u-r,y+1,v-1,u+r,y+10,v,AIR)
        for d in (-1,1):
            a=u+d*(r+1)
            self.b(a,y+1,v-1,a,y+12,v+1,b)
            self.b(u+d*r,y+1,v-4,u+d*r,y+10,v,b)
            self.b(u+d*r,y+4,v-3,u+d*r,y+8,v-1,FROST)
            self.b(u+d*(r-1),y+4,v-4,u+d*(r-1),y+5,v-4,BRASS)
        self.b(u-r,y+11,v-1,u+r,y+12,v,FROST)
        self.b(u-r-1,y+13,v,u+r+1,y+13,v+1,b)
        self.b(u-r,y+10,v,u+r,y+10,v+1,b)
        for i in (-2,2):self.b(u+i,y+11,v,u+i,y+12,v,b)

    def win(self,u,y,v,r,h,b=WHITE,g=GLASS,cross=True,box=False):
        self.b(u-r-1,y,v-1,u+r+1,y+h+1,v,b)
        self.b(u-r,y+1,v-1,u+r,y+h,v,g)
        self.b(u-r-1,y,v+1,u+r+1,y,v+1,b)
        if cross:
            self.b(u,y+1,v,u,y+h,v,b)
            self.b(u-r,y+h-1,v,u+r,y+h-1,v,b)
        if box:
            self.b(u-r,y,v+2,u+r,y,v+3,BRASS)
            for x in range(u-r,u+r+1):
                self.p(x,y+1,v+2,LEAF)
                self.p(x,y+1,v+3,LEAF if abs(x)%3==0 else 'red_wool')

    def arch(self,u,y,v,r,h,b=WHITE):
        for i in range(-r,r+1):
            rise=round(.63*math.sqrt(max(0,r*r-i*i)))
            self.b(u+i,y+h+rise,v-1,u+i,y+h+rise+2,v+1,b)

    def plinth(self,u,v,U,V,y=0,b=DRESSED):
        self.land(u,v,U,V,y,b)
        self.b(u,y,v,U,y,V,b)

def _terrace(frame,u,v,U,V,h=0,r=22,mat=LAWN):
    """Taper the perimeter of a garden back into the sampled hillside."""
    a=frame
    xx,zz=np.meshgrid(np.arange(u-r,U+r+1),np.arange(v-r,V+r+1))
    X=np.rint(xx*a.co-zz*a.si).astype(int)+a.x
    Z=np.rint(xx*a.si+zz*a.co).astype(int)+a.z
    orig=_hill(X,Z)
    clear(int(X.min())-11,int(Z.min())-11,int(X.max())+11,int(Z.max())+11)
    ts=np.maximum(np.maximum(u-xx,xx-U),np.maximum(v-zz,zz-V))
    w=np.clip((ts-1)/max(r-1,1),0,1)
    w=w*w*(3-2*w)
    H=np.rint(w*(orig-a.h-h)+h).astype(int)
    for j in range(v-r,V+r+1):
        for i in range(u-r,U+r+1):
            a.f(i,j,int(H[j-v+r,i-u+r]),mat)

def _plant(a,u,v,h,kind=0,base=0):
    """A forked tree with independently rounded sprays of foliage."""
    dx,dz=a.at(u,v)
    rng=_random.Random(dx*833+dz*10657)
    log=('dark_oak_log','cherry_log','oak_log','birch_log')[kind]
    shades=(('oak','azalea','dark_oak'),('cherry','cherry','cherry'),('azalea','oak','flowering_azalea'),('birch','birch','oak'))[kind]
    y=a.h+base
    def stem(x,z,yy,X,Z,YY,r):
        for i,j in ((0,0),(1,0),(0,1),(1,1),(-1,0),(0,-1)):
            if r==1 and (i or j):continue
            if r==2 and (i<0 or j<0):continue
            line(x+i,yy,z+j,X+i,YY,Z+j,log)
    stem(dx,dz,y+1,dx,dz,y+round(h*.75),3)
    radius=round(.29*h)
    for k in range(9):
        theta=k*2.396+dx
        l=(.32 if k<7 else .12)*radius*2.5
        x=dx+round(l*math.cos(theta));z=dz+round(l*math.sin(theta))
        Y=y+round(h*(.69+.025*k+rng.uniform(-.035,.035)))
        stem(dx,dz,Y-h//3,x,z,Y-2,2)
        for sub in range(3):
            size=max(3,round(radius*rng.uniform(.35,.62)))
            u=x+rng.randint(-size//2,size//2);v=z+rng.randint(-size//2,size//2)
            H=Y+rng.randint(-size//2,size//2)
            stem(x,z,Y-2,u,v,H,1)
            leaf=shades[rng.randrange(3)]+'_leaves:persistent=true'
            for i in range(-size,size+1):
                for j in range(-size,size+1):
                    n=size*size-i*i-j*j
                    if n<1:continue
                    t=max(1,round(.68*math.sqrt(n))+rng.randint(-1,1))
                    box(u+i,H-t,v+j,u+i,H+t,v+j,leaf)
                    if rng.random()<.047:put(u+i,H+t+1,v+j,leaf)

def _roof(a,u,v,U,V,y,material='bricks',pitch=.54,hip=.0,rake=3,trim=WHITE,gable=None):
    """A sloping roof with fascia boards, ridge, soffits and optional hip ends."""
    if V-v>U-u and hip:hip=0
    for j in range(v-rake,V+rake+1):
        t=min(j-v+rake,V+rake-j)
        H=y+round(t*pitch)
        span=round(t*hip)
        x1=u-rake+span;x2=U+rake-span
        a.b(x1,H-1,j,x2,H,j,material)
        if hip:
            for i in range(0,span):
                h=y+round(i*pitch/hip)
                a.b(u-rake+i,h-1,j,u-rake+i,h,j,material)
                a.b(U+rake-i,h-1,j,U+rake-i,h,j,material)
        for x in (u-rake,U+rake):
            if not hip:
                a.b(x,H-2,j,x,H-1,j,trim)
                if gable and v<=j<=V and H>y:a.b(u if x<u else U,y,j,u if x<u else U,H-1,j,gable)
        if t==0:a.b(x1,H-2,j,x2,H-2,j,trim)
        if j==(v+V)//2:a.b(x1,H+1,j,x2,H+1,j,material)

def _shop(a,w,d,style,levels=2,label='',rich=True):
    """A masonry town house with an open shop on the lower floor."""
    wall,trim,timber,cap,awning=[
        ('calcite',WHITE,DARK,'bricks','red_wool'),
        ('yellow_terracotta',CREAM,IRON,SLATE,'cyan_wool'),
        ('bricks',WHITE,DARK,'red_terracotta','green_wool'),
        ('light_gray_terracotta',WHITE,'warped_planks',COPPER,'cyan_wool'),
        (CREAM,WHITE,'spruce_planks',MAROON,'brown_wool'),
        ('white_terracotta',CREAM,'polished_blackstone','bricks','green_wool'),
        ('white_concrete',WHITE,DARK,'dark_prismarine','red_wool'),
        ('stone_bricks',CREAM,'mangrove_planks','bricks','orange_wool')][style%8]
    _terrace(a,-w-1,-d-2,w+1,2,0,10,DRESSED)
    # Low stone foundation and one step from the paving.
    a.plinth(-w-1,-d-1,w+1,2,1,'stone_bricks')
    a.b(-w,2,-d,w,2,1,'spruce_planks')
    a.b(-w,1,2,w,1,3,DRESSED)
    a.b(-w,2,1,w,2,2,DRESSED)
    front=2
    nwin=max(3,round((2*w-7)/11))
    xs=np.rint(np.linspace(-w+7,w-7,nwin)).astype(int).tolist()
    height=21+(levels-1)*15
    for x in [-w,w]:
        a.b(x,3,-d,x,height,0,wall)
        for zz in [-d,-1]:
            a.b(x-1,3,zz-1,x+1,height,zz+1,trim)
    a.b(-w,3,-d,w,height,-d,wall)
    a.b(-w,3,-1,w,height,0,wall)
    for fy in range(21,height+1,15):
        a.b(-w,fy,-d,w,fy,0,'spruce_planks')
        a.b(-w-1,fy,-1,w+1,fy+1,1,trim)
        a.b(-w-1,fy,-d-1,w+1,fy,-d,trim)
        for x in [-w,w]:a.b(x,fy,-d,x,fy,0,trim)
        for x in xs:
            a.win(x,fy-11,-d,3,7,timber,FROST,True)
            if fy>21:
                a.win(x,fy-11,0,3,7,timber if style%2 else trim,GLASS,True,rich and (style+x//9)%3==0)
                a.b(x-4,fy-2,1,x+4,fy-2,1,trim)
                if rich and style%3==0:
                    for q in [-5,5]:a.b(x+q,fy-10,1,x+q,fy-4,1,timber)
        for x in [-w,w]:
            for j in range(-d+6,-5,12):
                a.b(x,fy-11,j-3,x,fy-3,j+3,timber)
                a.b(x,fy-10,j-2,x,fy-4,j+2,FROST)
                a.b(x,fy-10,j,x,fy-4,j,timber)
        a.b(-3,fy-1,-d//2-1,3,fy-1,-d//2+1,GLOW)
    for x in (-w+2,w-2):
        a.b(x-1,3,0,x+1,20,1,trim)
        a.b(x-2,3,0,x+2,5,2,'polished_andesite')
    # Window display and open shop entry.
    for side in (-1,1):
        a.b(side*7,4,-1,side*(w-4),14,0,timber)
        a.b(side*8,6,-1,side*(w-5),13,0,'light_gray_stained_glass')
        a.b(side*7,12,0,side*(w-4),12,0,timber)
        for dx in range(12,w-4,6):a.b(side*dx,6,0,side*dx,14,0,timber)
        a.b(side*7,5,1,side*(w-4),5,1,trim)
    a.door(0,2,0,4,timber)
    if label:
        a.b(-w+4,14,1,w-4,21,2,timber)
        n=min(10,max(8,(2*w-10)//len(label)))
        a.b(-w+4,13,1,w-4,14+n,2,timber)
        a.text(0,14,3,label,n,'yellow_concrete' if style%2 else 'white_concrete')
    if style%4!=1:
        for i in range(-w+4,w-3):
            if label and abs(i)<6:continue
            cloth=awning if ((i+w)//3)%2 else 'white_wool'
            top=14 if label else 16
            for j in range(6):a.p(i,top-j//2,2+j,cloth)
            a.p(i,top-3,7,cloth)
            if not i%3:a.p(i,top-4,7,cloth)
    else:
        a.b(-w+3,15,1,w-3,15,6,timber)
        for x in xs:
            a.b(x-1,14,3,x+1,14,5,GLOW)
    for i in [-w+2,w-2]:
        a.b(i,15,1,i,15,6,METAL)
        a.light(i,10,5,RUBY)
    if rich:
        # Market counters under the windows and products visible through the glass.
        for side in [-1,1]:
            a.b(side*8,3,-8,side*(w-5),5,-5,timber)
            a.b(side*8,6,-8,side*(w-5),6,-5,trim)
            for i in range(9,w-5,3):
                a.b(side*i,7,-7,side*(i+1),8+(i//3)%2,-6,
                    ('bookshelf','pumpkin','honeycomb_block','red_wool','blue_wool')[(i+style)%5])
            for j in range(-d+4,-12,9):
                a.b(side*(w-2),3,j-2,side*(w-1),12,j+2,'bookshelf')
                for k in (6,9):a.b(side*(w-3),k,j-3,side*(w-1),k,j+3,timber)
            a.b(side*7,3,-d+4,side*(w-5),6,-d+9,timber)
            a.b(side*7,7,-d+4,side*(w-5),7,-d+9,trim)
        # stair to upper gallery with 5 block clear width
        for i in range(19):
            a.b(-w+5,3+i,-10-i,-w+10,3+i,-10-i,DARK)
            if 7<i<18:a.b(-w+5,21,-10-i,-w+10,21,-10-i,AIR)
        for j in (-d+9,-9):
            for u in (-w+8,w-8):
                a.b(u,17,j,u,20,j,timber)
                a.light(u,13,j,timber)
        if levels>1 and style%3==2:
            a.b(-w+3,21,2,w-3,21,7,trim)
            a.rail(-w+3,w-3,7,22,timber)
    # Eaves, ridge caps, paired masonry chimney and occasional dormers.
    _roof(a,-w,-d,w,0,height+2,cap,.54,.73 if style%4==2 and w*2>d else 0,3,trim,wall)
    if rich:
        cy=height+round(d*.27)+5
        a.b(-w+4,height+2,-d//2-6,-w+7,cy,-d//2-3,'bricks')
        a.b(-w+3,cy,-d//2-7,-w+8,cy+1,-d//2-2,CREAM)
        a.b(-w+4,cy+2,-d//2-6,-w+7,cy+2,-d//2-3,SLATE)
        if style%2==0 or style==3:
            for u in [-w//2,w//2]:
                a.b(u-5,height+4,-8,u+5,height+11,-4,wall)
                a.win(u,height+4,-4,2,5,trim,FROST,False)
                for i in range(-6,7):
                    h=height+16-round(abs(i)*.7)
                    a.b(u+i,h-1,-d//2,u+i,h,-2,cap)
                    if h>=height+12:a.b(u+i,height+11,-4,u+i,h-1,-4,trim)
    if style%4==1:
        # stepped front gable
        for i in range(-w//2,w//2+1):
            h=height+12-round(abs(i)*.57)
            a.b(i,height+1,-2,i,h,0,wall)
            a.b(i,h,0,i,h+1,1,trim)
        a.win(0,height+2,0,2,4,trim,FROST,False)

def _traverse(points):
    p=np.asarray(points,float)
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]
    s=np.arange(round(d[-1])+1)
    x,z=map(lambda c:ndi.gaussian_filter1d(np.interp(s,d,c),10),p.T)
    yy=_hill(x,z)
    h=np.rint(ndi.gaussian_filter1d(yy.astype(float),53)).astype(int)
    for k in range(0,len(s),2):h[k:k+2]=h[k]
    return x,z,h

def _streetlamp(a,x,z,h,sign=1):
    y=h
    a.b(x-1,y+1,z-1,x+1,y+4,z+1,METAL)
    a.b(x,y+5,z,x+1,y+23,z+1,METAL)
    for dy in (5,15,21):a.p(x,y+dy,z,BRASS)
    a.b(x,y+22,z-3,x,y+22,z+3,METAL)
    for d in (-3,3):
        a.light(x,y+18,z+d)
    a.b(x,y+15,z,x,y+15,z+5*sign,METAL)
    a.b(x-1,y+7,z+2*sign,x+1,y+14,z+4*sign,'red_wool')
    a.b(x-1,y+7,z+2*sign,x+1,y+7,z+4*sign,'yellow_wool')
    a.b(x-1,y+14,z+2*sign,x+1,y+14,z+4*sign,'yellow_wool')
    a.b(x,y+5,z+3*sign,x,y+6,z+3*sign,RUBY)

def _bus(a):
    # Small green mountain shuttle, its tyres touch the graded lay-by
    b=a.b
    l='green_concrete'
    b(-18,2,-4,18,3,4,METAL)
    b(-21,3,-4,21,12,4,l)
    b(-21,6,-4,21,11,4,'gray_stained_glass')
    for v in [-4,4]:
        b(-20,5,v,20,5,v,'white_concrete')
        for u in range(-21,22,6):b(u,6,v,u,11,v,METAL)
        for u in [-14,14]:
            for i in range(-2,3):
                h=round(math.sqrt(5-i*i))
                b(u+i,3-h,v,u+i,3+h,v+v//4,'black_concrete')
            b(u-1,2,v+v//4,u+1,4,v+v//4,DRESSED)
        b(9,3,v,9,11,v,METAL)
        b(15,3,v,15,11,v,METAL)
        b(10,4,v,14,10,v,FROST)
        b(12,4,v,12,10,v,METAL)
        a.p(21,4,v,GLOW);a.p(-21,5,v,'redstone_block')
        b(-20,12,v,20,12,v,WHITE)
    b(-20,13,-3,20,13,3,WHITE)
    b(-14,14,-2,-3,14,2,DRESSED)
    b(21,3,-2,21,4,2,IRON)

def _town():
    road=next(p for t,p in ways if t.get('name')=='牯岭街')
    X,Z,H=_traverse(road[::-1])
    def route(k,side=1,d=0,L=36):
        i,j=max(0,k-L),min(k+L,len(X)-1)
        a=math.atan2(Z[j]-Z[i],X[j]-X[i])+(math.pi if side<0 else 0)
        return _Frame(X[k]+d*math.sin(a),int(H[k]),Z[k]-d*math.cos(a),a)
    # Sample the road normal from the nearest OSM chainage along the street.
    x0,z0=-1060,-19394
    R=np.full((1240,3250),-1,'i')
    Xb=np.rint(X-x0).astype(int);Zb=np.rint(Z-z0).astype(int)
    R[Zb,Xb]=np.arange(len(X))
    dist,idx=ndi.distance_transform_edt(R<0,return_indices=True)
    ix=R[tuple(idx)]
    cross=[810,1420,1828,2271,2575,2870,3342,3440]
    for z,x in zip(*np.where(dist<=42)):
        k=int(ix[z,x]);v=round(dist[z,x]);h=int(H[k])
        if v<=16:
            b=IRON
            if v<=1 and k%30<17:b='yellow_concrete'
            elif v==15:b='white_concrete'
            if any(abs(k-j)<11 for j in cross):b='white_concrete' if v%5<3 else IRON
        else:
            h+=1
            if v==17:b=DRESSED
            elif v==24:b='cut_sandstone'
            elif v>37:b='stone_bricks'
            else:b='stone_bricks' if v%7==0 or k%13==0 else PAVER
        floor(int(x)+x0,int(z)+z0,h,b)
    # Follow the principal shopping blocks around the bend; reject overlapping façades.
    taken=np.zeros_like(R,dtype='?')
    def footprint(a,w,d):
        ux,vz=np.meshgrid(np.arange(-w-4,w+5),np.arange(-d-5,3))
        xx=np.rint(a.x+ux*a.co-vz*a.si-x0).astype(int)
        zz=np.rint(a.z+ux*a.si+vz*a.co-z0).astype(int)
        if xx.min()<0 or zz.min()<0 or xx.max()>=R.shape[1] or zz.max()>=R.shape[0]:return
        if taken[zz,xx].any() or np.min(dist[zz,xx])<30:return
        taken[zz,xx]=True
        return True
    shops=[]
    def add(k,s,w,d,i,levels,label='',detail=True,off=39):
        a=route(k,s,off)
        if footprint(a,w,d):
            a.h+=1
            shops.append((k,s,a,w,d,i,levels,label,detail))
            return True
        return False
    for spec in [
      (2405,1,30,42,2,3,'云雾茶庄'),(2487,1,40,46,3,2,'牯岭旅舍'),
      (2584,1,35,39,0,3,'山城饭店'),(2668,1,24,36,4,2,'庐山'),
      (2428,-1,32,44,6,2,'庐山邮局'),(2511,-1,39,40,1,3,'牯岭'),
      (2618,-1,37,43,5,2,'庐山宾馆'),(2818,-1,26,40,6,2,'茶室'),
      (2940,-1,35,40,3,3,'九江银行'),(3142,-1,29,41,0,2,'新华书店'),
      (3291,-1,28,48,6,2,'花店'),(1636,1,32,38,5,2,'庐山茶社'),
      (1790,1,38,40,2,2,'山珍特产'),(1790,-1,27,44,0,2,'客栈'),
      (1017,1,30,50,3,3,'云庐'),(1160,1,33,42,1,2,'山乡菜馆'),
      (1209,-1,32,49,0,2,'茶馆'),(2117,1,28,38,4,2,'茶庄')]:
        add(*spec)
    for s in [1,-1]:
        k=833
        while k<3490:
            if 1320<k<1540 or 1850<k<2000 or (2780<k<2880 and s==1) or (k>3380 and s==-1):
                k+=30;continue
            w=_rng.randint(20,32);d=_rng.randint(34,45)
            typ=_rng.randrange(8);l=2 if _rng.random()<.78 else 3
            if add(k,s,w,d,typ,l,'',k>2170):k+=2*w+6
            else:k+=13
    del taken
    for k,s,a,w,d,i,levels,label,rich in shops:
        _shop(a,w,d,i,levels,label,rich)
        a.cache.clear()
    for k in range(735,3590,89):
        for s in [-1,1]:
            a=route(k,s,21)
            _streetlamp(a,0,0,1)
            if k>1080:
                a.bed(11,-4,26,0,1,k%3)
                if k%3==0:a.bench(-13,-1,1)
    # Mature street trees at intervals. Avoid the camera and shop doorways.
    for k,s in [(2286,-1),(2380,1),(2537,-1),(2793,1),(2880,-1),(3005,1),(3215,-1),(3350,1),(1817,1),(1201,-1),(1020,-1)]:
        a=route(k,s,24)
        a.land(-3,-3,3,3,1,'rooted_dirt')
        _plant(a,0,0,29,2 if s>0 else 1,1)
    _bus(route(3121,1,10))
    # View down the curved central street, slightly to the south of its centreline.
    a=route(2385,-1,8)
    xx,zz=a.x,a.z
    grade(xx-3,zz-3,xx+3,zz+3,a.h,IRON)
    tp('town','牯岭街',xx,a.h+1,zz,-98,-6,'沿着山脊逛老街，路旁有茶馆、书店和红顶旅舍。')

def _masonry(a,x1,x2,v,y,Y,stone=0):
    """Random lengths shared across each course of stone."""
    colors=(['andesite','stone','polished_andesite','stone_bricks','cobblestone','tuff'] if not stone else
            ['stone_bricks','andesite','polished_andesite','light_gray_terracotta','stone','tuff_bricks'])
    for h in range(y,Y+1,2):
        x=x1
        while x<=x2:
            n=_rng.randrange(3,8)
            a.b(x,h,v-1,min(x+n,x2),min(h+1,Y),v,_rng.choice(colors))
            x+=n+1

def _table(a,x,y,z):
    b=a.b
    b(x-4,y+3,z-2,x+4,y+3,z+2,CEDAR)
    for i in (-3,3):
        for j in (-1,1):
            b(x+i,y+1,z+j,x+i,y+2,z+j,WALNUT)
    for j in [-5,5]:
        b(x-3,y+1,z+j-1,x+3,y+2,z+j+1,'spruce_planks')
        b(x-3,y+3,z+j+j//5,x+3,y+4,z+j+j//5,'brown_wool')
    b(x-1,y+4,z,x+1,y+4,z,CREAM)
    a.p(x,y+5,z,'lantern')

def _salon(a,x,y,z):
    b=a.b
    b(x-11,y+1,z-10,x+11,y+1,z+10,'red_carpet')
    b(x-9,y+1,z-8,x+9,y+1,z+8,'brown_carpet')
    for side in (-1,1):
        b(x+side*6,y+1,z-6,x+side*9,y+2,z+6,WALNUT)
        b(x+side*6,y+3,z-6,x+side*9,y+3,z+6,'red_wool')
        b(x+side*9,y+3,z-6,x+side*10,y+6,z+6,MAROON)
        for j in (-6,6):
            b(x+side*6,y+2,z+j,x+side*9,y+5,z+j,WALNUT)
    b(x-2,y+1,z-4,x+2,y+2,z+4,DARK)
    b(x-2,y+3,z-4,x+2,y+3,z+4,CREAM)
    a.p(x,y+4,z,'lantern')

def _luster(a,x,y,z):
    a.b(x,y-4,z,x+1,y,z+1,BRASS)
    for i,j in ((0,1),(1,0)):
        a.b(x-i*4,y-4,z-j*4,x+i*4,y-4,z+j*4,BRASS)
        for side in (-1,1):a.b(x+i*4*side,y-3,z+j*4*side,x+i*4*side,y-2,z+j*4*side,GLOW)
    a.b(x-1,y-5,z-1,x+1,y-5,z+1,'pearlescent_froglight')

def _meilu():
    a=_Frame(1579,4260,-16509,1.090)
    b=a.b
    _terrace(a,-96,-65,110,143,0,31)
    # Garden paths flowing around the lawn.
    for j in range(36,177):
        x=round(-23*math.sin((min(180,j)-52)/44))-1
        for i in range(x-7,x+8):
            a.f(i,j,0 if j<143 else -round((j-143)*.21),('gravel' if abs(i-x)<6 else 'polished_andesite'))
    for i in range(-71,93):
        v=round(125-.006*i*i)
        for j in range(v-4,v+5):a.f(i,j,0,'gravel' if abs(j-v)<4 else DRESSED)
    for d in (-1,1):
        for j in range(-40,118):
            i=d*(59+round(13*math.sin((j-20)*.03)))+(17 if d>0 else -3)
            for u in range(i-4,i+5):a.f(u,j,0,'gravel')
    # Modulated planting beds around a stone with the name carved in red.
    for i in range(23,76):
        for j in range(59,90):
            t=((i-49)/26)**2+((j-74)/14)**2
            if t<1:
                a.p(i,1,j,'moss_block' if t<.83 else 'cobblestone')
                if t<.8 and _rng.random()<.43:a.p(i,2,j,_rng.choice(['red_tulip','poppy','allium','white_tulip']))
    for j in range(-7,8):
        for i in range(-19,20):
            f=(i/20)**2+(j/8)**2
            if f>1:continue
            top=round(16-2.5*f+math.sin(i/5)-1.5*math.cos(i*.44))
            stone=_rng.choice(['stone','stone','andesite','polished_andesite'])
            b(i+48,1,j+72,i+48,top,j+72,stone)
    b(35,3,78,61,14,79,'smooth_stone')
    a.text(48,3,80,'美庐',12,'red_concrete')
    for u,v,h,k in [(-83,-35,48,0),(-74,14,40,3),(-82,78,37,1),(-61,102,35,2),(-46,136,45,3),(14,133,42,2),(80,129,40,0),(87,53,38,1),(99,-36,44,0),(-25,-54,46,0),(44,-54,40,3)]:
        _plant(a,u,v,h,k)
    for u,v in [(-69,43),(-65,49),(-64,53),(-75,-14),(61,32),(65,32),(95,-12),(97,-15),(-64,119),(69,111)]:
        for i in range(-5,6):
            for j in range(-5,6):
                if i*i+j*j<29:b(i+u,1,j+v,i+u,round(5-(i*i+j*j)/9),j+v,'flowering_azalea_leaves:persistent=true')
    a.bench(-47,108);a.bench(46,104)
    # Recessed wing at the north side.
    a.plinth(34,-44,77,-4,0,DRESSED)
    b(35,1,-43,76,6,-5,'stone_bricks')
    for x in [36,74]:
        b(x,7,-43,x+1,30,-6,'andesite')
        for z in (-36,-24,-12):
            b(x,10,z-3,x+1,20,z+3,WHITE)
            b(x,11,z-2,x+1,19,z+2,GLASS)
            b(x,11,z,x+1,19,z,WALNUT)
    for j in [-42,-6]:
        _masonry(a,36,75,j,7,29)
        for u in (45,65):a.win(u,9,j,3,10,WHITE,GLASS)
    a.door(55,6,-6,4,WHITE)
    for i in range(6):b(49,1,-5+i,61,6-i,-5+i,DRESSED)
    _roof(a,35,-43,76,-6,29,COPPER,.51,.76,3,WHITE)
    # The main villa. Deep loggias across both levels.
    a.plinth(-44,-28,44,35,0,DRESSED)
    for v in range(-27,35):
        x=44 if v<21 else 42
        for u in range(-x,x+1):
            a.f(u,v,5,'stone_bricks')
    b(-43,6,-27,43,6,34,'spruce_planks')
    for u in [-43,42]:
        b(u,7,-27,u+1,39,21,'stone_bricks')
        for h in [6,22]:
            for j in [-18,-5,8]:
                b(u,h+3,j-4,u+1,h+13,j+4,WHITE)
                b(u,h+4,j-3,u+1,h+12,j+3,FROST)
                b(u,h+4,j,u+1,h+12,j,WALNUT)
                b(u,h+10,j-3,u+1,h+10,j+3,WALNUT)
    for j in [20,-26]:
        _masonry(a,-43,43,j,7,39)
        for h in (6,22):
            for i in (-35,-21,-11,11,21,35):
                a.win(i,h+2,j,3,10,WHITE,FROST,True,h==6 and j>0 and abs(i)==21)
            a.door(0,h,j,4,WALNUT)
    for i in (-43,-28,28,43):
        b(i-1,7,19,i+1,38,21,DRESSED)
        for h in range(8,39,5):b(i-1,h,19,i+1,h+1,21,'diorite')
    for h in (6,22):
        b(-44,h+16,-28,44,h+16,34,'spruce_planks')
        b(-44,h+15,20,44,h+16,34,WHITE)
        for i in range(-42,43,14):
            a.shaft(i,h+1,32,1,h+14,WHITE)
            b(i-2,h+1,30,i+2,h+3,34,WHITE)
            b(i-2,h+13,30,i+2,h+15,34,WHITE)
            for d in [-1,1]:
                a.lap(i,h+10,31,i+d*4,h+14,31,WHITE)
                a.lap(i,h+10,32,i+d*4,h+14,32,WHITE)
        for i in (-35,-21,-7,7,21,35):
            if abs(i)!=7 or h>6:a.rail(i-6,i+6,32,h+1,WHITE)
            b(i,h+11,28,i+1,h+14,29,WALNUT)
            b(i-1,h+9,27,i+1,h+11,29,GLOW)
        # Timber room dividers and oak doors opening onto a long central hall.
        for x in [-9,9]:
            b(x,h+1,-26,x,h+15,18,'white_terracotta')
            b(x,h+1,-7,x,h+11,0,AIR)
            b(x,h+1,-21,x,h+11,-14,AIR)
            b(x,h+1,7,x,h+11,14,AIR)
        for i in [-32,-25,-18]:
            b(i-3,h+1,-24,i+3,h+11,-23,'bookshelf')
            b(i-3,h+12,-24,i+3,h+12,-22,DARK)
            b(i-3,h+1,-22,i+3,h+1,-22,DARK)
        _salon(a,-26,h,2)
        _table(a,25,h,5)
        for i in (-27,26,0):_luster(a,i,h+15,0)
    # Stair flight and bannister, 7 clear blocks across.
    for j in range(16):
        b(26,7+j,-21+j,32,7+j,-21+j,'spruce_planks')
        if j>=6:b(26,22,-21+j,32,22,-21+j,AIR)
        for x in (25,33):
            b(x,7+j,-21+j,x,11+j,-21+j,WALNUT)
    b(26,22,-6,32,22,-6,'spruce_planks')
    for i in (-43,43):
        for j in range(23,32,2):
            b(i,7,j,i,10,j,WHITE)
            b(i,23,j,i,26,j,WHITE)
        for h in (11,27):b(i,h,21,i,h,32,WHITE)
    for step in range(6):
        h=6-step
        b(-13,1,35+2*step,13,h,36+2*step,'polished_andesite')
        for x in [-14,14]:b(x-1,1,35+2*step,x+1,h+3,36+2*step,WHITE)
    for x in [-14,14]:
        a.light(x,10,35)
        a.light(x,5,46)
    a.bed(-43,37,-20,42,0,0);a.bed(20,37,43,42,0,1)
    # Seamed green roof with a projecting central gable.
    _roof(a,-44,-28,44,34,40,COPPER,.48,.68,4,WHITE)
    for u in range(-15,16):
        high=53-round(abs(u)*.76)
        b(u,39,35,u,high,36,WHITE)
        b(u,high,19,u,high+1,38,'dark_prismarine')
        b(u,high-2,38,u,high-1,38,WHITE)
    for i in [-4,0,4]:b(i-1,42,36,i+1,47-abs(i)//2,37,FROST)
    for x in (-25,25):
        b(x-2,41,-3,x+2,61,2,'bricks')
        b(x-3,60,-4,x+3,61,3,CREAM)
        b(x-2,62,-3,x+2,63,2,'bricks')
    for i in (-30,37):a.bench(i,52)
    x,z=a.at(-17,113)
    grade(x-3,z-3,x+3,z+3,a.h,'gravel')
    tp('meilu','美庐别墅',x,a.h+1,z,-107,-10,'走过花园，沿白栏台阶进入二层石砌别墅。')

def _hall():
    """Former auditorium. The long wall follows the measured footprint."""
    a=_Frame(-1086,3990,-14111,-.737)
    b=a.b
    _terrace(a,-116,-85,116,142,0,39)
    a.land(-96,-67,96,85,0,'stone_bricks')
    a.land(-68,85,68,130,0,PAVER)
    for j in (89,112,126):
        b(-68,0,j,68,0,j+1,DRESSED)
    for u in (-66,-40,-34,34,40,66):
        b(u,0,85,u+1,0,130,DRESSED)
    a.land(-9,130,9,153,0,'gravel')
    for side in (-1,1):
        for u,v,h,k in [(103,10,44,2),(98,106,51,0),(108,66,39,3),(72,128,32,1),(86,-73,44,0),(23,-69,33,2)]:
            _plant(a,u*side,v,h,k)
        x=side*57
        for j in [67,102]:
            a.bed(x-11,j-4,x+11,j+4,0,0)
        for j in (74,110):a.bench(x,j)
        for j in [84,117]:
            x=side*40
            b(x-2,1,j-2,x+2,3,j+2,'stone_bricks')
            b(x-1,4,j-1,x+1,17,j+1,METAL)
            b(x-2,15,j-2,x+2,16,j+2,BRASS)
            a.light(x,18,j)
            for i in [-5,5]:
                b(x,16,j,x+i,16,j,METAL)
                a.light(x+i,16,j)
        b(79*side,1,59,84*side,5,89,HEDGE)
        b(49*side,1,83,80*side,4,88,LEAF)
    # Raised eight-quarter-metre plinth and broached granite staircase.
    a.land(-75,-52,75,52,7,'stone_bricks')
    b(-75,8,-52,75,8,52,'oak_planks')
    for y,mat in [(1,'tuff_bricks'),(5,'stone_bricks'),(7,DRESSED)]:
        b(-77,y,52,77,y+1,53,mat)
        b(-77,y,-53,77,y+1,-52,mat)
        for t in (-76,76):b(t-1,y,-52,t+1,y+1,52,mat)
    a.plinth(-35,52,35,73,8,DRESSED)
    for k in range(8):
        v=74+k*2
        b(-35,1,v,35,8-k,v+1,PAVER)
        for x in [-35,35]:
            b(x-2,1,v,x+2,10-k,v+1,'stone_bricks')
            b(x-2,11-k,v,x+2,11-k,v+1,'polished_diorite')
        b(-10,9-k,v,10,9-k,v+1,'red_carpet')
    b(-10,9,44,10,9,73,'red_carpet')
    # Rusticated walls, bifora and a white dressed-stone cornice.
    for v in (-51,52):
        _masonry(a,-75,75,v,9,51,1)
    def tall_window(x,z,side=0):
        def segment(i,h,H,mat,ext=False):
            if side:
                b(x-side,h,z+i,x+side*int(ext),H,z+i,mat)
            else:
                b(x+i,h,z-1,x+i,H,z+int(ext),mat)
        for i in range(-6,7):
            rise=round(math.sqrt(max(0,36-i*i)))
            segment(i,13,37+rise,CREAM,True)
            if abs(i)<6:segment(i,14,36+rise,WALNUT,True)
            if abs(i)<5 and i:
                segment(i,15,35+rise,FROST,True)
                for h in (22,30,35):segment(i,h,h,WALNUT,True)
            segment(i,12,13,WHITE,True)
        for i in [-2,2]:segment(i,36,40,WALNUT,True)
    for x in (-62,-44,44,62):tall_window(x,52)
    for t in (-1,1):
        x=75*t
        b(x,9,-52,x-t,51,52,'stone_bricks')
        for j in range(-40,41,20):tall_window(x,j,t)
        for v in range(-50,51,20):
            b(x-t,9,v-2,x+t,50,v+2,DRESSED)
            for h in range(10,48,5):b(x, h,v-2,x+t,h+1,v+2,'stone')
        for i in [35,53,72]:
            x=i*t
            b(x-1,9,52,x+1,50,54,DRESSED)
            for h in (9,45):b(x-2,h,52,x+2,h+3,55,'polished_diorite')
    b(-75,50,-51,75,51,52,CREAM)
    for z in (-53,53):
        b(-77,46,z-1,77,46,z+1,CREAM)
        b(-77,49,z-1,77,51,z+1,WHITE)
    for x in (-76,76):
        b(x-1,46,-53,x+1,46,53,CREAM)
        b(x-1,49,-53,x+1,51,53,WHITE)
    _roof(a,-75,-52,75,52,54,'bricks',.48,.72,4,CREAM)
    # Three doors and a deep, arched portico supporting the entrance gable.
    for i in (-20,0,20):
        a.door(i,8,52,5)
        a.win(i,24,52,5,11,CREAM,FROST)
        _luster(a,i,37,60)
    for i in (-30,-10,10,30):
        b(i-3,9,65,i+3,12,72,DRESSED)
        b(i-3,12,65,i+3,13,72,WHITE)
        a.shaft(i,14,69,3,29,CREAM,True)
        b(i-3,28,66,i+3,29,72,'quartz_pillar')
        b(i-4,30,65,i+4,31,73,WHITE)
    for i in (-20,0,20):
        for j in range(-10,11):
            rise=round(math.sqrt(max(0,64-j*j)))
            b(i+j,29+rise,66,i+j,42,72,'polished_diorite')
            b(i+j,29+rise,66,i+j,31+rise,73,WHITE)
    b(-34,38,52,34,41,72,WHITE)
    b(-35,41,52,35,42,74,CREAM)
    b(-34,43,68,34,56,72,'smooth_quartz')
    # Main plaque and shallow triangular tympanum, with a curved ridge tile.
    b(-35,56,52,35,57,74,CREAM)
    a.text(0,44,73,'庐山会议旧址',11,'red_concrete')
    for i in range(-38,39):
        top=58+round(.34*(38-abs(i)))
        if abs(i)<35:b(i,58,41,i,top,72,'smooth_quartz')
        b(i,top-1,43,i,top,75,CREAM)
        b(i,top+1,39,i,top+2,76,'bricks')
        if abs(i)<32 and i%4==0:b(i,top,39,i,top+3,76,'red_terracotta')
    # Stage, drapes, desk lamps, and the rows of upholstered wooden seats.
    b(-67,9,-49,67,12,-29,'spruce_planks')
    for j in range(3):
        b(-13,9,-28+j,13,11-j,-28+j,'spruce_planks')
    for x in range(-68,69):
        j=-48+round(2*math.sin(x*.74))
        b(x,13,j,x,48,j+1,'red_wool' if x%8<5 else 'red_terracotta')
    b(-67,43,-44,67,48,-42,'red_wool')
    b(-66,43,-41,66,43,-41,'yellow_wool')
    for i in (-1,1):
        b(i*54,13,-42,i*67,43,-34,'red_terracotta')
        b(i*52,13,-41,i*55,44,-32,'red_wool')
        for u in (52,62,67):b(i*u,13,-32,i*u,42,-31,'red_wool')
        b(i*52,23,-32,i*67,24,-31,'yellow_wool')
    for x in (-34,-21,-8,8,21,34):
        b(x-6,13,-35,x+6,16,-33,DARK)
        b(x-6,16,-36,x+6,16,-32,CEDAR)
        b(x-2,13,-39,x+2,18,-37,'spruce_planks')
        b(x-2,18,-39,x+2,19,-39,'red_wool')
        b(x-2,17,-34,x+2,17,-33,WHITE)
        a.p(x+4,17,-33,GLOW)
    for u in (-57,-27,0,27,57):
        for z in (-30,-9,15,37):
            b(u-1,43,z-1,u+1,50,z+1,BRASS)
            _luster(a,u,43,z)
    for i in (-66,-33,0,33,66):
        b(i-4,9,-23,i+4,9,43,'red_carpet')
    for z in range(-17,41,7):
        for side in [-1,1]:
            for i in [9,15,21,27,40,46,52,58]:
                u=side*i
                b(u-2,9,z,u+2,10,z+3,'spruce_planks')
                b(u-2,11,z,u+2,11,z+2,'red_wool')
                b(u-2,11,z+3,u+2,13,z+3,DARK)
                b(u-1,12,z+2,u+1,13,z+2,'red_wool')
                for c in [-2,2]:
                    b(u+c,11,z-1,u+c,12,z+2,CEDAR)
    x,z=a.at(8,139)
    grade(x-3,z-3,x+3,z+3,a.h,'gravel')
    yaw=math.degrees(math.atan2(x-a.x,a.z-z))
    tp('hall','庐山会议旧址',x,a.h+1,z,yaw,-17,'穿过石柱拱廊，可走进红幕与木椅环绕的礼堂。')

def _cabin(a,u,v,H,k=0,open_door=False):
    """Enclosed gondola with dark glazed corners and a suspension arm."""
    def b(x,y,z,X,Y,Z,m):
        a.b(u+x,H+y,v+z,u+X,H+Y,v+Z,m)
    shell=['red_concrete','yellow_concrete','blue_concrete'][k%3]
    b(-1,-6,-1,1,0,1,IRON)
    b(-2,-1,-2,2,1,2,METAL)
    for i in range(-6,7):
        sz=6-max(0,abs(i)-4)
        b(-sz,-16,i,sz,-15,i,shell)
        b(-sz,-7,i,sz,-6,i,METAL)
        for t in [-1,1]:
            x=t*sz
            b(x,-14,i,x,-9,i,FROST)
            b(x,-8,i,x,-8,i,shell)
        if abs(i)==6:b(-sz,-14,i,sz,-9,i,FROST)
        if abs(i)==5:b(-3,-17,i,3,-17,i,'gray_concrete')
    for i in [-1,1]:
        b(-4,-14,i*5,4,-14,i*4,METAL)
        b(-4,-13,i*5,4,-13,i*4,'gray_wool')
        b(-3,-8,i*6,3,-8,i*6,shell)
        for j in [-1,1]:
            b(4*i,-15,j*5,5*i,-8,j*6,METAL)
    b(-1,-8,-1,1,-8,1,GLOW)
    for t in [-1,1]:
        for j in (-3,3):b(t*6,-14,j,t*6,-9,j,METAL)
        if open_door and t*u<0:b(t*6,-15,-3,t*6,-8,3,AIR)
        else:b(t*6,-14,0,t*6,-9,0,METAL)
    b(-4,-5,-4,4,-5,4,IRON)
    b(-2,-4,-3,2,-4,3,PAVER)

def _ropeway(a):
    # Height of the static haul rope. First tower lifts the line above the ridge.
    stations=[(-600,93),(-358,83),(-180,66),(-57,17),(32,17)]
    def height(j):
        for (v,h),(V,H) in zip(stations,stations[1:]):
            if v<=j<=V:
                f=(j-v)/(V-v)
                return round(h+f*(H-h)-f*(1-f)*(.13*(V-v) if v<-57 else 0))
    # Clear only the narrow band underneath the gondolas.
    for v in range(-603,-96):
        x,z=a.at(0,v)
        if v%16==0:clear(x-52,z-52,x+52,z+52)
        if v<-190:continue
        for u in range(-64,65):
            x,z=a.at(u,v)
            target=_height(x,z)
            f=max(0,min(1,(-v-100)/66))
            g=max(0,min(1,(abs(u)-39)/25))
            t=f+g*(min(1,f*2.1)-f)
            a.f(u,v,round(t*(target-a.h)),LAWN)
    for v,h in stations[:3]:
        x,z=a.at(0,v)
        foot=_height(x,z)-a.h
        a.plinth(-10,v-8,10,v+8,foot,DRESSED)
        b=a.b
        b(-7,foot+1,v-6,7,foot+5,v+6,'light_gray_concrete')
        for y in range(foot+6,h+3):
            r=3+round(2*(h-y)/(h-foot))
            a.shaft(0,y,v,r,y,'light_gray_concrete')
        for side in (-1,1):
            b(side*3,foot+6,v-1,side*4,h,v+1,DRESSED)
            for j in range(-5,5,2):
                a.lap(side*2,h-10,v+j,side*19,h+2,v+j,IRON)
                a.lap(side*2,h-9,v+j,side*19,h+3,v+j,IRON)
            b(side*20,h+1,v-8,side*18,h+3,v+8,IRON)
            for j in range(-7,8,4):
                b(side*20,h-2,v+j-1,side*18,h-1,v+j+1,METAL)
            b(side*18,h+5,v-3,side*23,h+6,v+3,DRESSED)
            a.p(side*20,h+7,v,'redstone_torch')
        b(-22,h+2,v-3,22,h+5,v+3,IRON)
        b(-23,h+6,v-4,23,h+6,v+4,DRESSED)
        a.rail(-22,22,v+4,h+6,'light_gray_concrete')
        a.rail(-22,22,v-4,h+6,'light_gray_concrete')
    for u in [-19,19]:
        last=None
        for j in range(-600,33):
            x,z=a.at(u,j)
            p=(x,a.h+height(j),z)
            if last!=None:line(*last,*p,METAL)
            last=p
    for u,v,k in [(-19,-551,1),(19,-478,0),(-19,-388,0),(19,-309,2),(-19,-242,1),(19,-158,1),(-19,-106,0),(19,-36,0),(-19,-6,2)]:
        _cabin(a,u,v,height(v),k,v>=-56)

def _terminal():
    # Lower public concourse and forecourt. The approach descends from the NW.
    a=_Frame(-1207,4440,-19932)
    b=a.b
    _terrace(a,-208,-68,172,93,0,39)
    a.land(-194,-61,167,80,0,PAVER)
    for i in range(-192,167,17):
        b(i,0,-60,i+1,0,80,DRESSED)
    for j in range(-58,76,16):
        b(-194,0,j,167,0,j+1,DRESSED)
    for i in [-110,-70,70,110]:
        a.bed(i-13,50,i+13,55)
        a.bench(i,58)
        a.bench(i,66)
    for i in [-121,-74,72,121]:
        _plant(a,i,79,31,3)
    for i in [-160,-58,58,153]:
        _streetlamp(a,i,69,0)
    # Grey stone wings and central three-storey curtain wall.
    b(-141,1,-51,141,1,39,PAVER)
    for side in (-1,1):
        x=141*side
        b(x-side,2,-51,x,38,39,'stone_bricks')
        for j in range(-43,37,16):
            b(x-side,6,j,x,32,j+9,FROST)
            for y in [17,19]:b(x-side,y,j,x,y,j+9,IRON)
    for z in (-50,39):
        b(-141,2,z-1,141,38,z,FROST)
        for y in [4,15,26,37]:
            b(-141,y,z-1,141,y,z+1,IRON)
        for x in range(-140,141,10):
            b(x,2,z-1,x,38,z+1,IRON)
            if abs(x)%40==0:
                b(x-2,2,z-2,x+2,39,z+2,WHITE)
        for x in [-20,0,20]:a.door(x,1,z,5,IRON)
    for x in range(-125,135,50):
        for j in [-24,12]:
            a.shaft(x,2,j,2,38,WHITE)
            _luster(a,x+12,37,j)
        if abs(x)>40:
            for j in (-38,-2,14):a.bench(x+10,j,1)
    b(-146,38,-54,146,39,42,'gray_concrete')
    for x in [-114,-57,0,57,114]:
        b(x-11,38,-45,x+11,40,19,GLASS)
        for j in range(-45,20,8):b(x-11,41,j,x+11,41,j,WHITE)
    b(-147,40,42,147,42,44,WHITE)
    b(-47,16,39,47,17,51,DRESSED)
    b(-48,18,40,48,18,52,WHITE)
    b(-46,19,40,46,38,42,IRON)
    a.text(0,21,43,'庐山索道',16,'yellow_concrete')
    for x in (-122,122):
        b(x-16,2,-22,x+16,6,-14,DRESSED)
        b(x-17,6,-23,x+17,6,-13,CREAM)
        b(x-14,11,-20,x+14,15,-19,FROST)
        b(x-15,16,-21,x+15,17,-18,IRON)
        for u in [-14,14]:b(x+u,6,-19,x+u,16,-19,WHITE)
    for j in (-22,10):
        for i in (-55,55):
            for dx in (-7,7):a.bench(i+dx,j,1)
    for x in (-30,-15,0,15,30):
        b(x-1,2,7,x+1,6,14,IRON)
        b(x-1,7,7,x+1,7,14,WHITE)
        b(x-1,8,10,x+1,8,12,'lime_concrete')
    # Road-side reception wing doors lead into the long gallery.
    b(-141,2,5,-140,12,16,AIR)

def _cable():
    _terminal()
    a=_Frame(-1533,4494,-20080,-math.atan2(484,536))
    b=a.b
    _terrace(a,-78,-99,78,104,0,30)
    a.land(-74,-95,74,101,0,PAVER)
    for u in [-66,-53,53,66]:
        b(u,0,-93,u+1,0,100,DRESSED)
    # Stairway linking public concourse and upper boarding platform.
    for v in range(100,233):
        y=max(-54,-((v-100)//2))
        for i in range(-19,20):
            a.f(i,v,y,DRESSED if abs(i)>16 else PAVER)
        for i in [-15,0,15]:
            if v%4==0:b(i,y+1,v,i+1,y+5,v,IRON)
            b(i,y+5,v,i+1,y+5,v,DRESSED)
        if v%24==9:
            for i in [-18,18]:
                b(i-1,y+1,v-1,i+1,y+9,v+1,IRON)
                a.light(i,y+9,v)
    # Trees flanking the entry and the first span of cable.
    for side in [-1,1]:
        x=side*49
        a.bed(x-9,90,x+9,95,0,0)
        _plant(a,side*69,98,34,2)
        _plant(a,side*64,-91,38,3)
        x,z=a.at(side*49,-183)
        f=_height(x,z)-a.h
        a.land(side*49-3,-186,side*49+3,-180,f,LAWN)
        _plant(a,side*49,-183,42,0,f)
    # Curved aluminium barrel roof. Glazed lantern over the moving machinery.
    def roofline(i):
        return round(33+16*(1-(i/61)**2))
    b(-56,0,-87,56,0,87,'polished_diorite')
    for i in range(-62,63):
        h=roofline(i)
        m=GLASS if 7<=abs(i)<=19 else 'white_concrete'
        if abs(i)%8==0:m=DRESSED
        b(i,h,-96,i,h+1,97,m)
        b(i,h-2,-96,i,h-1,-93,WHITE)
        b(i,h-2,95,i,h-1,97,WHITE)
        for j in range(-84,88,21):b(i,h-2,j-1,i,h-1,j+1,IRON)
        for j in [-86,87]:
            if abs(i)>56:continue
            if j>0 or abs(i)>39:
                b(i,1,j-1,i,h-1,j,FROST)
                if i%10==0:b(i,1,j-1,i,h-1,j+1,IRON)
            else:
                b(i,30,j-1,i,h-1,j,FROST)
                if i%10==0:b(i,30,j-1,i,h-1,j+1,IRON)
    for i in range(-45,46,15):
        b(i,1,46,i+2,6,53,IRON)
        b(i,7,46,i+2,7,53,WHITE)
        b(i,8,47,i+2,8,49,'lime_concrete')
    for j in [-86,87]:
        b(-56,30,j-1,56,32,j+1,'white_concrete')
        b(-56,37,j-1,56,38,j+1,IRON)
    b(-56,17,86,56,18,88,IRON)
    b(-44,18,87,44,19,96,WHITE)
    b(-42,20,88,42,37,89,IRON)
    a.text(0,22,90,'庐山索道',15,'yellow_concrete')
    for u in [-20,0,20]:a.door(u,0,87,5,IRON)
    for side in [-1,1]:
        u=56*side
        b(u,1,-86,u-side,roofline(u),87,FROST)
        for y in [9,20,31]:
            b(u+side,y,-86,u-side,y,87,IRON)
        for j in range(-84,88,21):
            b(u+side,1,j-1,u-2*side,35,j+1,WHITE)
            b(u-7*side,1,j-2,u-10*side,38,j+2,DRESSED)
            for dy in range(2):
                a.lap(u-side*8,26+dy,j,side*27,41+dy,j,WHITE)
        for j in [-58,-29,0,29,62]:
            a.bench(side*38,j)
            b(43*side,1,j-6,45*side,5,j-2,IRON)
            b(43*side,6,j-6,45*side,6,j-2,WHITE)
        for j in [-69,-42,-16,11,39,64]:
            b(side*34-2,32,j-2,side*34+2,33,j+2,GLOW)
            b(side*34-1,33,j-1,side*34+1,42,j+1,IRON)
        for i in [11,27]:
            b(side*i,0,-88,side*i,0,29,'yellow_concrete')
        # Machinery is suspended above each lane, leaving openings for the cars.
        b(side*15,20,-67,side*23,22,33,IRON)
        for j in range(-61,33,8):
            b(side*17,18,j-1,side*21,19,j+1,METAL)
            b(side*18,23,j-1,side*20,24,j+1,DRESSED)
        for j in [-64,-21,21]:
            b(side*29,1,j-2,side*32,27,j+2,IRON)
            b(side*30,25,j-2,0,27,j+2,DRESSED)
            b(side*21,22,j-1,side*17,25,j+1,IRON)
        b(32*side,1,-90,34*side,30,-87,WHITE)
    a.rail(-12,12,-89,1,DRESSED)
    for d in [-1,1]:
        a.rail(d*45-11,d*45+11,-89,1,DRESSED)
    for t in range(81):
        f=math.pi*t/80
        i,j=round(math.cos(f)*19),round(32+10*math.sin(f))
        b(i-1,17,j-1,i+1,20,j+1,IRON)
    _ropeway(a)
    x,z=a.at(0,-61)
    grade(x-3,z-3,x+3,z+3,a.h,'polished_diorite')
    tp('cable','庐山索道上站',x,a.h+1,z,138,-11,'从登乘站台望向山脊，近站一段索道与吊厢为静态模型。')

def build():
    _rng.seed(443827)
    _town()
    _meilu()
    _hall()
    _cable()
