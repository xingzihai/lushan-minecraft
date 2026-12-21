"""Freshwater littoral layer for Ruqin and Lulin. No surface-water edits.
Distances follow the exact wet raster consumed by lu.Terrain. All existing
graded/painted plots are excluded, including even submerged bridge footings.
"""
from geo import *
from draw import box,put
import draw,struct,gzip
from scipy.ndimage import maximum_filter, gaussian_filter, zoom
from collections import Counter
# Immutable baseline; never index current modules against their own mask.
old='woodwalk boneeast bonewest bonegorge lakes town falls summits west temples suburbs street waterside cloudwalk headlands oldpath ravine dalin verandas peakpath'.split()

def basins():
    # Header & dimensions are serialized by input4.py. No approximation at
    # the islet boundary and no separately redigitized shoreline.
    with gzip.open('gen/lushan4.bin.gz','rb') as f:
        f.seek(1224**2*2+4080**2+13248**2)
        for level in (4068,3936):
            x,z,w,h,code=struct.unpack('>5i',f.read(20))
            s=np.frombuffer(f.read(w*h),'i1').reshape(h,w)
            yield x,z,level,s

def protect(x,z,shape):
    h,w=shape
    mask=np.zeros((h+1,w+1),np.int32)
    for name in old:
        obj=np.memmap('gen/'+name+'.ops',dtype=[('p','>i4',(6,)),('m','>u2')],mode='r')
        a,_,b,u,_,v=obj['p'].T
        q=(u>=x)&(v>=z)&(a<x+w)&(b<z+h)
        if not q.any():continue
        a,u=np.maximum(a[q]-x,0),np.minimum(u[q]-x+1,w)
        b,v=np.maximum(b[q]-z,0),np.minimum(v[q]-z+1,h)
        for X,Z,k in [(a,b,1),(u,b,-1),(a,v,-1),(u,v,1)]:
            np.add.at(mask,(Z,X),k)
    mask=mask[:-1,:-1].cumsum(0,dtype=np.int32).cumsum(1,dtype=np.int32)>0
    return maximum_filter(mask,5)

def fields(x,z,level,s):
    blocked=protect(x,z,s.shape)
    wet=(s>0)&~blocked
    dry=(s<=-2)&(s>=-4)&~blocked
    # Deflect sediment toward inlets; exposed rock follows long ledges.
    rng=np.random.default_rng(6000+level)
    H,W=s.shape
    def field(step,az=1):
        grid=rng.normal(size=(H//step+3,W//(step*az)+3)).astype('f')
        return zoom(grid, (H/grid.shape[0],W/grid.shape[1]), order=1)
    broad=field(56)
    bars=.64*field(12,3)+.33*field(6)+.15*field(3)
    sediment=.65*broad+bars
    reeds=field(27)+.53*field(9)
    return wet,dry,sediment,bars,reeds
def road_buffer(x,z,shape):
    """Exclude existing road furniture and retaining walls from dry-bank art."""
    h,w=shape
    with gzip.open('gen/lushan4.bin.gz','rb') as f:
        f.seek(1224**2*2+4080**2+13248**2)
        for _ in range(2):
            _,_,i,j,_=struct.unpack('>5i',f.read(20))
            f.seek(i*j,1)
        n=struct.unpack('>i',f.read(4))[0]
        roads=np.frombuffer(f.read(n*24),dtype=[('pt','>f4',(5,)),('code','>i4')])
    a,b,c,d,_=roads['pt'].T
    layer=Image.new('L',(w,h))
    pen=ImageDraw.Draw(layer)
    for r in roads[(a>x-180)&(a<x+w+180)&(b>z-180)&(b<z+h+180)]:
        i,j,k,l,_=r['pt']
        pen.line((i-x,j-z,k-x,l-z),1,width=2*(int(r['code'])%64+11))
    return np.array(layer)>0

def bank_ground(x,z,dry):
    import subprocess,tempfile,os
    iz,ix=np.nonzero(dry)
    with tempfile.TemporaryDirectory() as tmp:
        src=Path(tmp,'ReedBank.java')
        src.write_text("""
import lu.Terrain;
import java.io.*;
class ReedBank {
 public static void main(String[] args)throws Exception{
  Terrain.Column c=new Terrain.Column();
  var in=new DataInputStream(new BufferedInputStream(System.in));
  var out=new DataOutputStream(new BufferedOutputStream(System.out));
  for(int i=0;i<Integer.parseInt(args[0]);i++){
    int x=in.readInt(),z=in.readInt();
    c.sample(x,z,true);
    out.writeShort(c.y);out.writeShort(c.b);
  }
  out.flush();
 }
}
""")
        buf=subprocess.check_output(['java','-Xmx640m','-XX:ActiveProcessorCount=1','-cp',
            os.pathsep.join(['build/next/mod','build','build/mod']),str(src),str(len(ix))],
            input=np.array([ix+x,iz+z],dtype='>i4').T.tobytes())
    yy,bb=np.frombuffer(buf,'>i2').reshape(-1,2).T
    assert np.all((bb==5)|(bb==16)),np.unique(bb)
    return zip(ix.tolist(),iz.tolist(),yy.tolist())

materials=['gravel','sand','clay','packed_mud','tuff','andesite',
           'mossy_cobblestone','cobblestone','moss_block','stone']
def shoal(x,z,y,s,wet,f,b,r,counts,rng):
    # Nested elongated sand bars, clay pockets, red-brown deep mud.
    depth=s.astype(int)//2+3
    q=np.select([f<-.48,f<-.1,f<.18,f<.6], [2,3,0,1],4)
    near=s<=18
    q[near]=np.select([f<-.42,f<.0,f<.35,f<.75],[2,1,0,5],7)[near]
    q[near&(f>.43)&(r>.5)]=6
    q[(s>48)&(f<.14)]=3
    # A long submerged gravel shelf only at the foot of a mineral bank.
    # The top two source layers including all surface tiles stay untouched.
    rise=np.maximum(0,np.floor(1.5*f+1.7*b-.45)).astype(int)
    rise=np.minimum(rise,np.minimum(4,depth-3))
    rise[~near]=0
    # Runs of a given depth, height and sediment along x.
    runs=np.where(wet,1+depth*256+rise*16+q,0)
    L,K=np.nonzero(runs!=np.pad(runs[:, :-1],((0,0),(1,0))))
    for j,i,end in zip(L.tolist(),K.tolist(),K[1:].tolist()):
        if not runs[j,i]:continue
        h=y-int(depth[j,i])
        box(x+i,h,z+j,x+end-1,h+int(rise[j,i]),z+j,materials[q[j,i]])
    counts['bed columns']=int(wet.sum())
    counts['raised shelves']=int((wet&(rise>0)).sum())
    grass=wet&(s>=3)&(s<26)&(r+.7*b>.54)&(f<.12)&(depth-rise>3)
    for j,i in np.argwhere(grass):
        if rng.random()<.34:
            put(x+i,y-depth[j,i]+rise[j,i]+1,z+j,'seagrass')
            counts['submerged grass']+=1

def fringes(x,z,y,s,wet,dry,f,b,r,counts,rng):
    # Outcrops aligned like the local bands of bedrock. Tapers and dark
    # waterline stones reveal gaps between closely spaced reed beds.
    avoid=road_buffer(x,z,s.shape)
    dry&=~avoid
    pick=rng.choice
    for i,j,h in bank_ground(x,z,dry):
        X,Z=x+i,z+j
        # Preserve the existing root flare on the western edge of Ruqin.
        if X==-4451 and Z==-16713:continue
        rock=f[j,i]-.29*r[j,i]-(.21 if y==4068 else 0)
        clump=r[j,i]+.53*b[j,i]
        if rock>.34:
            H=min(5,max(0,round(2.35*rock+.47*math.sin((X+.32*Z)/5)+rng.uniform(-.7,.5))))
            course=math.floor(.93*X+.37*Z+4*b[j,i])%11
            color=pick(['tuff','andesite','andesite','stone']) if course<9 else 'smooth_basalt'
            box(X,h-2,Z,X,h+H,Z,color)
            if clump>.23 or rng.random()<.15:
                put(X,h+H,Z,'mossy_cobblestone')
                if rng.random()<.58:put(X,h+H+1,Z,'moss_carpet')
            counts['stone bank']+=1
        elif clump>.39:
            put(X,h,Z,pick(['moss_block','moss_block','grass_block','rooted_dirt']))
            if clump>.63 and rng.random()<.30:
                # Paired vertical rush blades with occasional tawny seed tips.
                n=min(6,max(2,round(2.6+1.2*clump+rng.uniform(-1.8,1.4))))
                box(X,h+1,Z,X,h+n,Z,pick(['green_terracotta','green_wool','moss_block']))
                if n>=4 and rng.random()<.44:put(X,h+n+1,Z,'brown_wool')
                counts['rushes']+=1
            elif rng.random()<.67:
                put(X,h+1,Z,pick(['fern']*5+['short_grass']*3+['moss_carpet']*4+
                                (['allium','azure_bluet'] if clump>1.02 else [])))
                counts['groundcover']+=1
        else:
            put(X,h,Z,pick(['gravel','clay','gravel','andesite']) if f[j,i]>-.3 else
                pick(['sand','gravel','sand','clay','sand']))
            counts['shingle']+=1
    # Floating leaf rosettes occupy open water in sheltered bays. Every
    # pad is supported by a full source block. Preserve a continuous channel.
    quiet=wet&~avoid&(s>=5)&(s<34)&(r>.56)&(f<.07)
    selected=np.zeros_like(quiet)
    candidates=np.argwhere(quiet).tolist()
    rng.shuffle(candidates)
    for j,i in candidates:
        if selected[j,i] or rng.random()>.022:continue
        if y==3936 and rng.random()>.45:continue
        size=rng.randint(4,8)
        heading=rng.uniform(0,math.tau)
        for k in range(1,1+size*2):
            radius=math.sqrt(k)*1.4
            u=i+round(radius*math.cos(k*2.4+heading))
            v=j+round(radius*math.sin(k*2.4+heading))
            if not wet[v,u] or avoid[v,u] or selected[v,u]:continue
            put(x+u,y+1,z+v,'lily_pad')
            counts['lily pads']+=1
        selected[j-size:j+size+1,i-size:i+size+1]=True

def build():
    for x,z,y,s in basins():
        counts=Counter()
        rng=random.Random(3936+y)
        wet,dry,f,b,r=fields(x,z,y,s)
        shoal(x,z,y,s,wet,f,b,r,counts,rng)
        fringes(x,z,y,s,wet,dry,f,b,r,counts,rng)
        print(y,counts,flush=True)
