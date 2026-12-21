"""Read the frozen Xigu 4:1 atlas. Write only random-access mixed-cell data.
The paired canonical region colour and orientation IDs remain unchanged.
No Minecraft save is created or modified here.
"""
import argparse,itertools,hashlib,json,os,struct,tempfile,zlib
from pathlib import Path
from reader import Atlas
MAGIC=b'LUSHQ001'
HEADER=struct.Struct('>8sI32s')
ENTRY=struct.Struct('>iiQII')
RECORD=struct.Struct('>I64s')
PALETTE=bytes.fromhex('8369ddb58b07c9efb31f1b5cf4223192c912bbba7d752273315390c90d234388')
MAX_BYTES=1520*256*RECORD.size
DEFAULT=Path(__file__).resolve().parents[2]/'local/Lushan-Quarter-Atlas.sqlite'
def open_source(path):
 a=Atlas(path)
 raw=a.db.execute("SELECT value FROM info WHERE key='palette.bin'").fetchone()[0]
 if hashlib.sha256(raw).digest()!=PALETTE or len(a.palette)!=195:
  raise ValueError('Unexpected original block-state palette')
 return a
def index_keys(a):
 """Each destination chunk covers up to 4×4 original columns."""
 for rx,rz in a.db.execute("SELECT x,z FROM region ORDER BY x,z"):
  b=a.get_region(rx,rz)
  starts=struct.unpack_from('<1024I',b,8)
  for x,z in sorted({((j%32)//4,(j//32)//4) for j,s in enumerate(starts) if s}):
   yield rx*8+x,rz*8+z
def columns(a,cx,cz):
 for dz in range(4):
  for dx in range(4):
   try:source=a.column(cx*4+dx,cz*4+dz)
   except KeyError:continue
   yield 4*dx,4*dz,source
def positions(a,cx,cz):
 """Yield original X/Z offsets and surveyed Y span, half open."""
 for x,z,sections in columns(a,cx,cz):
  yield x,z,min(sections),max(sections)+4
def cells(a,cx,cz,mixed=True,uniform=True):
 """Yield (packed xyz, material ID or bytes[64]); index 0 is true air.
 Does not synthesize data for absent/out-of-height source columns.
 To avoid iterating billions of plain cells use uniform_runs() for solids.
 """
 for x,z,sections in columns(a,cx,cz):
  base=x+16*z
  for sy,sec in sections.items():
   k0=sy*256+base
   if sec[0]!=255:
    if sec[0]>=195:raise ValueError('unknown uniform section')
    if not uniform:continue
    for k in range(64):yield k0+OFF[k],sec[0]
    continue
   p=1
   for k in range(64):
    mid=sec[p];p+=1
    if mid!=255:
     if mid>=195:raise ValueError('unknown uniform metre')
     if uniform:yield k0+OFF[k],mid
    else:
     if mixed:
      data=sec[p:p+64]
      if len(data)!=64 or max(data)>=195 or data.count(data[0])==64:raise ValueError('bad mixed metre')
      yield k0+OFF[k],data
     p+=64
   if p!=len(sec):raise ValueError('bad section size')
OFF=[(j&3)+((j>>2&3)*16)+(j>>4)*256 for j in range(64)]
def uniform_runs(a,cx,cz):
 """Yield (local x, absolute y, local z, width, height, depth, original ID).
 A mixed or absent metre never appears here. Spans are half open.
 Each homogeneous source section is emitted as one 4×4×4 metre box.
 """
 for x,z,sections in columns(a,cx,cz):
  for sy,sec in sections.items():
   if sec[0]!=255:
    if sec[0]>=195:raise ValueError('unknown homogeneous section')
    yield x,sy,z,4,4,4,sec[0]
    continue
   p=1
   for k in range(64):
    mid=sec[p];p+=1
    if mid==255:p+=64
    else:
     if mid>=195:raise ValueError('unknown homogeneous metre')
     yield x+(k&3),sy+(k>>4),z+(k>>2&3),1,1,1,mid
   if p!=len(sec):raise ValueError('bad section size')
def palette_tags(a):
 """Raw named-block compounds from the frozen source's palette.bin.
 Values can be parsed by nbtlib.Compound.parse, not File.parse.
 """
 raw=a.db.execute("SELECT value FROM info WHERE key='palette.bin'").fetchone()[0]
 n,=struct.unpack_from('>I',raw,0)
 p=4;tags=[]
 for i in range(n):
  m,=struct.unpack_from('>I',raw,p);p+=4
  tags.append(raw[p:p+m]);p+=m
 if p!=len(raw) or n!=len(a.palette):raise ValueError('broken palette')
 return tags
def block_bytes(a,cx,cz):
 if not any(True for _ in positions(a,cx,cz)):raise KeyError(('chunk outside survey',cx,cz))
 pairs=sorted(cells(a,cx,cz,uniform=False))
 raw=bytearray(len(pairs)*RECORD.size)
 prev=-1
 for j,(key,data) in enumerate(pairs):
  if not prev<key<1520*256:raise ValueError('bad coordinates')
  RECORD.pack_into(raw,j*RECORD.size,key,data);prev=key
 return raw
def write(a,keys,path,level=6):
 keys=sorted(set(keys))
 if not keys:raise ValueError('no selection')
 if path.exists():raise FileExistsError(path)
 path.parent.mkdir(parents=True,exist_ok=True)
 order=sorted(keys,key=lambda t:(t[0]//8,t[1]//8,t[0],t[1]))
 index={}
 with tempfile.NamedTemporaryFile('w+b',dir=path.parent,prefix='.'+path.name+'-') as f:
  f.write(HEADER.pack(MAGIC,len(keys),PALETTE))
  f.seek(ENTRY.size*len(keys),os.SEEK_CUR)
  for k in order:
   raw=block_bytes(a,*k)
   zipped=zlib.compress(raw,level)
   if zlib.decompress(zipped)!=raw:raise ValueError('zlib round trip failed')
   index[k]=(f.tell(),len(zipped),len(raw)//RECORD.size)
   f.write(zipped)
  f.seek(HEADER.size)
  for k in keys:f.write(ENTRY.pack(*k,*index[k]))
  f.flush();os.fsync(f.fileno())
  # Create-if-absent on same filesystem; the temporary name is cleaned by tempfile.
  os.link(f.name,path)
 return dict(chunks=len(keys),records=sum(n for _,_,n in index.values()),bytes=path.stat().st_size)
class Cold:
 def __init__(self,path):
  self.path=Path(path);size=self.path.stat().st_size;self.index={}
  with self.path.open('rb')as f:
   magic,n,digest=HEADER.unpack(f.read(HEADER.size))
   if magic!=MAGIC or digest!=PALETTE or n<1 or n>(size-HEADER.size)//ENTRY.size:raise ValueError('bad header')
   prior=None
   for j in range(n):
    cx,cz,p,nb,m=ENTRY.unpack(f.read(ENTRY.size));key=(cx,cz)
    if prior is not None and prior>=key:raise ValueError('bad ordering')
    if p<HEADER.size+n*ENTRY.size or nb<8 or nb>MAX_BYTES+65536 or nb>size-p or m>1520*256:raise ValueError('bad extent')
    self.index[key]=(p,nb,m);prior=key
   expected=HEADER.size+n*ENTRY.size
   for p,nb,m in sorted(self.index.values()):
    if p!=expected:raise ValueError('gaps or overlaps in compressed data')
    expected+=nb
   if expected!=size:raise ValueError('trailing file data')
 def block(self,cx,cz):
  p,nb,m=self.index[(cx,cz)]
  with self.path.open('rb')as f:
   f.seek(p);reader=zlib.decompressobj();raw=reader.decompress(f.read(nb),m*68+1)
  if not reader.eof or reader.unused_data or len(raw)!=m*68:raise ValueError('bad compressed block')
  out={};last=-1
  for k,data in RECORD.iter_unpack(raw):
   if not last<k<1520*256 or max(data)>=195 or data.count(data[0])==64:raise ValueError('bad mixed record')
   out[k]=data;last=k
  return out
if __name__=='__main__':
 opt=argparse.ArgumentParser(description=__doc__)
 opt.add_argument('--atlas',type=Path,default=DEFAULT)
 opt.add_argument('--output',type=Path,required=True)
 selection=opt.add_mutually_exclusive_group(required=True)
 selection.add_argument('--chunk',action='append',nargs=2,type=int,metavar=('CX','CZ'))
 selection.add_argument('--square',nargs=3,type=int,metavar=('CX','CZ','RADIUS'),help='center chunk and integer radius, all requested chunks must exist')
 selection.add_argument('--all',action='store_true',help='include every surveyed chunk')
 opt.add_argument('--level',type=int,default=6,choices=range(10))
 cfg=opt.parse_args()
 a=open_source(cfg.atlas)
 if cfg.square:
  cx,cz,radius=cfg.square
  if not 0<=radius<=256:opt.error('radius must be 0..256')
  keys=itertools.product(range(cx-radius,cx+radius+1),range(cz-radius,cz+radius+1))
 else:keys=index_keys(a) if cfg.all else map(tuple,cfg.chunk)
 print(json.dumps(write(a,keys,cfg.output,cfg.level)))
