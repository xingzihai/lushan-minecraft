"""Station and double bore from MTR rail positions, with an independent egress at the north terminus."""
from common import *
from scipy.spatial import cKDTree
def bore():
 axis=np.array([list(map(float,r[2:5])) for r in read_rows(plans/'commute/all.csv') if r[0].startswith('C2.')])
 assert len(axis)>4000
 t=cKDTree(axis[:,[0,2]]-.5)
 skin=set()
 columns=set()
 for x,y,z in axis:
  i,j=math.floor(x),math.floor(z)
  columns.update(product(inc(i-4,i+4),inc(j-4,j+4)))
 coords=sorted(columns)
 dist,idx=t.query(coords)
 heights={}
 for p,d,j in zip(coords,dist,idx):
  if d>3.45:continue
  y=axis[j,1]
  heights[p]=(math.floor(y+1e-5),math.ceil(y-1e-5),d)
 stations=[(156,-4618,1060,0),(24,-4642,1060,0),(-364,-5058,1068,1)]
 station={}
 for x,z,y,rot in stations:
  for i,k in product(inc(-27,27),inc(-9,9)):
   p=(x+k,z+i) if rot else (x+i,z+k)
   station[p]=(i,k)
   heights[p]=(y,y,abs(abs(k)-6))
 # Solid sidewall traced along the full circumference of both bores.
 for (x,z),info in heights.items():
  for p in surrounding(x,z):
   if p not in heights:skin.add(p)
 for x,z in sorted(skin):
  neighbors=[heights[p]for p in surrounding(x,z)if p in heights]
  hall=any(p in station for p in surrounding(x,z))
  lo=min(h[0] for h in neighbors)
  hi=max(h[1] for h in neighbors)
  for y in inc(lo-2,hi+5):
   dy=y-lo
   m='tuff_bricks'
   if dy==-2:m='deepslate_bricks'
   elif dy==0:m='deepslate_tiles'
   elif dy==2:m='cyan_terracotta' if hall else 'waxed_oxidized_cut_copper'
   elif (x+z)%8==1 and dy==3:m='ochre_froglight'
   elif (x+z)%8==0:m='stripped_spruce_wood' if hall else 'polished_tuff'
   elif hall:m='calcite' if dy<4 else 'stripped_dark_oak_wood'
   put(x,y,z,m)
 for (x,z),(lo,hi,d) in heights.items():
  hall=(x,z) in station
  if hall:i,k=station[x,z]
  put(x,lo-2,z,'deepslate_bricks')
  put(x,lo-1,z,'polished_blackstone' if d<.56 else 'polished_andesite' if (x-z)%5==0 else 'smooth_basalt')
  for y in inc(lo,hi+4):put(x,y,z,None)
  lamp=(i%4==1 and k%4==0) if hall else ((x+2*z)%7==0 and d<1.35)
  m='ochre_froglight' if lamp else 'stripped_dark_oak_wood' if hall and i%4==0 else 'polished_tuff' if (x-z)%6==0 else 'tuff_bricks'
  put(x,hi+5,z,m)
  if hall and -24<=i<=23 and -4<=k<=4:
   m='smooth_stone' if (i+k)%4 else 'polished_diorite'
   if abs(k)==4:m='light_blue_concrete'
   if abs(k)==3 and i%8 in (1,2,3):m='yellow_concrete'
   if k==0:m='waxed_oxidized_cut_copper'
   put(x,lo,z,m)
   if k==0 and i in (-16,-8,8,16):
    for y in inc(lo+1,hi+4):
     put(x,y,z,'ochre_froglight' if y==lo+3 else 'stripped_dark_oak_wood')
   if k in (-1,1) and i in (-16,16):
    put(x,lo+1,z,'spruce_stairs[facing='+('east' if k==-1 else 'west' if x<0 and z<-5000 else 'north' if k==1 else 'south')+',half=bottom,shape=straight,waterlogged=false]')
 # Ropeway upper terminal, forest opening selected from native cells.
 ladder(-364,-5061,1068,1131)
 for x,z in product(inc(-365,-363),inc(-5062,-5060)):
  if (x,z) in [(-364,-5061),(-365,-5061)]:continue
  put(x,1131,z,'ochre_froglight' if z==-5062 and x==-364 else 'polished_tuff')
  for h in (1132,1133):put(x,h,z,None)
 put(-365,1132,-5061,'ochre_froglight')
 align_bed(axis,'C2')
 for k in load('R0'):D.pop(k,None)
if __name__=='__main__':
 bore();write('C2')
