from read4 import *
from collections import Counter
def scan(x,z,upper):
 raw=read(x,z,upper)
 v=raw.split(b'\x0a\x00\x06biomes')
 assert len(v)==255
 # omit four-byte Y header and value of following section
 start=(2064-(2016 if upper else -32))//16+1
 return [k[:-5] for k in v[start:start+120]]
for j in [8,18]:
 _,x,z,X,Z=map(int,Path('gen/rects.txt').read_text().splitlines()[j].split())
 n=0;c=Counter()
 for a in range(x>>4,(X>>4)+1):
  for b in range(z>>4,(Z>>4)+1):
   v=scan(a,b,False);w=scan(a,b,True)
   n+=1
   if v!=w:
    for i,(u,t) in enumerate(zip(v,w)):
     if u!=t:c[i]+=1
 print(j,n,'different sections',sum(c.values()),c.most_common(8),flush=True)
extra=0;bad=[]
for flag,x,z,X,Z in np.loadtxt('gen/rects.txt',dtype=int)[30:]:
 if flag:continue
 for a in range(x>>4,(X>>4)+1):
  for b in range(z>>4,(Z>>4)+1):
   extra+=1
   if scan(a,b,False)!=scan(a,b,True):bad.append((a,b))
print('links',extra,len(bad),bad[:16])
