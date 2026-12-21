"""Compare the road projection and gameplay clearance in the new infill tiles."""
import math,subprocess
from collections import Counter,defaultdict
from read4 import *
from geo import ways
import csv
old=set();tiles=set()
for j,(h,x,z,u,v) in enumerate(np.loadtxt('gen/rects.txt',dtype=int)):
 if not h:continue
 (old if j<30 else tiles).update((a,b) for a in range(x//16,u//16+1) for b in range(z//16,v//16+1))
ends=Counter()
for t,p in ways:
 if 'highway' in t and t.get('tunnel')!='yes' and t['highway']!='construction':ends.update(a for i,a in enumerate(p) if i==0 or a!=p[i-1])
def center(pts):
 p=np.array(pts);q=[p[0]]
 for a,b,c in zip(p,p[1:],p[2:]):
  if ends[tuple(b)]>1:q.append(b);continue
  u=b-a;v=c-b
  a=b-u*min(.28,27/np.linalg.norm(u));c=b+v*min(.28,27/np.linalg.norm(v))
  for t in (0,.33,.67,1):q.append(a*(1-t)**2+b*(2*t*(1-t))+c*t*t)
 q.append(p[-1]);out=[]
 for a,b in zip(q,q[1:]):
  n=int(math.dist(a,b)*2)+1
  for x,z in np.rint(np.linspace(a,b,n+1)).astype(int).tolist():
   if not out or out[-1]!=(x,z):out.append((x,z))
 return out
def inspect():
 spans=json.load(open('gen/spans.json'));walks=[center(s['waypoints']) for s in spans]
 covered=tiles|old;lookup={}
 for walk in walks:
  for x,z in walk:
   assert (x>>4,z>>4) in covered
   if (x>>4,z>>4) not in tiles:continue
   for dx in (-1,0,1):
    for dz in (-1,0,1):lookup[x+dx,z+dz]=0
 pos=np.array(list(lookup),'>i4')
 cmd=['java','-Xmx1G','-cp','build/next:build/next/mod:build:build/mod','tools/Guess.java',str(len(pos))]
 res=subprocess.run(cmd,input=pos.tobytes(),stdout=subprocess.PIPE,check=True)
 h=np.frombuffer(res.stdout,'>i4')
 @functools.lru_cache(512)
 def section(x,z,y):return one(x,z,1,y)
 def get(x,y,z):
  s=section(x>>4,z>>4,y&~15)
  return s if isinstance(s,int)else int(s[y&15,z&15,x&15])
 trouble=[]
 for (x,z),y in zip(lookup,h.tolist()):
  lookup[x,z]=y
  mat=get(x,y,z)
  if mat==0 or mat==19 or any(get(x,k,z) not in (0,35,36,45) for k in range(y+1,y+10)):trouble.append((x,z,y,mat))
 bad=set((x,z) for x,z,_,_ in trouble)
 print('test',len(lookup),'obstacles',len(bad),trouble[:12])
 rows=[]
 for s,walk in zip(spans,walks):
  n=0;prev=None;err=[];ob=0
  for x,z in walk:
   if (x>>4,z>>4) not in tiles:prev=None;continue
   n+=1
   nine=[(x+dx,z+dz) for dx in (-1,0,1) for dz in (-1,0,1)]
   y=max(lookup[p] for p in nine)
   if any(p in bad for p in nine):ob+=1
   if prev is not None and abs(prev-y)>3:err.append((x,z,y,prev))
   prev=y
  print(s['name'],len(walk),n,len(err),ob,err[:4])
  rows.append([s['name'],s['meters'],len(walk),n,len(err),ob])
 with open('gen/links.csv','w',encoding='utf-8-sig')as f:
  w=csv.writer(f);w.writerow(['路网参考区间','折线总长（米）','全线投影采样数','新增地段中线采样数','连续采样高差超过3格','九宫格净空异常']);w.writerows(rows)
if __name__=='__main__':inspect()
