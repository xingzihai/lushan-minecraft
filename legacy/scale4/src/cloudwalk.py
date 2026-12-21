"""Roadside planting for the five western walks. Coordinates local to west.py."""
from draw import *
from math import cos,sin,sqrt,pi,hypot
from collections import defaultdict

R=random.Random(72941)
FIR,OAK,HOLLY,AZ,BLOOM=[k+'_leaves:persistent=true' for k in
    ('spruce','oak','dark_oak','azalea','flowering_azalea')]
MOSS='moss_block'
PINE='spruce_wood'
ROCK=('stone','andesite','tuff','andesite','stone','smooth_basalt','tuff','stone')

class Verge:
    """Read the actual shoulders, including the cuts made by the stairs.
    Do not plant in the stair footprints, on railings or in the sightlines
    reserved below. The woody canopy can overhang above three metres.
    """
    def __init__(self,ops,x,z):
        self.x=x
        self.z=z
        self.base={}
        self.keep=set()
        self.data=defaultdict(dict)
        selected=ops[(abs(ops['f0']-x)<=180)&(abs(ops['f2']-z)<=167)]
        for i,h,j,k,_,l,b in selected.tolist():
            for u in range(i-x,k+1-x):
                for v in range(j-z,l+1-z):
                    self.base[u,v]=h
                    if i!=k or j!=l:self.keep.add((u,v))

    def reserve(self,x,z,u,v):
        self.keep.update((i,j) for i in range(x,u+1) for j in range(z,v+1))

    def p(self,x,y,z,b):
        i,j,h=round(x),round(z),round(y)
        g=self.base.get((i,j))
        if g is None or g>h or ((i,j) in self.keep and h<=g+12):return
        self.data[i,j][h]=b

    def ship(self):
        for (i,j),blocks in self.data.items():
            low=None
            for h,b in sorted(blocks.items()):
                if low is not None and (b!=prev or high+1!=h):
                    box(self.x+i,low,self.z+j,self.x+i,high,self.z+j,prev)
                    low=None
                if low is None:low=h
                high,prev=h,b
            box(self.x+i,low,self.z+j,self.x+i,high,self.z+j,prev)

    def turf(self,x,z,a,b,fall=False):
        for u in range(-a,a+1):
            for v in range(-b,b+1):
                i,j=x+u,z+v
                y=self.base.get((i,j))
                if y is None or (i,j) in self.keep:continue
                d=(u/a)**2+(v/b)**2+.18*sin(.5*i+.35*j)+.13*cos(.94*j-.4*i)
                if d>R.uniform(.76,1.17):continue
                self.p(i,y,j,R.choice((MOSS,MOSS,'podzol','grass_block','rooted_dirt')))
                if R.random()<.4:
                    self.p(i,y+1,j,R.choice(('fern','short_grass','moss_carpet','moss_carpet',
                                              'brown_carpet' if fall else 'fern')))

    def stone(self,x,z,a,h,b):
        # Inclined jointing planes with a broken, moss-covered crest.
        y=self.base[x,z]
        tilt=R.choice((-1,1))
        for u in range(-a,a+1):
            for v in range(-b,b+1):
                i,j=x+u,z+v
                g=self.base.get((i,j))
                if g is None or (i,j) in self.keep or abs(y-g)>h+4:continue
                d=(abs(u+.23*v)/a)**2.5+(abs(v)/b)**2.5+.075*sin(i*1.45+j)
                if d>=1:continue
                top=y+round(h*(1-d)**.47+.22*u*tilt-v*.13)
                if top<g:continue
                for k in range(g,top+1):
                    layer=(k-y+round(.29*u*tilt+.13*v+.65*sin(.55*v)))%13
                    mat=ROCK[layer%8]
                    if layer in (3,10) and R.random()<.7:mat='mossy_cobblestone'
                    if k==top and sin(i*.6+j*.38)+R.uniform(-1,1)>.45:
                        mat=MOSS
                        if R.random()<.44:self.p(i,k+1,j,R.choice(('moss_carpet','fern')))
                    self.p(i,k,j,mat)
                self.base[i,j]=top

    def drift(self,x,z,a,b,h=4,flower=1):
        # Broken clusters of petals with their lightest colours on the rim.
        for u in range(-a,a+1):
            for v in range(-b,b+1):
                i,j=x+u,z+v
                y=self.base.get((i,j))
                if y is None or (i,j) in self.keep:continue
                d=(u/a)**2+(v/b)**2+.16*sin(.64*i-.38*j)+R.uniform(-.1,.1)
                if d>=1:continue
                top=y+max(1,round(h*sqrt(1-d)+.6*sin(j*.8)+R.uniform(-.7,.7)))
                signal=sin(i*1.3+j*.3)+cos(j*1.45-i*.4)
                for k in range(y+1,top):
                    self.p(i,k,j,R.choice((HOLLY,OAK,AZ,AZ)))
                leaf=R.choice((AZ,OAK,AZ,BLOOM) if flower else (OAK,FIR,HOLLY))
                if flower and signal>R.uniform(.25,1.5):
                    leaf=R.choice((BLOOM,'red_wool','red_wool','magenta_wool') if flower==1
                                   else (BLOOM,'pink_wool','pink_wool','cherry_leaves:persistent=true'))
                    if signal>1.63:self.p(i,top+1,j,'pink_wool' if flower==1 else 'white_wool')
                self.p(i,top,j,leaf)

    def limb(self,a,b,r,t):
        n=max(1,round(max(abs(u-v) for u,v in zip(a,b))*1.5))
        for k in range(n+1):
            x,y,z=[u+(v-u)*k/n for u,v in zip(a,b)]
            size=r+(t-r)*k/n
            s=int(size)
            for i in range(-s,s+1):
                for j in range(-s,s+1):
                    for v in range(-s,s+1):
                        if i*i+j*j+v*v<=size*size:self.p(x+i,y+v,z+j,PINE)

    def pad(self,x,y,z,a,b,h):
        # Round the origin once. Rounding half-block branch heights afresh
        # for every leaf can leave a gap at every other level.
        x,y,z=map(round,(x,y,z))
        for u in range(-a,a+1):
            for v in range(-b,b+1):
                d=(u/a)**2+(v/b)**2+.11*sin(u*.8+v*.75)+R.uniform(-.1,.18)
                if d>=1:continue
                k=round(h*sqrt(1-d))
                for i in range(-k,k+1):
                    self.p(x+u,y+i+round(.5*sin(v)+.35*cos(u)),z+v,R.choice((FIR,FIR,FIR,HOLLY)))

    def pine(self,x,z,angle,H=35,lean=16):
        """A crooked trunk, fan-shaped branchlets and separate cloud-like sprays."""
        y=self.base[x,z]
        def pt(a,b,c):
            return (x+a*cos(angle)-c*sin(angle),y+b,z+a*sin(angle)+c*cos(angle))
        chain=[pt(0,0,0),pt(1,6,-1),pt(lean*.43,H*.38,1),pt(lean*.37,H*.6,3),
               pt(lean*.85,H*.75,-1),pt(lean*.8,H*.91,-1),pt(lean,H,1)]
        limbs=[]
        for i in range(6):
            a=i*1.047
            r=R.randint(6,10)
            u=x+round(r*cos(a));v=z+round(r*sin(a))
            g=self.base.get((u,v),y)
            if abs(g-y)<8:limbs.append(((x,y+4,z),(u,g,v),1.45,.4))
            limbs.append((chain[i],chain[i+1],2.6-i*.33,2.3-i*.33))
        for i,offset,length in [(2,.12,21),(3,2.66,16),(3,-1.6,10),(4,-.8,14),(5,1.7,12)]:
            a=angle+offset+R.uniform(-.32,.32)
            lx,ly,lz=chain[i]
            length*=H/37
            mid=(lx+length*cos(a)*.55,ly+2,lz+length*sin(a)*.55)
            end=(lx+length*cos(a),ly+1,lz+length*sin(a))
            limbs.extend([(chain[i],mid,1.55,1.1),(mid,end,1.12,.65)])
            for j in (-1,0,1):
                q=a+j*1.9
                tip=(end[0]+5*cos(q),end[1]+R.randint(2,5),end[2]+5*sin(q))
                limbs.append((end,tip,.75,.4))
                self.pad(*tip,R.randint(5,8),R.randint(4,7),R.randint(1,2))
        self.pad(*chain[-1],8,7,3)
        for args in limbs:self.limb(*args)

    def lantern(self,x,z):
        # A squat stone lantern with an amber core and a patinated copper cap.
        y=self.base[x,z]
        for i in range(-2,3):
            for j in range(-2,3):
                r=max(abs(i),abs(j))
                if abs(i)+abs(j)>3:continue
                g=self.base.get((x+i,z+j),y)
                for v in range(g,y+2):self.p(x+i,v,z+j,'mossy_stone_bricks')
                if r<2:
                    self.p(x+i,y+2,z+j,'polished_tuff')
                    for h in (5,9):self.p(x+i,y+h,z+j,'chiseled_stone_bricks')
                    if i*j:
                        for h in (6,7,8):self.p(x+i,y+h,z+j,'polished_blackstone_wall')
                self.p(x+i,y+10,z+j,'waxed_weathered_cut_copper_slab' if r==2 else 'waxed_weathered_cut_copper')
        for h in (3,4):self.p(x,y+h,z,'polished_basalt')
        for h in (6,7,8):self.p(x,y+h,z,'ochre_froglight')
        self.p(x,y+11,z,'waxed_oxidized_copper')
        self.p(x,y+12,z,'polished_blackstone_wall')


def valley(ops):
    a=Verge(ops,-4682,-17570)
    a.reserve(-15,31,11,57)
    a.reserve(-15,-32,11,30)
    a.reserve(16,-5,25,10)
    for args in [(-28,16,15,21),(23,23,10,18),(-32,48,12,7),(-79,75,30,9),(81,50,23,8)]:
        a.turf(*args)
    for args in [(-28,8,10,9,8),(-22,16,7,5,7),(-36,37,8,4,6),(27,30,9,7,6),
                 (16,36,5,3,6),(-84,79,12,11,8),(-65,76,7,4,6),(55,58,7,6,4)]:
        a.stone(*args)
    for args in [(-19,28,5,9,5),(-25,22,8,6,5,2),(-17,14,4,7,3),(-34,4,6,6,4,0),
                 (17,16,5,8,5,2),(22,23,8,6,6),(16,28,4,7,4),(26,36,6,5,3,0),
                 (-31,47,9,5,4),(-54,74,9,5,5),(-72,76,12,6,4,2),(-94,85,10,6,4),
                 (42,55,8,6,4),(64,55,8,5,5,2)]:
        a.drift(*args)
    a.pine(-26,10,-.42,37,21)
    a.pine(-93,75,3.84,42,14)
    a.lantern(-19,38)
    a.ship()


def grotto(ops):
    a=Verge(ops,-6356,-15790)
    a.reserve(-80,-13,0,13)
    a.reserve(-58,-50,-46,54)
    a.reserve(-78,35,-72,41)
    a.reserve(-16,14,0,34)
    a.reserve(-65,43,-63,46)
    for args in [(-38,-25,13,9),(-28,25,13,11),(-70,31,11,8),(-81,75,11,18)]:
        a.turf(*args)
    for args in [(-34,-25,9,9,9),(-27,-19,8,5,4),(-26,27,8,8,9),(-32,21,8,4,5),
                 (-68,26,8,6,6),(-78,74,7,5,7),(-79,61,11,6,5)]:
        a.stone(*args)
    for args in [(-40,-19,6,5,4,0),(-33,-17,7,4,4,2),(-29,19,6,4,4),(-72,20,7,6,3,0),
                 (-79,68,7,7,4,0),(-83,80,8,8,6,2),(-39,-77,6,14,6,0)]:
        a.drift(*args)
    # Leaves hang from the rock lip; preserve all three engraved glyphs.
    for side in (-1,1):
        for j in range(21,59):
            if R.random()<.27:continue
            k=39 if j<=31 else max(42,round(50+8*sin(.102*j*side)+2*cos(.52*j)))
            dx=-22 if j<=31 else -21
            if j<=31:a.p(dx,3821+k,j*side,FIR)
            reach=R.randint(3,7)+round((.5+.5*sin(.49*j))*17)
            for h in range(reach):
                a.p(dx-1,k+3821-h,j*side,OAK if h%3 else FIR)
                if h<reach*.67 and R.random()<.62:a.p(dx-2,k+3821-h,j*side,HOLLY)
    a.lantern(-38,18)
    # West-facing offering niche in the little mound at the north jamb.
    # A stepped recess, stone shelf, amber lamp and narrow slate drip cap.
    for v in range(-3,4):
        for k in range(1,8):
            inside=abs(v)<=1 and 3<=k<=6-abs(v)
            mat='tuff_bricks' if k!=2 else 'polished_andesite'
            for i in range(-40,-35):
                a.data[i,-25+v][3821+k]='air' if inside and i<-36 else mat
        for i in range(-41,-35):
            a.data[i,-25+v][3829]='deepslate_tile_slab' if i==-41 else 'deepslate_tiles'
    for k in (3,4):a.data[-38,-25][3821+k]='ochre_froglight'
    a.data[-38,-25][3826]='polished_blackstone_slab'
    a.p(-41,3823,-25,'polished_tuff')
    a.pine(-68,50,-2.86,40,18)
    a.ship()


def cliff(ops):
    a=Verge(ops,-9384,-13525)
    a.reserve(-78,-12,-31,12)
    a.reserve(-35,-1,-22,86)
    a.reserve(-42,28,-36,35)
    a.reserve(-49,24,-46,27)
    a.turf(-51,35,12,20)
    a.turf(-34,-28,9,14)
    for args in [(-56,32,7,8,10),(-53,19,6,4,5),(-51,48,10,4,6),(-34,-22,6,8,7),
                 (-45,73,7,8,11),(-14,43,8,4,10)]:
        a.stone(*args)
    for args in [(-55,16,7,4,4,2),(-60,28,4,7,4,0),(-37,-17,5,4,4),(-45,43,7,7,5,0),
                 (-16,35,5,12,5,2),(-45,66,8,7,4),(-54,-38,7,6,4)]:
        a.drift(*args)
    a.pine(-55,30,-2.36,34,24)
    a.pine(-14,56,2.1,38,15)
    a.lantern(-40,58)
    a.ship()


def bridge(ops):
    # Restrict planting to the backs of the two masonry abutments. Leave
    # the suspension cables, timber span and stream untouched.
    for x,z,d in [(-10732,-11835,1),(-10569,-11477,-1)]:
        a=Verge(ops,x,z)
        a.keep.clear()
        a.reserve(-9,-13,9,13)
        a.keep.update((i,j) for i,j in a.base if abs(i*.91-j*.414)<11)
        for u,v in [(-18,-5),(8,-17)]:
            a.reserve(u*d-2,v*d-2,u*d+2,v*d+2)
        for i,j,r,s in [(14,-16,5,4),(-22,-7,3,4),(-17,-12,5,4)]:
            i*=d;j*=d
            a.turf(i,j,r,s)
            a.stone(i,j,r-1,4,s-1)
            a.drift(i,j,r,s,3,0 if i<0 else 2)
        a.ship()


def grove(ops):
    a=Verge(ops,-4760,-10149)
    a.reserve(-12,29,2,102)
    a.reserve(-19,-12,6,42)
    a.reserve(75,5,81,11)
    for args in [(-29,66,17,9),(17,68,14,10),(-52,57,13,10),(53,65,25,7),
                 (-86,62,22,7),(-37,18,14,13),(19,20,12,10),(89,9,6,15)]:
        a.turf(*args,fall=True)
    for args in [(-27,65,11,7,7),(-18,69,5,3,5),(17,66,8,5,8),(29,67,8,3,6),
                 (-48,61,8,4,6),(-39,13,11,5,9),(23,22,9,6,6),(62,66,8,6,6),
                 (-83,58,13,5,9),(83,13,7,6,8)]:
        a.stone(*args)
    for args in [(-20,62,7,6,3,0),(10,68,7,6,4,0),(27,66,7,6,4,0),(-45,66,8,6,4,0),
                 (-32,24,6,5,5,0),(29,25,7,5,4,0),(-81,64,9,5,5,0),(70,63,10,5,4,0)]:
        a.drift(*args)
    a.pine(-32,64,-2.24,43,18)
    a.pine(24,65,-.54,34,21)
    a.pine(-79,61,-.25,38,17)
    a.lantern(-18,55)
    a.lantern(10,59)
    # Windswept gold under the ginkgo; a few stray leaves cross the flagstones.
    for i in range(-31,18):
        for j in range(-9,40):
            if (i,j) in a.data or (i,j) in a.keep and abs(i+8)>12:continue
            if R.random()<(.07+.12*sin(.41*i+.25*j)+.08*cos(.77*j-.17*i))*(40-j)/45:
                a.p(i,3634,j,R.choice(('yellow_carpet','yellow_carpet','orange_carpet')))
    a.ship()


def build():
    R.seed(72941)
    ops=np.fromfile('gen/west.ops',dtype='>i4,'*6+'>u2')
    surfaces=ops[ops['f4']==-9999]
    for site in (valley,grotto,cliff,bridge,grove):
        site(surfaces)
