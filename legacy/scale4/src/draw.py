from geo import *
import os,struct,atexit
def setup(name=None):
 global output,names,sites,ids,save,pack,totals
 save=name
 names=[];sites=[];ids={};totals=[0,0,0];pack=struct.Struct('>iiiiiiH').pack
 output=open('gen/'+save+'.ops','wb',buffering=1<<20) if save else None
setup(os.getenv('DRAW'))
def finish():
 if output:
  output.close()
  Path('gen/'+save+'.json').write_text(json.dumps([names,sites,totals],ensure_ascii=False))
 print('draw',save,totals,len(names),'blocks in palette',len(sites),'landings',flush=True)
atexit.register(finish)
def material(b):
 if b in ids:return ids[b]
 i=len(names)
 ids[b]=i;names.append(b)
 return i
def put(x,y,z,b):
 t=material(b)
 if output:
  x,y,z=round(x),round(y),round(z)
  output.write(pack(x,y,z,x,y,z,t))
 totals[0]+=1
def box(x1,y1,z1,x2,y2,z2,b):
 t=material(b)
 x1,y1,z1,x2,y2,z2=map(round,(x1,y1,z1,x2,y2,z2))
 if output:output.write(pack(min(x1,x2),min(y1,y2),min(z1,z2),max(x1,x2),max(y1,y2),max(z1,z2),t))
 totals[0]+=(abs(x1-x2)+1)*(abs(y1-y2)+1)*(abs(z1-z2)+1)
def line(x1,y1,z1,x2,y2,z2,b):
 x1,y1,z1,x2,y2,z2=map(round,(x1,y1,z1,x2,y2,z2))
 if (x1==x2)+(y1==y2)+(z1==z2)>=2:return box(x1,y1,z1,x2,y2,z2,b)
 dx,dy,dz=x2-x1,y2-y1,z2-z1
 n=max(abs(dx),abs(dy),abs(dz))
 for j in range(n+1):put(x1+dx*j/n,y1+dy*j/n,z1+dz*j/n,b)
def floor(x,z,y,b):
 t=material(b)
 if output:
  x,y,z=round(x),round(y),round(z)
  output.write(pack(x,y,z,x,-9999,z,t))
 totals[1]+=1
def grade(x1,z1,x2,z2,y,b='grass_block'):
 t=material(b)
 x1,z1,x2,z2,y=map(round,(x1,z1,x2,z2,y))
 if output:output.write(pack(min(x1,x2),y,min(z1,z2),max(x1,x2),-9999,max(z1,z2),t))
 totals[1]+=(abs(x1-x2)+1)*(abs(z1-z2)+1)
def clear(x1,z1,x2,z2):
 x1,z1,x2,z2=map(round,(x1,z1,x2,z2))
 if output:output.write(pack(min(x1,x2),0,min(z1,z2),max(x1,x2),-9998,max(z1,z2),0))
 totals[2]+=(abs(x1-x2)+1)*(abs(z1-z2)+1)
def tp(key,name,x,y,z,yaw,pitch,desc):
 sites.append(dict(key=key,name=name,x=int(round(x)),y=int(round(y)),z=int(round(z)),yaw=int(round(yaw)),pitch=int(round(pitch)),desc=desc))
