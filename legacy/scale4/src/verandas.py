"""Set-back Kuling shop fronts and cottage gardens alongside the tree walk."""
from dalin import *
import town, street
from town import _Frame
def build():
 town._rng.seed(9736);lk._R.seed(194)
 street.rng.seed(1981)
 for i,(s,d,off,w,style,label,floors) in enumerate(courts):
  x,y,z=point(s,d*off)
  a=_Frame(x,y+(3 if d<0 else 0),z,A[s]+(pi if d>0 else 0))
  town._shop(a,w,35,style,floors,label,True)
  a.land(-w-5,3,w+5,20,0,'grass_block')
  a.land(-w-4,3,w+4,10,0,'stone_bricks')
  a.land(-5,3,5,19,0,slab)
  for side in [-1,1]:
   for u in range(8,w+7):
    height=4+int(u in [8,9,10,w,w+1,w+2])*4
    a.b(side*u,1,20,side*u,height,21,'mossy_stone_bricks' if (u+i)%7<2 else br)
    a.b(side*u,height+1,20,side*u,height+1,21,ash if height>4 else 'polished_tuff')
    if 11<=u<w and u%3==2:a.b(side*u,6,20,side*u,8,20,'polished_blackstone_wall')
   a.b(side*12,9,20,side*(w-1),9,20,oak)
   a.b(side*8,9,19,side*10,10,21,lamp)
   a.b(side*7,11,18,side*11,11,22,slate)
   a.b(side*8,12,19,side*10,12,21,slate)
   a.b(side*(w+5),1,1,side*(w+6),4,20,br)
   for u in (14,21,w+4):
    street.posy(a,side*u,16,0,street.PINKS if i%2 else street.BLUES,4)
  if i%2:a.bench(-14,11)
  # Descend from the veranda to the sidewalk, leaving the original centre course open.
  for j in range(18,off-12):
   yy=round((y-a.h)*min(1,(j-17)/(off-31)))
   for u in range(-6,7):
    a.f(u,j,yy,ash)
    a.b(u,yy+1,j,u,yy+11,j,'air');a.p(u,yy,j,slab if abs(u)<=4 else 'polished_tuff')
  # Shade tree and mixed hedge against the low walls.
  for side in [-1,1]:
   for k in range(4):
    x,z=a.at(side*(w+7+k*4),14)
    h=dem4(x,z)
    if abs(a.h-h)<9:
     grade(x-3,z-3,x+3,z+3,a.h-1,'moss_block')
     lk._bush(x,a.h-1,z,4,k%2==1)
 # Uneven understorey and stone edges close small gaps below taller canopy.
 rng.seed(13699)
 for d in [-1,1]:
  for s in range(78,2040,8):
   if any(abs(s-k)<9 and e==d for k,e in [(139,1),(211,-1),(330,-1),(614,-1),(736,1),(958,-1),(1140,1),(1436,-1)]):continue
   if rng.random()<.28:continue
   x,y,z=point(s,d*rng.randint(16,21))
   if s<1300 and rng.random()<.58:
    azalea(x,y,z,rng.randint(3,5),['light_blue_wool','blue_wool','light_blue_wool','white_wool']if d<0 else ['pink_wool','magenta_wool','white_wool'])
   else:
    lk._bush(x,y,z,4,rng.random()<.3)
    if s>1340:lk._stone(x,y,z,5)
 # Timber benches on the stream and two niches above the valley.
 for k in niches:
  x,y,z=point(k,17)
  a=_Frame(x,y,z,A[k]+pi)
  a.land(-12,-7,12,5,0,ash)
  a.b(-12,-9,-7,12,-1,5,'stone_bricks')
  a.b(-12,1,-7,12,1,-7,oak);a.b(-12,5,-7,12,5,-7,oak)
  for u in [-12,-6,0,6,12]:a.b(u,1,-7,u,5,-7,oak)
  a.bench(0,-3);a.b(-10,1,5,10,7,9,'air')
  a.b(-10,0,5,10,0,9,ash);a.b(9,1,-4,10,3,-3,br)
  a.b(9,4,-4,10,5,-3,lamp);a.b(8,6,-5,11,6,-2,slate)
 # Remove branches at eye level from the approach to the bridge while keeping its leafy roof.
 for k in range(2248,2319):
  for v in range(-12,-5):
   x,y,z=point(k,v);box(x,y+3,z,x,y+14,z,'air')
