"""Quarter-metre trail and cataract models. Heights are WGS terrain elevations x4.
Local u goes in the downstream direction, +v goes to the visitor's left
when facing upstream. All ledges, vegetation and boardwalks are static.
"""
from draw import *
from scipy.interpolate import PchipInterpolator
from math import sin, cos, pi, sqrt, hypot, atan2, degrees

def ramp(x, a, b):
    t = np.clip((x-a)/(b-a), 0, 1)
    return t*t*(3-2*t)

def curve(u, pairs):
    x,z = zip(*pairs)
    return PchipInterpolator(x,z)(np.clip(u,x[0],x[-1])).astype(np.float32)

def noise(shape, p, rng, aspect=1.):
    m,n = shape
    g=rng.standard_normal((int(m/p)+3, int(n/p/aspect)+3), dtype='f')
    return ndi.zoom(g,(m/g.shape[0],n/g.shape[1]),order=3,mode='reflect')

def native_surface(g):
    """Same Catmull-Rom, road cut, water and noise as the live generator."""
    import subprocess, tempfile, os
    source="""
import lu.Terrain;
import java.io.*;
class RiverBank {
    public static void main(String[] argv)throws Exception{
        int[] r=java.util.Arrays.stream(argv).mapToInt(Integer::parseInt).toArray();
        var out=new DataOutputStream(new BufferedOutputStream(System.out));
        Terrain.Column col=new Terrain.Column();
        for(int u=r[2];u<=r[3];u++)for(int v=r[4];v<=r[5];v++){
            col.sample(r[0]+(r[6]==1?u:-v),r[1]+(r[6]==1?v:u),true);
            out.writeShort(col.y);out.writeByte(col.b);
        }
        out.flush();
    }
}"""
    with tempfile.TemporaryDirectory() as tmp:
        script=Path(tmp)/'RiverBank.java'
        script.write_text(source)
        cp=os.pathsep.join(['build','build/mod'])
        raw=subprocess.check_output(['java','-Xmx520m','-XX:ActiveProcessorCount=1',
            '-cp',cp,str(script),*map(str,(g.x0,g.z0,g.a,g.b,g.c,g.d,int(g.big)))])
    vals=np.frombuffer(raw,dtype=[('h','>i2'),('mat','u1')]).reshape(g.b-g.a+1,g.d-g.c+1)
    return vals['h'].astype('f'),vals['mat']==19

def hsh(u,v,y=0):
    a=(u*1234591+v*96949+y*198529)&0xffffffff
    a=((a^(a>>16))*0x7feb352d)&0xffffffff
    return (a^(a>>15))&0xffff

rock=('andesite','stone','stone','andesite','tuff','stone','stone','polished_andesite',
      'andesite','light_gray_terracotta','cobblestone','mossy_cobblestone','gravel','moss_block',
      'grass_block','podzol','coarse_dirt','water','diorite','clay','tuff','andesite')
leaves=('spruce_leaves:persistent=true','oak_leaves:persistent=true','dark_oak_leaves:persistent=true',
        'azalea_leaves:persistent=true','birch_leaves:persistent=true')

class Gorge:
    def __init__(self, big):
        self.big=big
        if big:
            self.x0,self.z0=20368,-15974
            self.a,self.b,self.c,self.d=-718,1232,-526,874
            self.key='falls'
            # lip u, lip v, water surface above, total fall, reach, breadth at lip
            self.drops=[(-66,31,3336,128,12,9),(-28,10,3208,92,19,11),(14,7,3116,400,40,13)]
            self.channel=[(-718,293.5),(-710,293.5),(-636,317),(-425,390),(-320,394),(-268,332),
                (-250,189),(-185,76),(-124,46),(-66,31),(-51,29),(-28,10),(-5,8),
                (14,7),(54,13),(101,16),(174,25),(279,117),(422,225),(637,421),(856,508),
                (1103,570),(1227,621.5),(1232,621.5)]
            self.width=[(-718,7),(-600,13),(-400,7),(-275,16),(-239,9),(-153,7),(-96,14),
                (-66,9),(-50,18),(-28,11),(-10,19),(0,20),(14,13),(32,43),(62,58),(100,51),
                (128,28),(152,9),(195,13),(271,7),(373,13),(543,8),(632,12),(777,7),(937,17),(1232,7)]
            self.profile=[(-718,3339),(-500,3338),(-330,3337),(-155,3336),
                (127,3336),(170,3335),(522,3333),(850,3330),(988,3310),(1075,3282),(1150,3189),(1232,3116)]
            self.reach=[(-718,35),(-590,95),(-340,170),(-220,266),(-95,394),(39,417),
                (222,339),(390,377),(636,391),(860,305),(1030,165),(1232,30)]
        else:
            self.x0,self.z0=5495,-6249
            self.a,self.b,self.c,self.d=-471,549,-445,475
            self.key='dakou'
            self.drops=[(-9,6,3800,160,28,18)]
            self.channel=[(-471,23.5),(-467,23.5),(-380,73),(-209,78),(-126,72),(-74,53),(-9,6),
                (17,10),(64,41),(119,95),(189,130),(343,214),(528,382),(544,391.5),(549,391.5)]
            self.width=[(-471,6),(-286,7),(-178,10),(-68,16),(-9,18),(18,43),
                (48,51),(81,23),(110,8),(181,14),(222,12),(341,7),(462,12),(549,6)]
            self.profile=[(-471,3907),(-380,3904),(-209,3853),(-125,3804),(-71,3800),
                (90,3800),(151,3776),(205,3731),(343,3630),(458,3525),(549,3450)]
            self.reach=[(-471,28),(-174,165),(-44,260),(35,272),(201,194),(343,120),(549,32)]
        self.rng=random.Random(2615+int(big))
        self.seed=40814 if big else 16087
        self.top=self.drops[0][2]
        self.base=self.drops[-1][2]-self.drops[-1][3]
        self.umin=self.drops[0][0]
        self.umax=self.drops[-1][0]
        self.sites=[]
    def world(self,u,v):
        return (self.x0+u,self.z0+v) if self.big else (self.x0-v,self.z0+u)
    def pt(self,u,h,v,mat):
        x,z=self.world(u,v);put(x,h,z,mat)
    def solid(self,u,h,v,U,H,V,mat):
        x,z=self.world(u,v);X,Z=self.world(U,V)
        box(x,h,z,X,H,Z,mat)
    def beam(self,u,h,v,U,H,V,mat):
        x,z=self.world(u,v);X,Z=self.world(U,V)
        line(x,h,z,X,H,Z,mat)
    def ground(self,u,v):
        return int(self.y[round(u)-self.a,round(v)-self.c])
    def terrain(self):
        rng=np.random.default_rng(self.seed)
        u=np.arange(self.a,self.b+1,dtype='f')[:,None]
        v=np.arange(self.c,self.d+1,dtype='f')[None,:]
        ground,old_water=native_surface(self)
        shape=ground.shape
        q=curve(u,self.channel)
        section=curve(u,self.width)
        stream=curve(u,self.profile)
        radius=curve(u,self.reach)
        r=v-q
        broad=noise(shape,44,rng)
        mid=noise(shape,18,rng)
        bands=noise(shape,12,rng,2.1)
        fine=noise(shape,5,rng)
        grit=noise(shape,2.3,rng)
        frac=noise(shape,34,rng,.4)
        # Coherent meanders at the margins of the pools.
        waviness=1.0
        for t,c,y,drop,run,w in self.drops:
            waviness=waviness*ramp(abs(u-t),3,19)
        width=section+waviness*(mid*1.5+fine*.75+grit*.48)*np.clip(section/8,1,2.8)
        # Match the eight-block inlet and outlet exactly before opening
        # out into rougher pools. Keep cross sections connected at bends.
        edge=np.minimum(u-self.a,self.b-u)
        width=4+ramp(edge,4,42)*(np.maximum(width,4.75)-4)
        away=np.abs(r)-width
        wet=away<=0
        height=np.broadcast_to(stream,shape).copy()
        energy=np.zeros(shape,'f')
        for t,c,y,drop,run,w in self.drops:
            # Jointed buttresses protrude from the upper face, broken off at
            # different depths. The throat beneath the falling sheet is clear.
            dv=v-c
            side=ramp(abs(dv),w+1,w+44)
            lean=ramp(abs(dv),w,w+155)
            local=(11*np.sin(dv*.118+1.2)+4*np.sin(dv*.4)+12*np.sin(dv*.043))
            displ=side*(local+frac*9+mid*6+fine*2+grit*.35)+lean*(57 if self.big else 30)
            length=(2+run*.17)+(22+drop/9)*lean
            step=np.clip((u-t+1-displ)/length,0,1)
            # Five separate break planes; vertical facets dominate the chute.
            k=(.21*(step>0)+.19*(step>.18)+.22*(step>.45)+.16*(step>.72)+
               .12*(step>.94)+.1*step).astype('f')
            # Descending sheets do not wait for the upper rock lip to recede.
            neck=(u>=t) & (u<t+int(2+run*.17))
            wet&=~neck
            height-=drop*k
            energy=np.maximum(energy,ramp(u,t-12,t+run+14))
        foot=np.maximum(0,away)
        ledge=ramp(foot,0,22)
        # Narrow talus aprons pass into vertical clefts then rounded sunny shoulders.
        crags=(broad*18+mid*6+bands*4+fine*2.4+grit*1.05+frac*6)
        absr=np.abs(r)
        grade=.34+energy*(1.14 if self.big else .54)
        shoulder=(foot*grade+crags*ledge)*ramp(foot,-4,43)
        texture=(.25*mid+.72*fine+.47*grit+1.1*bands)*ramp(foot,1,13)
        relief=np.maximum(1+np.minimum(foot*.32,7),shoulder+texture)
        raw=height+relief
        # Keep water continuous everywhere except below the sculpted lips.
        water=stream.copy()
        for t,c,y,drop,run,w in self.drops:
            water-=drop*(u>=t)
        # Preserve the lateral tilt of each native stream right up to the
        # joins. Let that tilt decay inland rather than forcing a flat lip.
        water=np.broadcast_to(water,shape).copy()
        for i,dist in ((0,u-self.a),(-1,self.b-u)):
            assert np.array_equal(wet[i],old_water[i])
            rim=np.flatnonzero(wet[i])
            tilt=np.interp(v,rim+self.c,ground[i,rim])-water[i,0]
            water[:]+=tilt*(1-ramp(dist,0,32))
        raw=np.where(wet,water,raw)
        # The DEM smooths away the plunge pool and the slot directly below
        # it. Return to the native surface earlier on the outer shoulders.
        # Use actual Euclidean distance on the upstream hairpin. A transverse
        # distance alone makes a near-vertical artificial wall on the bend.
        blend=ramp(u,185,370) if self.big else ramp(u,105,215)
        if self.big:
            bend=ramp(u,-445,-300)*(1-ramp(u,-184,-103))
            dst=ndi.distance_transform_edt(~wet).astype('f')
            foot=foot+(dst-foot)*bend
            radius=radius*(1-.48*bend)
            # Sculpt outcrops only near the falls. Broad artificial rock
            # shelves were displacing the original ridges by up to 100 m.
            shoulder_cap=np.maximum(ground+10,stream+35+crags*.45)
            raw=np.minimum(raw,shoulder_cap)
        else:
            raw=np.minimum(raw,np.maximum(ground+10,stream+28+crags*.45))
        upstream=1-ramp(u,self.umin-25,self.umax+115)
        if self.big:
            # Leave the original backing wall behind the eastern overlook.
            blend=blend*(1-(1-ramp(r,-48,-3))*(1-ramp(u,395,555)))
        falloff=np.maximum(18,radius*(1-.32*blend-.27*upstream)-section)
        influence=1-ramp(foot,3+(.32-.24*blend-.23*upstream)*falloff,falloff)
        margin=np.minimum(v-self.c,self.d-v)
        influence*=ramp(edge,0,36)*ramp(margin,0,48)
        # Hide displaced remnants of the original raster stream, including
        # the diagonal one-pixel parts near each tie-in.
        mask=(influence>.001)|wet|old_water
        h=np.rint(ground+influence*(raw-ground)).astype('i2')
        h[wet]=np.rint(water[wet]).astype('i2')
        bank=(~wet)&(edge>0)&(away<4)&((u<self.umin-14)|(u>self.umax+105))
        h[bank]=np.maximum(h[bank],np.rint(water[bank])+1)
        self.depth=np.rint(4+8*ramp(edge,6,85)).astype('i2')
        thin=ndi.minimum_filter(h,footprint=[[0,1,0],[1,1,1],[0,1,0]])
        grad=np.hypot(*np.gradient(ndi.gaussian_filter(h.astype('f'),1.24)))
        high=grad>1.18
        detail=ndi.maximum_filter(h,3)-thin
        vegetated=(~wet)&mask&(away>2)&(grad<1.18)&(detail<6)
        # Inclined seams of dark metamorphic stone and pale mineral veins.
        rmat=np.mod(np.floor((v+u*.19+frac*4+bands*2)/7)+np.floor((h+v*.17+fine*2)/13),11).astype('u1')
        rmat[(bands+mid>.77)&(grad<1.55)]=11
        rmat[vegetated&(broad+.4*mid>-.42)]=14
        rmat[vegetated&(mid*1.3+grit>.95)]=15
        rmat[vegetated&(mid*1.3+grit<-.65)]=13
        rmat[(away>=0)&(away<6)&(grit>-.15)]=12
        rmat[wet]=17
        self.u=u;self.v=v;self.height=height;self.q=q
        self.y=h;self.mask=mask;self.mat=rmat;self.grad=grad
        self.veggies=vegetated;self.wet=wet;self.thin=thin;self.away=away
        self.road=np.zeros_like(mask)
        self.broad=broad
        self.ripple=fine
    def emitGround(self):
        a,c=self.a,self.c
        # Coalesce equal surface cells on each transverse scanline for compact ops.
        ids=np.where(self.mask,self.y.astype('i4')*32+self.mat,-1)
        for i,row in enumerate(ids):
            idx=np.r_[0,1+np.flatnonzero(np.diff(row)),len(row)].tolist()
            for p,q in zip(idx,idx[1:]):
                h=int(row[p])
                if h<0:continue
                x,z=self.world(a+i,p+c)
                if q==p+1:
                    floor(x,z,h//32,rock[h%32])
                else:
                    X,Z=self.world(a+i,q+c-1)
                    grade(x,z,X,Z,h//32,rock[h%32])
        # Export fills painted water twelve voxels deep. Rebuild a shallow
        # cobbled substrate tapering to the native four-voxel channel depth.
        for i,j in zip(*np.where(self.mask & self.wet & (self.depth<12))):
            u,v=int(i)+a,int(j)+c
            bed=int(self.y[i,j])-int(self.depth[i,0])
            self.solid(u,int(self.y[i,j])-11,v,u,bed,v,'gravel' if hsh(u,v)%4 else 'clay')
        # Exposed rock beyond the top two blocks gets a continuous veneer. A
        # slight vertical lean, geological banding and moss break up long faces.
        us,vs=np.where(self.mask & ~self.wet & (self.y-self.thin>=3))
        for i,j in zip(us.tolist(),vs.tolist()):
            u=i+a;v=j+c
            x,z=self.world(u,v)
            high=int(self.y[i,j]);low=int(self.thin[i,j])
            key=sin(v*.121+u*.164)*2.3
            # Tall streaks beneath the lip follow water along joints.
            dark=abs(v-float(self.q[i,0]))<40
            for y in range(high-1,low,-1):
                t=y*.042+key
                phase=(v*.061+u*.118+sin(t)*.47+t*.17)
                vein=(y+v*.14+u*.22+2.5*sin(phase*1.5)+1.55*sin(.29*v+u*.12))%54
                crack=abs(sin(phase*1.21+t*.22))
                if dark and crack<.28:b='deepslate'
                elif crack<.12:b='tuff'
                elif vein<1.25:b='diorite'
                elif vein<7.5:b='andesite'
                elif sin(phase)>.51:b='tuff' if dark else 'andesite'
                elif cos(t+phase)<-.63:b='andesite'
                else:b='stone'
                if y>=high-4 and hsh(u//3,v//4,y//8)%9==0:b='mossy_cobblestone'
                put(x,y,z,b)
    def cataract(self):
        # Vertical free fall with a continuous sheet behind the aerated edges.
        # Parabolic horizontal displacement turns the middle fall onto the
        # neighbouring ledge, and lets the last plume fan out above the pool.
        for layer,(t,c,y,drop,run,w) in enumerate(self.drops):
            surge=.94 if layer==1 else 1.
            split=(not self.big)
            bottom=y-drop
            for i in range(drop):
                a=i/drop; f=sqrt(a)
                cur=t+run*f
                ctr=c+([(-3)*f,(-2)*f,6*f][layer] if self.big else f*5)
                half=w*(.98-.25*sin(a*pi)+.23*f+.79*a**3)
                left=round(ctr-half+(.8*sin(i*.125)+sin(i*.057))*f)
                right=round(ctr+half+(.72*sin(i*.157)+sin(i*.071))*f)
                for v in range(left,right+1):
                    if i==0 and not self.wet[t-1-self.a,v-self.c]:
                        continue
                    g=(v-ctr)/half
                    # Thin braids stream round a central cleft in Dakou.
                    if split and a>.06 and abs(g-.16*sin(4.1*a))<.15*sin(pi*(a-.06))**.5:continue
                    fork=(2.4*sin(.58*v+.013*i)+1.15*sin(1.56*v-.042*i)+
                          1.48*sin(.22*v+.081*i))*min(1,f*4)
                    dx=round(cur+fork-surge*g*g*3*f)
                    thick=round(3+3*(1-g*g)+cos(6*g+2.3*a))
                    lo=max(t,dx-thick)
                    if i==0:dx=t;lo=t
                    if i<=1:lo=t
                    if self.ground(dx,v)>=y-i:continue
                    # Dense translucent water spine and outward-facing spindrift.
                    self.solid(lo,y-i,v,dx,y-i,v,'water:level=8')
                    streak=sin(g*14+2.1*a)+.47*sin(.18*i+.43*v)+.54*sin(5.34*g+1.05*a)
                    bright=streak>.91 or abs(g)>.91 or a>.975
                    if bright and hsh(v,i,dx)%17>3:
                        mat='white_stained_glass' if streak>1.38 or a>.982 else 'light_blue_stained_glass'
                        self.pt(dx+1,y-i,v,mat)
                    if a>.28 and abs(g)>.83 and hsh(v,i,dx)%8==0:
                        self.pt(dx+2,y-i,v,'light_blue_stained_glass')
            # Lacy foam mottles the plunge bowl, dissipating into a few ripples.
            xu=t+run
            zv=c+([-3,-2,6][layer] if self.big else 5)
            radius=13 if self.big and layer<2 else min(44,round(w*2.94))
            for u in range(xu-radius,xu+radius+1):
                for v in range(zv-int(1.36*radius),zv+int(1.36*radius)+1):
                    if not self.wet[u-self.a,v-self.c] or abs(self.ground(u,v)-bottom)>1:continue
                    d=hypot((u-xu)*1.24,v-zv)*.90/radius
                    d+=.11*sin(.46*u+v*.29)+.038*sin(v*.95+u*.49)
                    if d>1.10:continue
                    q=hsh(u,v)/65535
                    if q<.74-d*.59 or (.84<d<.91 and q<.64):
                        self.pt(u,bottom,v,'white_stained_glass' if q>.23 else 'light_blue_stained_glass')
                    if d<.59 and q<.47:
                        self.pt(u,bottom+1,v,'white_stained_glass')
                        if q<.06:self.pt(u,bottom+2,v,'white_stained_glass')
    def trails(self):
        # Stair grades are less than one block per step, 9-block walkable width.
        # The turns are landings connected to a cantilevered stone viewing deck.
        if self.big:
            decks=[(208,-100,2928,20,15),(111,-40,2732,14,12),
                   (337,-68,3077,16,13),(146,-96,2895,9,8)]
            paths=[
                [(188,-100,2928),(180,-100,2928),(152,-100,2900),(146,-100,2895),
                 (146,-93,2895),(146,-84,2891),(146,-78,2887),(152,-78,2887),
                 (205,-78,2840),(212,-78,2840),(212,-57,2824),(207,-57,2824),
                 (131,-57,2755),(123,-57,2755),(123,-43,2745),(123,-36,2745),
                 (118,-36,2740),(111,-36,2732)],
                [(228,-109,2928),(243,-109,2936),(243,-114,2940),(243,-144,2970),
                 (249,-144,2970),(300,-144,3015),(307,-144,3015),
                 (307,-90,3065),(307,-83,3065),(321,-83,3077),(325,-83,3077),(325,-76,3077)],
                [(352,-63,3077),(383,-63,3089),(398,-63,3090)]]
            self.spawn=(193,-90,2928,67,-10)
            self.pavilion=(216,-105,2928)
        else:
            decks=[(111,-32,3751,17,14),(67,7,3653,14,12),(-35,-54,3820,14,12)]
            paths=[[(115,-18,3751),(115,-9,3748),(115,44,3703),(115,50,3703),
                    (107,50,3703),(87,50,3685),(81,50,3685),(81,43,3685),(81,12,3653),
                    (81,7,3653),(77,7,3653)],
                   [(99,-46,3751),(99,-88,3766),(50,-88,3778),(-35,-88,3821),(-35,-66,3820)],
                   [(-35,-66,3820),(-35,-132,3843)]]
            self.spawn=(98,-23,3751,162,14)
            self.pavilion=(119,-37,3751)
        self.decks=decks
        # Map the whole walkway first, so the rail follows the perimeter even at
        # a re-entrant switchback or where two decks meet.
        track={}
        rail={}
        def place(u,v,y,k):
            track[u,v]=(y,k)
        for chain in paths:
            for (x,z,y),(X,Z,Y) in zip(chain,chain[1:]):
                assert x==X or z==Z
                n=abs(X-x)+abs(Z-z)
                for i in range(n+1):
                    u=round(x+(X-x)*i/n)
                    v=round(z+(Z-z)*i/n)
                    h=round(y+(Y-y)*i/n)
                    for a in range(-5,6):
                        for b in range(-5,6):
                            if abs(a)+abs(b)>9:continue
                            # Grow a rounded slot; avoid raising the edge of
                            # the previous step as the path bends.
                            if (u+a,v+b) in track and abs(track[u+a,v+b][0]-h)>6:continue
                            place(u+a,v+b,h,'path')
        for i,(u,v,y,w,d) in enumerate(decks):
            for a in range(-w,w+1):
                for b in range(-d,d+1):
                    if abs(a)+abs(b)>w+d-3:continue
                    place(u+a,v+b,y,'stone' if i!=1 else 'plank')
        # Grading the whole path graph with upper and lower cones guarantees
        # a maximum rise of one block between adjacent cells, including turns.
        import heapq
        def arrive(sign):
            q=[(sign*y,p) for p,(y,k) in track.items() if k!='path']
            heapq.heapify(q);d={}
            while q:
                cost,p=heapq.heappop(q)
                if p in d:continue
                d[p]=cost
                x,z=p
                for a,b in ((1,0),(-1,0),(0,1),(0,-1)):
                    nxt=x+a,z+b
                    if nxt in track and nxt not in d:heapq.heappush(q,(cost+1,nxt))
            return d
        high,low=arrive(1),arrive(-1)
        for pt,(h,kind) in track.items():
            val=(high[pt]-low[pt])//2
            if kind!='path':assert val==h
            track[pt]=(val,kind)
        for (u,v),(h,kind) in track.items():
            i=u-self.a; j=v-self.c
            self.road[i,j]=True
            self.mask[i,j]=True
            if self.y[i,j]>h-4 or h-12<=self.y[i,j]:
                self.y[i,j]=h-4
                self.wet[i,j]=False
                self.mat[i,j]=0
            for du,dv in ((0,1),(0,-1),(1,0),(-1,0)):
                if (u+du,v+dv) not in track:
                    rail[u,v]=(du,dv)
        self.track=track;self.rail=rail
        # Ease deep walk cuttings on the uphill side of each hairpin. A
        # shared upper envelope from every flight prevents seams midway
        # between neighbouring ramps at different elevations. Keep actual
        # waterfall faces and cantilevered sections intact.
        a,b=np.where(self.road)
        rect=np.s_[a.min()-46:a.max()+47,b.min()-46:b.max()+47]
        ceiling=np.full(self.y.shape,8400,dtype='i2')
        for (u,v),(h,k) in track.items():
            ceiling[u-self.a,v-self.c]=h-4
        limit=ceiling[rect]
        for radius in range(44):
            gradient=3 if radius<8 else 5
            limit[:]=np.minimum(limit,ndi.minimum_filter(limit,3)+gradient)
        cut=(self.y>ceiling)&~self.road&~self.wet
        self.y[cut]=ceiling[cut]
        self.mat[cut]=4
        self.mask[cut]=True
        self.grad[cut]=3.
        self.road=ndi.maximum_filter(self.road,size=11)
        self.thin=ndi.minimum_filter(self.y,footprint=[[0,1,0],[1,1,1],[0,1,0]])
    def buildwalk(self):
        for (u,v),(h,kind) in self.track.items():
            q=hsh(u,v)
            rim=(u,v) in self.rail
            b='polished_andesite' if rim else (('stone_bricks' if q%7 else 'andesite') if kind=='path' else
                 ('spruce_planks' if v%5 else 'dark_oak_planks') if kind=='plank' else
                 ('smooth_stone' if (u//6+v//6)%2 else 'polished_andesite'))
            self.pt(u,h,v,b)
            self.solid(u,h-3,v,u,h-1,v,'stone_bricks' if kind!='plank' else 'dark_oak_planks')
            if (u%10==0 and v%10==0) or (rim and (u+v)%12==0):
                # Paired narrow battered legs and a stone cap.
                lo=min(self.ground(u+a,v+b) for a,b in ((0,0),(-1,0),(0,-1)))
                if lo<h-3:
                    self.solid(u-1,lo-3,v-1,u,h-4,v,'stone_bricks')
                    self.solid(u-2,h-6,v-2,u+1,h-4,v+1,'polished_andesite')
                    if h-lo>21:
                        self.solid(u-2,lo-1,v-2,u+1,lo+4,v+1,'mossy_stone_bricks')
            if rim:
                if (u+v)%8==0:
                    self.solid(u,h+1,v,u,h+4,v,'polished_andesite')
                    self.pt(u,h+5,v,'smooth_stone_slab')
                else:
                    self.pt(u,h+1,v,'stone_bricks')
                    self.pt(u,h+3,v,'dark_oak_planks')
                    if (u+v)%2==0:self.pt(u,h+2,v,'stripped_dark_oak_log')
                if (u+v)%32==0:
                    self.pt(u,h+5,v,'polished_blackstone')
                    self.pt(u,h+6,v,'lantern')
        u,v,h=self.pavilion
        self.canopy(u,v,h)
        u,v,h,yaw,pitch=self.spawn
        x,z=self.world(u,v)
        tp(self.key,'三叠泉' if self.big else '大口瀑布',x,h+1,z,yaw,pitch,
           '向上看三级飞瀑，沿折返石阶下到潭边。' if self.big else '循栈道到水边，可看瀑布分流入潭。')
    def canopy(self,u,v,h):
        # Open-sided resting pavilion, full-size red columns with stone plinths,
        # two rows of timber brackets, coffered soffit and lifted black-tile eaves.
        pole='stripped_mangrove_log';wood='dark_oak_planks'
        for a in (-7,7):
            for b in (-7,7):
                x=u+a;z=v+b
                self.solid(x-1,h+1,z-1,x+1,h+1,z+1,'polished_andesite')
                self.solid(x,h+2,z,x+1,h+13,z+1,pole)
                self.solid(x,h+12,z,x+1,h+12,z+1,'gold_block')
                self.solid(x-2,h+13,z,x+3,h+13,z+1,wood)
                self.solid(x,h+13,z-2,x+1,h+13,z+3,wood)
                self.solid(x-2,h+14,z-2,x+3,h+14,z+3,'dark_prismarine')
                j=2 if a>0 else -2
                k=2 if b>0 else -2
                self.pt(x+j,h+13,z+k,'chain')
                self.pt(x+j,h+12,z+k,'lantern:hanging=true')
        self.solid(u-9,h+15,v-9,u+10,h+15,v+10,wood)
        for a in (-7,7):
            self.solid(u+a,h+13,v-7,u+a+1,h+14,v+8,pole)
            self.solid(u-7,h+13,v+a,u+8,h+14,v+a+1,pole)
            self.solid(u+a,h+1,v-4,u+a+1,h+1,v+4,'spruce_planks')
            self.solid(u+a,h+2,v-4,u+a+1,h+2,v+4,'spruce_slab')
        for a in (-4,4):
            for b in (-4,4):
                self.pt(u+a,h+14,v+b,'lantern:hanging=true')
        for a in range(-12,14):
            for b in range(-12,14):
                dx=abs(a-.5);dz=abs(b-.5)
                j=round(12.5-max(dx,dz));r=min(dx,dz)
                y=h+16+round(j*j*.041+max(0,r-8)**2*.145)
                self.solid(u+a,y-1,v+b,u+a,y,v+b,'deepslate_tiles')
                if dx==dz:self.pt(u+a,y+1,v+b,'polished_blackstone')
                elif min(abs(a),abs(b))%3==0:self.pt(u+a,y+1,v+b,'deepslate_tile_slab')
        self.solid(u,h+23,v,u+1,h+25,v+1,'polished_blackstone')
        self.solid(u,h+26,v,u+1,h+26,v+1,'gold_block')
        self.solid(u,h+27,v,u+1,h+28,v+1,'dark_prismarine')
    def clump(self,u,y,v,r,d,b,ratio=1.):
        for j in range(-r,r+1):
            for k in range(-d,d+1):
                width=1.09-(j/r)**2-(k/d)**2
                if width<=0:continue
                i=round(sqrt(width)*r*ratio)
                l=self.rng.randrange(2) if i>1 else 0
                self.solid(u-i,y+k,v+j,u+i-l,y+k,v+j,b)
    def tree(self,u,v,h,lean=0,pine=False):
        y=self.ground(u,v)
        rng=self.rng
        if self.big and y+h>4024:return
        b=leaves[0 if pine else rng.choice([1,1,2,3,4])]
        trunk='spruce_log' if pine else 'oak_log'
        r=rng.random()*2*pi
        h0=h-4
        def ctr(i):
            return u+round(lean*i/h+.7*sin(i*.16)),v+round(sin(i*.12+r))
        # Bark, spreading exposed roots and a tapering leader.
        for j in range(4):
            a=r+j*pi/2
            x=round(u+4*cos(a));z=round(v+4*sin(a))
            self.beam(u,y+4,v,x,min(y,self.ground(x,z)),z,trunk)
        for i in range(-2,h0+1):
            x,z=ctr(i)
            thick=1 if i<h*.72 else 0
            self.solid(x,y+i,z,x+thick,y+i,z+thick,trunk)
        for i in range(8):
            a=r+i*2.39996
            t=i/8
            start=round(h0*((.34+.62*t) if pine else (.43+.45*t)))
            end=round(start+h0*(.15+rng.random()*.08))
            radius=max(2,round(h0*(.25-.18*t)))
            x,z=ctr(start)
            X=round(x+radius*cos(a));Z=round(z+radius*sin(a))
            mid=round(x*.4+X*.6);bridge=round(z*.4+Z*.6)
            self.beam(x,y+start,z,mid,y+start+1,bridge,trunk+(':axis=x' if abs(X-x)>abs(Z-z) else ':axis=z'))
            self.beam(mid,y+start+1,bridge,X,y+end,Z,trunk)
            size=min(6,max(3,round(h0*(.142-.042*t))))
            self.clump(X,y+end,Z,size,2 if pine else 3,b,1.06)
        x,z=ctr(h0)
        self.clump(x,y+h0,z,max(3,round(h*.12)),4,b)
    def flora(self):
        rng=self.rng
        allowed=self.mask & ~self.road & ~self.wet & (self.away>5)
        # Protect the stair treads and keep both lookout sight cones unobstructed.
        gx,gz,h,yaw,pitch=self.spawn
        canyon=(self.u>self.umin-9)&(self.u<gx+12)&(np.abs(self.v-(gx*0+self.u*gz/gx))<29)
        near=ndi.maximum_filter(self.road,size=22)
        trees=allowed & ~near & ~canyon & (self.away>16)
        for u0 in range(self.a+30,self.b-48,23):
            for v0 in range(self.c+30,self.d-48,23):
                u=u0+rng.randrange(17);v=v0+rng.randrange(17)
                i=u-self.a;j=v-self.c
                if not trees[i,j] or self.grad[i,j]>1.65:continue
                if rng.random()>.77+.24*self.broad[i,j]:continue
                high=self.grad[i,j]>.91
                h=rng.randint(21,33) if high else rng.randint(29,49)
                pine=high or (rng.random()<.46)
                self.tree(u,v,h,rng.choice([-5,0,4,7]) if pine else rng.choice([-3,3]),pine)
        # A few windswept pines rooted in small ledges directly on the cliff.
        for t,c,y,drop,run,w in self.drops:
            for sign in (-1,1):
                for k in range(3 if drop>=160 else 1):
                    u=t+2+9*k;v=c+sign*(w+21+k*19)
                    if min(u-self.a,self.b-u,v-self.c,self.d-v)<30:continue
                    if near[u-self.a,v-self.c] or self.wet[u-self.a,v-self.c]:continue
                    self.tree(u,v,24+k*3,7,True)
        # Banks, irregular boulders, groundcover and wildflower islands.
        shrubs=allowed & ~self.road & (self.grad<2.0)
        for i,j in zip(*np.nonzero(shrubs[::8,::8])):
            i=int(i)*8+rng.randrange(8);j=int(j)*8+rng.randrange(8)
            if i<12 or j<12 or i+12>=len(self.u) or j+12>=self.v.shape[1]:continue
            if not shrubs[i,j]:continue
            u=i+self.a;v=j+self.c;y=self.ground(u,v)
            choice=rng.random()
            if choice<.10 and self.away[i,j]<36:
                self.clump(u,y,v,rng.randint(2,5),rng.randint(2,4),rng.choice(['andesite','stone','mossy_cobblestone','tuff']))
            elif choice<.22 and self.away[i,j]>9:
                self.clump(u,y+1,v,rng.randrange(2,4),rng.randrange(1,3),rng.choice(leaves[1:4]))
            elif self.mat[i,j] in (13,14,15):
                flower=rng.choice(['fern','fern','short_grass','short_grass','azure_bluet','lily_of_the_valley'])
                for n in range(rng.randint(2,11)):
                    a=i+rng.randrange(-4,5);b=j+rng.randrange(-4,5)
                    if self.mat[a,b] in (13,14,15) and not self.road[a,b]:
                        self.pt(a+self.a,int(self.y[a,b])+1,b+self.c,flower)
        # Moist ledges with short draping moss and leafy tendrils.
        for i,j in zip(*np.nonzero((self.y-self.thin>11)&~self.road&~self.wet)):
            i=int(i);j=int(j)
            if rng.random()>.04 or i<2 or j<2 or i>=self.y.shape[0]-3 or j>=self.y.shape[1]-3:continue
            u=i+self.a;v=j+self.c;y=int(self.y[i,j])
            dx,dz=min(((0,-1),(0,1),(-1,0),(1,0)),key=lambda p:self.ground(u+p[0],v+p[1]))
            length=rng.randint(2,12)
            for k in range(rng.randint(-3,0),rng.randint(1,4)):
                x=u+dx-k*dz;z=v+dz+k*dx
                base=self.ground(x-dx,z-dz)
                if abs(y-base)>5:continue
                self.solid(x,base+1,z,x,base-length+rng.randrange(4),z,rng.choice(leaves[1:4]))
    def paint(self):
        self.terrain()
        self.trails()
        self.emitGround()
        self.flora()
        self.cataract()
        self.buildwalk()

def build():
    for big in (True,False):
        Gorge(big).paint()
