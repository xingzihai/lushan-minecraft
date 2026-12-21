from draw import *
import draw, subprocess, tempfile
from town import _Frame

# Preserve the Paths edition's surveyed building selection and deterministic
# architecture, independent of changes in soft landscaping envelopes.
def build():
 r=random.Random(19317)
 pads=[1385, 1388, 2207, 3001, 3003, 3004, 3005, 3032, 3037, 3040, 3055, 3057, 3060, 3062, 3067, 3071, 3073, 3083, 3089, 3102, 3103, 3105, 3107, 3114, 3115, 3128, 3130, 3132, 3219, 3220, 3222, 3224, 3225, 3233, 3234, 3235, 3270, 3273, 3279, 3280, 3282, 3283, 3284, 3286, 3287, 3290, 3291, 3296, 3297, 3299, 3302, 3304, 3306, 3308, 3309, 3312, 3325, 3327, 3328, 3330, 3331, 3334, 3335, 3336, 3337, 3446, 3447, 3448, 3449, 3450, 3452, 3454, 3455, 3456, 3457, 3458, 3460, 3461, 3465, 3466, 3467, 3468, 3478, 3483, 3484, 3485, 3488, 3491, 3492, 3493, 3496, 3497, 3498, 3500, 3506, 3514, 3593, 3596, 3597, 3602, 3604, 3605, 3767, 3769, 3787, 3789, 3795, 3798, 3805, 3819, 3820, 3828, 3829, 3830, 3846, 3847, 4250, 4251, 4253, 4254, 4272]
 n=0
 for i in pads:
  t,p=ways[i]
  assert 'building' in t
  x,z=map(int,(np.min(p,0)+np.max(p,0))//2)
  w,l=(np.ptp(p,0)*.346).astype(int).tolist()
  w=min(w,40);l=min(l,30)
  y=dem4(x,z)
  n+=1
  clear(x-w-14,z-l-14,x+w+14,z+l+14)
  grade(x-w-3,z-l-4,x+w+3,z+l+6,y,'grass_block')
  wall=r.choice(['white_terracotta','calcite','bricks','smooth_sandstone','stone_bricks','polished_diorite'])
  roof=r.choice(['bricks','bricks','red_terracotta','orange_terracotta','dark_prismarine','deepslate_tiles'])
  trim='smooth_quartz' if wall in ['bricks','stone_bricks','white_terracotta']else 'stripped_dark_oak_log'
  floors=r.choice([1,2,2,2,3]);h=14*floors
  for k in range(floors):
   a=y+k*14
   box(x-w,a,z-l,x+w,a,z+l,'spruce_planks')
   for side in [-1,1]:
    for v in [0,1]:
     def facade(i,j,u,t,b):
      if v:box(x+side*w,a+j,z+i,x+side*w,a+t,z+u,b)
      else:box(x+i,a+j,z+side*l,x+u,a+t,z+side*l,b)
     m=l if v else w
     facade(-m,1,m,13,wall);facade(-m,13,m,13,trim)
     for i in range(-m+5,m-4,10):
      facade(i-2,4,i+2,10,'light_blue_stained_glass')
      facade(i,4,i,10,trim);facade(i-2,8,i+2,8,trim)
      facade(i-3,3,i+3,3,trim)
     for i in (-m,m):facade(i,1,i,13,trim)
   box(x-w+2,a+13,z-l+2,x+w-2,a+13,z+l-2,'birch_planks')
   for i in [-w//2,w//2]:put(x+i,a+12,z,'lantern:hanging=true')
  box(x-3,y+1,z+l,x+3,y+10,z+l,'air')
  for j in range(-l-3,l+4):
   t=y+h+round((l+3-abs(j))*.61)
   box(x-w,y+h,z+j,x-w,t,z+j,wall);box(x+w,y+h,z+j,x+w,t,z+j,wall)
   box(x-w-3,t,z+j,x+w+3,t+1,z+j,roof)
  box(x-w+5,y+h,z-4,x-w+8,y+h+round(l*.6)+5,z,'bricks')
  box(x-w+4,y+h+round(l*.6)+6,z-5,x-w+9,y+h+round(l*.6)+6,z+1,trim)
  box(x-8,y,z+l+1,x+8,y,z+l+6,'polished_andesite')
  box(x-9,y+12,z+l,x+9,y+13,z+l+7,roof)
  for i in [-7,7]:box(x+i,y,z+l+5,x+i+1,y+12,z+l+6,trim)
  put(x,y+11,z+l+3,'lantern:hanging=true')
 print('other villas',n)

 if draw.output:
  draw.output.flush()
  tie_banks()

# Sample the terrain including the exact road crossfalls, cubic elevation
# interpolation, vegetation biomes and fine relief used at export.
SAMPLER="""
import lu.Terrain;
import java.io.*;
class Banks {
 public static void main(String[] args)throws Exception{
  Terrain.Column c=new Terrain.Column();
  try(var out=new DataOutputStream(new BufferedOutputStream(System.out,262144))){
   for(int j=0;j<args.length;j+=4){
    int x=Integer.parseInt(args[j]),z=Integer.parseInt(args[j+1]);
    int X=Integer.parseInt(args[j+2]),Z=Integer.parseInt(args[j+3]);
    for(int b=z;b<Z;b++)for(int a=x;a<X;a++){
     c.sample(a,b,true);
     out.writeShort(c.y);
     out.writeShort(c.b);
    }
   }
  }
 }
}
"""
def read_ops(name):
 rows=np.memmap('gen/'+name+'.ops',mode='r',dtype=[('p','>i4',(6,)),('b','>u2')])
 mats=draw.names if name=='suburbs' else json.loads(Path('gen/'+name+'.json').read_text())[0]
 return rows,mats

def tie_banks():
 # Solver collars are inside the prebuilt regions, each with a free boundary
 # at original terrain. The height solve takes place in world X/Z, not in
 # rotated building grids, so neighbouring pads share a single hillside.
 zones={
 'cable':(-2162,-20780,-819,-19492),
 'hall':(-1672,-14600,-533,-13472),
 'meilu':(1016,-17120,2210,-15964),
 'academy':(23415,4380,24275,5185),
 'donglin':(-12245,-32105,-11415,-30866),
 'pagoda':(-13900,-32192,-13250,-31421),
 'xiufeng':(2180,24805,2976,25615),
 'town':(-1235,-19487,2408,-17828)}
 with tempfile.TemporaryDirectory() as td:
  f=Path(td)/'Banks.java'
  f.write_text(SAMPLER)
  ref=subprocess.check_output(['java','-XX:ActiveProcessorCount=1','-Xmx550m','-cp','build:build/mod',str(f)]+[str(c)for bounds in zones.values()for c in bounds])
 import re
 mats=re.search('KEYS=\\("([^"]+)"',Path('src/lu/Terrain.java').read_text()).group(1).split()
 ref=np.frombuffer(ref,dtype='>i2').reshape(-1,2)
 data={s:read_ops(s) for s in ('town','temples','suburbs')}
 for name,(x,z,u,v) in zones.items():
  n=(v-z)*(u-x)
  base=ref[:n].reshape(v-z,u-x,2).astype(np.int16)
  ref=ref[n:]
  solve(name,x,z,base,mats,data)

def solve(name,x,z,base,mats,data):
 raw=base[:,:,0]
 h=raw.copy()
 nz,nx=raw.shape
 j,i=np.ogrid[:nz,:nx]
 X,Z=x+i,z+j
 grade_name='temples' if name in ('academy','donglin','pagoda','xiufeng') else 'town'
 pal=data[grade_name][1]
 b=np.full_like(raw,-1)
 keep=np.zeros_like(h,bool)
 road=np.zeros_like(h,bool)
 area=np.zeros_like(h,bool)
 rows=data[grade_name][0]
 a=rows['p']
 ids=np.where((a[:,4]==-9999)&(a[:,0]>=x)&(a[:,3]<x+nx)&(a[:,2]>=z)&(a[:,5]<z+nz))[0]
 a=rows['p'][ids].astype(int)
 aa,y,bb,cc,_,dd=a.T
 aa-=x;cc-=x;bb-=z;dd-=z
 mm=rows['b'][ids]
 one=(aa==cc)&(bb==dd)
 if name=='town':
  first=np.flatnonzero(rows['p'][:,4]==-9998)[0]
  r=ids<first
  road[bb[r],aa[r]]=True
 h[bb[one],aa[one]]=y[one]
 b[bb[one],aa[one]]=mm[one]
 for k in np.flatnonzero(~one):
  s=np.s_[bb[k]:dd[k]+1,aa[k]:cc[k]+1]
  h[s]=y[k];b[s]=mm[k]
 area=b>=0
 # Standalone street paving, terraces and all physical structures are fixed.
 if grade_name=='temples':
  ax,az=np.load('gen/court-'+name+'.npy')
  keep[az-z,ax-x]=True
 elif name=='town':
  keep=area&((b!=pal.index('polished_andesite'))|road)
 elif name=='cable':
  a=_Frame(-1533,4494,-20080,-math.atan2(484,536))
  u=np.rint((X-a.x)*a.co+(Z-a.z)*a.si)
  v=np.rint((Z-a.z)*a.co-(X-a.x)*a.si)
  staircase=(abs(u)<=19)&(v>=100)&(v<=232)
  upper=(abs(u)<=74)&(v>=-95)&(v<=101)
  lower=(X>=-1359)&(X<=-1040)&(Z>=-19993)&(Z<=-19843)
  keep=area&(staircase|upper|lower|(v<-166)&(abs(u)<=56))
  # Keep the bottom landing. The sloped planting strip between the stairs
  # and lower court extends into what was a sheer paved edge.
  keep|=area&(X>=-1415)&(X<=-1040)&(Z>=-19934)&(Z<=-19843)&(h==4440)
 elif name in ('meilu','hall'):
  if name=='hall':
   a=_Frame(-1086,3990,-14111,-.737)
   limits=(-110,110,-76,139)
  else:
   a=_Frame(1579,4260,-16509,1.090)
   limits=(-90,106,-60,142)
  u=np.rint((X-a.x)*a.co+(Z-a.z)*a.si)
  v=np.rint((Z-a.z)*a.co-(X-a.x)*a.si)
  left,right,back,front=limits
  keep=area&((b!=pal.index('grass_block'))|((u>=left)&(u<=right)&(v>=back)&(v<=front)))
 # Existing villa yards stay exactly as built and constrain both slopes.
 yard=np.zeros_like(keep)
 if grade_name=='town':
  a=data['suburbs'][0]['p']
  for ax,y,az,au,_,av in a[a[:,4]==-9999]:
   if ax<x or az<z or au>=x+nx or av>=z+nz:continue
   s=np.s_[az-z:av-z+1,ax-x:au-x+1]
   h[s]=y;yard[s]=True
 keep|=yard|(base[:,:,1]==19)&~area
 # Solve a screened Laplace surface by successively shrinking the diffusion
 # stencil. Reapply geometric constraints at every scale. The final iterations
 # use adjacent columns to distribute the residual cut/fill without a cliff.
 H=raw.astype('f')
 H[keep]=h[keep]
 sizes=([113,87,61,39,25,15] if name in ('hall','cable','academy') else [59,41,27,15])+[9,7,5,3]
 for size in sizes:
  for _ in range(3 if size>5 else 10):
   P=ndi.uniform_filter(H,size,mode='nearest')
   H[~keep]=P[~keep]
   H[keep]=h[keep]
  if size==sizes[0]:
   # Freeze natural terrain away from this site. Preserve surrounding roadways
   # and tree stands, particularly in the wider commercial district.
   d=ndi.distance_transform_edt(~(area|yard))
   cutoff=np.minimum(np.minimum(j,nz-1-j),np.minimum(i,nx-1-i))
   weight=np.minimum(np.clip((size-d)/max(1,size*.68),0,1),np.clip(cutoff/35,0,1))
   weight=weight*weight*(3-2*weight)
   keep|=(weight==0)&~area
   H[keep]=h[keep]
 # Preserve remote foliage and avoid levelling small relief away from the pad.
 delta=(H-raw)*weight
 taper=1.8*np.clip((d-7)/24,0,1)
 y=np.rint(raw+np.sign(delta)*np.maximum(0,np.abs(delta)-taper)).astype('i2')
 if name=='cable':
  # The concourse has decorative flush striping. Do not undercut these tiles.
  stripe=(X>=-1401)&(X<=-1040)&(Z>=-19993)&(Z<=-19852)&(h==4440)
  y[stripe]=np.maximum(y[stripe],4440)
 y[keep]=h[keep]
 edit=(y!=h)&~keep
 print('bank',name,'adjusted',int(edit.sum()),'worst edge',max(abs(np.diff(y,axis=k)).max() for k in (0,1)),flush=True)
 # Run-length-encode only the altered columns. Decals and tree shapes are
 # independent drawing operations and retain their exact world coordinates.
 mapid=np.zeros(len(mats),'i')
 for m in np.unique(base[:,:,1][edit&~area]):
  mapid[m]=material(mats[m])
 grass=material('grass_block')
 B=mapid[base[:,:,1]]
 B[area]=grass
 # Mineral and moss bands on steep man-made banks, including the west
 # head of the academy brook. The stone apron follows the new contours.
 rock=material('andesite')
 moss=material('moss_block')
 g=np.hypot(*np.gradient(y.astype('f')))
 bands=(X//13+Z//9+y//5)%5
 bank=edit & (area | np.isin(base[:,:,1],[1,4,5,6,7,8,11,12,13,14]))
 B[bank&(g>0.65)]=np.where(bands[bank&(g>0.65)]<2,moss,rock)
 code=np.where(edit,y.astype('i')*65536+B,-1)
 for k,row in enumerate(code):
  cuts=np.flatnonzero(np.diff(row,prepend=-1,append=-1))
  for s,t in zip(cuts,cuts[1:]):
   if row[s]>=0:
    grade(x+s,z+k,x+t-1,z+k,y[k,s],draw.names[B[k,s]])
