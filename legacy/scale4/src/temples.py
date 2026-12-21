"""Quarter-metre architectural scenes. All vertical dimensions in 25 cm units."""
from draw import *
from PIL import ImageFont
from math import sin,cos,pi,hypot,sqrt,atan2

PAV='polished_andesite'; STEPS='stone_bricks'; WHITE='smooth_quartz'; IVORY='calcite'
GOLD='gold_block'; BLACK='polished_blackstone_bricks'; TILE='deepslate_tiles'
MOSS='moss_block'; TURQ='dark_prismarine'; BRASS='waxed_oxidized_cut_copper'
OAK='dark_oak_planks'; ELM='stripped_dark_oak_log'; CEDAR='spruce_planks'; RED='stripped_mangrove_log'
GRASS='grass_block'; FIRE='shroomlight'; LAMP='ochre_froglight'; GLASS='light_gray_stained_glass'
MAPLE='cherry_leaves:persistent=true'; FIR='spruce_leaves:persistent=true'; LEAF='oak_leaves:persistent=true'
YEW='dark_oak_leaves:persistent=true'; TEA='azalea_leaves:persistent=true'; ROSE='flowering_azalea_leaves:persistent=true'

class Court:
    """Local grid, with a reversible three-shear rotation for the Donglin axis."""
    def __init__(self, x,z, X,Z,w,d,low,height,ang=0):
        self.x=x; self.z=z; self.X=X; self.Z=Z; self.low=low; self.ang=ang
        self.palette=['']; self.id={'':0}
        self.y=np.zeros((d,w),np.int16)
        self.mat=np.zeros((d,w),np.uint8)
        self.a=np.zeros((d,w,height),np.uint8)
        self.r=random.Random(x*37+z)
        self.s=sin(pi*ang/180); self.t=math.tan(pi*ang/360)
        self.spawns=[]
    def coord(self,i,j):
        if self.ang:
            i=i+np.rint(j*self.t).astype(int)
            j=j-np.rint(i*self.s).astype(int)
            i=i+np.rint(j*self.t).astype(int)
        return self.x+i,self.z+j
    def key(self,b):
        if b not in self.id:
            self.id[b]=len(self.palette); self.palette.append(b)
        return self.id[b]
    def box(self,x,y,z,u,v,w,b):
        if x>u:x,u=u,x
        if y>v:y,v=v,y
        if z>w:z,w=w,z
        assert self.X<=x<=u<self.X+self.a.shape[1] and self.Z<=z<=w<self.Z+self.a.shape[0] and self.low<=y<=v<self.low+self.a.shape[2], (x,y,z,u,v,w,b)
        self.a[z-self.Z:w+1-self.Z,x-self.X:u+1-self.X,y-self.low:v+1-self.low]=self.key(b)
    def block(self,x,y,z,b):
        self.a[z-self.Z,x-self.X,y-self.low]=self.key(b)
    def lawn(self,x,z,u,w,h,b=GRASS):
        if x>u:x,u=u,x
        if z>w:z,w=w,z
        s=np.s_[z-self.Z:w+1-self.Z,x-self.X:u+1-self.X]
        self.mat[s]=self.key(b); self.y[s]=h
    def ground(self,x,z,h,b=GRASS):
        self.mat[z-self.Z,x-self.X]=self.key(b); self.y[z-self.Z,x-self.X]=h
    def top(self,x,z):return int(self.y[z-self.Z,x-self.X])
    def ray(self,x,y,z,u,v,w,b,r=0):
        n=max(1,round(max(abs(x-u),abs(y-v),abs(z-w))))
        for t in range(n+1):
            X=round(x+(u-x)*t/n);Y=round(y+(v-y)*t/n);Z=round(z+(w-z)*t/n)
            self.box(X-r,Y-r,Z-r,X+r,Y+r,Z+r,b)
    def ball(self,x,y,z,dx,dy,dz,b,noise=.13,seed=0):
        x,y,z,dx,dy,dz=map(round,(x,y,z,dx,dy,dz))
        X=x-self.X; Z=z-self.Z; Y=y-self.low
        view=self.a[Z-dz:Z+dz+1,X-dx:X+dx+1,Y-dy:Y+dy+1]
        iz,ix,iy=np.ogrid[-dz:dz+1,-dx:dx+1,-dy:dy+1]
        n=(iz/dz)**2+(ix/dx)**2+(iy/dy)**2
        if noise:n+=noise*((ix*23+iy*33+iz*13+ix*iy*iz*4+seed)%37/18.-1)
        m=(n<=1)&(view==0)
        view[m]=self.key(b)
    def path(self,x,z,u,w,h,r,mat=PAV):
        if z==w:self.lawn(x,z-r,u,w+r,h,mat)
        elif x==u:self.lawn(x-r,z,u+r,w,h,mat)
        else:
            n=max(abs(x-u),abs(z-w))
            for i in range(n+1):
                a=x+round((u-x)*i/n); b=z+round((w-z)*i/n)
                self.lawn(a-r,b-r,a+r,b+r,h,mat)
    def spawn(self,key,name,x,h,z,yaw,pitch,desc):
        self.lawn(x-3,z-3,x+3,z+3,h,PAV)
        a,b=self.coord(x,z)
        self.spawns.append((key,x,h,z))
        tp(key,name,a,h+1,b,yaw-self.ang,pitch,desc)
    def soften(self,n=34):
        # Feather each perimeter into the original local height field.
        mask=self.y==0
        # Survey the actual courtyard perimeter before feathering. Retain all
        # bridge, stair, planting and building datum columns during final grading.
        j,i=np.where(~mask)
        x,z=self.coord(i+self.X,j+self.Z)
        if Path('gen').exists():
            np.save('gen/court-'+self.spawns[0][0]+'.npy',np.array([x,z],dtype=np.int32))
        dd,(rz,rx)=ndi.distance_transform_edt(mask,return_indices=True)
        iz,ix=np.where(mask&(dd<n))
        X,Z=self.coord(ix+self.X,iz+self.Z)
        lon,lat=LL(X,Z)
        raw=4*ndi.map_coordinates(dem,[(29.68-lat)*3600,(lon-115.8)*3600],order=1)
        t=dd[iz,ix]/n;t=t*t*(3-2*t)
        self.y[iz,ix]=np.rint(raw*t+self.y[rz[iz,ix],rx[iz,ix]]*(1-t)).astype(np.int16)
        self.mat[iz,ix]=self.key(GRASS)
    def export(self):
        for name,x,y,z in self.spawns:
            test=self.a[z-self.Z-2:z-self.Z+3,x-self.X-2:x-self.X+3,y+1-self.low:y+11-self.low]
            assert not test.any(),(name,'blocked spawn',np.unique(test))
        # Vertical runs for oriented geometry. For orthogonal courts, horizontal
        # runs are generally longer on ridges, walls and tree canopies.
        iz,ix=np.indices(self.y.shape)
        X,Z=self.coord(ix+self.X,iz+self.Z)
        a=self.a;pal=self.palette
        assert len(pal)<256
        for j in range(len(self.y)):
            s=self.mat[j].astype(np.int32)*10000+self.y[j]
            cuts=np.r_[0,np.flatnonzero((s[1:]!=s[:-1])|(np.diff(Z[j])!=0)|(np.diff(X[j])!=1))+1,len(s)]
            for u,v in zip(cuts,cuts[1:]):
                if s[u]!=0:grade(int(X[j,u]),int(Z[j,u]),int(X[j,v-1]),int(Z[j,u]),int(self.y[j,u]),pal[self.mat[j,u]])
        for j in range(len(a)):
            layer=a[j] if self.ang else a[j].T
            diff=np.diff(layer,axis=1,prepend=np.uint8(0),append=np.uint8(0))
            r,k=np.nonzero((diff[:,:-1]!=0)&(layer!=0))
            _,l=np.nonzero((diff[:,1:]!=0)&(layer!=0))
            if self.ang:
                x=X[j,r];z=Z[j,r];y=k+self.low;v=l+self.low
                for xx,yy,zz,vv,b in zip(x.tolist(),y.tolist(),z.tolist(),v.tolist(),layer[r,k].tolist()):
                    box(xx,yy,zz,xx,vv,zz,pal[b])
            else:
                z=self.z+self.Z+j
                for x,y,u,b in zip((k+self.x+self.X).tolist(),(r+self.low).tolist(),(l+self.x+self.X).tolist(),layer[r,k].tolist()):
                    box(x,y,z,u,y,z,pal[b])
        print('court',self.spawns[0][0],int(np.count_nonzero(a)),'blocks',int(np.count_nonzero(self.y)),'graded',len(pal),'materials',flush=True)

class Frame:
    """A local building facing +z unless rotated by a right angle."""
    def __init__(self,c,x,y,z,q=0):
        self.c=c;self.x=x;self.y=y;self.z=z
        self.U=(1,0,-1,0)[q%4];self.V=(0,1,0,-1)[q%4]
    def b(self,x,y,z,u,v,w,m):
        a=self.U;d=self.V
        self.c.box(self.x+a*x-d*z,self.y+y,self.z+d*x+a*z,self.x+a*u-d*w,self.y+v,self.z+d*u+a*w,m)
    def p(self,x,y,z,m):
        self.c.block(self.x+self.U*x-self.V*z,self.y+y,self.z+self.V*x+self.U*z,m)
    def stem(self,x,y,z,v,m,r=0):self.b(x-r,y,z-r,x+r,v,z+r,m)
    def deck(self,w,d,h,b):self.b(-w,h,-d,w,h,d,b)

def stone_lamp(c,x,h,z,r=1):
    f=Frame(c,x,h,z)
    f.deck(2,2,1,STEPS);f.stem(0,2,0,6,IVORY,r)
    f.deck(2,2,7,PAV);f.stem(0,8,0,10,LAMP,1)
    for a in [-1,1]:
        for b in [-1,1]:f.stem(a,8,b,10,STEPS)
    f.deck(2,2,11,TILE);f.deck(1,1,12,TILE);f.p(0,13,0,IVORY)

def lantern(f,x,y,z,red=True):
    f.stem(x,y-1,z,y,'chain')
    f.stem(x,y-2,z,y-2,ELM,1)
    f.stem(x,y-5,z,y-3,'red_concrete' if red else 'yellow_terracotta',1)
    f.stem(x,y-6,z,y-6,ELM,1)
    for a,b in [(-1,0),(0,1),(1,0),(0,-1)]:f.stem(x+a,y-5,z+b,y-3,FIRE if red else LAMP)
    f.stem(x,y-8,z,y-7,RED if red else GOLD)

def plaque(f,x,y,z,s,size=10):
    # Timber signboards built from gilded strokes. The font is rasterised only
    # on the construction machine and never needs a resource pack.
    font=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',size,index=2)
    widths=(size+1)*len(s)
    img=Image.new('L',(widths,size+2))
    ink=ImageDraw.Draw(img)
    for j,ch in enumerate(s):ink.text((j*(size+1),0),ch,font=font,fill=255,anchor='lt')
    letters=np.array(img)
    w=widths//2+2;h=size+4
    f.b(x-w-1,y-1,z-1,x+w+1,y+h,z-1,ELM)
    f.b(x-w,y,z,x+w,y+h-1,z,'blue_terracotta')
    f.b(x-w,y,z,x+w,y,z,GOLD);f.b(x-w,y+h-1,z,x+w,y+h-1,z,GOLD)
    for i in (-w,w):f.stem(x+i,y,z,y+h-1,GOLD)
    for v,u in zip(*np.nonzero(letters>=83)):
        f.p(x+int(u)-widths//2,y+h-3-int(v),z,'yellow_concrete')

def roof(f,w,d,y,rise,style=0,hip=True):
    """Swept hip / gabled roof, half-block tiles, eave teeth and ridge beasts."""
    mat,half,cap=[
        (TILE,'deepslate_tile_slab',BLACK),
        ('waxed_weathered_cut_copper','waxed_weathered_cut_copper_slab',TURQ),
        ('red_sandstone','red_sandstone_slab','orange_terracotta'),
        ('cut_sandstone','cut_sandstone_slab','yellow_terracotta'),
        ('polished_blackstone_bricks','polished_blackstone_brick_slab','deepslate_bricks')
    ][style]
    end=w-(d if hip else 0)
    # Cross sections use tiles laid in rows. The corners turn upwards in two axes.
    def height(i,j):
        k=min(w-abs(i),d-abs(j)) if hip else d-abs(j)
        v=(k/max(d,1))
        turn=max(0,1-(w-abs(i))/max(5,d*.50))**2*max(0,1-(d-abs(j))/max(4,d*.60))
        return y*2+round(2*(rise*(.50*v+.5*v*v)+turn*min(5,d*.2)))
    for j in range(-d,d+1):
        for i in range(-w,w+1):
            a=height(i,j);top=a//2
            e=min(w-abs(i),d-abs(j))
            ridge=hip and w-abs(i)==d-abs(j)
            col=cap if ridge else mat
            if e==0:
                f.p(i,top-1,j,cap)
                if (i+j)%3==0:f.p(i,top-2,j,ELM)
            if a%2:
                f.p(i,top,j,col)
            else:
                f.p(i,top-1,j,col)
                f.p(i,top,j,half)
            if ridge or (not hip and abs(i)==w):
                f.p(i,top+1,j,cap)
                if e==0:f.p(i,top+2,j,cap)
                if e in (0,3,6) and d>=16:f.p(i,top+2,j,GOLD if style in [1,2,3] else TILE)
            if (i%5==0 and abs(j)==d) or (j%5==0 and abs(i)==w):
                f.p(i,top-1,j,'light_gray_terracotta' if style==0 else 'yellow_terracotta')
    f.b(-end,y+rise+1,0,end,y+rise+2,0,cap)
    for sign in [-1,1]:
        tx=sign*end
        f.b(tx-sign*2,y+rise+2,0,tx,y+rise+3,0,cap)
        f.stem(tx,y+rise+3,0,y+rise+5,cap)
        f.p(tx,y+rise+5,0,GOLD if style in [1,2,3] else mat)
    if w==d:
        f.stem(0,y+rise+3,0,y+rise+4,GOLD,1)
        f.stem(0,y+rise+5,0,y+rise+9,GOLD)

def brackets(f,x,y,z,style):
    b=RED if style else ELM
    f.b(x-1,y-2,z-1,x+1,y,z+1,b)
    f.b(x-3,y,z-1,x+3,y,z+1,BRASS if style else CEDAR)
    f.b(x-1,y+1,z-3,x+1,y+1,z+3,b)
    f.b(x-4,y+2,z,x+4,y+2,z,BRASS if style else CEDAR)
    for i in [-3,0,3]:
        for j in [-2,2]:
            f.b(x+i-1,y+1,z+j,x+i+1,y+2,z+j,GOLD if style and i==0 else ELM)

def seated(f,x,z,h=15):
    # Seated figure on a tiered lotus shrine.
    f.b(x-7,1,z-4,x+7,2,z+4,BLACK)
    f.b(x-5,3,z-4,x+5,4,z+4,RED)
    for i in range(-5,6,2):f.stem(x+i,4,z+4,5,GOLD)
    f.b(x-5,5,z-3,x+5,6,z+3,GOLD)
    f.b(x-3,7,z-2,x+3,h-5,z+2,GOLD)
    f.b(x-2,h-4,z-2,x+2,h,z+2,GOLD)
    f.b(x-2,h,z-2,x+2,h+1,z+1,TILE)
    f.stem(x,h+2,z,h+2,TILE,1)
    for i in [-1,1]:
        f.stem(x+i*4,7,z+2,h-8,GOLD,1)
        f.p(x+i,h-2,z+2,'yellow_terracotta')
    for j in range(10):
        a=pi*j/9
        f.stem(x+round(cos(a)*8),h-4+round(sin(a)*8),z-3,h-3+round(sin(a)*8),LAMP,1)

def hall(c,x,y,z,w,d,q=0,style=0,h=18,temple=False,double=False,name='',study=False,gate=False):
    """Pillar frame and porch enclosure, open central bay, altar or study desks."""
    f=Frame(c,x,y,z,q); p=f.p;b=f.b
    # Stone plinth and broad stone steps.
    f.deck(w+3,d+3,1,STEPS);f.deck(w+3,d+3,2,PAV);f.deck(w+1,d+1,3,'smooth_stone')
    f.deck(w,d,3,CEDAR if not temple else 'polished_diorite')
    for u in (-1,1):
        for v in range(3):
            b(-12,1,u*(d+4+v),12,3-v,u*(d+4+v),PAV)
    col=RED if style else ELM
    brick='yellow_terracotta' if style in [1,2,3] else 'white_concrete'
    width=w-4;depth=max(4,d-6)
    b(-width,4,-depth,width,6,depth,STEPS)
    b(-width+1,4,-depth+1,width-1,6,depth-1,'air')
    for u in [-width,width]:
        b(u,7,-depth,u,h+3,depth,brick)
        for j in range(-depth+4,depth-2,9):
            b(u,9,j-2,u,h-2,j+2,GLASS)
            b(u,9,j,u,h-2,j,OAK);b(u,12,j-2,u,12,j+2,OAK)
    # Carved timber fenestration; retain central openings through buildings.
    for face in (-1,1):
        v=face*depth
        b(-width,6,v,width,h+3,v,brick)
        for i in range(-width+2,width-1):
            if abs(i)<7:continue
            if i%10==0:
                f.stem(i,4,v,h+3,ELM,1);continue
            f.stem(i,5,v,8,col)
            f.stem(i,9,v,h-2,GLASS if i%3 else CEDAR)
            for a in [10,14,h-2]:
                p(i,a,v+face,col)
            p(i,8,v+face,ELM)
            if i%6==2:p(i,h-4,v+face,ELM)
        if not temple or face==1 or gate:
            b(-6,4,v,6,h-2,v,'air')
            b(-6,4,v-1,6,h-2,v+1,'air')
            for i in [-7,7]: f.stem(i,4,v,h+1,ELM,1)
            b(-8,h-1,v-1,8,h+1,v+1,col)
    # Rafters & exposed beam structure.
    f.deck(w,d,h+4,CEDAR)
    for i in range(-w+3,w+1,5):b(i,h+3,-d-3,i,h+3,d+3,OAK)
    count=max(3,round(w*2/15)); count+=1-count%2
    def posts(r,n):return sorted(set(round(-r+2*r*i/n) for i in range(n+1)))
    for v in [-d,d]:
        b(-w,h+1,v-1,w,h+3,v+1,col)
        for i in posts(w,count):
            if abs(i)<6:continue
            f.stem(i,4,v,5,IVORY,2);f.stem(i,6,v,h,col,1)
            brackets(f,i,h-1,v,style)
            if v==d and i not in (-w,w):lantern(f,i,h-1,v+3,style!=1)
    for u in [-w,w]:
        b(u-1,h+1,-d,u+1,h+3,d,col)
        for j in posts(d,max(2,round(2*d/16)))[1:-1]:
            f.stem(u,4,j,5,PAV,2);f.stem(u,6,j,h,col,1)
            brackets(f,u,h-1,j,style)
    for i in range(-w+10,w-8,14):
        p(i,h+3,0,LAMP)
        for j in range(-depth+4,depth-2,12): p(i,h+3,j,LAMP)
    if not gate:
        if temple:
            altar=Frame(c,x,y+3,z,q)
            for i in ([-20,0,20] if w>=38 else [0]):seated(altar,i,-depth+7,15 if h>21 else 13)
            b(-min(width-3,24),4,0,min(width-3,24),7,3,RED)
            for i in range(-min(width-4,21),min(width-3,22),7):
                p(i,8,2,FIRE);p(i,9,2,'lantern')
                if depth>=16:b(i-2,4,10,i+2,4,13,'yellow_wool')
        elif study:
            for i in [-width+2,width-2]:
                b(i,4,-depth+2,i,12,depth-2,'bookshelf')
                for j in range(-depth+3,depth-1,6):f.stem(i,4,j,12,ELM)
            for i in [-width//2,width//2]:
                for j in range(-depth+7,depth-2,12):
                    b(i-5,7,j-1,i+5,7,j+1,OAK)
                    for a in [-4,4]:f.stem(i+a,4,j,6,ELM)
                    b(i-4,4,j+3,i+4,5,j+4,CEDAR)
                    p(i-3,8,j,'lantern');p(i,8,j,'white_carpet');p(i+1,8,j,'white_carpet')
    ry=h+5
    if double:
        # The upper drum is visible above the first rake.
        roof(f,w+6,d+6,ry,max(8,d//3),style,True)
        rh=ry+max(8,d//3)+9
        ww=w-10;dd=d-9
        for v in [-dd,dd]:
            b(-ww,ry+3,v,ww,rh,v,RED)
            for i in range(-ww+3,ww-1,7):b(i,rh-8,v,i+3,rh-4,v,GLASS)
            for i in posts(ww,max(3,2*ww//14)):
                f.stem(i,ry+4,v,rh,RED,1);brackets(f,i,rh-4,v,style)
        for i in [-ww,ww]:b(i,ry+3,-dd,i,rh,dd,RED)
        f.deck(ww,dd,rh,ELM)
        roof(f,ww+6,dd+6,rh+1,max(10,round(dd*.57)),style,True)
    else:
        roof(f,w+5,d+5,ry,max(6,round(d*.55)),style,style!=0)
        if style==0:
            # White stepped firewalls on both gables.
            for u in [-w,w]:
                for j in range(-d,d+1):
                    k=round((d-abs(j))*4/d)
                    up=ry+2+round((k/4)**1.45*max(6,round(d*.55)))
                    f.stem(u,ry-1,j,up,'white_concrete')
                    b(u-1,up+1,j,u+1,up+1,j,TILE)
                    p(u,up+2,j,BLACK)
    if name:
        fs=10 if w>=36 else 8
        plaque(f,0,max(13,h-4),d+4,name,fs)

def tree(c,x,h,z,r=33,kind='oak'):
    rng=c.r
    log,leaf,leaf2={
        'oak':('oak_log',LEAF,TEA),'sakura':('cherry_log',MAPLE,MAPLE),
        'cedar':('spruce_log',FIR,YEW),'pine':('spruce_log',FIR,LEAF),
        'willow':('oak_log',TEA,LEAF),'maple':('dark_oak_log','red_wool','orange_wool')
    }[kind]
    shift=rng.randint(-2,2)
    c.ray(x,h,z,x+shift,h+round(r*.72),z,log,1)
    for k in range(5):
        a=2*pi*k/5
        c.ray(x,h+3,z,x+round(4*cos(a)),h,z+round(4*sin(a)),log)
    if kind=='cedar':
        c.ray(x+shift,h+int(r*.65),z,x+shift,h+r-1,z,log)
        for k in range(9):
            rad=max(2,round((9-k)*r/47))
            c.ball(x+shift,h+round(r*(.28+.083*k)),z,rad,4,rad,leaf if k%3 else leaf2,.33,k)
        return
    for i in range(9):
        rad=r*(.34 if kind=='pine' else .25)*sqrt(1-i/10)
        a=2.4*i+rng.random()*.5
        u=x+round(rad*cos(a))+shift;v=z+round(rad*sin(a))
        y=h+round(r*(.55+.04*i))
        c.ray(x+shift,h+round(r*(.34+i*.035)),z,u,y,v,log)
        q=max(4,r//5+rng.randint(-1,1))
        c.ball(u,y+1,v,q,3 if kind=='pine' else q*.7,q,leaf if i%4 else leaf2,.25,i)
        if kind=='willow':
            for j in range(10):
                dx=round((q-1)*sin(j*.628));dz=round((q-1)*cos(j*.628))
                c.box(u+dx,y-rng.randint(7,14),v+dz,u+dx,y,v+dz,leaf)
    c.ball(x+shift,h+r-2,z,r//6,4,r//6,leaf,.29)
def hedge(c,x,z,u,v,h,b=TEA):
    c.box(x,h+1,z,u,h+2,v,b)
    for a in range(min(x,u),max(x,u)+1,3):
        for j in range(min(z,v),max(z,v)+1,3):
            if c.r.random()<.57:c.block(a,h+3,j,ROSE)
def fence(c,x,z,u,v,h,b=IVORY):
    n=max(1,round(hypot(x-u,z-v)/10))
    for j in range(n+1):
        a=x+round((u-x)*j/n);d=z+round((v-z)*j/n)
        c.box(a-1,h+1,d-1,a+1,h+5,d+1,b)
        c.box(a-1,h+6,d-1,a+1,h+6,d+1,PAV if b==IVORY else ELM)
        c.block(a,h+7,d,b)
    for y in [2,5]:c.ray(x,h+y,z,u,h+y,v,b)

def wall(c,x,z,u,v,y,b='white_concrete',h=10):
    # Stucco on a grey stone plinth and dark coping tiles.
    dx=int(x==u);dz=int(z==v)
    c.box(x-dx,y+1,z-dz,u+dx,y+3,v+dz,STEPS)
    c.box(x-dx,y+4,z-dz,u+dx,y+h,v+dz,b)
    c.box(x-2*dx,y+h+1,z-2*dz,u+2*dx,y+h+1,v+2*dz,TILE)
    c.box(x,y+h+2,z,u,y+h+2,v,BLACK)
def promenade(c,x,y,z,w,d,q=0,style=0):
    f=Frame(c,x,y,z,q)
    f.deck(w,d,1,PAV)
    for j in [-d+1,d-1]:
        for i in range(-w+2,w,16):
            f.stem(i,2,j,13,RED if style else ELM,1)
            f.stem(i,2,j,3,IVORY,1)
            f.b(i-2,12,j,i+2,13,j,CEDAR)
        f.b(-w,14,j,w,14,j,RED if style else OAK)
    for i in range(-w+10,w-8,27):lantern(f,i,16,0,False)
    roof(f,w+2,d+3,15,5,style,False)
def flowers(c,n=800):
    # Scatter only on still-open ground.
    zz,xx=np.where(c.mat==c.id[GRASS])
    for _ in range(n):
        i=c.r.randrange(len(xx));x=int(xx[i]);z=int(zz[i]);h=int(c.y[z,x])-c.low
        view=c.a[z,x]
        if not (0<=h<len(view)-3) or view[h+1] or view[h+2]:continue
        view[h+1]=c.key(c.r.choice(['short_grass','fern','dandelion','white_tulip','pink_tulip','lily_of_the_valley','cornflower']))
def lotus(c,x,z,y,rx,rz,n=20):
    for _ in range(n):
        u=c.r.randint(x-rx,x+rx);v=c.r.randint(z-rz,z+rz)
        c.box(u-1,y+1,v-1,u+1,y+1,v+1,'green_terracotta')
        if c.r.random()<.45:
            c.box(u-1,y+2,v,u+1,y+2,v,MAPLE)
            c.box(u,y+2,v-1,u,y+2,v+1,MAPLE)
            c.block(u,y+3,v,'pink_wool')
def incense(c,x,y,z):
    f=Frame(c,x,y,z)
    f.deck(10,7,1,PAV)
    for i in [-5,5]:
        for j in [-2,2]:f.stem(i,2,j,7,BRASS,1)
    for k in range(5):f.b(-6-k//2,6+k,-3-k//2,6+k//2,6+k,3+k//2,BRASS)
    f.b(-9,11,-6,9,11,6,TURQ);f.b(-7,11,-4,7,11,4,'soul_soil')
    for a in [-9,9]:f.stem(a,10,0,15,BRASS,1)
    for i in range(-5,6,2):f.stem(i,12,0,17+c.r.randrange(4),RED)
    for i in [-5,-3,-1,1,3,5]:f.p(i,11,6,GOLD)
def small_pavilion(c,x,y,z,style=0,r=12):
    f=Frame(c,x,y,z)
    f.deck(r+2,r+2,1,STEPS);f.deck(r+1,r+1,2,PAV)
    for i in [-r,r]:
        for j in [-r,r]:
            f.stem(i,3,j,16,RED if style else ELM,1);f.stem(i,3,j,4,IVORY,2)
            brackets(f,i,14,j,style)
            lantern(f,i,14,j+int(math.copysign(3,j)))
        f.b(i,15,-r,i,17,r,ELM);f.b(-r,15,i,r,17,i,ELM)
        f.b(i,3,-r+1,i,5,r-1,OAK)
    f.deck(r,r,18,CEDAR)
    roof(f,r+6,r+6,19,r+2,style)
def bridge(c,x,z,y,length,width,arch):
    """North to south flagstone arch bridge."""
    for d in range(-length,length+1):
        a=round(arch*(1-(d/length)**2))
        bottom=round((8+arch)*sqrt(max(0,1-(d/(length-4))**2)))-12
        c.box(x-width,y+bottom,z+d,x+width,y+a,z+d,STEPS)
        c.box(x-width,y+a,z+d,x+width,y+a,z+d,PAV)
        for i in [-width,width]:
            for h in [2,5]:c.block(x+i,y+a+h,z+d,IVORY)
            if d%7==0 or abs(d)==length:
                c.box(x+i-1,y+a+1,z+d-1,x+i+1,y+a+5,z+d+1,IVORY)
                c.block(x+i,y+a+6,z+d,STEPS)
            elif d%7==4:c.box(x+i,y+a+1,z+d,x+i,y+a+4,z+d,IVORY)
def deer(c,x,y,z,sign=1):
    # A life-sized pale stone deer, with branching antlers and folded ears.
    f=Frame(c,x,y,z,0 if sign>0 else 2)
    f.b(-7,1,-3,7,2,3,STEPS)
    f.b(-5,3,-2,5,3,2,PAV)
    for a in [-2,2]:
        for v in [-1,1]:f.stem(a,4,v,7,IVORY)
    f.b(-3,7,-1,3,8,1,IVORY)
    f.b(2,8,-1,3,11,1,IVORY);f.b(3,10,-1,5,11,1,WHITE)
    f.p(-4,9,0,WHITE)
    for a in [-1,1]:
        f.p(4,11,a,BLACK);f.p(2,12,2*a,IVORY)
        f.stem(3,12,a,14,'stripped_birch_log')
        f.p(2,13,a,'stripped_birch_log');f.p(4,14,a,'stripped_birch_log')

def academy():
    # Connected academies: ceremonial hall, private reading court, archive.
    c=Court(23828,4771,-304,-275,650,600,406,124)
    h=442
    c.lawn(-242,-199,270,107,h)
    c.lawn(-236,108,266,230,h)
    # Longitudinal splits, garden portals and stepped gables.
    for x in [-224,-77,77,249]:
        wall(c,x,-183,x,-89,h)
        wall(c,x,-69,x,2,h)
        wall(c,x,24,x,91,h)
    wall(c,-224,-183,249,-183,h)
    for x,u in [(-224,-177),(-131,-42),(42,135),(196,249)]:
        wall(c,x,91,u,91,h)
    for x in [-154,0,165]:
        c.path(x,225,x,-170,h,9)
        for side in [-1,1]:c.path(x+side*9,220,x+side*9,-166,h,0,STEPS)
    for z in [13,-79]:c.path(-224,z,248,z,h,7)
    hall(c,0,h,91,37,15,gate=True,name='白鹿洞书院')
    hall(c,0,h,-34,48,24,h=21,study=True,name='明伦堂')
    hall(c,0,h,-140,48,25,h=21,study=True,name='御书阁')
    # Side courts of the teaching compound.
    for sign,cx in [(-1,-154),(1,165)]:
        hall(c,cx,h,91,26,11,gate=True)
        hall(c,cx,h,-135,47,21,h=17,study=True)
        hall(c,cx+sign*46,h,-21,40,13,q=sign,study=True)
        promenade(c,cx-sign*48,h,-19,55,7,1)
        for a in [-1,1]:
            for z in [36,-56,-94]:
                tree(c,cx+a*24,h,z,27+c.r.randrange(8),c.r.choice(['sakura','cedar','oak']))
        for i in range(3):stone_lamp(c,cx-14,h,-71+63*i)
    for side in [-1,1]:
        promenade(c,side*63,h,-33,45,7,1)
        tree(c,side*41,h,33,42,'pine')
        tree(c,side*52,h,-94,30,'cedar')
        hedge(c,side*14,24,side*17,62,h)
        stone_lamp(c,side*14,h,63)
        stone_lamp(c,side*14,h,117)
        deer(c,side*32,h,61,-side)
    # Three bridges over the front brook with an irregular stone-bank profile.
    for x in range(-232,263):
        k=round(3*sin(x*.05)+4*sin(x*.037));w=16+round(3*sin(x*.075))
        for j in range(-w-4,w+5):
            z=153+k+j;d=abs(j)-w
            if d<=0:c.ground(x,z,h-6,'water')
            else:c.ground(x,z,h-6+d+(d>2),c.r.choice(['andesite','stone','mossy_cobblestone','tuff']))
    for x in [-154,0,165]:
        bridge(c,x,153,h,32,10,5)
        for i in [-1,1]:stone_lamp(c,x+i*13,h,188)
    c.path(-220,206,250,206,h,6,STEPS)
    for x in [-194,-100,-43,35,85,142,228]:
        tree(c,x,h,-174,c.r.randint(30,46),'cedar')
    for x in [-209,-117,-75,-38,48,91,130,210]:
        tree(c,x,h,187,c.r.randint(32,44),'willow' if x%2 else 'sakura')
        tree(c,x+3,h,112,c.r.randint(28,44),'oak')
    c.spawn('academy','白鹿洞书院',0,h,194,180,-5,'越过石拱桥，从白墙黛瓦之间步入明伦堂。')
    flowers(c,1550);c.soften(45);c.export()

def donglin():
    # The original survey has an axis about 14° east of south. Both ponds,
    # gatehouse, front hall and rear sanctuary follow that axis.
    c=Court(-11997+186,-31535-6,-368,-519,608,1100,422,180,14)
    # Stepped processional way and hand-laid retaining walls.
    for z in range(-422,526):
        h=458+int(np.clip(round((-z-45)/2.5),0,8))+int(np.clip(round((-z-218)/2.5),0,11))
        w=138 if z<192 else 92
        c.lawn(-w,z,w,z,h)
        c.lawn(-14,z,14,z,h,'smooth_stone')
        for i in [-13,13]:c.ground(i,z,h,STEPS)
    for z,r,y in [(-66,7,466),(-245,10,477)]:
        for side in [-1,1]:
            c.box(19*side,y-r-2,z,132*side,y,z,STEPS)
            fence(c,side*23,z,side*130,z,y)
            for i in range(1,5):
                stone_lamp(c,side*(22+23*i),y,z-5)
    c.path(-119,-181,119,-181,466,8)
    c.path(-108,-11,109,-11,458,8)
    c.path(-92,226,92,226,458,8)
    # Mapped width 135 × 91 at four blocks per metre.
    hall(c,0,477,-349,62,40,style=3,h=29,double=True,temple=True,name='大雄宝殿')
    for side in [-1,1]:
        promenade(c,side*108,477,-337,70,9,1,3)
        wall(c,side*130,-411,side*130,-246,477,'yellow_terracotta')
        hall(c,side*94,466,-144,50,23,q=side,style=3,h=20,temple=True)
        for z in [-381,-291,-260]:tree(c,side*81,477,z,44,'cedar')
        stone_lamp(c,side*51,477,-284)
        hedge(c,side*39,-289,side*60,-287,477)
        for z in [-199,-158,-99]:
            tree(c,side*46,466,z,46,'pine' if z!=-158 else 'cedar')
            stone_lamp(c,side*19,466,z-8)
    incense(c,0,477,-265)
    wall(c,-130,-410,130,-410,477,'yellow_terracotta')
    # Bell and drum pavilions framing the approach.
    for side in [-1,1]:
        small_pavilion(c,side*95,458,-19,style=3,r=16)
        if side<0:
            c.box(-98,9+458,-22,-92,458+14,-16,'waxed_oxidized_copper')
            c.box(-99,8+458,-23,-91,458+9,-15,BRASS)
            c.box(-96,458+14,-20,-94,458+18,-18,ELM)
        else:
            c.box(89,461,-21,101,465,-18,OAK)
            c.ball(95,469,-19,6,6,4,'red_terracotta',0)
            c.box(92,466,-15,98,472,-15,'smooth_sandstone')
        for z in [9,51,86,120,151]:
            tree(c,side*92,458,z,c.r.randrange(28,40),'willow' if z in (51,120) else 'cedar')
        c.lawn(side*14,24,side*77,118,458,PAV)
        c.lawn(side*17,27,side*74,115,456,'water')
        lotus(c,side*45,71,456,26,41,32)
        for xx in [15,76]:fence(c,side*xx,25,side*xx,117,458)
        for zz in [25,117]:fence(c,side*15,zz,side*76,zz,458)
        for zz in [20,121]:stone_lamp(c,side*20,458,zz)
    hall(c,11,458,173,39,21,h=20,style=3,gate=True,name='天王殿')
    c.path(11,207,11,132,458,7)
    for side in [-1,1]:
        for z in range(253,462,38):
            tree(c,side*41,458,z,c.r.randint(35,47),'cedar')
            stone_lamp(c,side*19,458,z)
        hedge(c,side*26,247,side*29,447,458)
        promenade(c,side*68,458,347,104,8,1,3)
    hall(c,4,458,495,78,14,h=21,style=3,gate=True,name='东林寺')
    c.spawn('donglin','东林寺',0,466,-112,180,-15,'沿松柏夹道拾级而上，穿过香炉旁的石台，进入大雄宝殿。')
    flowers(c,1400);c.soften(32);c.export()

def tower(c,x,y,z):
    """Seven tapered storeys with arched light openings and a real internal stair."""
    f=Frame(c,x,y,z)
    col=f.stem
    def sides(r):
        for u in range(-r*6//5-2,r*6//5+3):
            for v in range(-r,r+1):
                # Side-normal projection on the closest of the six faces.
                a=round(atan2(u,v)*3/pi)*pi/3
                l=u*sin(a)+v*cos(a)
                if l<=r+.49:yield u,v,int(l+.5),round(abs(u*cos(a)-v*sin(a))),a
    for u,v,l,t,a in sides(38):
        f.stem(u,1,v,2,PAV)
        if l<35:f.stem(u,3,v,4,'polished_diorite')
        if l<32:f.stem(u,5,v,6,STEPS)
        if 34<=l<=36 and t>=6:
            f.p(u,5,v,PAV)
            if l==35:f.p(u,8,v,IVORY)
            if t%8==0:f.stem(u,5,v,9,IVORY)
    base=6
    for lev,r in enumerate([26,25,23,22,20,19,17]):
        h=26-lev
        corner=round(r*.57735)
        # Set-back arch reveals and a band of corbelled masonry.
        for u,v,l,t,a in sides(r+5):
            if l>r:
                if l==r+1:col(u,base+h-7,v,base+h-5,STEPS)
                up=round(2.8*(max(0,t-corner+2)/5)**2)
                k=h-3-(l-r)//2
                col(u,base+k-2+up,v,base+k+up,TILE)
                if l>=r+5:
                    f.p(u,base+k+up,v,BLACK)
                    if t>=corner+2:f.p(u,base+k+up+1,v,'polished_andesite')
                continue
            if l>r-4:
                door=(lev==0 and abs(a)<.2)
                window=t<=(6 if door else 4)
                high=h-11
                m=base+high-int((t/(6 if door else 4))**2*3)
                if window:
                    if not door:col(u,base+1,v,base+4,STEPS)
                    col(u,m+1,v,base+h-8,IVORY)
                    f.p(u,m+1,v,'bricks')
                    if not door and t in [0,3] and l==r-2:col(u,base+5,v,m,ELM)
                else:
                    col(u,base+1,v,base+h-8,IVORY if t<corner-1 else 'bricks')
                    if t==5 and not door and l==r:f.stem(u,base+4,v,base+high-1,'bricks')
                col(u,base+h-7,v,base+h,PAV)
                if l==r:f.p(u,base+h-7,v,'bricks')
            elif l>=12:
                f.p(u,base,v,CEDAR)
                if lev==6:f.p(u,base+h,v,ELM)
            if r-4<=l<=r:
                f.p(u,base+h-3,v,TILE)
                f.p(u,base+h-1,v,'bricks')
            if r-5<=l<=r-4 and t<2:
                f.p(u,base+h-8,v,LAMP)
        # One turn per level. A landing to the side provides a route around
        # the stair's radial start/end seam without hitting a low ceiling.
        if lev<6:
            for u,v,l,t,a in sides(12):
                k=round(h*((atan2(u,v)/(2*pi))%1))
                if 4<=l<=11:f.p(u,base+k,v,CEDAR)
                if l<=4:col(u,base,v,base+h,ELM)
        else:
            for u,v,l,t,a in sides(12):
                if l<=4:col(u,base,v,base+h,ELM)
                elif l==12:f.p(u,base,v,CEDAR)
                else:
                    # Open a stairwell in the final landing for the preceding flight.
                    a=(atan2(u,v)/(2*pi))%1
                    if a<.42:f.p(u,base,v,CEDAR)
                f.p(u,base+h,v,TILE)
        base+=h
    for u,v,l,t,a in sides(18):
        d=round(13*(1-l/18)**1.33)
        col(u,base+d,v,base+1+d,TILE if t>1 else PAV)
    for i in range(10):
        k=(2+(i%2)) if i<6 else (1+(i%2))
        f.stem(0,base+13+i,0,base+13+i,BLACK if i%2 else GOLD,k)
    f.stem(0,base+23,0,base+26,GOLD)

def pagoda():
    c=Court(-13621,-31837,-281,-250,622,632,360,290)
    y=422
    c.lawn(-138,-168,226,274,y)
    c.path(0,274,0,-151,y,10)
    c.path(-130,116,217,116,y,7)
    c.path(-122,-75,210,-75,y,7)
    for i in [-62,62]:
        c.path(i,-75,i,116,y,5)
        for x in [-1,1]:
            for z in [-35,44]:tree(c,i+x*24,y,z,c.r.randint(28,42),'cedar' if x>0 else 'pine')
        for z in [155,211,240]:tree(c,i,y,z,c.r.randint(31,44),'oak' if z==155 else 'cedar')
        for z in [-71,71,146,240]:stone_lamp(c,i//4,y,z)
    for z in [148,190,223]:
        for x in (104,148,188):
            tree(c,x,y,z,35,'cedar' if x==148 else 'sakura')
    # Temple buildings sit to the east of the tower court.
    hall(c,146,y,-116,44,24,style=4,h=22,temple=True,name='西林寺')
    promenade(c,202,y,3,78,8,1,4)
    small_pavilion(c,140,y,37,style=4,r=12)
    c.path(140,-96,140,116,y,6)
    for j in [-32,5,68]:tree(c,175,y,j,32,'sakura' if j!=5 else 'oak')
    for z in [-142,-96,-51,0,52,97,147,200]:tree(c,-106,y,z,c.r.randint(29,42),'oak')
    for j in [-42,42]:
        c.path(0,j,j,j,y,5);c.path(j,0,j,j,y,5)
    for u in [-128,218]:wall(c,u,-160,u,256,y)
    wall(c,-128,-160,218,-160,y)
    wall(c,-128,256,-36,256,y);wall(c,36,256,218,256,y)
    hall(c,0,y,256,33,14,gate=True,h=17,style=4)
    tower(c,0,y,0)
    c.spawn('pagoda','西林寺塔',0,y,205,180,-22,'入塔后沿木梯回旋而上，在七层的拱窗旁远眺。')
    flowers(c,1100);c.soften(50);c.export()

def xiufeng():
    c=Court(2575,25180,-354,-320,700,712,278,232)
    # Cliff-backed axial temple. The path from the east turns across the
    # lower forecourt, and then climbs three terraces.
    h=337
    for z in range(-180,274):
        y=h+int(np.clip((-z+34)//2,0,13))+int(np.clip((-z-76)//2,0,22))+int(np.clip((-z-128)//2,0,22))
        w=143 if z>0 else (107 if z>=-76 else (90 if z>=-128 else 60))
        c.lawn(-66-w,z,-66+w,z,y)
        c.lawn(-74,z,-58,z,y,PAV)
        for u in [-78,-54]:c.ground(u,z,y,STEPS)
    for z,r,y in [(8,104,350),(-120,85,372),(-172,57,394)]:
        for i in [-1,1]:
            c.box(-66+i*14,y-18,z,-66+i*r,y,z,STEPS)
            fence(c,-66+i*14,z,-66+i*(r-2),z,y)
            stone_lamp(c,-66+i*19,y,z-2)
    hall(c,-66,350,-34,43,22,style=2,h=21,temple=True,name='秀峰寺')
    for i in [-1,1]:
        for z in [-59,-8]:tree(c,-66+i*81,350,z,43,'cedar')
        for z in [46,104,155,229]:
            stone_lamp(c,-66+i*17,h,z)
            tree(c,-66+i*37,h,z,c.r.randint(30,42),'sakura' if z==46 else 'pine')
        hedge(c,-66+i*25,63,-66+i*27,113,h)
        hedge(c,-66+i*25,152,-66+i*27,212,h)
    # Small mountain sanctuary with ochre walls on the eastern terrace.
    hall(c,36,h,78,33,15,q=1,style=2,h=18,temple=True)
    hall(c,-66,h,192,39,14,h=19,gate=True,style=2,name='开先寺')
    c.path(-194,137,60,137,h,7)
    c.path(-188,55,15,55,h,7)
    c.path(-193,257,49,257,h,6)
    promenade(c,-179,h,95,73,8,1,2)
    for k in range(6):
        t=-146+k*16
        c.box(t,338,147,t+8,340,151,PAV)
        c.box(t+1,341,148,t+7,352,150,'andesite')
        c.box(t,352,147,t+8,353,151,TILE)
        c.box(t+1,354,148,t+7,354,150,PAV)
    # Oval dragon pool and long reflection path, with dark rock outcrops
    # punctuating the retaining wall. Coping and stairs descend to the shore.
    c.lawn(78,24,265,275,327)
    for z in range(24,276):
        for x in range(78,110):
            t=(x-78)/31
            c.ground(x,z,337-round(10*t),PAV if abs(z-137)<7 else GRASS)
    for x in range(111,253):
        for z in range(55,235):
            d=((x-181)/65)**2+((z-144)/83)**2+.06*sin(z*.07+x*.08)+.06*sin(z*.1-x*.03)
            if d<.98:c.ground(x,z,324,'water')
            elif d<1.13:c.ground(x,z,c.r.randint(325,327),c.r.choice(['andesite','tuff','cobblestone',MOSS]))
    c.path(108,137,258,137,327,6)
    for i in range(114,258):
        y=327+round(6*sin((i-114)/144*pi))
        c.box(i,324,131,i,y,143,PAV)
        for v in [131,143]:
            c.block(i,y+4,v,RED)
            if i%9==0:c.box(i-1,313,v-1,i+1,y+6,v+1,ELM)
    for x,z in [(145,48),(100,69),(247,57),(143,238),(233,219),(230,245)]:tree(c,x,327,z,34,'willow')
    small_pavilion(c,181,333,137,style=2,r=11)
    c.box(169,324,125,193,333,149,STEPS)
    lotus(c,188,90,324,26,14,27);lotus(c,162,188,324,24,20,28)
    # Meandering side ascent, cypresses, tea shrubs and cliff boulders.
    for side in [-1,1]:
        c.path(-66,1,-66+side*60,1,350,5)
        c.path(-66+side*60,1,-66+side*60,-69,350,5)
        c.path(-66+side*60,-69,-66,-69,350,5)
        for i in range(5):
            x=-66+side*(31+9*i);z=-92-6*i
            v=c.top(x,z)
            if v:
                tree(c,x,v,z,c.r.randrange(27,41),'cedar')
                c.ball(x-4,v,z+6,7,4,6,'andesite',.18)
        for i in range(3):
            x=-66+side*(35+8*i);z=-167+8*i
            v=c.top(x,z)
            if v:
                tree(c,x,v,z,27,'pine')
                c.ball(x-3,v,z+5,6,5,5,'mossy_cobblestone',.16)
    for i in range(9):
        x=-177+i*11
        tree(c,x,h,227+(i%2)*10,c.r.randint(30,48),'cedar')
    for i in [91,106,219,244]:
        for j in [36,252]:
            tree(c,i,c.top(i,j),j,c.r.randint(26,36),'cedar')
    small_pavilion(c,-66,394,-177,style=1,r=13)
    c.spawn('xiufeng','秀峰寺',-66,h,92,180,-15,'沿石阶上行看朱殿，向东过廊可到水上凉亭。')
    flowers(c,1050);c.soften(49);c.export()

def build():
    academy()
    donglin()
    pagoda()
    xiufeng()
