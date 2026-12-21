"""Inspect existing spawn coordinates against the frozen metre atlas and the material table.
This script never modifies an instance. Evaluate landscaping or railway overlays independently.
"""
import math
from write import *
db=open_source(DEFAULT)
boxes={0:[]}
for line in MATERIALS.read_text().splitlines():
 f=line.split('\t');boxes[int(f[0])]=[]if f[16]=='-' else [tuple(map(float,s.split(',')))for s in f[16].split(';')]
def shape(x,y,z):
 try:v=db.cell(x,y,z)
 except KeyError:return
 if v.count(v[0])==64:
  for b in boxes[v[0]]:yield (v[0],*[axis+val for axis,val in zip((x,y,z,x,y,z),b)])
 else:
  for k,i in enumerate(v):
   p=x+(k%4)/4,y+k//16/4,z+(k//4%4)/4
   for b in boxes[i]:yield (i,*[axis+val/4 for axis,val in zip(p+p,b)])
def test(x,y,z):
 col=[]
 for xx in range(math.floor(x-.3),math.floor(x+.3)+1):
  for zz in range(math.floor(z-.3),math.floor(z+.3)+1):
   for yy in range(int(y)-6,int(y)+8):
    for i,a,b,c,d,e,f in shape(xx,yy,zz):
     if a<x+.3 and d>x-.3 and c<z+.3 and f>z-.3:col.append((b,e,i))
 def quality(h):
  support=sorted({int(i)for a,b,i in col if b==h})
  hit=sorted({int(i) for a,b,i in col if a<h+1.8 and b>h})
  return bool(support)and not hit,support,hit
 surfaces=sorted({h for _,h,_ in col},key=lambda h:(abs(y-h),-h))
 ok,s,hits=quality(y)
 best=next((a for a in surfaces if quality(a)[0]),None)
 return ok,s,hits,best
def positions():
 d=n.load(SOURCE/'level.dat')['Data']
 yield 'player',tuple(map(float,d['Player']['Pos']))
 for f in sorted((SOURCE/'datapacks/lushan/data/lushan/function').glob('*.mcfunction')):
  s=f.read_text()
  if s.startswith('execute in minecraft:overworld run tp @s '):yield f.stem,tuple(map(float,s.split()[6:9]))
if __name__=='__main__':
 for name,xyz in positions():
  ok,s,hits,best=test(*xyz)
  print(name,*xyz,'supported and clear'if ok else 'ADJUST',s,hits,'bestY',best)
