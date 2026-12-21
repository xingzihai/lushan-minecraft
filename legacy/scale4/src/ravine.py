"""Lower ledges, glens and spring-fed cuts in the existing two gorge walks."""
from draw import *
from falls import Gorge, hsh, leaves
from math import cos,sin,hypot,sqrt

class Walk(Gorge):
    def margin(self):
        # Compute the cut relative to the *actual* graded walk, including its turns.
        # Keep the outside of every switchback separate from the next flight below.
        self.terrain()
        self.trails()
        self.rng=random.Random(7960+int(self.big))
        r=self.rng
        self.banks={}
        for (x,z) in self.rail:
            h=self.track[x,z][0]
            for a in range(-14,15):
                for b in range(-14,15):
                    p=x+a,z+b
                    if p in self.track:continue
                    d=a*a+b*b
                    if d<=196 and (p not in self.banks or d<self.banks[p][0]):
                        self.banks[p]=d,h
        # Small shaded pools sit against the inside wall of several bends.
        # (rail point, outward normal, height of the split in the rock)
        springs=([(373,-68,0,-1,18),(271,-149,0,-1,29),(217,-68,1,0,21),
                  (149,-62,0,-1,25),(201,-115,0,-1,14)] if self.big else
                 [(97,-93,0,-1,17),(-30,-124,1,0,13),(3,-93,0,-1,21),(86,12,1,0,18)])
        self.wells={}
        for u,v,du,dv,drop in springs:
            h=self.track[u,v][0]
            for a in range(-8,9):
                for b in range(1,13):
                    p=u+du*b-dv*a,v+dv*b+du*a
                    if p in self.track:continue
                    self.wells[p]=(a,b,h,drop)
        # Replace planar, near vertical sides by diverging seams and shelves.
        touched={}
        for (u,v),(sq,h) in self.banks.items():
            i,j=u-self.a,v-self.c
            if self.wet[i,j]:continue
            d=sqrt(sq)
            y=self.ground(u,v)
            s=sin(.17*u+.14*v)+.66*cos(.40*v-.25*u)+.36*sin(.66*u+.28*v)
            t=max(0,d+.93*s+.43*self.ripple[i,j])
            top=h+round(-2+t*.53+t**2*.19+max(0,t-6)**2*1.38)
            z=min(y,top)
            if d<=8 and y>h-5:
                z+=round(max(0,2.8*s)*max(0,1-abs(d-3)/5))
            if (u,v) in self.wells:
                a,b,w,drop=self.wells[u,v]
                depth=hypot(a/5.4,(b-4)/3.1)
                if depth<1:z=w-2
                elif b<8:z=w+round(1+2.6*(depth-1)+s*1.25)
                else:
                    crest=w+drop+round(1.7*s+2*sin(a)+.5*(b-8))
                    z=round(crest+(z-crest)*min(1,(b-8)/4))
                if b==8 and abs(a)<2:z=w+drop
            if z==y and d>7:continue
            if z<y:
                self.solid(u,z+1,v,u,y+2,v,'air')
            elif z>y:self.solid(u,y,v,u,z,v,'tuff')
            self.y[i,j]=z
            touched[u,v]=z
        # Layer the exposed front as well as the cap, with vertical wet streaks.
        for (u,v),z in touched.items():
            joint=sin(.54*u+.48*v)+.61*sin(.14*u-.31*v)
            low=min(self.ground(u+a,v+b) for a,b in ((1,0),(0,1),(-1,0),(0,-1)))
            for y in range(low+1,z):
                band=(y+.19*u+.31*v+sin(.3*v+.2*u)*2)%14
                b='deepslate' if joint>1.19 else 'tuff' if band<5 else 'andesite' if band<10 else 'stone'
                if band<1 and joint<-.83:b='diorite'
                if z-y<=3 and joint>.05:b='mossy_cobblestone'
                self.pt(u,y,v,b)
            moss=joint+.52*sin(.22*u+.12*v)>-.27
            p=u,v
            if p in self.wells:
                a,b,w,drop=self.wells[p]
                if z==w-2 and b<8:
                    self.pt(u,z,v,r.choice(['dark_prismarine','tuff','clay','andesite']))
                    self.pt(u,z+1,v,'cyan_stained_glass')
                    self.pt(u,z+2,v,'light_blue_stained_glass' if r.random()<.13 else 'cyan_stained_glass')
                    continue
                if abs(a)<=3 and b>4:continue
            self.pt(u,z,v,'moss_block' if moss else r.choice(['andesite','tuff','mossy_cobblestone']))
            if moss and r.random()<.52:
                self.pt(u,z+1,v,r.choice(['fern']*5+['moss_carpet']*3+['lily_of_the_valley','short_grass']))
            if moss and r.random()<.23:
                for a in range(-2,3):
                    for b in range(-2,3):
                        x,t=u+a,v+b
                        if (x,t) in self.track or (x,t) in self.wells:continue
                        gap=z-self.ground(x,t)
                        if gap<0 or a*a+b*b>r.randint(2,6):continue
                        length=min(gap,r.randint(2,10) if gap>=4 else 0)
                        self.solid(x,z+1-length,t,x,z+1+r.randrange(2),t,r.choice(leaves[1:4]))
        for u,v,du,dv,drop in springs:
            # Braids emerge beneath a projecting lip; stained glass never flows.
            h=self.track[u,v][0]
            def at(a,y,b,block):
                self.pt(u+du*b-dv*a,h+y,v+dv*b+du*a,block)
            for a in range(-3,4):
                for y in range(1,drop+1):
                    at(a,y,8,'deepslate' if abs(a)<2 else 'mossy_cobblestone')
                at(a,drop+1,8,'moss_block' if abs(a)>1 else 'cyan_stained_glass')
                if abs(a)>1:
                    for y in range(drop-r.randint(2,8),drop+2):at(a,y,7,leaves[2])
            for y in range(drop+1):
                t=y/drop
                front=7-round(2*sqrt(1-t))
                for a in (-1,0,1):
                    if a==1 and .24<t<.63:continue
                    for b in range(front,8):at(a,y+1,b,'cyan_stained_glass')
                    if a==0 or r.random()<.74:at(a,y+1,front,'light_blue_stained_glass')
                    if a==-1 and .24<t<.8 and r.random()<.55:at(a,y+1,front,'white_stained_glass')
            for a in range(-3,4):
                for b in (3,4,5):
                    if r.random()<.50:at(a,0,b,'white_stained_glass' if abs(a)<2 else 'light_blue_stained_glass')
            at(0,-1,5,'sea_lantern')
    def shade(self):
        # Low, asymmetric crowns leaning across the tread. Enforce headroom on
        # each cell along a rising flight, including the 4x player's shoulders.
        r=self.rng
        def plant(x,y,z,b):
            p=x,z
            if p in self.track:
                h,k=self.track[p]
                if k!='path' or y<h+14:return
            elif y<self.ground(x,z):return
            if p in self.wells and y<sum(self.wells[p][2:])+3:return
            self.pt(x,y,z,b)
        def limb(start,end,b):
            n=max(abs(a-c) for a,c in zip(start,end))
            for i in range(n+1):plant(*(round(a+(c-a)*i/max(n,1)) for a,c in zip(start,end)),b)
        trees=([(395,-71,0,1),(384,-55,0,-1),(362,-72,0,1),(348,-85,0,1),
                (317,-96,-1,0),(298,-130,1,0),(283,-152,0,1),(258,-136,0,-1),
                (235,-131,1,0),(231,-100,-1,0),(190,-118,0,1),(148,-110,0,1),
                (213,-49,0,-1),(188,-65,0,1),(171,-49,0,-1),(133,-65,0,1),
                (122,-66,0,1)] if self.big else
               [(-43,-130,1,0),(-27,-111,-1,0),(-45,-93,1,0),(-19,-96,0,1),
                (14,-96,0,1),(84,-96,0,1),(81,-80,0,-1),(91,-70,1,0),
                (107,-81,-1,0),(107,-58,-1,0),(123,-45,-1,0),(107,15,1,0),
                (108,32,1,0),(89,26,-1,0),(76,-9,0,1)])
        for x,z,dx,dz in trees:
            if (x,z) in self.track:continue
            h=self.ground(x,z)
            y0=self.banks[x,z][1]
            if h<y0-30:continue
            wood=r.choice(['dark_oak_wood','oak_wood','spruce_wood'])
            top=max(y0+22,h+r.randint(18,29))
            for y in range(h,top):
                t=(y-h)/(top-h)
                u=x+round(5*t*t*dx+sin(6*t)*dz)
                v=z+round(5*t*t*dz+sin(6*t)*dx)
                plant(u,y,v,wood)
                if t<.76:
                    plant(u-dx,y,v-dz,wood)
                    if t<.36:plant(u+dz,y,v+dx,wood)
            leaf=r.choice([leaves[0],leaves[1],leaves[2]]) if self.big else r.choice(leaves[1:4])
            for k in range(9):
                angle=k*2.4+.35
                arm=r.randrange(5,11)
                a,b=u+round(arm*cos(angle)),v+round(arm*sin(angle))
                c=top+k-5
                limb((u,top-6,v),(a,c,b),wood)
                radius=r.randrange(4,8)
                for i in range(-radius,radius+1):
                    for j in range(-radius,radius+1):
                        thick=1-(i*i+j*j)/radius**2+.14*r.uniform(-1,1)
                        if thick<0:continue
                        depth=round(sqrt(thick)*r.choice([2,3,4]))
                        fringe=r.randint(2,6) if r.random()<.055 else 0
                        for y in range(c-depth-fringe,c+depth+1):
                            mat=leaf
                            if not self.big and k in (2,5) and y>=c+depth-1:mat='flowering_azalea_leaves:persistent=true'
                            plant(a+i,y,b+j,mat)
    def path(self):
        for (u,v),(h,kind) in self.track.items():
            if kind!='path' or (u,v) in self.rail:continue
            q=hsh(u,v)
            edge=any((u+a,v+b) in self.rail for a,b in [(1,0),(0,1),(-1,0),(0,-1)])
            wet=sin(.27*u+.22*v)+.67*cos(.13*u-.48*v)+.32*sin(h*.9)
            if edge:
                mat='mossy_stone_bricks' if wet>-.2 else 'polished_tuff'
            elif wet>1:
                mat='tuff_bricks' if q%5 else 'polished_tuff'
            elif wet<-.95:mat='andesite' if q%6 else 'cracked_stone_bricks'
            elif q%9==0:mat='polished_andesite'
            else:continue
            self.pt(u,h,v,mat)
        # Under-eave waylights on short cantilevered timber brackets; the
        # support occupies an existing baluster, never the walkable lane.
        for u,v in ([(381,-58),(368,-68),(303,-139),(258,-149),(248,-118),
                     (209,-83),(160,-52),(134,-62)] if self.big else
                    [(104,-68),(94,-80),(-40,-113),(13,-93),(120,28),(86,25)]):
            if (u,v) not in self.rail:continue
            dx,dz=self.rail[u,v]
            floor=self.track[u,v][0]
            h=1+max(self.track.get((u-i*dx,v-i*dz),(floor,))[0] for i in range(4))
            self.solid(u,floor+4,v,u,h+12,v,'dark_oak_wood')
            self.pt(u,floor+5,v,'polished_blackstone')
            self.beam(u+dx,h+12,v+dz,u-3*dx,h+12,v-3*dz,'spruce_wood')
            self.pt(u-dx,h+11,v-dz,'dark_oak_wood')
            self.pt(u,h+13,v,'polished_blackstone_slab')
            self.pt(u-2*dx,h+11,v-2*dz,'chain')
            self.pt(u-2*dx,h+10,v-2*dz,'lantern:hanging=true')
    def shore(self):
        r=self.rng
        # Low islands along the edge of the plunge pools. Keep the central
        # spindrift and the original line of sight from both balconies clear.
        for u,v in ([(80,-46),(90,-45),(103,-23),(126,-17),(135,-10),(147,1),
                     (96,63),(65,76),(116,58)] if self.big else
                    [(58,-14),(46,-21),(35,-33),(64,72),(78,71),(103,78),(98,65)]):
            for i in range(6):
                x,z=u+r.randint(-6,6),v+r.randint(-5,5)
                if (x,z) in self.track:continue
                y=self.ground(x,z)
                if abs(y-self.base)>10:continue
                radius=r.randint(3,7)
                for a in range(-radius,radius+1):
                    for b in range(-radius,radius+1):
                        p=x+a,z+b
                        if p in self.track:continue
                        depth=1-(a/radius)**2-(b/radius)**2+.11*sin(a+b)
                        if depth<=0:continue
                        high=y+round(sqrt(depth)*radius*.75)
                        low=self.ground(*p)
                        if low>high:continue
                        stone='tuff' if a+b<1 else 'andesite'
                        self.solid(p[0],low-3,p[1],p[0],high,p[1],stone)
                        if depth>.35 and sin(p[0]*.45+p[1]*.36)>.05:
                            self.pt(p[0],high,p[1],'moss_block')
                            if r.random()<.2:self.pt(p[0],high+1,p[1],'fern')
def build():
    for big in (True,False):
        walk=Walk(big)
        walk.margin()
        walk.shore()
        walk.shade()
        walk.path()
