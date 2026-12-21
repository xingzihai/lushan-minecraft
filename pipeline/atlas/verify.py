from reader import *
import numpy as np
p=sys.argv[1]
atlas=Atlas(p)
assert atlas.db.execute("pragma integrity_check").fetchone()[0]=='ok'
rows=atlas.db.execute("select x,z from region order by x,z").fetchall()
assert len(rows)==428
count=[0]*4
sections=0
for x,z in rows:
 b=atlas.get_region(x,z);pos=4104
 for j in range(1024):
  p=u32(b,8+j*4)
  if p:
   assert p==pos
   t=b[p];count[t]+=1;pos+=1
   n=[0,252,253,380][t]
   sections+=n
   for _ in range(n):pos=skip(b,pos)
 assert pos==len(b)
assert count[1:]==[23104,207599,28155] and sections==69043655
print('regions',len(rows),'columns',count,'sections',sections,flush=True)
total=0
for path in sorted((Path(__file__).parent.parent/'convert').glob('*.npz')):
 f=np.load(path);x,y,z,h,l,d=[int(v)//4 for v in f['bounds']]
 a=f['table'][f['indices']]
 for i,j,k in np.ndindex(a.shape[:3]):
  assert atlas.cell(x+k,y+i,z+j)==a[i,j,k].tobytes(),(path,i,j,k)
 print(path.name,a.size,'positions exact',flush=True)
 total+=a.size
print('total',total)
