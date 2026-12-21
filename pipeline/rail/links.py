"""Static traversal, connectivity and trackbed checks. This is not a substitute for a client ride."""
from common import *
import json
from collections import deque
from section import u
from functools import lru_cache
A={}
names=['R0','C2','W1']
for name in names:
 part=load(name)
 A.update(part);A.update({k:'0'for k in nodes(name)})
@lru_cache(None)
def block(x,y,z):
 m=A.get((x,y,z))
 if m is not None:return m
 # Access checks may use natural empty air, never pass through an untested solid.
 return '0' if max(atlas.cell(x,y,z))==0 else 'terrain'
def vacant(x,y,z):return white(block(x,y,z))
def step(x,y,z):
 return vacant(x,y,z) and vacant(x,y+1,z) and (not vacant(x,y-1,z) or block(x,y,z).startswith('ladder') or block(x,y-1,z).startswith('ladder'))
def walk(start,goal,box):
 assert step(*start) and step(*goal),(start,goal)
 q=deque([(start,0)]);seen=set()
 while q:
  p,n=q.popleft()
  if p in seen:continue
  seen.add(p)
  if p==goal:return n
  x,y,z=p
  for i,k in surrounding(x,z):
   for j in (y,y+1,y-1):
    if not (box[0]<=i<=box[1] and box[2]<=k<=box[3]):continue
    if (i,j,k) not in seen and step(i,j,k) and (j<=y or vacant(x,y+2,z)) and (j>=y or vacant(i,y+1,k)):q.append(((i,j,k),n+1))
  for j in (y-1,y+1):
   if (x,j,z) not in seen and block(x,min(y,j),z).startswith('ladder') and step(x,j,z):q.append(((x,j,z),n+1))
 raise ValueError(('cannot reach',start,goal,len(seen)))
def components():
 cells=set(k for k,v in part.items() if not white(v))
 roots=set()
 for row in read_rows('W1-piers.csv')[1:]:
  for coord in row[10].split(';'):
   i,k=map(int,coord.split('/'))
   y=min(y for x,y,z in cells if x==i and z==k)
   assert max(atlas.cell(i,y-1,k))>0,(i,y,k)
   roots.add((i,y,k))
 stats=[]
 while cells:
  stack=[next(iter(cells))];group=set()
  while stack:
   p=stack.pop()
   if p not in cells:continue
   cells.remove(p);group.add(p);x,y,z=p
   stack.extend([(x+1,y,z),(x-1,y,z),(x,y+1,z),(x,y-1,z),(x,y,z-1),(x,y,z+1)])
  stats.append([len(group),len(group&roots)])
  if not (group&roots):print('unrooted',len(group),list(sorted(group))[:5])
 return stats
def tracks():
 e={}
 for name in names:
  if name=='W1':axis=[(x+.5,y,z+.5)for _,x,y,z,_ in u]
  if name=='C2':axis=[tuple(map(float,r[2:5]))for r in read_rows(plans/'commute/all.csv') if r[0].startswith('C2.')]
  if name=='R0':axis=[(float(r[1]),1072.,float(r[2])) for r in read_rows(plans/'station/output/sweep.csv')[1:]]
  occ=set();void=set();high=gap=0.
  for x,y,z in axis:
   i,k=math.floor(x),math.floor(z)
   h=math.floor(y+1e-5)
   # Half-slabs, with sub-millimetre interpolation retained at nominal integral nodes.
   support=None
   for j in range(h+3,h-3,-1):
    m=block(i,j,k)
    if m=='0':continue
    top=j+(.5 if '_slab[' in m and 'bottom' in m else 1)
    if support is None:support=top
    if top>y+.001:occ.add((i,j,k))
   if support is None:void.add((i,h-1,k))
   else:gap=max(gap,float(y-support));high=max(high,float(support-y))
  print(name,len(axis),len(occ),len(void),'largest penetration (mm)',round(high*1000,4),'max railway clearance over ballast',round(gap,5),list(occ)[:4],list(void)[:4])
  e[name]=dict(samples=len(axis),axisClashOver1mm=len(occ),emptyBed=len(void),maxRiseMm=round(high*1000,5),maxGapM=round(gap,5))
 return e
def run():
 g=(141,169,-4625,-4613);b=(23,46,-4665,-4637);b2=(23,46,-4665,-4637)
 trips=[
 ('A-R0',(149,1101,-4622),(162,1073,-4619),g),
 ('A-C2',(149,1101,-4622),(162,1061,-4615),g),
 ('B-R0',(30,1089,-4647),(31,1073,-4657),b),
 ('B-C2',(30,1089,-4647),(30,1061,-4639),b),
 ('B-W1',(30,1089,-4647),(27,1113,-4663),b2),
 ('Cable-C2',(-364,1132,-5061),(-367,1069,-5043),(-368,-360,-5063,-5038)),
 ('Tingquan-W1',(-417,1046,-4413),(-416,1088,-4409),(-422,-409,-4417,-4400)),
 ('Ruqin-W1',(-945,1022,-4128),(-951,1054,-4122),(-963,-943,-4130,-4121)),
 ('Huajing-W1',(-1138,1024,-4088),(-1143,1046,-4090),(-1149,-1134,-4092,-4086))]
 result=dict(tracks=tracks(),bridge_components=components())
 checks={}
 for n,a,b,c in trips:
  try:d=walk(a,b,c)
  except (ValueError,AssertionError) as err:print(err);d=None
  print(n,d);checks[n]=dict(start=a,end=b,pathSteps=d)
 result['walks']=checks
 print(result['bridge_components'][:20])
 Path('links.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 assert all(a['pathSteps'] for a in checks.values())
 assert len(result['bridge_components'])==1 and result['bridge_components'][0][1]>0
 assert all(v['axisClashOver1mm']==0 and v['emptyBed']==0 for v in result['tracks'].values())
if __name__=='__main__':run()
