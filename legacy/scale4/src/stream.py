"""将军河：follow the existing stream, preserving its profile, outcrops and bridge."""
from draw import put,box
from pathlib import Path
from math import sin,cos,exp
import numpy as np,json,random

def profile():
 d=np.memmap('gen/west.ops',mode='r',dtype=[('p','>i4',(6,)),('b','>u2')]);a=d['p']
 m=json.load(open('gen/west.json'))[0]
 sel=(a[:,4]==-9999)&(a[:,0]<-10000)&(d['b']==m.index('water'))
 chan={}
 for x,y,z,*_ in a[sel].tolist():chan.setdefault(x,[]).append((y,z))
 lines=[]
 for x,pts in sorted(chan.items()):
  y=pts[0][0];zz=sorted(z for h,z in pts)
  assert zz==list(range(zz[0],zz[-1]+1))
  lines.append((x,y,zz[0],zz[-1]))
 return lines

def build():
 lines=profile()
 R=random.Random(9873)
 channel={};islands={};edges={}
 for i,(x,y,a,b) in enumerate(lines):
  half=(b-a)*.5
  swing=sin(i/22)*.29+.13*sin(i/9)
  mid=(a+b)/2+swing*half
  # common, navigable slots between terraces, offset into the outside bend
  m=round(mid)
  if i:m=max(last-2,min(last+2,m))
  m=max(a+2,min(m,b-2));last=m
  fast=min(1,(lines[min(i+11,len(lines)-1)][1]-lines[max(i-11,0)][1])/5)
  pool=exp(-((x+10648)/45)**2)
  a1=round(m+max(2,half*.26)*sin(i*.071))
  for z in range(a,b+1):
   edge=min(b-z,z-a)
   u=abs(z-m)/max(m-a if z<m else b-m,1)
   flow=max(0,1-u*u)
   q=sin(x*.29+z*.22)+cos(x*.11-z*.35)+.44*sin(x+z*.7)
   depth=round(1.45+flow*(4.8-2.1*fast+1.5*cos(i*.062)+.9*sin(i*.15)+4*pool)+.58*q)
   depth=max((3 if abs(z-m)<=2 else 1),min(12,depth))
   core=abs(z-m)<=2
   channel[x,z]=y,depth,core
   rock='gravel' if q<-.36 else 'clay' if q<.05 and fast<.6 else 'tuff' if q<.52 else 'andesite' if q<1.6 else 'cobblestone'
   if depth<12:box(x,y-11,z,x,y-depth,z,rock)
   else:put(x,y-depth,z,rock)
   if core:
    # Remove only stones in the narrow slot. Preserve the deep ravine walls.
    box(x,y-depth+1,z,x,y,z,'water')
    box(x,y+1,z,x,y+7,z,'air')
   elif fast>.55 and edge>=2 and abs(z-a1)<=2 and R.random()<.18:
    put(x,y-1,z,'light_blue_stained_glass')
   if edge==0:edges[x,z]=y
  if i<45 or i>len(lines)-45:continue
  # Tapering spurs at the pool heads and small slip-off slopes.
  if i%27==12 and half>6:
   side=1 if sin(i*.103)>0 else -1
   islands[x,b-1 if side>0 else a+1]=(R.randint(3,7),R.randint(2,5),side)
 raised={}
 for (x,z),(r,w,sign) in islands.items():
  for dx in range(-r,r+1):
   for dz in range(-w,w+1):
    k=x+dx,z+dz
    if k not in channel:continue
    y,d,core=channel[k];shape=1-(dx/r)**2-((dz-.18*dx*sign)/w)**2+.18*R.random()
    if core or shape<=.06:continue
    t=y+round(shape*2.7-.75+dx/r*.55)
    raised[k]=t
    box(k[0],y-d,k[1],k[0],t,k[1],'andesite' if dx<0 else 'tuff')
    if t>=y:
     put(k[0],t,k[1],'moss_block' if shape>.61 else 'mossy_cobblestone')
     if shape>.61 and R.random()<.21:put(k[0],t+1,k[1],'fern')
 # Fern colonies on low banks, never on the walking bridges above.
 v=np.memmap('gen/west.ops',mode='r',dtype=[('p','>i4',(6,)),('b','>u2')])['p']
 ok=(v[:,0]<-10160)&(v[:,0]>-11132)&(v[:,4]==-9999)&(v[:,2]<-11400)&(v[:,2]>-11834)
 ground={(x,z):y for x,y,z,*_ in v[ok].tolist()}
 n=0
 for (x,z),y in edges.items():
  if sin(.07*x+.09*z)<-.12:continue
  for j in range(-6,7):
   k=x,z+j;g=ground.get(k,0)
   if k in channel or not y<g<y+6 or R.random()>.66:continue
   if g<y+4 or sin(x*.32-z*.14)>.15:
    put(x,g,z,'moss_block')
    if R.random()<.4:put(x,g+1,z,'moss_carpet' if j%2 else 'fern')
    n+=1
 print(len(lines),'transects',len(channel),'bed cells',len(islands),'spurs',len(raised),'raised',n,'moss')
