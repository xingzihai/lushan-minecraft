from geo import *
import struct
from collections import Counter
def pack(out):
 roads=[];ends=Counter();L=0.
 for t,p in ways:
  if 'highway' not in t or t.get('tunnel')=='yes' or t['highway']=='construction' or len(p)<2:continue
  ty=t['highway']
  width=4 if ty in ('footway','path','steps','track','cycleway')else 6 if ty=='pedestrian' else 18 if ty in ('primary','secondary','motorway','trunk') else 13 if ty in ('tertiary','unclassified','motorway_link','trunk_link') else 10
  p=[a for i,a in enumerate(p) if i==0 or a!=p[i-1]]
  ends.update(p)
  # Upper bits carry paving hints only. Lower six bits retain the original
  # road half-width and all geometry, including corner smoothing, is unchanged.
  style=0
  if width<=6:
   style={'ground':1,'dirt':1,'cobblestone':2,'wood':3}.get(t.get('surface'),
          {'steps':4,'path':5,'track':5,'cycleway':6}.get(ty,0))
  roads.append((width,p,style))
 seg=[]
 for width,p,style in roads:
  q=[p[0]]
  for i in range(1,len(p)-1):
   a=np.array(p[i-1]);b=np.array(p[i]);c=np.array(p[i+1])
   if ends[tuple(b)]>1:q.append(tuple(b));continue
   u=b-a;v=c-b
   a=b-u*min(.28,27/np.linalg.norm(u));c=b+v*min(.28,27/np.linalg.norm(v))
   for t in (0,.33,.67,1):q.append(tuple(a*(1-t)**2+b*(2*t*(1-t))+c*t*t))
  q.append(p[-1]);s=0.
  for (x,z),(u,v) in zip(q,q[1:]):
   d=math.hypot(u-x,v-z)
   if d<.01:continue
   if abs((x+u)/2)<53000+d/2 and abs((z+v)/2)<53000+d/2:
    n=math.ceil(d/100)
    for j in range(n):
     seg.append(struct.pack('>fffffi',x+(u-x)*j/n,z+(v-z)*j/n,x+(u-x)*(j+1)/n,z+(v-z)*(j+1)/n,s+d*j/n,width+64*style))
    L+=d
   s+=d
 print(len(roads),'ways',len(seg),'segments',round(L/4000,1),'raw km')
 out.write(struct.pack('>i',len(seg)));out.write(b''.join(seg))
