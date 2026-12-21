"""Absolute metre integer construction overlays, using the existing survey only."""
from stations import *
import csv,gzip,io,math,hashlib,struct
from collections import Counter,defaultdict
from itertools import product
root=Path(__file__).resolve().parent
plans=Path(os.environ.get('PLANS',root/'inputs'))
D={}
def put(x,y,z,m):
 assert int(x)==x and int(y)==y and int(z)==z
 D[int(x),int(y),int(z)]=m or '0'
def inc(a,b):return range(int(a),int(b)+1)
def prism(x1,x2,y1,y2,z1,z2):
 return product(inc(x1,x2),inc(y1,y2),inc(z1,z2))
def read_rows(path):return list(csv.reader(Path(path).read_text(encoding='utf-8-sig').splitlines()))
def white(m):return m=='0' or m.startswith('ladder')
def encoded(m):
 m={"ochre_froglight":"53","stripped_dark_oak_wood":"64","stripped_spruce_wood":"92"}.get(m,m)
 return "minecraft:"+m if not m.isdigit() and ":" not in m else m
def export(path,rows):
 buf=io.StringIO(newline='')
 w=csv.writer(buf);w.writerow(['x','y','z','material']);w.writerows(rows)
 data=buf.getvalue().encode();p=Path(path)
 p.write_bytes(gzip.compress(data,compresslevel=5,mtime=0) if p.suffix=='.gz' else data)
def nodes(name):
 p=(root/'mtr' if (root/'mtr').exists() else root.parent/'mtr')/(name+'-nodes.csv')
 return [tuple(map(int,r[:3])) for r in read_rows(p)[1:]]
def write(name):
 nn=nodes(name)
 for k in nn:
  assert D.get(k,'0')=='0',(name,k,D.get(k))
  D.pop(k,None)
 export(name+'.csv.gz',[(*k,encoded(m))for k,m in sorted(D.items())])
 export(name+'-air.csv',[(*k,'0')for k in nn])
 print(name,len(D),'nodes',len(nn),'air',sum(m=='0'for m in D.values()),'materials',len(set(D.values())))
def ladder(x,z,b,t,offset=(-1,0),existing=False):
 # b,t are integers for the lower and upper landing floors
 a,c=offset
 face={(-1,0):'east',(1,0):'west',(0,-1):'south',(0,1):'north'}[offset]
 for y in inc(b+1,t):
  put(x+a,y,z+c,'stripped_spruce_wood' if y%6 else 'ochre_froglight')
  put(x,y,z,'ladder[facing='+face+',waterlogged=false]')
 for y in inc(t+1,t+2):put(x,y,z,None)
def stairs(x,z,b,t,span):
 # Each two-flight staircase rises by six metres. Landings face the platform.
 for i,y,k in prism(x,x+4,b+1,t+3,z,z+span):
  put(i,y,k,None)
 for h in range(b,t,6):
  for k in inc(z,z+span):
   for i,y in [(x,h),(x,h+6),(x+4,h+3)]:put(i,y,k,'spruce_planks')
  for j in range(1,4):
   for i,y,k,d in [(x+j,h+j,z,'east'),(x+4-j,h+3+j,z+span,'west')]:
    put(i,y,k,'spruce_stairs[facing='+d+',half=bottom,shape=straight,waterlogged=false]')
  for y in inc(h+1,h+6):
   for i in inc(x+1,x+3):
    for k in inc(z+1,z+span-1):
     put(i,y,k,'ochre_froglight' if y%3==1 and i==x+2 else 'waxed_oxidized_cut_copper'if y%3==2 else 'polished_tuff')
def load(name):
 with gzip.open(root/(name+'.csv.gz'),'rt')as f:
  return {tuple(map(int,row[:3])):row[3].removeprefix('minecraft:') for row in list(csv.reader(f))[1:]}
def surrounding(x,z):
 return [(x-1,z),(x+1,z),(x,z-1),(x,z+1)]
def roof(name,h,stem):
 return 'ochre_froglight' if h%4==1 else 'stripped_spruce_wood' if h%4==0 else stem
def align_bed(axis,name):
 # Minecraft rails are continuous. Choose a full block or bottom half slab no higher
 # than the lowest sampled rail within a 1.6 metre radius, including half-cell shifts.
 from scipy.spatial import cKDTree
 a=np.asarray(axis,dtype=float)
 t=cKDTree(a[:,[0,2]]-.5)
 nodecols={(x,z):y for x,y,z in nodes(name)}
 pts=set()
 for x,y,z in a:
  if y%1==0:continue
  i,k=math.floor(x),math.floor(z)
  pts.update(product(inc(i-2,i+2),inc(k-2,k+2)))
 changes=Counter()
 for i,k in sorted(pts):
  hits=t.query_ball_point((i,k),1.60)
  if not hits:continue
  lo=min(a[j,1]for j in hits)
  hi=max(a[j,1]for j in hits)
  if (i,k) in nodecols:
   # A rail block requires the entire cell directly below, even at a vertical-curve tangent.
   assert abs(nodecols[i,k]-lo)<.02
   continue
  h=math.floor(lo+1e-8)
  if hi-lo<1e-8:continue
  old=next((y for y in range(math.ceil(hi)+1,h-3,-1) if D.get((i,y,k),'0')!='0'),None)
  assert old is not None and h-1<=old<=h,(name,i,k,h,old)
  d,j=t.query((i,k))
  if h-1<old:
   # Reduce local ballast shoulder as well. The supporting slab remains bonded.
   put(i,h-1,k,'polished_blackstone' if d<.60 else 'smooth_basalt')
   put(i,h,k,None)
   changes['lowered']+=1
  if lo-h>=.500001:
   put(i,h,k,('polished_blackstone_slab' if d<.60 else 'polished_deepslate_slab')+'[type=bottom,waterlogged=false]')
   changes['half']+=1
 print(name,'refined bed',dict(changes))
