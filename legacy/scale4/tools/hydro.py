from read4 import *
for x,z,dx,dz,y1,y2,hi in [(19652,-15681,1,0,3340,3340,0),(21597,-15349,1,0,2496,2495,0),(5470,-6718,0,1,3907,3907,1),(5100,-5703,0,1,3290,3290,1)]:
 ds=[]
 for i,y in enumerate([y1,y2]):
  g=0
  while block(x+i*dx,y-g,z+i*dz,hi)=='water':g+=1
  ds.append(g)
  assert block(x+i*dx,y+1,z+i*dz,hi)!='water'
 print(x,z,y1,y2,'depth',ds);assert ds==[4,4]
water=[]
prev=3936
for u in range(-73,324):
 x,z=-2647-u,-10456-round(u*214/320)
 y=next((y for y in range(prev+2,prev-16,-1)if block(x,y,z,True)=='water'),None)
 assert y is not None,(x,z,prev)
 water.append(y);prev=y
print('Lulin 397',water[0],water[73],water[139],water[-1],'max rise',np.diff(water).max())
assert np.diff(water).max()<=0
