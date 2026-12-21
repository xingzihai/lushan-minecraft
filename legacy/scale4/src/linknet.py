from geo import *
from collections import Counter,defaultdict
import heapq
def itinerary():
 xy={'lake': (-3689, -16752), 'garden': (-4701, -16377), 'lulin': (-2650, -10369), 'town': (623, -18417), 'meilu': (1471, -16472), 'hall': (-987, -14013), 'cable': (-1574, -20125), 'falls': (20561, -16064), 'dakou': (5518, -6151), 'four': (15101, -8372), 'wulao': (16705, -9436), 'summit': (-7592, 12948), 'sunrise': (2362, -7226), 'wangjiang': (3806, -22066), 'tianchi': (5529, -24061), 'valley': (-4685, -17530), 'cave': (-6420, -15790), 'cliff': (-9428, -13521), 'bridge': (-10735, -11841), 'trees': (-4769, -10055), 'academy': (23828, 4965), 'donglin': (-11838, -31650), 'pagoda': (-13621, -31632), 'xiufeng': (2509, 25272), 'lane1': (144, -18681), 'lane2': (-1114, -17822), 'lane3': (-1552, -17434), 'lane4': (-2972, -16944), 'post': (644, -18451), 'tea': (-3843, -16799), 'rill': (20757, -16037), 'moon': (23734, 4784)}
 graph=defaultdict(dict)
 for i,(t,p) in enumerate(ways):
  typ=t.get('highway')
  if not typ or typ.startswith(('motorway','trunk','construction')) or t.get('tunnel')=='yes':continue
  for a,b in zip(p,p[1:]):
   if a==b: continue
   d=math.dist(a,b)
   graph[a][b]=graph[b][a]=(d*(1 if typ in ('footway','steps','path','pedestrian') else 1.3),i)
 def route(a,b):
  src,dst=xy[a],xy[b];u,v=(min(graph,key=lambda c:math.dist(c,s)) for s in (src,dst))
  prev={u:(None,None)};cost={u:0};q=[(0,u)]
  while q:
   h,n=heapq.heappop(q)
   if h>cost[n]:continue
   if n==v:break
   for t,(d,i) in graph[n].items():
    if t not in cost or cost[t]>h+d:
     cost[t]=h+d;prev[t]=(n,i);heapq.heappush(q,(h+d,t))
  if v not in cost:
   print('gap',a,b,u,v,len(cost),min(cost,key=lambda t:math.dist(t,v)));return []
  path=[];n=v
  while n!=u:
   w,i=prev[n];path.append([w,n,i]);n=w
  print(a,b,u,v,len(path),int(sum(math.dist(t,r) for t,r,i in path)/4),list(dict.fromkeys(ways[i][0].get('name','') for w,n,i in path)))
  return path[::-1]
 return [route(a,b) for a,b in [('valley','cave'),('town','meilu'),('meilu','hall'),('lulin','trees'),('sunrise','four'),('four','wulao'),('wulao','falls'),('cliff','bridge')]]
if __name__=='__main__':itinerary()
labels=['锦绣谷—仙人洞','牯岭街—美庐','美庐—会议旧址','芦林湖—三宝树','含鄱口—四峰','四峰—五老峰','五老峰—三叠泉','龙首崖—石门涧']
def spans(rects):
 base=set()
 for h,x,z,u,v in rects:
  base.update((h,a,b) for a in range(x//16,u//16+1) for b in range(z//16,v//16+1))
 paths=itinerary()
 tiles=set();info=[]
 for i,path in enumerate(paths):
  coords=[a for a,b,k in path]+[path[-1][1]]
  info.append(dict(name=labels[i],waypoints=coords,meters=round(sum(math.dist(a,b) for a,b,k in path)/4,1)))
  for a,b,k in path:
   n=math.ceil(math.dist(a,b)/25)
   for j in range(n+1):
    x,z=(int(round((u+(v-u)*j/n)/16-.5)) for u,v in zip(a,b))
    low=i>=6 and dem4(x*16,z*16)<3600
    for r in range(-10,11):
     for t in range(-10,11):
      if r*r+t*t>105:continue
      tiles.add((1,x+r,z+t))
      if low:tiles.add((0,x+r,z+t))
 # Avoid a cropped lower layer near the top of the transition band.
 ext=set()
 for h,x,z in tiles-base:
  if not h and max(dem4(x*16+u,z*16+v) for u in (0,16) for v in (0,16))>3880:continue
  ext.add((h,x,z))
 n=len(ext)
 print('total',len(base)+n,'extra',n,'ground',len({(x,z) for h,x,z in base|ext}))
 Path('gen/spans.json').write_text(json.dumps(info,ensure_ascii=False))
 add=[]
 for h,x,z in sorted(ext):
  if (h,x,z) not in ext:continue
  u=x
  while (h,u+1,z) in ext:u+=1
  v=z
  while all((h,t,v+1) in ext for t in range(x,u+1)):v+=1
  for t in range(x,u+1):
   for w in range(z,v+1):ext.remove((h,t,w))
  add.append((h,x*16,z*16,u*16+15,v*16+15))
 return add
