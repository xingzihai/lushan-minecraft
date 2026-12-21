"""High-level alignment following the existing W1 plan. All supports are seated in surveyed natural columns."""
from common import *
from section import u,top,pblock
from scipy.spatial import cKDTree
t=cKDTree(u[:,[1,3]])
def nearest(x,z):
 d,j=t.query([x,z])
 return float(d),int(j)
def line(x,z,i,k):
 # Four-connected Manhattan raster of a short cap beam.
 steps=abs(i-x)+abs(k-z)
 yield x,z
 if steps:
  for j in range(1,steps+1):
   a=round(abs(i-x)*j/steps)
   yield x+a*(1 if i>x else -1),z+(j-a)*(1 if k>z else -1)
def pillar_options():
 coords=set()
 for _,x,y,z,j in u[::3]:
  i,k=round(x),round(z)
  coords.update(product(inc(i-7,i+7),inc(k-7,k+7)))
 ok=set(p for p in coords if pblock(*p))
 out=[]
 for x,z in sorted(ok):
  if x>101 or x<-1156:continue
  if any(abs(x-i)<=2 and abs(z-k)<=2 for i,k in exits):continue
  d,j=nearest(x,z)
  if d>6.6:continue
  s,c,y,b,n=u[j]
  if max(top(i,k)[7]for i,k in line(x,z,round(c),round(b)))>int(y)-3:continue
  candidate=[(x,z)]
  for a,f in product([-1,1],repeat=2):
   p=[(x,z),(x+a,z),(x,z+f),(x+a,z+f)]
   q=[h for h in p if h in ok and top(*h)[7]<=int(y)-3 and h not in exits]
   if len(q)==2 and p[-1] in q:continue
   if len(q)>len(candidate):candidate=q
  out.append((s,d,j,x,z,candidate))
 return sorted(out)
def choose(opts):
 # Find a minimum-cost chain of anchor points rather than forcing a pier into a stand of trees.
 N=len(opts);score=np.full(N,np.inf);prev=np.full(N,-2)
 for i,(s,d,j,x,z,p) in enumerate(opts):
  cost=2.35+.52*d+.63*(4-len(p))
  if s-u[0,0]<=8:
   score[i]=cost+.05*(s-u[0,0])**2;prev[i]=-1
  for k in range(i-1,-1,-1):
   span=s-opts[k][0]
   if span>54:break
   if span<11:continue
   alt=score[k]+cost+.028*(span-19)**2
   if alt<score[i]:score[i]=alt;prev[i]=k
 s,i=min((score[i]+.05*(u[-1,0]-v[0])**2,i)for i,v in enumerate(opts)if u[-1,0]-v[0]<=8)
 if not np.isfinite(s):raise ValueError('no valid crossing')
 sel=[]
 while i>=0:
  sel.append(opts[i]);i=prev[i]
 return sel[::-1]
def surface(x,z,h):
 for y in range(int(h),int(h)-10,-1):
  b=set(atlas.cell(x,y,z))
  assert b<=OK,(x,y,z,b)
  if not b=={0}:return y
 raise ValueError(('no ground',x,z,h))
def piers(sel):
 rows=[];last=None
 for s,d,j,x,z,p in sel:
  _,c,y,b,n=u[j]
  h=int(y)
  a,f=round(c),round(b)
  feet=[]
  for i,k in p:
   low=surface(i,k,top(i,k)[0]+1)
   feet.append(low)
   for r in inc(low,h-3):
    m='polished_tuff' if r<low+2 else 'waxed_weathered_cut_copper' if r%9==0 else 'tuff_bricks'
    put(i,r,k,m)
   for e,g in line(i,k,x,z):
    put(e,h-3,g,'polished_tuff')
  # Reinforced tapered crossbeam to the spine. Ground placement is deliberately asymmetric.
  cap=list(line(x,z,a,f))
  for m,(i,k) in enumerate(cap):
   put(i,h-3,k,'polished_tuff')
   put(i,h-2,k,'waxed_weathered_cut_copper')
   for yy in range(h-4,h-7+m,-1):
    if yy>top(i,k)[7]:put(i,yy,k,'tuff_bricks')
  d0=u[min(j+2,len(u)-1)]-u[max(0,j-2)]
  dx,dz=d0[1],d0[3]
  for q in [-2.3,2.3]:
   i,k=round(c+q*dz/math.hypot(dx,dz)),round(b-q*dx/math.hypot(dx,dz))
   for l,r in line(a,f,i,k):
    if top(l,r)[7]<=h-3:put(l,h-3,r,'polished_tuff')
  rows.append([round(s,3),0 if last is None else round(s-last,3),a,f,h,x,z,min(feet),max(feet),len(p),';'.join('%d/%d'%pt for pt in p)])
  last=s
 with open('W1-piers.csv','w',newline='')as f:
  w=csv.writer(f);w.writerow('m span_to_previous centerX centerZ Y pierX pierZ low high feet footXZ'.split());w.writerows(rows)
 print('piers',len(rows),'span',max(row[1]for row in rows),'tallest',max(row[4]-row[7]for row in rows))
def girder(sel):
 coords=set()
 for _,x,y,z,j in u[::2]:
  i,k=round(x),round(z)
  coords.update(product(inc(i-4,i+4),inc(k-4,k+4)))
 coords=sorted(coords)
 ds,js=t.query(coords)
 tips=np.array([a[0]for a in sel])
 inside=set(p for p,d in zip(coords,ds)if d<=3.27)
 for (x,z),d,j in zip(coords,ds,js):
  if (x,z) not in inside:continue
  s,c,y,b,n=u[j];h=math.floor(y+1e-6)
  # Slab, rail alignment, glazed parapets with occasional lighted uprights.
  put(x,h-1,z,'polished_blackstone' if d<.56 else 'smooth_basalt' if d<1.7 else 'polished_andesite')
  edge=any(p not in inside for p in surrounding(x,z))
  m='waxed_oxidized_cut_copper' if edge else 'polished_tuff' if d<1.9 else 'tuff_bricks'
  put(x,h-2,z,m)
  if edge and d>=2.25:
   put(x,h,z,'ochre_froglight' if int(s)%12==1 else 'light_gray_stained_glass')
   put(x,h+1,z,'waxed_weathered_cut_copper' if int(s)%12==1 else 'light_gray_stained_glass')
  right=int(np.searchsorted(tips,s))
  if 0<right<len(tips):
   length=tips[right]-tips[right-1]
   if length>=32 and 1.0<=d<=2.5:
    for k in range(1,1+int(2+3*abs(2*(s-tips[right-1])/length-1))):
     if h-2-k>top(x,z)[7]:put(x,h-2-k,z,'waxed_weathered_cut_copper' if k==1 else 'tuff_bricks')
def platform(x,y,z,depth,index):
 # depth=0 is the boarding edge, depth=4 the protected rear railing
 put(x,y-2,z,'waxed_oxidized_cut_copper')
 put(x,y-1,z,'polished_tuff')
 put(x,y,z,'lime_concrete' if depth==0 else 'yellow_concrete' if depth==1 and index%6 in (1,2) else 'spruce_planks')
 for h in inc(y+1,y+4):put(x,h,z,None)
 if depth>=4:
  put(x,y+1,z,'light_gray_stained_glass')
  put(x,y+2,z,'light_gray_stained_glass')
 if depth>=4 and index%6==0:
  for h in inc(y+1,y+4):put(x,h,z,'stripped_dark_oak_wood')
 if depth:
  m='ochre_froglight' if index%6==0 and depth==2 else 'waxed_weathered_cut_copper' if depth in (1,4) else 'stripped_spruce_wood'
  put(x,y+5,z,m)
def bridges():
 # Huayin Lane, Ruqin Lake South, Huajing East.
 for a,b,y,z,d in [(20,52,1112,-4666,1),(-966,-942,1053,-4119,-1),(-1155,-1131,1045,-4093,1)]:
  for x,k in product(inc(a,b),inc(0,4)):platform(x,y,z+d*(2+k),k,x-a)
 # Diagonal station at Tingquan North. Centreline x+z=-4820.
 for x,z in product(inc(-429,-404),inc(-4422,-4397)):
  k=-4820-x-z;s=z-x+4010
  if 0<=s<=34 and 3<=k<=9:
   platform(x,1087,z,[0,0,1,2,3,4,4][k-3],s//2)
 for a,b,y,c,d in [(29,32,1112,-4660,-4646),(-947,-944,1053,-4129,-4125),(-418,-415,1087,-4414,-4411)]:
  for x,z in product(inc(a,b),inc(c,d)):
   put(x,y-2,z,'waxed_oxidized_cut_copper')
   put(x,y-1,z,'polished_tuff')
   put(x,y,z,'spruce_planks')
   for h in inc(y+1,y+4):put(x,h,z,None)
   if x in (a,b) and z not in (-4660,-4125,-4411,-4412) or z in (-4646,-4129,-4414):
    put(x,y+1,z,'light_gray_stained_glass')
    put(x,y+2,z,'light_gray_stained_glass')
 for (x,z),(base,y,offset) in exits.items():
  if (x,z)!=(31,-4647):
   put(x,base,z,'polished_tuff')
   i,k=x+offset[0],z+offset[1]
   for h in inc(min(surface(i,k,top(i,k)[0]+1),base),base):put(i,h,k,'polished_tuff')
  ladder(x,z,base,y,offset)
 # Upper accesses above the tracks are deliberately separate from the R0 passage.
 for x in inc(-1140,-1136):
  for h in inc(1046,1048):put(x,h,-4087,None)
  put(x,1046,-4087,'light_gray_stained_glass')
  put(x,1047,-4087,'light_gray_stained_glass')
exits={
 (31,-4647):(1088,1112,(0,-1)),
 (-417,-4413):(1045,1087,(0,1)),
 (-945,-4128):(1021,1053,(-1,0)),
 (-1138,-4088):(1023,1045,(-1,0))}
if __name__=='__main__':
 opts=pillar_options()
 blocked=set()
 while True:
  sel=choose([p for p in opts if not any(k in blocked for k in p[-1])])
  before=len(blocked)
  for row in sel:
   for x,z in row[-1]:
    if any(not set(atlas.cell(x,y,z))<=OK for y in inc(int(top(x,z)[0])-2,int(u[row[2],2])-3)):blocked.add((x,z))
  if len(blocked)==before:break
 print('discarded support columns',len(blocked))
 piers(sel);girder(sel);bridges();align_bed([(x+.5,y,z+.5) for _,x,y,z,_ in u],'W1');write('W1')
