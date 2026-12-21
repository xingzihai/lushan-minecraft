"""Quarter-metre landscape: the Ruqin islet, the poet's garden and Lulin Dam.

All coordinates are geographic grid coordinates, including Y. The palace roofs
use the distance to a regular polygon, with additional lift at each ridge.
"""
from draw import *
from math import pi, tau, cos, sin, hypot, atan2, sqrt, ceil, exp
_R = random.Random(914)
red = 'stripped_mangrove_log'
cinnabar = 'red_concrete'
dark = 'dark_oak_wood'
jade = 'dark_prismarine'
brown = 'stripped_dark_oak_wood'
teal = 'warped_planks'
saffron = 'yellow_terracotta'
black = 'polished_blackstone'
charcoal = 'deepslate_tiles'
marble = 'smooth_quartz'
stone = 'polished_andesite'
flag = 'smooth_stone'
chalk = 'polished_diorite'
brick = 'stone_bricks'
gold = 'gold_block'
grass = 'grass_block'
leaves = ':persistent=true'
rng = _R.random
pick = _R.choice

def _slab(mat, top=False):
    return mat+'_slab'+(':type=top' if top else '')
def _box(x,y,z,r,b,d=None):
    if d is None:d=r
    box(x-r,y,z-d,x+r,y,z+d,b)
def _column(x,y,z,y2,r,b):
    box(x-r,y,z-r,x+r,y2,z+r,b)
def _orb(x,y,z,rx,ry,rz,b,ragged=0):
    """Filled horizontal spans, with a slightly scalloped crown for trees."""
    for j in range(-ry,ry+1):
        for w in range(-rz,rz+1):
            v=1-(j/(ry+.22))**2-(w/(rz+.25))**2
            if v<=0:continue
            r=round(rx*sqrt(v))
            a=r+(_R.randint(-ragged,ragged) if ragged else 0)
            c=r+(_R.randint(-ragged,ragged) if ragged else 0)
            if a+c>=0:box(x-a,y+j,z+w,x+c,y+j,z+w,b)
def _branch(x,y,z,x2,y2,z2,r,b):
    for a,c in [(0,0),(-1,0),(1,0),(0,1),(0,-1)]:
        if r>=1 or not (a or c):line(x+a,y,z+c,x2+a,y2,z2+c,b)
    if r>=2:
        for a in [-1,1]:
            for c in [-1,1]:line(x+a,y,z+c,x2+a,y2,z2+c,b)
def _blossom(x,y,z,h=29,kind='cherry',lean=(0,0)):
    # Crown masses sit on the ends of a forked, slightly wind-swept trunk.
    trunk=('cherry_wood' if kind=='cherry' else ('spruce_wood' if kind=='pine' else 'oak_wood'))
    lf=('cherry_leaves' if kind=='cherry' else 'spruce_leaves' if kind=='pine' else 'oak_leaves')+leaves
    sx,sz=lean
    forks=[]
    for j in range(8):
        a=j*2.4+sx*.8
        f=.24+.46*rng() if j<7 else .07
        px=x+round(h*f*cos(a)+sx); pz=z+round(h*f*sin(a)+sz)
        py=y+round(h*(.94+j/56-f*.59))
        r=max(3,round(h*(.20+.06*rng())))
        ry=round(r*.45) if kind=='pine' else int(r*.68)
        _orb(px,py,pz,r,ry,r,lf,1)
        for k in range(3):
            t=2*pi*k/3+a
            u=round(px+r*cos(t)*.77);w=round(pz+r*sin(t)*.77)
            _orb(u,py-1,w,int(r*.68),max(1,ry-1),int(r*.68),lf,1)
            if kind=='willow':
                for q in range(7):
                    ii,jj=u+_R.randint(-2,2),w+_R.randint(-2,2)
                    box(ii,py-1,jj,ii,py-_R.randint(4,max(6,int(h*.53))),jj,lf)
        forks.append((px,py,pz))
    tx,tz=x+sx*.42,z+sz*.42
    _column(x,y-1,z,y+4,1,trunk)
    _branch(x,y,z,tx,y+round(h*.38),tz,2,trunk)
    _branch(tx,y+round(h*.38),tz,x+sx*.8,y+round(h*.7),z+sz*.8,1,trunk)
    for j,(a,b,c) in enumerate(forks):
        m=int(y+h*(.51 if j%2 else .37))
        u=round(tx*.4+a*.6);v=round(tz*.4+c*.6)
        n=round(m*.53+b*.47)
        _branch(tx,m,tz,u,n,v,1,trunk)
        _branch(u,n,v,a,b,c,0,trunk)
        _branch(u,n,v,a-2,b-1,c+3,0,trunk)
    for u,v in [(3,1),(-2,2),(0,-3),(-3,-1)]:
        _branch(x,y+4,z,x+u,y+1,z+v,0,trunk)
        put(x+u,y+1,z+v,'moss_block')
def _bush(x,y,z,r=3,flower=True):
    _orb(x,y+1,z,r,2,r,('flowering_azalea_leaves' if flower else 'azalea_leaves')+leaves,1)
    if r>=3: _orb(x+1,y+2,z,r-1,1,r-1,'azalea_leaves'+leaves)
def _stone(x,y,z,h=7):
    for j in range(0,h,2):
        r=max(1,round((h-j)*.42)+1)
        _orb(x+_R.randrange(-1,2),y+j,z,r,2,r+1,pick(['stone','tuff','andesite','mossy_cobblestone']),1)
def _lamp(x,y,z,style=0):
    """Stone garden lantern on a square foot and waist."""
    _box(x,y+1,z,1,brick)
    box(x,y+2,z,x,y+4,z,stone)
    _box(x,y+5,z,1,stone)
    _column(x,y+6,z,y+7,1,'ochre_froglight' if style==0 else 'shroomlight')
    for a in [-1,1]:
        for b in [-1,1]:line(x+a,y+6,z+b,x+a,y+7,z+b,dark)
    _box(x,y+8,z,2,_slab('deepslate_tile',True))
    _box(x,y+9,z,1,charcoal)
    put(x,y+10,z,'polished_blackstone_wall')
def _pendant(x,y,z,s=0):
    """Silk cylinder lantern with a gold bead and tassel, suspended at y."""
    line(x,y,z,x,y-2,z,'chain')
    _box(x,y-3,z,1,brown)
    _column(x,y-4,z,y-6,1,'shroomlight' if s else 'ochre_froglight')
    for u in (-1,1):
        for v in (-1,1):line(x+u,y-4,z+v,x+u,y-6,z+v,cinnabar)
    _box(x,y-7,z,1,'mangrove_planks')
    put(x,y-8,z,gold)
    put(x,y-9,z,'red_stained_glass_pane')

def _ring(n,phi,r):
    return [(round(cos(phi+tau*i/n)*r),round(sin(phi+tau*i/n)*r)) for i in range(n)]
def _edge(n,phi,x,y,z,r,b):
    v=_ring(n,phi,r)
    for (a,c),(u,w) in zip(v,v[1:]+v[:1]):
        line(x+a,y,z+c,x+u,y,z+w,b)

def _pagoda_roof(x,y,z,n,phi,r,rise,cap=True,blue=False):
    """A convex n-gon of curved tile sheets with projecting radial ridges."""
    a=pi/n
    ap=r*cos(a)
    cornice='polished_blackstone_bricks'
    tile='deepslate_tiles' if not blue else 'dark_prismarine'
    half='deepslate_tile' if not blue else 'dark_prismarine'
    for u in range(-r,r+1):
        for v in range(-r,r+1):
            ang=(atan2(v,u)-phi)%(2*a)-a
            d=hypot(u,v)
            t=d*cos(ang)/ap
            if t>1:continue
            side=round(d*sin(ang))
            wing=(abs(ang)/a)**3.4*t**3
            h=rise*(1-t)**1.77+wing*r*.20
            height=round(2*h)
            q=y+height//2
            b=tile if height%2==0 else _slab(half)
            # Soffit, decorative beam ends and corrugated rows of pan tiles.
            if t>.91:
                put(x+u,q-3,z+v,jade if side%3==0 else brown)
                put(x+u,q-2,z+v,'waxed_oxidized_cut_copper' if side%3 else teal)
                put(x+u,q-1,z+v,cornice)
            else:
                put(x+u,q-2,z+v,brown if abs(side)%4 else red)
                put(x+u,q-1,z+v,dark)
            put(x+u,q,z+v,b)
            if abs(side)%3==1 and t<.96 and t>.25 and not height%2:
                put(x+u,q+1,z+v,_slab(half))
    for j in range(n):
        dx,dz=cos(phi+j*tau/n),sin(phi+j*tau/n)
        for i in range(r+5):
            t=min(i/r,1)
            f=rise*(1-t)**1.77+t**3*r*.20
            h=y+round(f)+max(0,i-r)
            u=x+round(i*dx);v=z+round(i*dz)
            _box(u,h-1,v,1,black)
            _box(u,h,v,1,black)
            put(u,h+1,v,'polished_blackstone_bricks')
            if i>=r:
                put(u,h-2,v,gold if i==r+3 else jade)
            if i==r-3:
                put(u,h+2,v,'polished_blackstone_wall')
                put(u,h+3,v,'polished_blackstone_slab')
            if i==r+4:
                put(u,h+2,v,'polished_blackstone_wall')
                put(u,h+3,v,'lightning_rod')
        tx,tz=x+round(dx*(r-3)),z+round(dz*(r-3))
        _pendant(tx,y+round(r*.13)-2,tz,j%2)
    if cap:
        q=y+rise
        _box(x,q,z,3,black)
        _box(x,q+1,z,2,'polished_blackstone_bricks')
        _column(x,q+2,z,q+4,1,gold)
        _box(x,q+4,z,2,jade)
        _column(x,q+5,z,q+6,1,black)
        put(x,q+7,z,gold)
        put(x,q+8,z,'lightning_rod')

def _pavilion(x,y,z,rotation=pi/6,large=False,blue=False,base=4067):
    """One open storey. A double roof and drum on the outer lake pavilion."""
    n=8 if large else 6
    phi=rotation-pi/n
    rad=22 if large else 16
    ap=cos(pi/n)
    for u in range(-rad-5,rad+6):
        for v in range(-rad-5,rad+6):
            ang=(atan2(v,u)-phi)%(tau/n)-pi/n
            d=hypot(u,v)
            t=d*cos(ang)/ap
            X=x+u; Z=z+v
            if t>rad+5:continue
            if t<rad+3.6 and base<y:
                box(X,base,Z,X,y-2,Z,brick if (u+v)%7 else 'cracked_stone_bricks')
            put(X,y-1,Z,stone)
            b=chalk if t>=rad+3 else stone if t>=rad+1 else 'spruce_planks'
            if 6<t<7 or 10<t<11:b=dark
            if t<6:b=jade if int((atan2(v,u)+tau)*n/pi)%2 else 'waxed_oxidized_cut_copper'
            put(X,y,Z,b)
    pillars=_ring(n,phi,rad)
    by=y+(20 if large else 18)
    for j,((a,b),(c,d)) in enumerate(zip(pillars,pillars[1:]+pillars[:1])):
        dx=cos(phi+j*tau/n); dz=sin(phi+j*tau/n)
        for k in range(-1,2):
            sx=round(k*dx);sz=round(k*dz)
            ex=round(k*cos(phi+(j+1)*tau/n));ez=round(k*sin(phi+(j+1)*tau/n))
            for h,m in [(by-2,red),(by-1,brown),(by,jade),(by+1,'warped_planks')]:
                line(x+a+sx,h,z+b+sz,x+c+ex,h,z+d+ez,m)
        # Benches opposite one another. Keep both axial gateways open.
        if j not in [0,n//2]:
            for step in range(20):
                aa=x+round(a+(c-a)*step/19);bb=z+round(b+(d-b)*step/19)
                line(aa,y+1,bb,aa,y+2,bb,red)
                put(aa,y+3,bb,'mangrove_planks')
                if step%4==0:put(aa,y+4,bb,red)
                put(aa,y+5,bb,brown)
        # Mortised vermilion columns on two flared stone drums.
        X=x+a;Z=z+b
        _box(X,y+1,Z,2,stone)
        _column(X,y+2,Z,y+3,1,'polished_diorite')
        _column(X,y+4,Z,by-2,1,red)
        _column(X,by-3,Z,by-3,1,saffron)
        for i,m in enumerate([jade,teal,red,brown,jade,teal]):
            r=2+i//2
            v=by-2+i
            if i%2:
                _box(X,v,Z,r,m,1);_box(X,v,Z,1,m,r)
            else:_box(X,v,Z,r,m)
            if i>=2:
                line(X,v,Z,X+round(dx*(2+i*.7)),v,Z+round(dz*(2+i*.7)),m)
                put(X+round(dx*(2+i*.7)),v,Z+round(dz*(2+i*.7)),saffron)
        # Interior radial beams and brackets.
        line(X,by+2,Z,x,by+2,z,brown)
        line(X,by+3,Z,x,by+3,z,red)
    for j,(t,m) in enumerate([(9,brown),(8,jade),(7,teal),(6,red),(5,saffron),(4,jade),(3,brown),(2,'ochre_froglight'),(1,gold)]):
        _edge(n,phi,x,by+1+j//3,z,t,m)
    if large:
        _pagoda_roof(x,by+6,z,n,phi,rad+10,9,False,blue)
        # Continuous glazed drum supporting the upper canopy.
        for j in range(10):
            _edge(n,phi,x,by+10+j,z,16,brown if j%8 in [0,1,7] else 'cyan_stained_glass')
            for u,v in _ring(n,phi,16):_box(x+u,by+10+j,z+v,1,red)
        _pagoda_roof(x,by+21,z,n,phi,23,14,True,blue)
    else:
        _pagoda_roof(x,by+5,z,n,phi,rad+10,15,True,blue)

def _strip(points,width):
    """Rasterize a rounded polyline with distance and chainage at each voxel."""
    start=0
    tiles={}
    for (x,z),(u,v) in zip(points,points[1:]):
        a,b=u-x,v-z
        d=hypot(a,b)
        for i in range(min(x,u)-width,max(x,u)+width+1):
            for j in range(min(z,v)-width,max(z,v)+width+1):
                t=max(0,min(1,((i-x)*a+(j-z)*b)/(d*d)))
                dist=hypot(i-x-a*t,j-z-b*t)
                if dist<=width+.025 and ((i,j) not in tiles or dist<tiles[i,j][0]):
                    tiles[i,j]=(dist,start+t*d)
        start+=d
    return tiles

def _paving(s,d,r):
    if d>r-1.2:return stone
    if d>r-2.25:return 'polished_tuff'
    if round(s)%7==0 and d<r-2:return 'polished_andesite'
    return pick([flag,flag,flag,'polished_diorite',flag])
def _path(points,width=7):
    spine=[p[:2] for p in points]
    elevs=[p[2] for p in points]
    run=np.r_[0,np.cumsum(np.hypot(*np.diff(spine,axis=0).T))]
    for (x,z),(d,s) in _strip(spine,width).items():
        y=round(np.interp(s,run,elevs))
        floor(x,z,y,_paving(s,d,width))
def _archbridge():
    # Nine bends follow the surveyed alignment of the footbridge.
    points=next(p for t,p in ways if p[0]==(-3568,-16609) and t.get('bridge')=='yes')
    deck=4077
    clear(-3740,-16790,-3535,-16575)
    for (x,z),(d,s) in _strip(points,8).items():
        floor(x,z,4068,'water')
        put(x,deck-3,z,dark)
        put(x,deck-2,z,brown)
        put(x,deck-1,z,red if d>6 else brick)
        put(x,deck,z,stone if d>6 else 'spruce_planks' if round(s)%6 else 'dark_oak_planks')
        if d>6.7 and 3<s<219:
            put(x,deck+1,z,red)
            if int(s)%4==2:box(x,deck+2,z,x,deck+3,z,cinnabar)
            put(x,deck+4,z,'mangrove_planks')
    for j,((x,z),(u,v)) in enumerate(zip(points,points[1:])):
        r=hypot(u-x,v-z)
        a,b=(v-z)/r,(x-u)/r
        for side in (-1,1):
            for t in ([.19,.63] if r>=30 else [.41]):
                X=x+round(t*(u-x)+7*a*side);Z=z+round(t*(v-z)+7*b*side)
                _column(X,4053,Z,4068,1,'mossy_stone_bricks')
                _column(X,4069,Z,deck-2,1,brick)
                _box(X,deck-1,Z,2,stone)
                _box(X,deck,Z,1,stone)
                _column(X,deck+1,Z,deck+5,1,red)
                _box(X,deck+6,Z,1,'mangrove_planks')
                if j in (0,3,6,9) and (side==1 if j%2 else side==-1):
                    _box(X,deck+7,Z,1,black)
                    put(X,deck+8,Z,'ochre_froglight')
                    put(X,deck+9,Z,'polished_blackstone_slab')
                else:put(X,deck+7,Z,saffron)
    grade(-3579,-16620,-3554,-16596,4077,stone)
    _path([(-3568,-16609,4077),(-3548,-16662,4080),(-3530,-16713,4078)],6)
    _lamp(-3558,4077,-16602)
    _lamp(-3578,4077,-16602)
    grade(-3712,-16761,-3701,-16752,4077,stone)
    tp('lake','如琴湖',-3689,4078,-16752,114,-10,'沿湖上曲桥走向六角亭，穿过樱花小径可到岛西的重檐亭。')

def _lotus(x,z,r,y=4068):
    for _ in range(r*5):
        u=x+_R.randint(-r,r);v=z+_R.randint(-r,r)
        if (u-x)**2+(v-z)**2>r*r:continue
        put(u,y+1,v,'lily_pad')
        if rng()<.16:
            put(u,y+1,v,'moss_carpet')
            put(u+1,y+1,v,'moss_carpet')
            put(u-1,y+1,v,'moss_carpet')
            put(u,y+1,v+1,'moss_carpet')
            put(u,y+1,v-1,'moss_carpet')
            put(u,y+1,v,pick(['pink_wool','pink_concrete','white_wool']))

def _island():
    # Reset only the small island, keeping its survey outline.
    clear(-4040,-16945,-3675,-16721)
    mask=Image.new('L',(350,201),0)
    ImageDraw.Draw(mask).polygon([(x+4020,z+16930) for x,z in isle],1)
    a=np.array(mask)
    dist=ndi.distance_transform_edt(a)
    for j,i in zip(*np.nonzero(a)):
        x,z=int(i-4020),int(j-16930)
        d=dist[j,i]; y=4072 if d>3 else 4069+round(d*.8)
        floor(x,z,y,grass if d>4 else pick(['moss_block','gravel','andesite','mossy_cobblestone','coarse_dirt']))
        if d<2 and rng()<.067:_stone(x,y,z,_R.randint(2,4))
        elif 3<d<8 and rng()<.075:put(x,y+1,z,pick(['short_grass','fern','azure_bluet','lily_of_the_valley']))
    _path([(-3707,-16756,4077),(-3761,-16784,4077),(-3828,-16796,4072),
           (-3908,-16813,4072),(-3949,-16849,4074),(-3986,-16894,4077)],7)
    # Two benches and flying saucer-shaped lanterns flank the island walk.
    for x,z in [(-3825,-16807),(-3871,-16794)]:
        grade(x-10,z-4,x+10,z+4,4072,stone)
        for d in [-5,5]:_column(x+d,4073,z,4073,1,dark)
        _box(x,4074,z,8,'spruce_planks',1)
        _box(x,4075,z+1,8,brown,0)
        _box(x,4076,z+1,8,'spruce_planks',0)
        _lamp(x+9,4072,z)
    for x,z,h,k,lean in [
         (-3757,-16748,31,'cherry',(-7,6)),(-3731,-16824,28,'cherry',(5,-2)),
         (-3800,-16811,35,'pine',(-5,-5)),(-3802,-16765,25,'cherry',(-3,3)),
         (-3843,-16839,39,'willow',(0,-9)),(-3865,-16818,23,'cherry',(2,-4)),
         (-3851,-16781,25,'willow',(-2,7)),(-3902,-16853,33,'pine',(-5,-5)),
         (-3929,-16820,22,'cherry',(-2,6)),(-3953,-16873,27,'cherry',(0,-6)),
         (-3975,-16867,27,'pine',(-6,4))]:
        grade(x-2,z-2,x+2,z+2,4072,grass)
        _blossom(x,4072,z,h,k,lean)
    for x,z in [(-3713,-16772),(-3750,-16751),(-3786,-16768),(-3770,-16824),(-3815,-16784),(-3933,-16864),(-3917,-16811),(-3896,-16854),(-3794,-16832)]:
        grade(x-4,z-4,x+4,z+4,4072,grass)
        _bush(x,4072,z,4)
        _stone(x+2,4072,z-2,6)
    for x,z,r in [(-3732,-16720,16),(-3787,-16716,20),(-3800,-16891,16),(-3914,-16912,16),(-4053,-16889,19),(-3980,-16810,14),(-3643,-16750,9),(-3625,-16625,12),(-3670,-16658,12)]:
        _lotus(x,z,r)
    # Entry is oriented on the long axis of the bridge approach.
    _pavilion(-3761,4077,-16784,.48,False,False,4066)
    _pavilion(-3986,4077,-16894,.85,True,False,4055)
    _archbridge()

def _survey(x0,z0,x1,z1):
    """Query the same road and shoreline-aware ground used by the exporter."""
    import subprocess,tempfile
    with tempfile.TemporaryDirectory() as tmp:
        src=Path(tmp,'LakeGround.java')
        src.write_text('''
import lu.Terrain;
import java.io.*;
class LakeGround {
 public static void main(String[] args)throws Exception{
  Terrain.Column c=new Terrain.Column();
  int x0=Integer.parseInt(args[0]),z0=Integer.parseInt(args[1]);
  int x1=Integer.parseInt(args[2]),z1=Integer.parseInt(args[3]);
  DataOutputStream out=new DataOutputStream(new BufferedOutputStream(System.out));
  for(int z=z0;z<z1;z++)for(int x=x0;x<x1;x++){
     c.sample(x,z,true);out.writeShort(c.y);out.writeShort(c.b);
  }
  out.flush();
 }
}
''')
        buf=subprocess.check_output(['java','-Xmx560m','-XX:ActiveProcessorCount=1','-cp',
            os.pathsep.join(['build','build/mod']),str(src),*map(str,(x0,z0,x1,z1))])
    return np.frombuffer(buf,'>i2').reshape(z1-z0,x1-x0,2).transpose(2,0,1).astype(int)

def _ease(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)

def _shore():
    # Tie the bridge to the south bank first.  Keep the promenade a few
    # steps above the near-water terrace as it rounds the eastern point.
    p=[(-3568,-16609,4077),(-3584,-16566,4077),
       (-3650,-16533,4082),(-3733,-16491,4089),(-3914,-16508,4095),
       (-4100,-16528,4095),(-4311,-16447,4088),
       (-4439,-16431,4085),(-4476,-16425,4089)]
    road=_strip([w[:2] for w in p],19)
    run=np.r_[0,np.cumsum(np.hypot(*np.diff(np.array(p)[:,:2],axis=0).T))]
    x0,z0=-4530,-16662
    base,mat=_survey(x0,z0,-3510,-16368)
    anchors=np.zeros_like(base)
    for (x,z),(d,s) in road.items():
        if d<=8.25:
            anchors[z-z0,x-x0]=round(np.interp(s,run,[q[2] for q in p]))
    # Extend a continuous inclined bank from the pavement.  Relax the
    # cross-fall against both the in-game shoreline and the outside DEM.
    radius,near=ndi.distance_transform_edt(anchors==0,return_indices=True)
    deck=anchors[tuple(near)]
    shore=ndi.distance_transform_edt(mat!=19)
    width=np.where(mat==19,12,np.clip(radius+shore,12,30))
    influence=np.minimum(1,np.maximum(0,1-radius/width))
    relief=base+(deck-base)*influence
    for _ in range(14):
        smooth=ndi.gaussian_filter(relief,1.12)
        relief=np.where(radius==0,deck,np.where(radius<width,smooth,base))
    Z,X=np.indices(base.shape)
    # Existing northbound bridge approach and bridge foot take precedence.
    mask=(radius<35)&(Z+z0>=-16620)&(X+x0>=-4476)
    fixed=np.rint(relief).astype(int)
    for j,i in zip(*np.nonzero(mask&(radius>5)&(fixed!=base))):
        x,z=i+x0,j+z0
        if fixed[j,i]<=4068:continue
        b=grass if fixed[j,i]>4071 else ('gravel' if (x+z)%3==0 else 'andesite')
        floor(x,z,fixed[j,i],b)
    def bank(x,z):return int(fixed[z-z0,x-x0])
    for (x,z),(d,s) in road.items():
        y=bank(x,z)
        if d<=7:
            floor(x,z,y,_paving(s,d,7))
        elif d<14:
            floor(x,z,y,grass)
            if rng()<.06:put(x,y+1,z,pick(['pink_tulip','allium','short_grass','azure_bluet']))
    for k in range(50,round(run[-1])-60,60):
        x=round(np.interp(k,run,[q[0] for q in p]))
        z=round(np.interp(k,run,[q[1] for q in p]))
        y=bank(x,z-11)
        grade(x-1,z-12,x+1,z-10,y,stone)
        _lamp(x,y,z-11)
        y=bank(x,z+14)
        grade(x-1,z+13,x+1,z+15,y,grass)
        _blossom(x,y,z+14,_R.randint(22,30),'cherry',(-3,7))
        if k%120==50:
            # Root willows at the computed shoreline; no flat raised pads.
            u,v=x-4,z-20
            while bank(u,v)<4070 and v<z-10:v+=1
            y=bank(u,v)
            grade(u-1,v-1,u+1,v+1,y,grass)
            _blossom(u,y,v,25,'willow',(-9,-11))

def _huajing(x,y,z,b=gold):
    # Cut strokes of 花径 into the lintel; viewed from the south.
    glyph=['...#...#... ..#....######.',
           '########### .#......#..#..',
           '...#...#... #...#....##...',
           '..#...#.... ...#....#..##.',
           '.#....#..#. ..#...##......',
           '##....#.#.. .##....######.',
           '.#....##... #.#......#....',
           '.#...##.... ..#......#....',
           '.#..#.#...# ..#......#....',
           '.#....#...# ..#......#....',
           '.#.....###. ..#...########']
    for j,row in enumerate(glyph):
        for i,ch in enumerate(row):
            if ch=='#':put(x+i-12,y-j,z,b)

def _portico(x,y,z):
    for i in [-26,-13,13,26]:
        _box(x+i,y+1,z,3,stone)
        _column(x+i,y+2,z,y+4,2,flag)
        _column(x+i,y+5,z,y+(31 if abs(i)==13 else 19),1,red)
        _box(x+i,y+14,z,2,jade)
    for k in [-21,21]:
        _box(x+k,y+15,z,9,red,1)
        _box(x+k,y+16,z,9,teal,1)
        _box(x+k,y+17,z,9,brown,1)
        _box(x+k,y+18,z,9,jade,1)
        _box(x+k,y+19,z,10,dark,2)
        for j in range(-6,7):
            h=y+20+(6-abs(j))//2
            a,b=(10,11) if k>0 else (11,10)
            if j>=4:
                if k>0:a=5
                else:b=5
            box(x+k-a,h,z+j,x+k+b,h,z+j,charcoal)
            for i in [-1,1]:
                if i*k<0:continue
                put(x+k+i*11,h+1,z+j,black)
                if abs(j)>4:put(x+k+i*11,h+2,z+j,black)
        _pendant(x+k,y+15,z,1)
    for k in [-13,13]:
        for j in range(5):
            _box(x+k,y+14+j,z,2+j//2,[red,teal,dark,gold,red][j],1 if j<2 else 2)
    box(x-16,y+16,z-2,x+16,y+32,z+2,red)
    box(x-15,y+17,z+3,x+15,y+31,z+3,'ochre_froglight')
    box(x-14,y+18,z+3,x+14,y+30,z+3,black)
    _huajing(x,y+29,z+4)
    for j in range(-8,9):
        for i in range(-20,21):
            h=y+33+round((1-abs(j)/8)**1.5*5)+round((abs(i)/20)**6*(abs(j)/8)**2*4)
            put(x+i,h-1,z+j,brown)
            put(x+i,h,z+j,charcoal if i%2 else black)
            if abs(i)==20 or j==0:put(x+i,h+1,z+j,black)
            if abs(i)==20 and abs(j)==8:
                put(x+i,h+2,z+j,jade)
                put(x+i,h+3,z+j,gold)
            if abs(j)==8:put(x+i,h-2,z+j,teal if i%3 else red)
    for i in range(-65,66):
        if abs(i)<27:continue
        box(x+i,y-1,z-1,x+i,y+11,z+1,marble)
        box(x+i,y,z-1,x+i,y+2,z+1,stone)
        for j in range(-3,4):put(x+i,y+12+(3-abs(j))//2,z+j,charcoal)
        for k in [-48,48]:
            if abs(i-k)<=4:
                r=round(sqrt(16-(i-k)**2))
                for h in range(-r,r+1):
                    box(x+i,y+7+h,z-1,x+i,y+7+h,z+1,'air')
                    if h%3==0 or i%3==0:put(x+i,y+7+h,z,brown)

def _cottage(x,y,z):
    # A three-bay study with deep eaves, covered porch and lattice windows.
    padw,padd=59,29
    grade(x-61,z-31,x+61,z+34,y-1,stone)
    _box(x,y,z,padw,brick,padd)
    _box(x,y,z,padw-3,'spruce_planks',padd-3)
    for v in [-22,17]:
        for i in range(-52,53):
            if v==17 and abs(i)<8:continue
            line(x+i,y+1,z+v,x+i,y+16,z+v,'white_terracotta')
            put(x+i,y+2,z+v,brick)
            if (abs(i)-9)%15 in range(3,14):
                for t in range(5,14):
                    put(x+i,y+t,z+v,'brown_stained_glass')
                    if (abs(i)-9)%15 in [3,6,10,13] or t in [5,9,13]:
                        put(x+i,y+t,z+v+(1 if v==17 else -1),brown)
            else:line(x+i,y+3,z+v,x+i,y+17,z+v,brown)
        for j in [1,2,15,16]:
            for i in [-1,1]:line(x+i*52,y+j,z+v,x+i*8,y+j,z+v,dark)
    for u in [-52,52]:
        for v in range(-22,18):
            top=y+17+round((1-abs(v)/29)*15)
            line(x+u,y+1,z+v,x+u,top,z+v,'white_terracotta')
            if v%10==0 or v in [-22,17]:
                line(x+u,y+1,z+v,x+u,top,z+v,brown)
            for h in [1,2,16,17]:put(x+u,y+h,z+v,dark)
    for u in [-52,-36,-21,-8,8,21,36,52]:
        for v in [-22,26]:
            _column(x+u,y+1,z+v,y+2,1,stone)
            _column(x+u,y+3,z+v,y+15,1,'spruce_wood')
            _box(x+u,y+15,z+v,2,'stripped_spruce_wood')
        box(x+u-1,y+16,z-25,x+u+1,y+17,z+27,brown)
        for side in [-1,1]:
            line(x+u,y+17,z+side*23,x+u,y+32,z,dark)
        line(x+u,y+17,z,x+u,y+32,z,'stripped_spruce_wood')
    for h in [15,16]:_box(x,y+h,z+26,57,dark,1)
    for u in [-43,-15,15,43]:
        _pendant(x+u,y+15,z+26,1)
        _pendant(x+u,y+19,z-1)
        _box(x+u,y+20,z-1,6,brown,1)
        line(x+u,y+20,z-1,x+u,y+32,z-1,'spruce_log')
    # Individually staggered lengths of thatch; dark cedar binding poles.
    for u in range(-61,62):
        for v in range(-32,33):
            top=round(y+16+17*((32-abs(v))/32)**1.12)
            color=pick(['hay_block:axis=z']*6+['ochre_froglight'] if rng()<.005 else ['hay_block:axis=z']*6+['yellow_terracotta','packed_mud'])
            put(x+u,top-1,z+v,'spruce_planks')
            put(x+u,top,z+v,color)
            if u%9==0:put(x+u,top+1,z+v,'stripped_spruce_log:axis=z')
            if v%12==0:put(x+u,top+1,z+v,'stripped_spruce_log:axis=x')
            if abs(v)==32:box(x+u,top-_R.randint(1,3),z+v,x+u,top,z+v,color)
    _box(x,y+35,z,62,dark,1)
    # Book stacks, alcove partitions, window desks, benches, writing table.
    for i in [-41,-24,23,40]:
        _column(x+i,y+1,z-18,y+10,0,brown)
        box(x+i-6,y+1,z-21,x+i+6,y+10,z-18,'bookshelf')
        for k in [1,5,10,11]:_box(x+i,y+k,z-19,7,dark,2)
        for k in [-6,0,6]:line(x+i+k,y+1,z-17,x+i+k,y+11,z-17,'stripped_spruce_wood')
        _box(x+i,y+3,z+10,5,'spruce_planks',2)
        for k in [-4,4]:_column(x+i+k,y+1,z+10,y+2,0,dark)
        _box(x+i,y+2,z+5,3,brown,1)
        _box(x+i,y+1,z+5,2,dark,0)
        put(x+i+3,y+4,z+10,'lantern')
    for u in [-16,16]:
        _column(x+u,y+1,z-9,y+16,1,brown)
        _column(x+u,y+1,z+6,y+16,1,brown)
        box(x+u,y+1,z-17,x+u,y+12,z-9,brown)
        box(x+u,y+1,z+6,x+u,y+12,z+16,brown)
    _box(x,y+3,z-6,10,'spruce_planks',3)
    for i in [-8,8]:
        for v in [-2,2]:line(x+i,y+1,z-6+v,x+i,y+3,z-6+v,dark)
    _box(x,y+4,z-6,4,'white_carpet',2)
    put(x-5,y+4,z-6,'polished_blackstone_slab')
    put(x-8,y+4,z-6,'lantern')
    _box(x,y+1,z-13,3,'mangrove_planks',2)
    _box(x,y+2,z-13,3,'red_carpet',2)
    for i in [-7,0,7]:
        box(x+i-2,y+4,z-21,x+i+2,y+13,z-21,'smooth_sandstone')
        for t in [3,14]:_box(x+i,y+t,z-21,3,dark,0)
        for v in range(5,13):
            put(x+i+_R.randint(-1,1),y+v,z-20,'polished_blackstone_button:face=wall,facing=south')
    for i in [-32,32]:
        box(x+i-8,y+2,z+26,x+i+8,y+2,z+28,'spruce_planks')
        for v in [-7,7]:put(x+i+v,y+1,z+27,'spruce_log')

def _garden():
    # Local relief is eased at the pavilion, lintel and house foundations.
    x0,z0=-5090,-16718
    width,depth=614,382
    clear(x0,z0,x0+width-1,z0+depth-1)
    Z,X=np.mgrid[z0:z0+depth,x0:x0+width]
    lon,lat=LL(X,Z)
    h=4*ndi.map_coordinates(dem,[(29.68-lat)*3600,(lon-115.8)*3600],order=1)
    # Include road grading at the four edges of the garden, leaving
    # cottage, pavilion and gate foundations at their design heights.
    natural,_=_survey(x0,z0,x0+width,z0+depth)
    margin=np.minimum.reduce([X-x0,Z-z0,x0+width-1-X,z0+depth-1-Z])
    h=natural+(h-natural)*_ease(margin/17)
    def terrace(x,z,w,d,y,blend=20):
        a=np.maximum(abs(X-x)-w,abs(Z-z)-d)
        h[:]=h+(y-h)*np.clip(1-a/blend,0,1)
    terrace(-4890,-16576,67,39,4045,24)
    terrace(-4701,-16535,35,38,4064,34)
    terrace(-4701,-16435,68,12,4075,31)
    terrace(-4701,-16377,12,11,4081,18)
    lake=next(p for t,p in ways if p[0]==(-5058,-16513))
    im=Image.new('L',(width,depth))
    ImageDraw.Draw(im).polygon([(u-x0,v-z0) for u,v in lake],1)
    edge=ndi.distance_transform_edt(np.asarray(im)==0)
    h[:]=h+(4033-h)*np.clip(1-(edge-3)/14,0,1)
    h=np.rint(h).astype('int16')
    def height(u,v):return int(h[v-z0,u-x0])
    for j in range(depth):
        for i in range(width):
            x,z=x0+i,z0+j
            if edge[j,i]==0:
                floor(x,z,4032,'water')
                if rng()<.013:put(x,4033,z,'lily_pad')
            else:
                y=int(h[j,i])
                floor(x,z,y,grass if edge[j,i]>3 else pick(['stone','mossy_cobblestone','gravel']))
    # Paths and stone border strips slope continuously from the gate.
    paths=[
       [(-5086,-16521),(-5022,-16460),(-4950,-16450),(-4890,-16478),(-4860,-16487),(-4810,-16450),(-4701,-16490),(-4652,-16507),(-4585,-16458),(-4477,-16425)],
       [(-4890,-16478),(-4890,-16532)],
       [(-4701,-16351),(-4701,-16435),(-4701,-16490),(-4701,-16535),(-4701,-16628)],
       [(-4958,-16608),(-5007,-16624),(-5054,-16584),(-5086,-16521)],
       [(-5007,-16624),(-4918,-16666),(-4794,-16651),(-4701,-16628),(-4625,-16594),(-4594,-16512),(-4585,-16458)]]
    walk=Image.new('L',(width,depth))
    d=ImageDraw.Draw(walk)
    for i,p in enumerate(paths):
        d.line([(u-x0,v-z0) for u,v in p],1,width=[14,14,16,9,10][i],joint='curve')
    clearway=np.array(walk)
    dist=ndi.distance_transform_edt(clearway)
    for j,i in zip(*np.nonzero(clearway)):
        x,z=int(i+x0),int(j+z0)
        floor(x,z,height(x,z),_paving(x+z,7-dist[j,i],7))
    # Avoid covering paths and blank areas around buildings.
    room=ndi.distance_transform_edt(clearway==0)
    def ok(x,z,margin=4):
        return (room[z-z0,x-x0]>margin and edge[z-z0,x-x0]>margin and
         not(abs(x+4890)<65+margin and abs(z+16576)<38+margin) and
         not(abs(x+4701)<33+margin and abs(z+16535)<34+margin) and
         not(abs(x+4701)<68+margin and abs(z+16435)<12+margin))
    for j in range(10,depth-10):
        for i in range(10,width-10):
            x,z=x0+i,z0+j
            if not ok(x,z,1):continue
            y=int(h[j,i])
            if room[j,i]<9 and rng()<.55:
                put(x,y+1,z,pick(['pink_tulip','azure_bluet','allium','lily_of_the_valley','white_tulip','red_tulip']))
            elif rng()<.045:put(x,y+1,z,pick(['short_grass','fern','cornflower','pink_tulip']))
    planted=[]
    for j in range(250):
        x,z=x0+_R.randint(20,width-21),z0+_R.randint(20,depth-21)
        if not ok(x,z,15) or any(hypot(x-u,z-v)<40 for u,v in planted):continue
        planted.append((x,z))
        y=height(x,z)
        grade(x-2,z-2,x+2,z+2,y,grass)
        _blossom(x,y,z,_R.randint(22,38),pick(['cherry','cherry','pine','willow' if edge[z-z0,x-x0]<30 else 'cherry']))
    for j in range(250):
        x,z=x0+_R.randint(8,width-9),z0+_R.randint(8,depth-9)
        if not ok(x,z,6):continue
        if rng()<.2:_stone(x,height(x,z),z,_R.randint(4,9))
        else:_bush(x,height(x,z),z,_R.randint(3,5))
    _cottage(-4890,4046,-16576)
    _portico(-4701,4075,-16435)
    _pavilion(-4701,4066,-16535,pi/2,False,True,4064)
    for x in [-4715,-4687]:
        for z in [-16392,-16417,-16461,-16490]:
            y=height(x,z)
            grade(x-2,z-2,x+2,z+2,y,brick)
            _lamp(x,y,z)
    for x in [-4903,-4877]:
        for z in [-16533,-16510,-16487]:
            y=height(x,z)
            grade(x-2,z-2,x+2,z+2,y,brick);_lamp(x,y,z)
    tp('garden','花径',-4701,4082,-16377,180,-8,'穿花径门入园，往西循石路可到白居易草堂。')

def _lulin():
    # Inclined coordinates follow the crest line of the mapped dam.
    xa,za=-2776,-10301
    xb,zb=-2370,-10579
    ln=hypot(xb-xa,zb-za)
    ux,uz=(xb-xa)/ln,(zb-za)/ln
    def point(a,v):
        return round(xa+ux*a-uz*v),round(za+uz*a+ux*v)
    def road(a):
        return 3952+round(max(0,70-a)*.12+max(0,a-(ln-116))*.37)
    clear(-2840,-10614,-2328,-10255)
    x0,z0=-3010,-10730
    Z,X=np.mgrid[z0:-10080,x0:-2275]
    raw,kind=_survey(x0,z0,-2275,-10080)
    a=(X-xa)*ux+(Z-za)*uz
    v=(X-xa)*(-uz)+(Z-za)*ux
    y=3952+np.rint(np.maximum(0,70-a)*.12+np.maximum(0,a-(ln-116))*.37)
    # Wing walls recede into the existing banks at both ends. Avoid pulling
    # high ground down to a single datum across the northeast approach.
    apron=(1-_ease((abs(v)-21)/28))*_ease((a+36)/36)*_ease((ln+38-a)/38)
    land=raw+(y-raw)*apron
    wing=_ease((a-10)/54)*_ease((ln-43-a)/95)
    face=_ease((-v-12)/10)*(1-_ease((-v-33)/42))*wing
    land+=face*(np.minimum(raw,3939+np.maximum(0,a-250)*.055)-land)
    lake=_ease((a-16)/30)*_ease((ln-46-a)/89)*(1-_ease((v-50)/29))
    land=np.where(v>21.8,land+(3936-land)*lake,land)
    # Maintain a stone revetment on the lake side and consolidate the
    # approach under the existing south-west lawn.
    land=np.where(v>21.8,np.maximum(3936,land),land)
    # OSM stream starts at (-2647,-10456) at a mapped culvert. Sample the
    # native stream thalweg at each cross-section, then filter the grade
    # monotonically from the outlet to an overlapping natural water reach.
    k=214/320
    along=-2647-X
    across=(-10456-Z-k*along)/hypot(1,k)
    ii=np.arange(-36,322)
    jj=-10456-z0-np.rint(ii*k).astype(int)
    xx=-2647-x0-ii
    profile=raw[jj,xx]-(kind[jj,xx]!=19)*3
    # A modest drop below lake level leaves space for the culvert soffit.
    profile=np.minimum(profile,np.minimum(3933,3930-ii*.135))
    profile=np.minimum.accumulate(ndi.gaussian_filter1d(profile,2.5))
    channel=np.interp(along,ii,profile)
    width=4.7+.72*np.sin(along/14)+1.15*np.cos(along/24)
    width+=.90*_ease((along-265)/32)
    delta=np.abs(across)-width
    stream=(v<-23)&(along>=-36)&(along<=320)&(delta<=0)
    easeout=1-_ease((along-306)/21)
    banks=(1-_ease(delta/17))*easeout*_ease((along+36)/8)
    banks=np.where((v<-22)&(along<=320),banks,0.)
    lip=channel+1+np.maximum(0,delta)*.58
    land+=banks*(lip-land)
    # Reveal the arch rings without reinstating the former enclosed trench.
    # The shallow forecourt drains sideways to the mapped channel.
    open_face=_ease((a-40)/35)*_ease((378-a)/35)*_ease((-v-20)/4)*(1-_ease((-v-42)/40))
    grade_line=3932+np.abs(a-204)*.026+np.maximum(0,-v-37)*.08
    land+=(np.minimum(grade_line,land)-land)*open_face
    # Set the foot of the lookout on a low spur. Three old trees nestle on
    # a planted shelf above the water. Taper the lawn into the native slope.
    px,pz=-2750,-10238
    radius=np.hypot((X-px)*1.08,(Z-pz)*.92)
    lawn=_ease((X+2834)/33)*_ease((-2745-X)/23)*_ease((Z+10294)/34)*_ease((-10118-Z)/50)
    land+=lawn*(3950-land)
    tongue=_ease((70-a)/51)*_ease((a+35)/23)*(1.-_ease((v-23)/27))*_ease((v-17)/5)
    land+=(np.maximum(land,3952.)-land)*tongue
    platform=(1.-_ease((radius-37)/17))*_ease((v-20)/20)
    land+=platform*(3950-land)
    roots=[(-2801,-10223,3950),(-2783,-10192,3950),(-2759,-10171,3950),
           (-2752,-10181,3946),(-2724,-10289,3951)]
    for tx,tz,ty in roots:
        d=np.hypot(X-tx,Z-tz)
        land+=(ty-land)*(1.-_ease((d-4)/15))
    # Ease the footpath into the sloping neck between terrace and bridge.
    q=np.clip((Z+10288)/50,0,1)
    neck=np.hypot(X+2757-7*q,Z+10288-50*q)
    share=(1-_ease((neck-6)/11))*_ease((v-21)/6)
    land+=share*(3959-7*q-land)
    land=np.rint(land).astype(int)
    # Wet columns have a four-block inset bed, matching the adjoining stream.
    flooded=(v>21.8)&((lake>0)|(kind==19))&(land<=3936)
    land[stream]=np.rint(channel[stream]).astype(int)
    crest=(a>=0)&(a<=ln)&(np.abs(v)<=22)
    facade=(v<-22)&(v>=-34)&(a>=66)&(a<351)
    keep=(land!=raw)|crest|facade|flooded|stream|((kind==19)&(banks>.02))
    riparian=random.Random(783)
    for j,i in zip(*np.nonzero(keep)):
        x,z=i+x0,j+z0
        q,t=float(a[j,i]),float(v[j,i])
        h=int(land[j,i])
        if crest[j,i]:continue
        if flooded[j,i]:
            if kind[j,i]!=19:floor(x,z,3936,'water')
            continue
        if facade[j,i]:
            # Five arches; align one opening with the mapped stream.
            u=(q-9)%57-28.5
            if t>=-25 or abs(u)>23:
                floor(x,z,3949,stone)
                box(x,min(3931,h),z,x,3949,z,brick if abs(u)>23 else stone)
                if t<-31 and abs(u)>23:
                    box(x,h,z,x,h+2,z,"mossy_stone_bricks")
                    put(x,3950,z,flag)
                continue
            spring=3937+round(11*sqrt(max(0,1-(u/23)**2)))
            box(x,spring,z,x,3949,z,brick)
            if t<-32:
                box(x,spring-1,z,x,spring+1,z,stone if int(q)%4 else flag)
                if abs(u)<1.25:box(x,spring-2,z,x,3950,z,marble)
            elif t<-29:put(x,spring,z,stone)
        if stream[j,i]:
            floor(x,z,h,'water')
            # The painting pass normally carves 12 blocks under a lake.
            # Backfill the stream to avoid a sudden change in bed depth.
            box(x,h-11,z,x,h-5,z,'stone')
            put(x,h-4,z,'gravel')
        elif banks[j,i]>.5:
            b='gravel' if delta[j,i]<2 else 'moss_block' if delta[j,i]<5 else grass
            floor(x,z,h,b)
            if t<-43 and delta[j,i]>2 and riparian.random()<.09:
                put(x,h+1,z,riparian.choice(['fern','fern','short_grass','moss_carpet']))
            elif t<-43 and delta[j,i]<2 and riparian.random()<.02:
                put(x,h+1,z,riparian.choice(['andesite','mossy_cobblestone']))
        else:
            b=grass
            if kind[j,i] in (20,21,22,23,24,46,50) and apron[j,i]<.72 and radius[j,i]>48:
                b={20:'stone_bricks',21:'mossy_stone_bricks',22:stone,23:'gray_concrete',
                   24:flag,46:'smooth_basalt',50:'white_concrete'}[kind[j,i]]
            elif 3937<=h<3940 and t>25:
                b='gravel' if (x+z)%3 else 'mossy_cobblestone'
            floor(x,z,h,b)
    for j,i in zip(*np.nonzero(crest)):
        x,z=int(i+x0),int(j+z0)
        q,t=float(a[j,i]),float(v[j,i])
        top=road(q)
        # The top is paved, with full quarter-metre curbs, sidewalks and granite railing.
        depth=abs(t)
        floor(x,z,top,stone)
        if depth<11:
            m='gray_concrete'
            if depth<.7 and int(q)%22<12:m='white_concrete'
            if 9.7<depth<10.5:m='white_concrete'
            put(x,top,z,m)
        elif depth<19:
            put(x,top+1,z,flag if depth>12 else chalk)
        else:
            put(x,top+1,z,stone)
            if (q<27 or q>ln-27) and t>0:continue
            if 19<=depth<21.3:
                put(x,top+2,z,flag)
                if int(q)%5<2:box(x,top+3,z,x,top+4,z,marble)
                put(x,top+5,z,chalk)
    # Masonry courses on the exposed face. Carve a water-filled culvert
    # through the dam on the mapped line without disturbing the crown.
    for j,i in zip(*np.nonzero(crest&(v>20.4)&(a>45)&(a<405))):
        x,z=i+x0,j+z0
        box(x,3936,z,x,3950,z,brick)
        put(x,3951,z,stone)
    bore=(v>=-25)&(v<=22)&(abs(across)<=5)
    for j,i in zip(*np.nonzero(bore)):
        x,z=i+x0,j+z0
        level=3933+round(3*(v[j,i]+25)/47)
        soffit=3941+round(4*sqrt(max(0,1-(across[j,i]/5)**2)))
        put(x,level-4,z,stone)
        box(x,level-3,z,x,level,z,'water')
        box(x,level+1,z,x,soffit-1,z,'air')
        put(x,soffit,z,brick)
    for k in range(38,462,15):
        for side in [-1,1]:
            x,z=point(k,20*side)
            y=road(k)
            _column(x,y+1,z,y+5,1,flag)
            _box(x,y+6,z,1,marble)
            if (k-38)%60==0:
                line(x,y+7,z,x,y+10,z,stone)
                _box(x,y+10,z,1,black)
                _column(x,y+11,z,y+13,1,'ochre_froglight')
                for i in [-1,1]:
                    for j in [-1,1]:line(x+i,y+11,z+j,x+i,y+13,z+j,brown)
                _box(x,y+14,z,2,_slab('deepslate_tile',True))
                _box(x,y+15,z,1,charcoal)
                put(x,y+16,z,black)
            else:put(x,y+7,z,'chiseled_quartz_block')
    # Rhododendrons among stones. Independent random sequence keeps the
    # original pavilion, flowering trees and lakeside props unchanged.
    state=_R.getstate()
    _R.seed(5963)
    for i in range(122):
        q=_R.randint(57,355)
        t=-_R.randint(42,116)
        x,z=point(q,t)
        r=x-x0;j=z-z0
        if abs(across[j,r])<11 or not keep[j,r] or stream[j,r]:continue
        yy=int(land[j,r])
        if np.ptp(land[j-2:j+3,r-2:r+3])>5:continue
        if i%6==0:_stone(x,yy,z,4+i%4)
        elif i%5==0 and t<-67 and abs(across[j,r])>45:_blossom(x,yy,z,19+i%9,'pine',(2,-1))
        else:_bush(x,yy,z,3+i%3,i%4==0)
    _R.setstate(state)
    # Lake-side terrace and double-eaved lookout.
    px,pz=-2750,-10238
    for x in range(-2815,-2699):
        for z in range(-10294,-10143):
            d=hypot((x-px)*1.08,(z-pz)*.92)
            if d<39:floor(x,z,3950,stone if d<34 else flag)
            elif d<43:
                floor(x,z,int(land[z-z0,x-x0]),brick)
    _path([(-2757,-10288,3959),(-2754,-10272,3957),(-2751,-10260,3954),(px,pz,3952)],8)
    _pavilion(px,3952,pz,-1.8,True,True,3949)
    for x,z,k,lean in [(-2801,-10223,'cherry',(1,-4)),(-2783,-10192,'pine',(8,3)),(-2759,-10171,'willow',(4,10))]:
        grade(x-2,z-2,x+2,z+2,3950,grass)
        _blossom(x,3950,z,34,k,lean)
    for x,z in [(-2678,-10273),(-2680,-10237),(-2712,-10140)]:_lotus(x,z,16,3936)
    x,z=point(143,15)
    grade(x-2,z-2,x+2,z+2,3953,flag)
    tp('lulin','芦林湖',x,3954,z,32,-4,'沿芦林桥朝西南走，向湖面一侧的重檐亭眺望。')

def build():
    _R.seed(914)
    _island()
    _shore()
    _garden()
    _lulin()
