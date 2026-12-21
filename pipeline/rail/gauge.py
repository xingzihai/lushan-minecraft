from links import *
from scipy.spatial import cKDTree
def alignment(name):
 if name=='R0':return [(float(r[1]),1072.,float(r[2])) for r in read_rows(plans/'station/output/sweep.csv')[1:]]
 if name=='C2':return [tuple(map(float,r[2:5]))for r in read_rows(plans/'commute/all.csv') if r[0].startswith('C2.')]
 return [(x+.5,y,z+.5)for _,x,y,z,_ in u]
def envelope(name):
 axis=np.array(alignment(name));tree=cKDTree(axis[:,[0,2]]-.5)
 result=[];obstacles=Counter();hbox=4.
 for k,m in A.items():
  if not white(m):result.append(k)
 pts=np.array(result)
 dd,jj=tree.query(pts[:,[0,2]],distance_upper_bound=2.25)
 err=[]
 for i in np.where(dd<2.25)[0]:
  x,y,z=pts[i];h=axis[jj[i],1]
  m=A[x,y,z];top=y+(.5 if '_slab[' in m else 1)
  if top<=h+.001 or y>=h+hbox:continue
  d=dd[i];r=axis[jj[i]]
  dc=math.hypot(max(0,abs(x+.5-r[0])-.5),max(0,abs(z+.5-r[2])-.5))
  if dc<=1.37:
   err.append((round(dc,2),(int(x),int(y),int(z)),m,round(float(top-h),5)))
   obstacles[m]+=1
 print(name,'nearby',len(err),obstacles.most_common(8),sorted(err)[:9])
 assert not err,name
if __name__=='__main__':
 for n in names:envelope(n)
