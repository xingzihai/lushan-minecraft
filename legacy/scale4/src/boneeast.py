"""Ridge edition: refine only natural, treeless rock beyond the existing visitor works.

Use the original road-aware generator as the height source. Preserve all columns
touched by the peak models, landing decks, decking, rock inscriptions and pines.
The dips, joint families and exposed bands are visual interpolation, not surveyed
geology. Heights expressed as voxel indices (top of ground plus one = foot).
"""
from draw import grade,dem,ndi,np,Path
import subprocess, tempfile, os

# Geographic anchors, local strike in grid degrees, crown cap in block indices.
# The 5th summit's higher built lookout is retained on the east shoulder.
sites=[(15115,-8394,-39,5414),(16617,-9614,-39,5442),
       (-7613,12899,-32,5893),(2356,-7310,2,10000),
       (3782,-22115,49,10000),(5563,-24226,27,10000)]
r=477
n=2*r+1
def substrate():
    # Sample after compiling Terrain and before assembling the final world.
    source="""import lu.Terrain;
import java.io.*;
class EastStone {
 public static void main(String[] a) throws Exception {
  Terrain.Column c=new Terrain.Column();
  try(var stream=new DataOutputStream(new BufferedOutputStream(System.out))){
   int r=Integer.parseInt(a[0]);
   for(int i=1;i<a.length;i+=2){
    int cx=Integer.parseInt(a[i]),cz=Integer.parseInt(a[i+1]);
    for(int z=cz-r;z<=cz+r;z++) for(int x=cx-r;x<=cx+r;x++){
     c.sample(x,z,true);
     stream.writeShort(c.y);stream.writeByte(c.b);stream.writeByte(c.species);
    }
   }
  }
 }
}"""
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp,'EastStone.java')
        p.write_text(source)
        seq=[str(v) for a in sites for v in a[:2]]
        raw=subprocess.check_output(['java','-XX:ActiveProcessorCount=1','-Xmx540m','-cp',
               os.pathsep.join(('build','build/mod','gen')),str(p),str(r),*seq])
    return np.frombuffer(raw,dtype=[('h','>i2'),('b','u1'),('plant','u1')]).reshape(len(sites),n,n)

def guard(x,z):
    # Rectangle union via a summed-area table, including explicit air operations.
    g=np.zeros((n+1,n+1),'i')
    for key in ('summits','headlands'):
        op=np.memmap('gen/'+key+'.ops',dtype='>i4,(5,)>i4,>u2',mode='r')
        l=op['f0'];near,right,far=op['f1'][:,1],op['f1'][:,2],op['f1'][:,4]
        idx=(right>=x)&(l<x+n)&(near<z+n)&(far>=z)
        a,b=np.maximum(l[idx]-x,0),np.minimum(right[idx]-x+1,n)
        c,d=np.maximum(near[idx]-z,0),np.minimum(far[idx]-z+1,n)
        for X,Z,v in ((a,c,1),(b,c,-1),(a,d,-1),(b,d,1)):
            np.add.at(g,(Z,X),v)
    return g.cumsum(0).cumsum(1)[:-1,:-1]>0

def ease(t):
    v=np.clip(t,0,1)
    return v*v*(3-2*v)

def roots(cx,cz):
    # Terrain.Chunk.woods places at most one trunk per 24x24 patch.
    # Protect *all* candidate root fans, including currently empty patches.
    def hashcode(i,j):
        s=(i*1140071481+j*673264597+264841)&0xffffffff
        s=((s^(s>>16))*0x7feb352d)&0xffffffff
        s=((s^(s>>15))*0x846ca68b)&0xffffffff
        return (s^(s>>16))&0x7fffffff
    keep=np.zeros((n,n),bool)
    for i in range((cx-r)//24-1,(cx+r)//24+2):
        for j in range((cz-r)//24-1,(cz+r)//24+2):
            x=i*24+hashcode(i,j)%23-cx+r
            z=j*24+hashcode(j-579,i)%23-cz+r
            if -6<=x<n+6 and -6<=z<n+6:
                keep[max(0,z-6):z+7,max(0,x-6):x+7]=True
    return keep

def refine(tag,site,data):
    cx,cz,angle,peak=site
    floor=data['h'].astype('f')
    mat=data['b']
    z,x=np.mgrid[-r:r+1,-r:r+1].astype('f')
    radius=np.hypot(x,z)
    lock=guard(cx-r,cz-r)
    # Preserve vegetation and avoid water or any road by a generous margin.
    safe=~ndi.maximum_filter(lock|np.isin(mat,[19,20,21,22,23,24,50,51]),size=39)
    protect=data['plant']!=0
    if tag in (12,13,15):protect &= roots(cx,cz)
    safe&=np.isin(mat,[1,4,5,6,7,8,9,46])&~protect
    safe&=(radius<r-4)&(radius>36)
    margin=ndi.distance_transform_cdt(safe,metric='chessboard')
    t=ease((margin-2)/(7 if tag in (12,13,15) else 16))*ease((r-radius-9)/64)
    # Reference by geographic index. Bilinear GLO-30 gives a conservative
    # profile without cubic crest overshoot. Blend only part of the residual.
    gz=(540+(z+cz)*(900/110850.0)).astype('f')
    gx=(630+(x+cx)*(900/96960.0)).astype('f')
    target=ndi.map_coordinates(dem,[gz,gx],order=1,output='f')*4.-1
    macro=ndi.gaussian_filter(floor,6.)
    dz,dx=np.gradient(macro)
    slope=np.hypot(dx,dz)
    rng=np.random.default_rng(327124+tag)
    def field(scale):
        a=rng.standard_normal((n//scale+6,)*2,dtype='f')
        return ndi.map_coordinates(a,[(z+r)/scale+2,(x+r)/scale+2],order=3)
    # Broad coherent spurs and recessed cross-joints. The two Wulao
    # exposures follow one strike. Tighter tilted ribbons weather in relief.
    ang=np.deg2rad(angle).astype('f')
    u=np.cos(ang)*x+np.sin(ang)*z
    v=np.cos(ang)*z-np.sin(ang)*x
    roll=field(67)
    seam=field(21)
    micro=field(6)
    band=macro+.37*v+.11*u+3.7*roll+.82*seam+.26*micro
    f=band%26
    cleavage=np.exp(-((f-8)/3.4)**2)
    hard=ease((f-8)/6)*ease((25-f)/5)
    joint=np.abs(((u+.16*v+roll*6+1.3*seam+20)%40)-20)
    groove=np.exp(-(joint/3.6)**2)
    ribs=np.cos((u+7*roll+2*seam)*.110)
    # Preserve large-scale profile at every shoulder; limit movement to 2 m.
    corr=4.8*np.tanh((target-floor)/9.)
    detail=(1.35*hard-1.6*cleavage-1.55*groove+.42+.9*ribs)*ease((slope-.55)/.65)
    h=np.rint(floor+t*np.clip(corr+detail,-8,8))
    h=np.where(safe,np.minimum(h,peak),floor)
    # Keep the initial slopes at protected edges, constrain new ledges.
    cross=ndi.generate_binary_structure(2,1)
    for _ in range(6):
        lo=ndi.maximum_filter(h,footprint=cross)-3
        hi=ndi.minimum_filter(h,footprint=cross)+3
        h=np.where(safe,np.clip(h,np.minimum(lo,floor),np.maximum(hi,floor)),floor)
    edit=safe & ((h!=floor)|((t>.64)&((hard>.6)|(cleavage>.6)|(groove>.67))))
    palette=('stone','andesite','tuff','smooth_basalt','diorite','mossy_cobblestone')
    color=np.where((f>16)&(f<22),1,0)
    color[(f>22)&(seam>.37)]=2
    color[(f>14)&(f<15.5)&(roll>.25)]=4
    color[groove>.66]=3
    color[(cleavage>.47)&(seam>.26)]=5
    color[(cleavage>.63)&(seam<=.26)]=2
    code=np.where(edit,h.astype('i')*8+color,-1)
    runs=0
    for j,row in enumerate(code):
        cuts=np.flatnonzero(np.diff(row,prepend=-1,append=-1))
        for a,b in zip(cuts,cuts[1:]):
            m=int(row[a])
            if m<0:continue
            grade(cx-r+a,cz-r+j,cx-r+b-1,cz-r+j,m//8,palette[m%8])
            runs+=1
    cnt=int(edit.sum())
    def err(a):return round(float(abs(a-target)[edit].mean())/4,3) if cnt else 0
    print('East',tag,cx,cz,'runs',runs,'surf',cnt,'height',int((h!=floor).sum()),'mean abs diff to bilinear GLO (m)',err(floor),err(h),'max shift',int(abs(h-floor).max()),flush=True)
    assert not (edit&lock).any() and not (edit&protect).any()

def build():
    for i,(site,data) in enumerate(zip(sites,substrate()),10):
        refine(i,site,data)
