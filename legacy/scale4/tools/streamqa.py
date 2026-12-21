from stream import profile
from read4 import *
from math import sin
import csv
def check():
 lines=profile();last=None;valid=0;lowest=100;deepest=0;drops=0
 @functools.lru_cache(800)
 def section(x,z,y):return one(x,z,False,y)
 def checkwater(x,y,z):
  q=section(x>>4,z>>4,y&~15)
  return blocks[q if isinstance(q,int)else int(q[y&15,z&15,x&15])]=='water'
 with open('gen/channel.csv','w',encoding='utf-8-sig') as f:
  w=csv.writer(f)
  w.writerow(['将军河断面','X','Z中心','表面海拔米','核心区最浅格数','核心区最深格数'])
  for i,(x,y,a,b) in enumerate(lines):
   half=(b-a)*.5;mid=(a+b)/2+(sin(i/22)*.29+.13*sin(i/9))*half
   m=round(mid)
   if i:m=max(last-2,min(last+2,m))
   m=max(a+2,min(m,b-2))
   if i:
    assert x==oldx+1 and y-oldy in (0,1)
    assert abs(m-last)<=4
    drops+=y-oldy
   last=m;oldx=x;oldy=y;water=[]
   for z in range(m-2,m+3):
    depth=0
    while checkwater(x,y-depth,z):depth+=1
    assert not checkwater(x,y+1,z)
    assert depth>=3,(x,y,z,depth)
    lowest=min(lowest,depth);deepest=max(deepest,depth)
    water.append(depth);valid+=1
   w.writerow([i+1,x,m,(y+1)/4,min(water),max(water)])
 print('rows',len(lines),'channel columns',valid,'depth',lowest,deepest,'descent',drops/4)
if __name__=='__main__':check()
