from read4 import *
import collections
walk=np.load('gen/walk.npy')
# The player hitbox at scale 4 covers at most four columns on each horizontal axis.
seen=set();miss=[];obstacles=[];step=[];mins=collections.Counter();spans=[]
heights={};bad=set()
@functools.lru_cache(2048)
def section(i,j,y):return one(i,j,True,y)
def at(x,y,z):
 q=section(x>>4,z>>4,y&~15)
 return blocks[q if isinstance(q,int)else q[y&15,z&15,x&15]]
for i,(x,y,z) in enumerate(walk):
 x,z=int(round(x)),int(round(z));y=int(y)
 for dx in range(-2,3):
  for dz in range(-2,3):
   a=x+dx;b=z+dz
   if (a,b) in seen:continue
   seen.add((a,b))
   try:
    seq=[at(a,h,b)for h in range(y-4,y+13)]
   except Exception as e: print('missing',i,x,y,z,e);raise
   ground=next((h for h in range(6,-1,-1) if seq[h] not in ('air','water')),None)
   if ground==None:
    miss.append([i,a,y,b,seq[:6]]);bad.add(i);continue
   h=ground-4+y
   heights[a,b]=h
   mins[seq[ground]]+=1
   for m in range(ground+1,ground+10):
    if seq[m]!='air':obstacles.append([i,a,h,b,seq[m],m-ground]);bad.add(i);break
for (x,z),h in heights.items():
 for k in [(x-1,z),(x,z-1)]:
  if k in heights and abs(heights[k]-h)>2:step.append((x,z,h,heights[k]))
print(len(walk),'steps',len(seen),'columns',len(miss),'gaps',len(obstacles),'obstructions',len(step),'jumps')
print(mins)
if miss:print('gaps',miss[:4])
if obstacles:print('headroom',obstacles[:8])
if step:print('height',step[:8])
print('blocking sites',sorted(bad)[:40])
print('max neighbour height delta',max(abs(h-heights.get((x+u,z+v),h))for (x,z),h in heights.items()for u,v in [(0,1),(1,0)]))
