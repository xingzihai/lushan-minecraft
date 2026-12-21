"""East and north ridges, 4 blocks per metre. Inputs and placements are in absolute elevations."""
from draw import *

# Granite, moss and brick palettes chosen to remain distinct in cloudy weather.
STONE = ('andesite','stone','stone','andesite','tuff','smooth_basalt','diorite','stone','cobblestone')
MOSS = ('grass_block','grass_block','grass_block','moss_block','podzol','rooted_dirt','coarse_dirt')
PAVE = ('stone_bricks','stone_bricks','stone_bricks','cracked_stone_bricks','andesite','stone_bricks','polished_andesite')
PEBBLE = ('gravel','coarse_dirt','gravel','rooted_dirt','andesite')
FIN = 'polished_andesite'
BASE = 'chiseled_stone_bricks'
RAIL = 'smooth_stone'
RIDGE = 'polished_blackstone'
TILE = 'deepslate_tiles'
POST = 'stripped_mangrove_log'
OAK = 'dark_oak_planks'
TREE = 'spruce_log'
CROWN = 'spruce_leaves:persistent=true'
PINE = 'dark_oak_leaves:persistent=true'
R = 402

def _sample_summits():
    """Query the built terrain classes to use exactly the same ridgeline at each seam."""
    import subprocess,tempfile
    locations=[(15115,-8394),(16617,-9614),(-7613,12899),(2356,-7310),(3782,-22115),(5563,-24226)]
    with tempfile.TemporaryDirectory() as tmp:
        src=Path(tmp)/'ReadRidge.java'
        src.write_text("""import java.io.*;
import lu.Terrain;
class ReadRidge {
    public static void main(String[] a) throws Exception {
        Terrain.Column s=new Terrain.Column();
        DataOutputStream out=new DataOutputStream(new BufferedOutputStream(System.out));
        int r=Integer.parseInt(a[0]);
        for(int i=1;i<a.length;i+=2) {
            int x=Integer.parseInt(a[i]), z=Integer.parseInt(a[i+1]);
            for(int j=-r;j<=r;j++)for(int k=-r;k<=r;k++){
                s.sample(x+k,z+j,true);
                out.writeShort(s.y);
            }
        }
        out.flush();
    }
}""")
        buf=subprocess.check_output(['java','-cp',os.pathsep.join(['build','build/mod','gen']),
                                     str(src),str(R),*(str(n) for q in locations for n in q)])
    return dict(zip(locations,np.frombuffer(buf,'>i2').reshape(len(locations),2*R+1,2*R+1).astype('f')))

_ground={}

def _envelope(h,rate):
    # Exact min-plus convolution by a Manhattan cone in four separable scans.
    # Preserves fixed levels while distributing the cut/fill into the hillside.
    for axis in (0,1):
        t=np.arange(h.shape[axis],dtype='f')*rate
        if not axis:t=t[:,None]
        h=np.minimum.accumulate(h-t,axis=axis)+t
        h=np.flip(np.minimum.accumulate(np.flip(h+t,axis),axis=axis),axis)-t
    return h


def _ease(a):
    q=np.clip(a,0,1)
    return q*q*(3-2*q)

def _linepts(a,b):
    x,z=a;u,v=b
    n=max(abs(u-x),abs(v-z),1)
    return [(round(x+(u-x)*i/n),round(z+(v-z)*i/n)) for i in range(n+1)]

def _series(points):
    return [p for a,b in zip(points,points[1:]) for p in _linepts(a,b)[:-1]]+[points[-1]]

def _ramp(a,b,n):
    return [round(a+(b-a)*i/max(1,n-1)) for i in range(n)]

def _polyline(x,y,z,points,b,close=True):
    for (u,v),(w,t) in zip(points,points[1:]+(points[:1] if close else [])):
        line(x+u,y,z+v,x+w,y,z+t,b)

def _ring(sides, radius, start=0):
    return [(round(math.cos(start+2*math.pi*i/sides)*radius),round(math.sin(start+2*math.pi*i/sides)*radius))
            for i in range(sides)]

def _fillpoly(x,y,z,points,mat):
    # Draw convex horizontal sections as runs to avoid hundreds of tiny block ops
    rows={}
    for u,v in _series(points+[points[0]]):
        lo,hi=rows.get(v,(u,u));rows[v]=min(u,lo),max(u,hi)
    for v,(a,b) in rows.items():
        box(x+a,y,z+v,x+b,y,z+v,mat)

class Site:
    def __init__(self,x,z):
        self.x=x;self.z=z
        self.seed=x*263+z
        self.random=random.Random(self.seed)
        rng=np.random.default_rng(self.seed&0xffffffff)
        self.Z,self.X=np.mgrid[-R:R+1,-R:R+1].astype('f')
        if not _ground:_ground.update(_sample_summits())
        self.base=_ground[x,z]
        self.fixed=np.zeros_like(self.base,dtype=bool)
        self.treads=self.fixed.copy()
        self.spine=self.fixed.copy()
        def field(scale):
            w=2*R//scale+6
            return ndi.map_coordinates(rng.standard_normal((w,w),dtype=np.float32),
                [(self.Z+R)/scale+2,(self.X+R)/scale+2],order=1)
        self.small=field(4)
        self.long=field(22)
        self.rough=field(12)*1.35+self.small*.55+field(32)*2.3
        self.noise=rng.integers(0,255,self.X.shape,dtype='uint8')
        self.h=self.base.copy()
        # Avoid broad high point overshoots introduced by interpolation and noise.
        cap={15115:5415,16617:5442,-7613:5893}.get(x)
        if cap:
            self.h=np.minimum(self.h,cap-1.5+.8*self.long+.35*self.small)
            self.h=np.minimum(self.h,cap)
        self.k=np.zeros(self.h.shape,dtype='uint8')
        self.objects=[]
        self.rails=[]
        self.plants=[]
    def pos(self,u,v):
        return self.x+u,self.z+v
    def y(self,u,v):
        return round(float(self.h[R+v,R+u]))
    def sculpt(self,cx,cz,rx,rz,y,angle=0,shear=0):
        """Crest a jointed spur on top of the surveyed slope. Distort individual rims in plan."""
        a=math.radians(angle);s,c=math.sin(a),math.cos(a)
        X,Z=self.X-cx,self.Z-cz
        u=X*c+Z*s;v=Z*c-X*s
        f=(np.abs((u+.15*v+self.long*3)/rx)**3.2+np.abs((v+.12*u+self.small*1.5)/rz)**3.2)**.3125
        d=f+(self.rough/self.h.shape[0]*23)
        # Low ledges below the main ridge break long flat walls into three bands of strata.
        cap=y-.12*v-.09*np.abs(u)+shear*u+self.rough*.78
        profile=cap-6*f*f-9*_ease((d-.79)/.08)-12*_ease((d-.92)/.06)-18*_ease((d-1.03)/.065)
        t=_ease((1.24-d)/.17)
        # Blend stepped rock texture continuously, with less distortion in saddles.
        lift=np.maximum(0,profile-self.base)
        lift=37*np.tanh(lift/37)
        u0=self.base+lift*_ease((1.29-d)/.36)
        if self.x==16617:u0=np.minimum(u0,5441+self.small*.35)
        if self.x==15115:u0=np.minimum(u0,5414+self.small*.4)
        if self.x==-7613:u0=np.minimum(u0,5892+self.small*.35)
        self.h=np.maximum(self.h,u0)
        self.k[(d<1.25)&(profile>self.h-6)]=1
    def pad(self,u,v,a,b,y,kind=3,margin=12,oval=False):
        dx=(np.abs(self.X-u)-a);dz=(np.abs(self.Z-v)-b)
        d=(np.hypot((dx+a)/a,(dz+b)/b)-1)*min(a,b) if oval else np.maximum(dx,dz)
        edge=_ease((margin-d)/max(1,margin))
        self.h+=(y-self.h)*edge
        self.k[(self.k==0)&(d<margin)]=2
        self.k[d<=0]=kind
        self.fixed[d<=0]=True
    def hide(self,u,v,w,t):
        clear(self.x+u,self.z+v,self.x+w,self.z+t)
    def path(self,p,rad=5,kind=3,guard=0,anchors=None,soft=8):
        """Project a stepped tread across the slope, mixing back into the banks."""
        pts=_series(p)
        x,z=np.array(pts).T
        step=np.arange(len(pts))
        if anchors is None:
            h=ndi.gaussian_filter1d(self.h[z+R,x+R],6,mode='nearest')
            for i in range(1,len(h)):h[i]=np.clip(h[i],h[i-1]-1,h[i-1]+1)
        else:
            ss=np.cumsum([0]+[len(_linepts(a,b))-1 for a,b in zip(p,p[1:])])
            h=np.interp(step,ss,anchors)
        h=np.rint(h).astype('int')
        sl=np.s_[min(z)+R-28:max(z)+R+29,min(x)+R-28:max(x)+R+29]
        mask=np.zeros(self.h.shape,dtype='int')
        mask[z+R,x+R]=step+1
        a=mask[sl]
        dist,ii=ndi.distance_transform_edt(a==0,return_indices=True)
        yp=h[a[tuple(ii)]-1]
        view=self.h[sl];k=self.k[sl]
        blend=_ease((rad+soft-dist)/soft)
        blend[self.fixed[sl]&(dist>rad+3)]=0
        blend[self.spine[sl]]=0
        view+=(blend*(yp-view)).astype('f')
        k[(dist<rad+soft)&(k==0)]=2
        self.fixed[sl][dist<rad+3]=False
        self.treads[sl][dist<=rad+1]=True
        self.spine[z+R,x+R]=True
        k[dist<rad+.2]=kind
        if kind==3:k[(dist<rad+1)&(dist>rad-.5)]=4
        if guard:
            # Top of the parapet follows the ground in discrete steps.
            ties=[]
            for i in range(3,len(pts)-4):
                u,v=pts[i];a,b=pts[i-3];c,d=pts[i+3];r=math.hypot(c-a,d-b)
                if r<.1:continue
                du,dv=round(guard*rad*(b-d)/r),round(guard*rad*(c-a)/r)
                ties.append((self.x+u+du,int(h[i]),self.z+v+dv))
            self.rails.append(ties)
    def pine(self,u,v,height,dx=1,dz=0):
        self.plants.append((u,v,height,dx,dz,self.random.randint(0,99999)))
        self.hide(u-9,v-9,u+9,v+9)
    def settle(self):
        # First form a continuous bench, keeping the road centre and foundations.
        # Then ease the side cuts; the exposed granite retains steeper ledges.
        fixed=self.fixed|self.spine|(self.k==6)
        h=self.h
        # Remove nearest-tread aliasing on switchback corners.
        blur=ndi.gaussian_filter(h,1.55)
        shoulder=(~fixed)&(self.k!=0)
        h[shoulder]=.33*h[shoulder]+.67*blur[shoulder]
        for speed,zone in [(1.35,self.treads),(2.75 if self.x==3782 else 2.30,None)]:
            upper=_envelope(np.where(fixed,h,30000),speed)
            lower=-_envelope(np.where(fixed,-h,30000),speed)
            aim=(_envelope(h,speed)-_envelope(-h,speed))*.5
            zone=(~fixed if zone is None else zone&~fixed)
            if speed<2:zone&=lower<=upper
            h[zone]=np.clip(aim[zone],lower[zone],upper[zone])
        # Carry the remaining micro-relief out to the exact terrain columns.
        edge=np.maximum(abs(self.X),abs(self.Z))
        self.h=self.base+(h-self.base)*_ease((R-2-edge)/19)
        extra=(self.k==0)&(np.rint(self.h)!=self.base)
        self.k[extra]=np.where(np.abs(self.h[extra]-self.base[extra])>=4,1,2)
        self.rails=[[(x,self.y(x-self.x,z-self.z),z) for x,y,z in row]for row in self.rails]
    def finish(self):
        self.settle()
        # Outside the landscaped islands the continuous world generator controls terrain.
        k=self.k;h=np.rint(self.h).astype('int32')
        k[(k==0)&(np.abs(self.h-self.base)>11)]=1
        low=ndi.minimum_filter(h,footprint=np.array([[0,1,0],[1,1,1],[0,1,0]],dtype=bool))
        mask=(k==1)
        cliff=(h-low)>1
        patches=(self.long+self.small*.45>.68)
        rock=mask & (cliff|~patches)
        k[mask&~rock]=2
        color=(self.noise%7)
        swath=np.floor((h*.14+self.X*.034-self.Z*.055+self.long*.8+self.small*.44)).astype(int)%8
        top=np.full(h.shape,'',dtype=object)
        for idx,pal in [(1,STONE),(2,MOSS),(3,PAVE),(4,(FIN,)),(5,PEBBLE),(6,('water',)),(7,('moss_block',)),(8,('grass_block',)),(9,('smooth_stone',))]:
            sel=k==idx
            if not sel.any():continue
            ii=swath[sel] if idx==1 else color[sel]
            top[sel]=np.asarray(pal,dtype=object)[ii%len(pal)]
        top[(k==1)&(self.noise<9)]='mossy_cobblestone'
        sparse=((k==2)&(self.noise<10)&(~cliff))
        clumps=((k==2)&(self.long>1.05)&(self.noise<20)&(~cliff))
        # repeated runs of the same surface consolidated by the global exporter
        for v,u in zip(*np.nonzero(k)):
            x,z=self.x+int(u)-R,self.z+int(v)-R
            y=int(h[v,u])
            floor(x,z,y,top[v,u])
            if sparse[v,u] or clumps[v,u]:
                if clumps[v,u]:
                    put(x,y+1,z,'azalea_leaves:persistent=true')
                    if self.noise[v,u]<5:put(x,y+2,z,'flowering_azalea_leaves:persistent=true')
                else:
                    put(x,y+1,z,'fern' if self.noise[v,u]%3 else 'short_grass')
            if h[v,u]-low[v,u]>2 and k[v,u]==1:
                # Hand-built striations on steep column faces, interleaved with granite bands.
                y0=int(low[v,u])
                for yy in range(y0+1,y):
                    m=int(math.floor(yy*.14+x*.034-z*.055+self.long[v,u]*.8+self.small[v,u]*.44))%8
                    put(x,yy,z,STONE[m])
        for u,v,height,dx,dz,s in self.plants:
            pine(self.x+u,self.y(u,v),self.z+v,height,dx,dz,s)
        for railing in self.rails:
            # Do not span a branch path with the parapet, even at tight turns.
            run=[]
            protected=ndi.maximum_filter(self.spine,size=7)
            for x,y,z in railing:
                if protected[R+z-self.z,R+x-self.x]:
                    if len(run)>=4:stone_rail(run)
                    run=[]
                else:run.append((x,y,z))
            if len(run)>=4:stone_rail(run)
    def land(self,key,name,u,v,yaw,pitch,desc):
        y=self.y(u,v)
        self.pad(u,v,4,4,y,3 if self.k[R+v,R+u] in (3,4) else 1,4)
        self.hide(u-23,v-23,u+23,v+23)
        tp(key,name,self.x+u,y+1,self.z+v,yaw,pitch,desc)

def stone_rail(pts,wood=False):
    for i,(x,y,z) in enumerate(pts):
        a,b,c=pts[max(0,i-1)]
        line(a,b+4,c,x,y+4,z,'stripped_spruce_log' if wood else FIN)
        line(a,b+2,c,x,y+2,z,'dark_oak_planks' if wood else 'stone_bricks')
        if i%10==0 or i==len(pts)-1:
            box(x-1,y-2,z-1,x,y,z,BASE)
            box(x,y+1,z,x,y+5,z,'stripped_dark_oak_log' if wood else RAIL)
            put(x,y+6,z,'lantern' if i%40==0 else 'polished_andesite_slab')

def pine(x,y,z,height,dx,dz,seed):
    """Mature mountain pine with lopsided stepped crowns, forked branches and exposed roots."""
    rnd=random.Random(seed)
    direction=math.atan2(dz,dx);bend=rnd.uniform(.28,.5);trunk=height/25
    avoid=set()
    def wood(a,b,r):
        X,Y,Z=a
        d=max(abs(b[0]-X),abs(b[1]-Y),abs(b[2]-Z),1)
        for i in range(d+1):
            px,py,pz=[round(aa+(bb-aa)*i/d)for aa,bb in zip(a,b)]
            if r<.8:
                put(px,py,pz,TREE)
                continue
            for j in range(-int(r),int(r)+1):
                for k in range(-int(r),int(r)+1):
                    if j*j+k*k<=r*r+.2:
                        put(px+j,py,pz+k,'spruce_wood' if rnd.random()<.34 else TREE)
    def stem(t):
        swing=height*(bend*t+.07*math.sin(t*math.pi*2))
        side=height*.052*math.sin(t*math.pi*3)
        return (x+round(swing*math.cos(direction)-side*math.sin(direction)),y+round(height*t),
                z+round(swing*math.sin(direction)+side*math.cos(direction)))
    def canopy(px,py,pz,r):
        reach=max(3,round(r));dzr=rnd.uniform(.6,.97)
        for i in range(-reach,reach+1):
            for j in range(-reach,reach+1):
                dist=(i*i+j*j/dzr**2)/r**2
                if dist>rnd.uniform(.75,1.18):continue
                c=round(math.sqrt(max(.01,1-dist))*r*.24)
                lo=rnd.choice([-1,-1,-2,0]);hi=c+rnd.choice([0,0,1])
                for l in range(lo,hi+1):
                    p=px+i,py+l,pz+j
                    if p in avoid:continue
                    avoid.add(p)
                    mat=CROWN if l>=0 else PINE
                    if l==hi and rnd.random()<.095:mat='oak_leaves:persistent=true'
                    put(*p,mat)
    # Draw the sprays first so trunks and fork junctions remain continuous.
    branches=[]
    for i in range(9):
        t=.35+i*.069+rnd.uniform(-.018,.018)
        a=direction+i*2.38+rnd.uniform(-.36,.36)
        radius=height*(1.13-t)*rnd.uniform(.26,.44)+2
        px,py,pz=stem(t)
        elbow=(round(px+math.cos(a)*radius*.62),py+rnd.randint(-1,1),round(pz+math.sin(a)*radius*.62))
        branches.append(((px,py,pz),elbow,trunk*(1-t)*.75))
        for j in (-1,1):
            w=a+j*.48
            tip=(round(elbow[0]+math.cos(w)*radius*.59),elbow[1]+rnd.randint(2,4),round(elbow[2]+math.sin(w)*radius*.59))
            canopy(*tip,rnd.uniform(.105,.16)*height)
            branches.append((elbow,tip,.45))
    canopy(*stem(.98),height*.15)
    for a,b,r in branches:wood(a,b,r)
    for i in range(12):wood(stem(i/12),stem((i+1)/12),max(.62,trunk*(1-i/14)))
    for i in range(6):
        a=i*math.pi/3+rnd.uniform(-.25,.25)
        e=(round(x+math.cos(a)*trunk*2.8),y-1,round(z+math.sin(a)*trunk*2.8))
        wood((x,y+4,z),e,max(.7,trunk*.67))
        box(*e,e[0],y-6,e[2],TREE)

# Twelve-pixel stone carvings. Strokes are expressed in the facade's local coordinate system.
_STROKES={
 '五':[(1,1,10,1),(5,1,3,10),(2,5,8,5),(8,5,8,10),(0,10,11,10)],
 '老':[(1,2,8,2),(5,0,5,5),(0,5,11,5),(10,1,6,5),(6,5,0,8),(4,7,4,11),(4,9,9,7),(4,11,10,11),(10,11,10,9)],
 '峰':[(0,4,0,9),(2,1,2,9),(4,4,4,9),(0,9,4,9),(8,0,6,2),(7,1,10,1),(10,1,5,5),(6,2,11,5),(6,6,10,6),(6,8,10,8),(5,10,11,10),(8,5,8,11)],
 '汉':[(0,1,2,2),(0,4,2,5),(2,7,0,10),(4,1,10,1),(10,1,8,6),(8,6,6,9),(6,9,3,11),(5,2,6,6),(6,6,11,11)],
 '阳':[(0,1,0,11),(0,1,4,1),(4,1,2,5),(2,5,4,7),(4,7,4,9),(4,9,2,9),(6,1,6,11),(10,1,10,11),(6,1,10,1),(6,6,10,6),(6,10,10,10)],
 '含':[(5,0,2,3),(2,3,0,4),(6,0,9,3),(9,3,11,4),(5,3,6,4),(2,5,9,5),(9,5,7,7),(2,8,9,8),(2,8,2,11),(2,11,9,11),(9,8,9,11)],
 '鄱':[(1,1,6,0),(0,4,7,4),(3,1,3,6),(1,2,1,2),(5,2,5,2),(3,4,0,6),(3,4,6,6),(1,7,6,7),(1,9,6,9),(1,11,6,11),(1,7,1,11),(3,7,3,11),(6,7,6,11),(8,1,8,11),(8,1,11,1),(11,1,10,5),(10,5,11,7),(11,7,11,9),(11,9,10,9)],
 '口':[(1,2,10,2),(1,2,1,10),(10,2,10,10),(1,10,10,10)]
}
def engrave(x,y,z,text,b,reverse=False):
    width=len(text)*14-2
    def gx(i,u):return x+(-1 if reverse else 1)*(i*14+u-width//2)
    for i,g in enumerate(text):
        for u,v,r,t in _STROKES[g]:
            line(gx(i,u),y+11-v,z,gx(i,r),y+11-t,z,b)

def stele(x,y,z,text,pale=True):
    """Carved cliff face with rough-edged shoulders pulled back to the sides."""
    rnd=random.Random(x+z)
    for i in range(-31,32):
        edge=abs(i)
        h=22+round(2*math.sin(.15*i)+1.3*math.sin(.58*i))-max(0,edge-23)
        if edge>26:h-=edge-26
        for j in range(-17,5):
            yy=round(h-max(0,abs(j+4)-6)*1.7)+rnd.randint(-1,1)
            if (abs(i)<22 and j<0):yy=max(yy,18)
            if j>=0 and (abs(i)<22 or j>max(0,(edge-21)//2)):continue
            d=max(1,yy)
            stone=rnd.choice(['stone','stone','andesite','tuff'])
            box(x+i,y-4,z+j,x+i,y+d,z+j,stone)
            if rnd.random()<.14:put(x+i,y+d,z+j,'mossy_cobblestone')
    box(x-21,y+4,z-1,x+21,y+17,z-1,'polished_diorite' if pale else FIN)
    engrave(x,y+5,z-1,text,'red_concrete' if pale else 'red_terracotta')

def lamp(x,y,z):
    box(x-1,y+1,z-1,x+1,y+1,z+1,BASE)
    box(x,y+2,z,x,y+4,z,FIN)
    box(x-1,y+5,z-1,x+1,y+5,z+1,'deepslate_bricks')
    box(x,y+6,z,x,y+7,z,'ochre_froglight')
    for i in (-1,1):
        for j in (-1,1):box(x+i,y+6,z+j,x+i,y+7,z+j,OAK)
    box(x-2,y+8,z-2,x+2,y+8,z+2,'polished_blackstone_slab:type=top')
    box(x-1,y+9,z-1,x+1,y+9,z+1,TILE)
    put(x,y+10,z,'polished_blackstone_wall')

def pagoda_roof(x,y,z,r,n,angle,turquoise=False):
    mat='dark_prismarine' if turquoise else TILE
    edge='prismarine_bricks' if turquoise else RIDGE
    h=round(r*.57)
    # A curved roof in every sector, with the hips swept upward at the tips.
    sec=math.pi/n;cos=math.cos(sec)
    for u in range(-r,r+1):
        for v in range(-r,r+1):
            a=(math.atan2(v,u)-angle)%(2*sec)-sec
            rr=math.hypot(u,v)*math.cos(a)/cos
            if rr>r+.44:continue
            d=rr/r;wing=abs(a)/sec
            hh=h*max(0,1-d)**1.75+(wing**5)*d**4*r*.18
            sy=y+round(hh)
            hip=wing>.90
            stripe=rr>r-1.2
            top=mat if not stripe else edge
            box(x+u,sy-2,z+v,x+u,sy,z+v,top)
            if hip or stripe:put(x+u,sy+1,z+v,'polished_blackstone_slab' if stripe and not hip else edge)
            elif (round(rr)%4==0 and d>.25):put(x+u,sy+1,z+v,'dark_prismarine_slab' if turquoise else 'deepslate_tile_slab')
            if rr>=r-3:put(x+u,sy-2,z+v,'stripped_dark_oak_log')
    for u,v in _ring(n,r,angle):
        box(x+u,y+round(r*.16)+1,z+v,x+u,y+round(r*.16)+3,z+v,edge)
        put(x+u,y+round(r*.16)+4,z+v,'lightning_rod')
    box(x-1,y+h+1,z-1,x+1,y+h+2,z+1,RIDGE)
    box(x,y+h+3,z,x,y+h+4,z,'gold_block')
    put(x,y+h+5,z,'lightning_rod')

def kiosk(x,y,z,n,r,angle,theme,entrances):
    """Polygonal open pavilion using regular radial bays and inlaid balustrades."""
    stone=theme=='stone'
    jade=theme=='jade'
    shaft=FIN if stone else POST
    frame='polished_deepslate' if stone else 'stripped_dark_oak_log'
    lintel='chiseled_stone_bricks' if stone else 'cyan_terracotta' if jade else 'warped_planks'
    points=_ring(n,r,angle)
    eaves=round(r*1.28)
    _fillpoly(x,y-1,z,_ring(n,r+4,angle),'stone_bricks')
    _fillpoly(x,y,z,_ring(n,r+3,angle),'smooth_stone')
    _fillpoly(x,y,z,_ring(n,r,angle),FIN if stone else 'spruce_planks')
    _polyline(x,y,z,_ring(n,r-2,angle),OAK)
    _polyline(x,y,z,_ring(n,4,angle),FIN if not stone else RAIL)
    for i,(u,v) in enumerate(points):
        a,b=points[(i+1)%n]
        # seating, stone plinths, red pillars
        if i not in entrances:
            for j in range(1,4):
                line(x+u,y+j,z+v,x+a,y+j,z+b,'dark_oak_planks' if j==3 else 'spruce_planks' if not stone else FIN)
            line(x+u,y+5,z+v,x+a,y+5,z+b,frame)
            for j in (.22,.5,.78):
                m=round((1-j)*u+j*a);o=round((1-j)*v+j*b)
                box(x+m,y+3,z+o,x+m,y+5,z+o,shaft)
        box(x+u-2,y+1,z+v-2,x+u+2,y+1,z+v+2,BASE)
        box(x+u-1,y+2,z+v-1,x+u+1,y+eaves,z+v+1,shaft)
        for h,bk in ((2,FIN),(3,BASE),(eaves-5,frame),(eaves-4,lintel)):
            box(x+u-1,y+h,z+v-1,x+u+1,y+h,z+v+1,bk)
        for step in range(3):
            delta=step+1
            box(x+u-delta,y+eaves-4+step,z+v-1,x+u+delta,y+eaves-4+step,z+v+1,frame if step!=1 else lintel)
            box(x+u-1,y+eaves-4+step,z+v-delta,x+u+1,y+eaves-4+step,z+v+delta,frame if step!=1 else lintel)
        line(x,y+eaves,z,x+u,y+eaves,z+v,frame)
        pu,pv=round((u+a)*.5),round((v+b)*.5)
        put(x+pu,y+eaves-6,z+pv,'lantern:hanging=true')
        for h,db in [(-5,frame),(-4,lintel),(-3,frame),(-2,shaft),(-1,frame)]:
            line(x+u,y+eaves+h,z+v,x+a,y+eaves+h,z+b,db)
        if jade or not stone:
            m,o=round(u*(r+3)/r),round(v*(r+3)/r)
            box(x+m,y+eaves-4,z+o,x+m,y+eaves,z+o,'chain')
            box(x+m-1,y+eaves-7,z+o-1,x+m+1,y+eaves-5,z+o+1,'red_stained_glass')
            put(x+m,y+eaves-6,z+o,'ochre_froglight');put(x+m,y+eaves-8,z+o,'gold_block')
    _fillpoly(x,y+eaves+1,z,_ring(n,r+2,angle),'dark_oak_planks')
    _polyline(x,y+eaves,z,_ring(n,round(r*.62),angle),lintel)
    _polyline(x,y+eaves,z,_ring(n,round(r*.35),angle),frame)
    put(x,y+eaves,z,'ochre_froglight')
    pagoda_roof(x,y+eaves+3,z,r+6,n,angle,jade)

def gate(x,y,z):
    """Hanpokou stone paifang, with three apertures and rising green tiled eaves."""
    for i in (-36,-15,15,36):
        top=42 if abs(i)<20 else 28
        box(x+i-4,y+1,z-5,x+i+4,y+2,z+5,FIN)
        box(x+i-3,y+3,z-4,x+i+3,y+6,z+4,BASE)
        box(x+i-2,y+7,z-2,x+i+2,y+top,z+2,'smooth_stone')
        for j in (-1,1):
            box(x+i-1,y+8,z+j*2,x+i+1,y+top-6,z+j*2,'polished_diorite')
            for k in range(5):box(x+i-2,y+3+k,z+j*(7-k),x+i+2,y+3+k,z+j*3,FIN)
        for k in (-4,-2,0):box(x+i-3,y+top+k,z-3,x+i+3,y+top+k,z+3,FIN)
    def sweep(mid,h,w,d):
        for u in range(-w,w+1):
            for v in range(-d,d+1):
                p=min(d-abs(v),w-abs(u));wing=abs(u)/w
                if mid and mid*u<0 and abs(v)>3:continue
                dy=round(.11*p**1.75+3.7*wing**6)
                box(x+mid+u,y+h+dy-1,z+v,x+mid+u,y+h+dy,z+v,'dark_prismarine')
                if abs(u)==w or abs(v)==d or abs(v)==0:put(x+mid+u,y+h+dy+1,z+v,'prismarine_bricks')
        for j in (-1,1):
            put(x+mid+j*w,y+h+6,z,'gold_block')
            put(x+mid+j*w,y+h+7,z,'lightning_rod')
    for side in (-1,1):
        xx=x+side*26
        box(xx-9,y+17,z-2,xx+9,y+28,z+2,FIN)
        for j in (-1,1):
            box(xx-7,y+20,z+j*3,xx+7,y+25,z+j*3,'polished_diorite')
            for i in (-4,0,4):
                put(xx+i,y+22,z+j*3,'chiseled_stone_bricks')
        for h in (17,19,26,28):box(xx-10,y+h,z-3,xx+10,y+h,z+3,'stone_bricks')
        sweep(side*26,29,13,6)
    for j in (-1,1):
        for h in range(6):
            box(x+j*14,y+17+h,z-2,x+j*(12-h),y+17+h,z+2,'smooth_stone')
    box(x-19,y+21,z-3,x+19,y+42,z+3,'smooth_stone')
    for h in (21,23,40,42):box(x-23,y+h,z-4,x+23,y+h,z+4,FIN)
    box(x-21,y+24,z-4,x+21,y+39,z+4,'polished_diorite')
    for d in (-1,1):
        engrave(x,y+26,z+d*4,'含鄱口','red_concrete',d==-1)
        for i in (-12,12):
            put(x+i,y+20,z+d*3,'lantern:hanging=true')
    sweep(0,43,26,8)

def stupa(x,y,z):
    """White memorial stupa, on a square plinth with lotus tiers and gilded finial."""
    for i in range(4):
        w=20-i
        box(x-w,y+i,z-w,x+w,y+i,z+w,FIN if i%2==0 else 'stone_bricks')
    for i in range(1,5):box(x-6,y+i-1,z+24-i,x+6,y+i-1,z+24-i,RAIL)
    for j in range(4,13):
        w=14 if j in (4,5,11,12) else 12
        box(x-w,y+j,z-w,x+w,y+j,z+w,'white_concrete' if j not in (4,12) else 'smooth_quartz')
    for i in range(4):
        a=i*math.pi/2
        for j in (-8,-4,0,4,8):
            u=round(12*math.cos(a)+j*math.sin(a));v=round(12*math.sin(a)-j*math.cos(a))
            box(x+u,y+7,z+v,x+u,y+9,z+v,'chiseled_quartz_block')
            put(x+u,y+8,z+v,'gilded_blackstone')
    for h,r in enumerate([13,13,12,11,10,9,8,8,8,9,10,11,11,11,11,10,10,9,9,8,8,7,6,6,7,7,8,8]):
        _fillpoly(x,y+13+h,z,_ring(16,r),'smooth_quartz' if h%4 else 'quartz_block')
    for j in range(13):
        r=max(1,6-j//2)
        _fillpoly(x,y+41+j,z,_ring(12,r),'gold_block' if j%2==0 else 'yellow_terracotta')
    _fillpoly(x,y+54,z,_ring(12,5),'gold_block')
    _fillpoly(x,y+55,z,_ring(12,4),'yellow_terracotta')
    box(x-1,y+56,z-1,x+1,y+58,z+1,'gold_block')
    box(x,y+59,z,x,y+61,z,'gold_block')
    put(x,y+62,z,'lightning_rod')

def four():
    s=Site(15115,-8394)
    # The two adjacent OSM summits are distinct bosses on a fractured SW-NE crest.
    s.hide(-248,-90,132,179)
    for data in [(-181,74,60,49,5386,-24,.035),(-192,111,41,24,5359,-35),
                 (-116,70,28,21,5366,-38),(-12,5,105,72,5415,-31),
                 (39,66,56,34,5374,-21),(87,47,55,38,5359,-32),
                 (145,44,43,24,5322,-55),(144,108,39,26,5286,-48),
                 (98,158,34,26,5254,-56),(55,186,28,36,5227,-64),
                 (-87,132,48,22,5313,-47),(-157,169,33,24,5308,-19)]:
        s.sculpt(*data)
    s.pad(-180,67,25,17,5381,1,17,True)
    s.pad(-8,3,42,36,5413,1,20,True)
    s.pad(-3,-12,31,15,5413,1,8)
    s.path([(-365,-31),(-332,-26),(-275,4),(-212,31),(-180,64),(-140,60),(-98,43),(-43,16),(-13,18)],4,3,1,
           [5325,5334,5352,5372,5381,5383,5392,5413,5413])
    s.path([(-43,16),(-32,-29),(-49,-59),(-133,-104),(-189,-125),(-265,-163),(-357,-190)],4,3,0,
           [5413,5411,5385,5341,5333,5302,5272])
    s.path([(-13,18),(-2,6),(6,0)],5,3,0,[5413]*3)
    for p in [(-210,69,44,-1,1),(-164,90,39,-1,1),(-193,33,43,-1,0),
              (-142,103,24,0,1),(-98,25,29,-1,-1),(-102,100,35,-1,1),
              (-76,86,27,1,1),(48,-15,37,1,0),(30,35,26,1,1),(-17,66,31,0,1),
              (104,1,46,1,-1),(119,113,49,1,1),(-68,-78,30,-1,-1)]:
        s.pine(*p)
    s.land('four','五老峰 · 四峰',-14,22,-156,-14,'峰顶石刻西侧有一条松下石阶，通向三峰。')
    s.finish()
    stele(s.x,5413,s.z-8,'五老峰')

def wulao():
    s=Site(16617,-9614)
    s.hide(-186,-40,212,309)
    for data in [(23,3,81,47,5431,-21),(86,145,100,81,5451,-12),
                 (155,228,67,42,5428,-14),(226,171,60,49,5406,-21),
                 (161,269,41,32,5399,-6),(112,279,47,49,5381,-20),
                 (42,264,42,43,5394,-31),(287,116,42,41,5397,17),
                 (292,193,38,48,5354,-8),(-14,192,64,41,5424,-42)]:
        s.sculpt(*data)
    s.pad(-104,68,23,23,5430,3,15,True)
    s.pad(78,167,29,22,5442,1,21,True)
    s.pad(156,221,21,20,5423,1,21,True)
    s.path([(-364,69),(-270,68),(-132,86),(-104,86),(-69,88),(-10,140),(73,168),(141,153),(218,148),(269,147),(316,171)],5,3,1,
           [5404,5413,5428,5430,5431,5434,5442,5437,5419,5393,5347])
    s.path([(-69,88),(-80,7),(-112,-131),(-168,-273),(-214,-364)],5,3,0,[5431,5424,5395,5353,5326])
    s.path([(73,168),(113,202),(156,220)],4,5,0,[5442,5442,5423])
    s.path([(-77,18),(-32,2),(5,4),(41,38),(63,110),(73,168)],4,3,0,[5425,5429,5431,5433,5442,5442])
    for p in [(-139,41,49,-1,0),(-69,114,43,1,1),(-19,105,36,-1,0),
              (101,120,53,1,-1),(25,162,38,-1,1),(167,186,32,1,1),(185,243,35,1,1),
              (130,241,37,0,1),(85,221,27,-1,1),(215,106,51,1,0),(254,202,30,1,1),
              (59,64,28,1,0),(-1,219,48,-1,1),(-79,246,30,-1,1)]:
        s.pine(*p)
    s.land('wulao','五老峰 · 五峰',88,178,-58,10,'沿右前方的山脊走向临崖观景台，西边有石亭可歇脚。')
    s.finish()
    kiosk(s.x-104,5430,s.z+68,4,15,math.pi/4,'stone',[0,1,3])
    stone_rail([(s.x+u,5423,s.z+v)for u,v in _series([(146,233),(157,236),(171,230),(173,218),(169,210)])])

def summit():
    s=Site(-7613,12899)
    s.hide(-164,-123,161,161)
    for p in [(-85,16,77,43,5895,-17),(-151,-30,46,23,5881,-34),
              (-24,-17,59,55,5894,-15),(64,-1,55,27,5888,-17),
              (-111,81,51,21,5885,-6),(-62,115,38,29,5871,-42)]:
        s.sculpt(*p)
    y=5893
    s.pad(-4,-12,36,20,y,1,14)
    s.pad(4,27,34,25,5891,2,14,True)
    s.path([(6,3),(6,29),(23,48),(85,66),(188,41),(227,-76),(290,-239),(308,-290)],4,5,0,
           [y,5891,5889,5876,5830,5822,5782,5770])
    s.path([(6,28),(-28,31),(-72,36),(-116,50),(-149,41)],3,5,0,[5891,5892,5892,5884,5881])
    for p in [(-50,-9,27,-1,-1),(50,-26,25,1,-1),(74,32,19,-1,0),
              (-107,8,24,-1,-1),(-97,102,24,-1,1),(36,-92,24,-1,0),
              (-146,-51,21,-1,0),(102,109,26,1,0),(-6,-139,27,1,0)]:
        s.pine(*p)
    s.land('summit','汉阳峰',21,49,156,-13,'汉阳峰为庐山主峰，沿题刻西侧石径可走到松林边。')
    s.finish()
    stele(s.x-3,y,s.z-4,'汉阳峰')

def sunrise():
    s=Site(2356,-7310)
    s.hide(-239,-92,297,194)
    s.pad(-4,20,53,57,4504,3,30,True)
    s.pad(-4,10,47,16,4504,3,20)
    s.pad(-154,30,29,27,4564,3,23,True)
    s.pad(217,5,37,37,4517,3,24,True)
    s.path([(-356,-222),(-283,-174),(-134,-135),(-71,-80),(-4,-26),(-4,10),(-4,76)],8,3,0,
           [4528,4523,4502,4506,4504,4504,4504])
    s.path([(-4,64),(-77,80),(-177,171),(-273,254),(-258,361)],5,3,1,[4504,4520,4507,4455,4393])
    s.path([(-77,80),(-114,64),(-145,57),(-174,53),(-190,31),(-301,34),(-367,41)],5,3,0,
           [4520,4540,4564,4564,4579,4623,4638])
    s.path([(-4,-20),(39,-13),(110,-8),(165,-6),(192,5),(217,5),(254,4),(364,0)],5,3,0,
           [4504,4505,4506,4511,4517,4517,4517,4505])
    s.path([(39,-13),(44,28),(72,79),(126,161),(197,314),(236,354)],5,3,-1,
           [4505,4500,4488,4448,4369,4346])
    s.pad(5,82,18,13,4504,3,12,True)
    for p in [(-76,-11,48,-1,-1),(-62,53,32,-1,1),(26,53,30,1,1),(-123,-8,39,1,-1),
              (79,-42,39,1,-1),(121,35,44,-1,-1),(-114,97,48,1,1),(-187,64,36,-1,1),
              (211,-33,35,1,-1),(198,53,36,1,1),(41,-103,55,1,-1),(-206,-36,48,1,-1),
              (-5,115,44,-1,1),(109,113,39,1,1)]:
        s.pine(*p)
    s.land('sunrise','含鄱口',6,84,172,-17,'过石坊向东可达望鄱亭，清晨适合看日出。')
    s.finish()
    gate(s.x-4,4504,s.z+10)
    kiosk(s.x+217,4517,s.z+5,8,18,math.pi/8,'jade',[1,3,5,7])
    kiosk(s.x-154,4564,s.z+30,6,15,math.pi/6,'red',[0,1,3,4])
    for i,j in [(-45,24),(36,23),(-28,53),(16,62),(172,-16),(174,9),(93,-21),(94,4),(-128,65)]:
        lamp(s.x+i,s.y(i,j),s.z+j)

def wangjiang():
    s=Site(3782,-22115)
    # The footprint in the OSM survey is pentagonal and sits on a very steep shoulder.
    s.hide(-177,-159,123,128)
    for p in [(-28,-14,47,56,4024,-48),(-83,28,49,38,3998,-10),
              (-65,-64,38,29,3966,-4),(67,-80,47,43,4016,-8),(-114,90,52,38,3984,-46)]:
        s.sculpt(*p)
    s.pad(-31,-26,15,12,4008,1,38,True)
    s.pad(0,0,19,19,4023,3,32,True)
    # Exit between two pavilion posts. Two turning terraces distribute the
    # climb to the southern ridge and leave the arrival deck level.
    s.path([(-35,-26),(-28,-21),(-21,-14),(-17,-10),(0,0),(7,21),(7,26),(-21,31),(-23,36),(-23,43),(-17,49),(17,49),(31,49),(66,38),(74,39),(82,46),(91,63),(66,117),(111,119),(158,139),(218,228),(250,308),(311,364)],5,3,1,
           [4008,4012,4019,4023,4023,4023,4027,4052,4055,4059,4063,4086,4086,4118,4124,4130,4147,4199,4237,4266,4300,4315,4331],soft=21)
    for p in [(-36,8,40,-1,-1),(9,-46,42,-1,-1),(-58,-12,32,-1,0),(61,-75,44,0,-1),
              (-118,70,34,-1,0),(-94,12,37,-1,0),(-42,-64,36,1,-1),(91,-84,29,1,-1),
              (-12,57,46,-1,0),(67,-27,46,1,0),(56,81,51,-1,-1)]:
        s.pine(*p)
    s.land('wangjiang','望江亭',24,49,154,36,'登五角亭向西北看山谷，南侧石阶通往山脊。')
    # Keep the interior fully open and leave three access bays.
    s.rails[0]=s.rails[0][66:]
    s.finish()
    kiosk(s.x,4023,s.z,5,16,math.pi,'red',[0,1,2,3,4])
    stone_rail([(s.x+i,s.y(i,j),s.z+j)for i,j in _series([(-44,-20),(-44,-29),(-34,-36),(-20,-36)])])

def tianchi():
    s=Site(5563,-24226)
    s.hide(-179,-93,104,228)
    s.pad(-2,4,34,32,4692,3,18)
    s.pad(-37,112,70,46,4687,2,19,True)
    s.path([(-364,-30),(-307,-28),(-237,8),(-188,26),(-142,49),(-87,57),(-28,57),(24,52),(24,174),(24,231),(16,360)],5,3,0,
           [4692,4703,4709,4702,4695,4689,4687,4687,4688,4678,4638])
    s.path([(0,24),(0,55),(-31,63)],5,3,0,[4692,4687,4687])
    s.path([(-87,57),(-114,86),(-109,140),(-76,165),(-32,177),(8,168),(24,145)],4,3,0,
           [4689,4691,4690,4688,4688,4688,4688])
    s.path([(-166,37),(-168,16),(-164,-11),(-145,-17),(-76,-12),(-28,5)],4,3,0,
           [4699,4705,4705,4705,4700,4692])
    s.pad(-143,8,23,23,4705,3,13,True)
    a=np.hypot((s.X+42)/56,(s.Z-111)/36)+s.long*.07+s.small*.02
    shore=(a<1.09)&(a>=1)
    s.k[shore]=1;s.h[shore]=4687+np.clip(s.small[shore]*.8,0,2)
    s.k[a<1]=6;s.h[a<1]=4686
    s.pad(-34,165,17,12,4688,3,11,True)
    for p in [(-102,34,46,1,1),(44,67,46,0,1),(53,34,46,1,-1),(-65,25,48,-1,1),
              (-129,124,34,-1,0),(9,185,34,1,1),(83,-5,43,-1,0),(-127,68,48,-1,0),
              (-62,-46,44,1,0),(62,-50,44,-1,1),(-132,184,43,1,0)]:
        s.pine(*p)
    s.land('tianchi','小天池',-34,165,-167,-6,'沿池岸石径向北，白色诺那塔立在松林之间。')
    s.finish()
    stupa(s.x,4692,s.z)
    kiosk(s.x-143,4705,s.z+8,6,14,math.pi/6,'red',[0,1,3,4])
    for i,j in [(-15,28),(15,28),(-29,-31),(29,-31),(-113,64),(6,149),(9,73),(-93,165)]:
        lamp(s.x+i,s.y(i,j),s.z+j)
    for i in range(-46,-22):
        box(s.x+i,4688,s.z+150,s.x+i,4689,s.z+162,'spruce_planks')
        if i%6==0:
            box(s.x+i,4673,s.z+150,s.x+i,4691,s.z+150,'stripped_dark_oak_log')
            put(s.x+i,4692,s.z+150,'lantern')
    rng=s.random
    for _ in range(165):
        x,z=rng.randint(-92,7),rng.randint(78,144)
        if s.k[R+z,R+x]==6 and .58<a[R+z,R+x]<.97:put(s.x+x,4687,s.z+z,'lily_pad')

def build():
    for site in (four,wulao,summit,sunrise,wangjiang,tianchi):
        site()
