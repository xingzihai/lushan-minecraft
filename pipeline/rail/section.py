from common import plans
import numpy as np
a=np.load(plans/'scenic/W.npz');X,Z=int(a['X']),int(a['Z']);v=a['v']/4
w=np.loadtxt('W1.geom',delimiter=',')
idx=np.array([0]+[w[w[:,0]==n,1].max() for n in range(1,18)]).cumsum()
u=np.asarray([(idx[int(n)-1]+d-16,x-.5,y,z-.5,int(n)) for n,d,x,y,z in w])
u=np.concatenate([np.asarray([(-16-i,52+i,1112,-4666,0)for i in reversed(range(1,49))]),u])
def top(x,z):return v[z-Z,x-X]
def pblock(x,z):
 p=top(x,z)
 return p[0]>0 and p[1:7].max()==0
def view(x,z,r):
 print('origin',x,z)
 for k in range(z-r,z+r+1):
  print(k,''.join(('+' if pblock(i,k) else '#') if i!=x else ('!' if pblock(i,k) else 'X') for i in range(x-r,x+r+1)))
if __name__=='__main__':
 for x,z in [(36,-4666),(-414,-4406),(-954,-4119),(-1143,-4093)]:view(x,z,10)
 for d in range(-55,1440,18):
  rows=[]
  for s,x,y,z,_ in u[abs(u[:,0]-d)<9.5][::2]:
   for i in range(int(round(x))-3,int(round(x))+4):
    for k in range(int(round(z))-3,int(round(z))+4):
     if pblock(i,k):rows.append((i,k))
  if len(set(rows))<3:print('gap',d,len(set(rows)))
