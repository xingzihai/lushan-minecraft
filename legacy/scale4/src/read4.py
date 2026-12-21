import zlib,json,struct,numpy as np,math,sys,functools,os
from pathlib import Path
sites=json.load(open('gen/locations-local.json'))
bykey={a['key']:a for a in sites}
blocks=json.load(open('gen/palette.json'))
root=Path('out/Lushan4')
def readi(f):return int.from_bytes(f.read(4),'big')
with open('gen/palette.bin','rb')as f:
 n=readi(f);blobs=[f.read(readi(f)) for _ in range(n)];material={k:i for i,k in enumerate(blobs)}
@functools.lru_cache(32)
def region(a,b,high):
 p=root/('region' if high else 'dimensions/lushan/foothills/region')/('r.%d.%d.mca'%(a,b))
 if not p.is_file():return None
 return open(p,'rb')
def read(cx,cz,high):
 f=region(cx>>5,cz>>5,high)
 if not f:return
 f.seek(((cx&31)+32*(cz&31))*4)
 k=readi(f)>>8
 if not k:return
 f.seek(k*4096);n=readi(f)
 assert f.read(1)==b'\x02'
 return zlib.decompress(f.read(n-1))
def decode(s):
 i=s.index(b'\x0a\x00\x0cblock_states')+15
 assert s[i:i+11]==b'\x09\x00\x07palette\x0a'
 count=int.from_bytes(s[i+11:i+15],'big');i+=15
 vs=[]
 for _ in range(count):
  start=i
  i+=9+int.from_bytes(s[i+7:i+9],'big')
  if s[i]:
   assert s[i:i+13]==b'\x0a\x00\x0aProperties'
   i+=13
   while s[i]:
    i+=3+int.from_bytes(s[i+1:i+3],'big')
    i+=2+int.from_bytes(s[i:i+2],'big')
   i+=1
  i+=1
  vs.append(material[s[start:i]])
 if count==1:return vs[0]
 assert s[i:i+7]==b'\x0c\x00\x04data'
 cnt=int.from_bytes(s[i+7:i+11],'big');a=np.frombuffer(s,dtype='>u8',count=cnt,offset=i+11).astype('uint64')
 bits=max(4,(count-1).bit_length());k=64//bits
 idx=((a[:,None]>>np.arange(0,k*bits,bits,dtype='uint64'))&((1<<bits)-1)).ravel()[:4096]
 return np.array(vs,np.uint8)[idx].reshape(16,16,16)
def slices(cx,cz,high,start,end):
 raw=read(cx,cz,high)
 if not raw:return
 base=2016 if high else -32
 for i in range(max(0,(start-base)//16),min(254,(end-base+15)//16)):
  t=raw.index(b'\x01\0\x01Y'+bytes([(i-127)&255])+b'\x0a\x00\x06biomes')
  yield base+i*16,decode(raw[t:t+65536])
@functools.lru_cache(300)
def one(cx,cz,high,y):return next(slices(cx,cz,high,y,y+1))[1]
def block(x,y,z,high):
 a=one(x>>4,z>>4,high,y&~15)
 return blocks[a if isinstance(a,int)else a[y&15,z&15,x&15]]
def verify():
 assert len(sites)==32
 for a in sites:
  x,y,z=a['x'],a['abs'],a['z'];hi=a['high']
  bad=[];base=set()
  for i in range(-2,3):
   for j in range(-2,3):
    g=block(x+i,y-1,z+j,hi);base.add(g)
    if g in ('air','water'):bad.append((i,j,'floor'))
    for k in range(9):
     b=block(x+i,y+k,z+j,hi)
     if b!='air':bad.append((i,j,k,b))
  print(a['name'],x,a['y'],z,base,'OK' if not bad else ('ERROR',bad[:6]))
def vox(key,x,y,z,w,h):
 hi=bykey[key]['high']
 X=(x-w//2)//16*16;Z=(z-w//2)//16*16;Y=(y-h//2)//16*16
 a=np.zeros((h,w,w),dtype=np.uint8)
 for i in range(0,w,16):
  for j in range(0,w,16):
   for b,v in slices((X+i)//16,(Z+j)//16,hi,Y,Y+h):
    if isinstance(v,int)and v==0:continue
    a[b-Y:b-Y+16,j:j+16,i:i+16]=v
 with open('shots/'+key+'.vox','wb')as f:
  f.write(struct.pack('<5i',X,Z,w,Y,h));a.tofile(f)
 print(key,'ready',flush=True)
shots={'lake':(-3830,4100,-16830,704,256),'garden':(-4740,4100,-16520,576,288),'town':(750,4432,-18430,672,288),'meilu':(1550,4300,-16509,576,288),'falls':(20489,3024,-15964,896,896),'academy':(23828,464,4770,768,304),'pagoda':(-13621,512,-31825,672,384),'sunrise':(2360,4500,-7300,576,368),'lulin':(-2660,3952,-10366,672,352),'bridge':(-10656,2608,-11648,768,672),'tianchi':(5563,4720,-24226,640,368),'hall':(-1090,4030,-14100,576,320),'cable':(-1640,4500,-20185,640,320),'donglin':(-11997,510,-31602,800,352),'dakou':(5470,3744,-6220,576,448)}
if __name__=='__main__':
 if len(sys.argv)==1:verify()
 else:
  for k in sys.argv[1:]:vox(k,*shots[k])
