"""Validate standalone sculpture footprints analytically and replay measured door approaches."""
from build_edge import *
import math,csv,gzip,re
from functools import lru_cache
SQ=math.sqrt(2);L=17*SQ
def load_region():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--region',type=Path,default=HERE/'copy/region'/FILENAME)
 return p.parse_args().region.read_bytes()
@lru_cache(None)
def read(idx):
 root=chunk(payload(b,idx)[2]);s=section(root);data=unpack(s)
 return root,s['palette'],data
def statehere(p):
 _,pal,d=read(slot(*p));return str(pal[d[cell(*p)]]['Name'])
def plate(x,z):return (x,z,x+1,z+1)
def tread(x,z,i,j):
 a=x+i/4;b=z+j/4
 return (a,b,a+.25,b+.25)
def overlap(x,z,rects):
 return sum(max(0,min(x+.3,r)-max(x-.3,l))*max(0,min(z+.3,d)-max(z-.3,t)) for l,t,r,d in rects)
def holes(rects,d,tol=1e-7):
 # Invert the player's square footprint independently in X and Z along the line.
 a=-404.5;c=-4414.5;h=.3-tol
 spans=[]
 for x,z,r,v in rects:
  lo=max((a-r-h)*SQ-d,(z-c-h)*SQ+d,0.)
  hi=min((a-x+h)*SQ-d,(v-c+h)*SQ+d,L)
  if hi>=lo:spans.append((lo,hi))
 u=0;gaps=[]
 for lo,hi in sorted(spans):
  if lo>u:gaps.append((u,lo))
  u=max(u,hi)
 if u<L:gaps.append((u,L))
 return gaps
def gap_length(rects,d):return round(sum(h-l for l,h in holes(rects,d)),6)
def segdist(x,y,a,b,c,d):
 k=(c-a)**2+(d-b)**2
 t=max(0,min(1,((x-a)*(c-a)+(y-b)*(d-b))/k))if k else 0
 return math.hypot(x-a-t*(c-a),y-b-t*(d-b))
def distance(seg,rect):
 a,b,c,d=seg;x,y,r,v=rect
 def point(t,u):return math.hypot(max(x-t,0,t-r),max(y-u,0,u-v))
 return min(point(a,b),point(c,d),*(segdist(t,u,a,b,c,d)for t in (x,r)for u in (y,v)))
def main():
 global b
 b=load_region()
 original=[];lip=[]
 for i in range(-430,-400):
  for k in range(-4422,-4390):
   if statehere((i,1087,k))=='mtr:platform':original.append(plate(i,k))
 sides=[]
 for x,y,z in TILES:
  e=next(e for e in read(slot(x,y,z))[0]['block_entities']if int(e['x'])==x)
  assert int(e['z'])==z and int(e['y'])==1087
  mat=bytes(e['cells'])
  for i in range(4):
   for j in range(4):
    if mat[i+4*j+48]:lip.append(tread(x,z,i,j))
  contacts=sum(statehere((x+i,y,z+j))=='mtr:platform' for i,j in [(-1,0),(0,-1)])
  assert contacts,(x,y,z);sides.append(contacts)
 assert len(lip)==18*6
 new=original+lip
 rail=[(float(r[2]),float(r[4]))for r in csv.reader((HERE.parent/'rail/W1.geom').open())if int(r[0])in (6,7,8)]
 near=[p for p in rail if -432<p[0]<-395 and -4426<p[1]<-4388]
 segs=[(*p,*q)for p,q in zip(near,near[1:]) if math.dist(p,q)<1]
 nearest=min(distance(seg,r)for seg in segs for r in lip)
 assert nearest>1.37
 audit={'sideContacts':sides,'newQuarterColumns':len(lip),'minAxisClearanceM':round(nearest,6),'fullPlatformLengthM':round(L,5),'unsupportedLengthBeforeAfterM':{}}
 for d in [1.2,1.22712576,1.25,1.375,1.5,1.6]:
  audit['unsupportedLengthBeforeAfterM'][str(d)]=[gap_length(original,d),gap_length(new,d)]
  assert not holes(new,d,.001),(d,holes(new,d))
 log=(HERE/'approach.tsv').read_text().splitlines()
 checked=[];measured=[]
 for s in log:
  if '\tapproach\t' in s:
   m=re.search(r'p=\(([^,]*), ([^,]*), ([^)]*)\)',s)
   if not m:continue
   x,y,z=map(float,m.groups())
   if abs(x+410)>5:continue
   checked.append((x,y,z,overlap(x,z,original),overlap(x,z,new)))
  if '\tdoor_center\t' in s:
   x,z=map(float,re.search(r'x=([^ ]+) z=([^ ]+)',s).groups())
   if abs(x+410)<5:measured.append((x,z,overlap(x,z,original),overlap(x,z,new)))
 assert checked and min(row[4]for row in checked)>0
 assert measured and min(row[3]for row in measured)>0
 audit.update(attemptSamples=len(checked),unsupportedBefore=sum(row[3]<1e-8 for row in checked),unsupportedAfter=sum(row[4]<1e-8 for row in checked),minContactM2=round(min(row[4]for row in checked),6),measuredDoors=measured[:2])
 (HERE/'audit.json').write_text(json.dumps(audit,indent=2)+'\n')
 print(json.dumps(audit,indent=2))
if __name__=='__main__':main()
