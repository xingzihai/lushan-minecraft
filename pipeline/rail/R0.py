from common import *
masks=dict(np.load(plans/'station/masks.npz'))
def cell(k,x,z):return bool(masks[k][z+4680,x+12])
def column(x,z):
 return cell('tunnel',x,z) or 141<=x<=171 and -4626<=z<=-4612 or 16<=x<=56 and -4670<=z<=-4650
def guide(x,z):
 return (z in (-4622,-4654) and 16<=x<=176 or z==-4666 and 16<=x<=56 or abs(np.hypot(x-176,z+4638)-16)<.51 and x>=176)
def material(x,y,z):
 if not column(x,z):return None
 free=cell('interior',x,z);deck=cell('platform',x,z)
 station=141<=x<=171 and z>=-4626 or 16<=x<=56 and z<=-4650
 if y==0:return 'deepslate_bricks'
 if y==1:
  if guide(x,z):return 'polished_blackstone'
  if not free:return 'polished_deepslate'
  if not cell('interior',x,z+1) or not cell('interior',x,z-1):return 'waxed_oxidized_cut_copper'
  if deck:return 'polished_tuff'
  return 'smooth_basalt' if (x+z)%5 else 'polished_andesite'
 if y==7:
  if free and ((x%4==1 and z%4==0) if station else (x%4==0 and z%4==0 or x>=172 and (x+2*z)%9==1)):
   return 'ochre_froglight'
  if station and x%6==0:return 'stripped_spruce_wood'
  if (x%4==3 and x<172) or (x>=172 and (x-z)%7==0):return 'polished_tuff'
  return 'tuff_bricks'
 if free:
  if y!=2 or not deck:return None
  if z in (-4620,-4656):return 'orange_concrete'
  if z==-4664:return 'green_concrete'
  if (142<=x<=147 and -4618<=z<=-4616) or (35<=x<=39 and -4662<=z<=-4658):return 'spruce_planks'
  if (148<=x<=150 and -4618<=z<=-4616) or (41<=x<=43 and -4661<=z<=-4659):return 'waxed_weathered_cut_copper'
  if z==-4619 and 159<=x<=165 or z==-4657 and 27<=x<=33:
   if x in (159,160,163,164,28,29,32,33):return 'yellow_concrete'
  return 'polished_diorite' if (x+z)%4==0 else 'smooth_stone'
 if y==2:return 'deepslate_tiles'
 if station:
  if x%6==0:return 'stripped_spruce_wood'
  if y==4:return 'waxed_oxidized_cut_copper' if z<=-4660 else 'terracotta'
  if y==6:return 'stripped_dark_oak_wood'
  if y==5 and x%6==3:return 'ochre_froglight'
  return 'calcite' if (x+3*z)%5 else 'polished_diorite'
 if y==4:return 'waxed_oxidized_cut_copper'
 if y==6 and (x+z)%6==0:return 'ochre_froglight'
 return 'tuff_bricks' if x%4 else 'polished_tuff'
def build():
 track=set()
 for row in read_rows(plans/'station/output/sweep.csv')[1:]:
  for i in (1,4,6):track.add((math.floor(float(row[i])),math.floor(float(row[i+1]))))
 for x,z in product(inc(-9,201),inc(-4677,-4598)):
  if not column(x,z):continue
  for y in range(8):
   m=material(x,y,z)
   if y==1 and (x,z) in track:m='polished_blackstone'
   put(x,y+1070,z,m)
 # Preserve the old W1 stub as a reserve, beyond the north platform edge.
 for x,z in product(inc(16,56),inc(-4669,-4665)):
  for y in inc(1072,1076):
   if x in (16,56):put(x,y,z,'waxed_oxidized_cut_copper' if y==1074 else 'polished_tuff')
 for x,y,z in prism(141,152,1084,1088,-4628,-4614):
  m=None
  if y==1084:m='smooth_stone' if z%4 else 'polished_diorite'
  elif y==1088:m='ochre_froglight' if x%4==1 and z%4==0 else 'stripped_dark_oak_wood'
  elif x in (141,152) or z in (-4628,-4614):m='terracotta' if y==1086 else 'calcite'
  put(x,y,z,m)
 for a,b,c,d in [(29,43,-4662,-4658),(28,36,-4657,-4645),(29,33,-4644,-4640)]:
  for x,y,z in prism(a,b,1066,1069,c,d):
   m='ochre_froglight' if x%4==1 and z%4==0 else 'smooth_stone' if z%4 else 'polished_diorite'
   put(x,y,z,m if y==1066 else None)
 # Main transfer ladders and natural-grade exits. Platform accesses from over- and underpasses.
 for x,z,b,t in [(149,-4617,1060,1084),(149,-4622,1084,1100),(30,-4647,1066,1088),(42,-4660,1066,1072),(31,-4642,1060,1066)]:
  ladder(x,z,b,t)
 stairs(142,-4618,1060,1084,2)
 stairs(35,-4661,1066,1072,2)
 # Deliberately keep the two stair approaches clear of platform edges.
 for x,z,y in [(149,-4622,1100),(30,-4647,1088)]:
  for i,k in product(inc(x-1,x+1),inc(z-1,z+1)):
   if k==z and i in (x-1,x):continue
   put(i,y,k,'ochre_froglight' if i==x and k<z else 'polished_tuff')
   for t in inc(y+1,y+2):put(i,t,k,None)
   if k==z and i==x+1:continue
   if i==x-1:put(i,y+1,k,'stripped_spruce_wood')
  put(x-1,y+1,z,'ochre_froglight')
 for h in (1089,1090):
  for z in (-4647,-4648):assert D.pop((31,h,z))=='0'
if __name__=='__main__':
 build();write('R0')
