"""Read-only proof against every source quarter-cell, including portals, structures and supports."""
from common import *
import json
def run(names):
 report={}
 known=set();combined={}
 for n in names:
  a=load(n)
  a.update({k:'0'for k in nodes(n)})
  for k in set(a)&known:
   if a[k]!=combined[k]:raise ValueError(('collision',n,k,combined[k],a[k]))
  known.update(a);combined.update(a)
  fail=[];q=Counter();mix=0;h=hashlib.sha256()
  for k in sorted(a,key=lambda k:(k[0]//128,k[2]//128,k[0],k[2],k[1])):
   b=atlas.cell(*k);s=set(b)
   h.update(struct.pack('<iii',*k));h.update(b)
   if not s<=OK:fail.append((k,a[k],sorted(s)))
   if len(s)>1:mix+=1
   if len(s)==1:q[b[0]]+=64
   else:q.update(b)
  report[n]=dict(cells=len(a),mixed=mix,rawQuarterMaterials={atlas.palette[k]:v for k,v in q.items()},protectConflicts=len(fail),sourceStateDigest=h.hexdigest())
  print(n,report[n]);print(fail[:5])
  if fail:
   Path(n+'-issues.json').write_text(json.dumps(fail))
   raise ValueError(('intrusion',n,len(fail)))
 for (x,y,z),m in combined.items():
  if m.startswith('ladder'):
   i,j={'east':(-1,0),'west':(1,0),'north':(0,1),'south':(0,-1)}[m.split('=')[1].split(',')[0]]
   assert not white(combined[x+i,y,z+j]),(x,y,z,m)
 Path('protected.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':run(sys.argv[1:] or ['R0','C2','W1'])
