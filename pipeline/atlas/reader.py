"""Read an absolute metre cell from a Lushan quarter-grid terrain database.
Python 3.10+ with system libzstd, or pip install zstandard. No mods involved.
"""
from pathlib import Path
from functools import lru_cache
import ctypes as c,ctypes.util,hashlib,json,sqlite3,struct,sys
try:
 import zstandard as zs
 def unzip(z,n):return zs.ZstdDecompressor().decompress(z,max_output_size=n)
except ImportError:
 lib=c.CDLL(ctypes.util.find_library('zstd') or 'libzstd.so.1')
 lib.ZSTD_decompress.restype=c.c_size_t
 def unzip(z,n):
  b=c.create_string_buffer(n)
  if lib.ZSTD_decompress(b,n,z,len(z))!=n:raise ValueError('invalid segment')
  return b.raw
def u32(b,i):return struct.unpack_from('<I',b,i)[0]
def skip(b,i):
 if b[i]!=255:return i+1
 i+=1
 for _ in range(64):
  i+=65 if b[i]==255 else 1
 return i
class Atlas:
 def __init__(self,path):
  self.db=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)
  self.palette=json.loads(self.db.execute("SELECT value FROM info WHERE key='palette.json'").fetchone()[0])
 @lru_cache(maxsize=4)
 def get_region(self,x,z):
  row=self.db.execute('SELECT raw_len,sha256,payload FROM region WHERE x=? AND z=?',(x,z)).fetchone()
  if not row:raise KeyError(('no region',x,z))
  b=unzip(row[2],row[0])
  if hashlib.sha256(b).hexdigest()!=row[1] or struct.unpack_from('<ii',b)!=(x,z):raise IOError(('bad payload',x,z))
  return b
 @lru_cache(maxsize=256)
 def column(self,cx,cz):
  b=self.get_region(cx//32,cz//32)
  offset=u32(b,8+4*(cx%32+cz%32*32))
  if not offset:raise KeyError(('outside survey',cx,cz))
  lo,hi={1:(0,1008),2:(508,1520),3:(0,1520)}[b[offset]]
  s=offset+1;entries={}
  for y in range(lo,hi,4):
   i=skip(b,s);entries[y]=b[s:i];s=i
  return entries
 def cell(self,x,y,z):
  sec=self.column(x//4,z//4)[y//4*4]
  if sec[0]!=255:return bytes([sec[0]])*64
  i=1
  for _ in range(x%4+4*(z%4)+16*(y%4)):i+=65 if sec[i]==255 else 1
  return sec[i+1:i+65] if sec[i]==255 else bytes([sec[i]])*64
 def print_cell(self,x,y,z):
  a=self.cell(x,y,z)
  print(dict((i,self.palette[i]) for i in sorted(set(a))))
  for j in range(4):
   print(f'y={y+j*.25:.2f} m')
   for k in range(4):print(' '.join(f'{n:3}' for n in a[j*16+k*4:j*16+k*4+4]))
if __name__=='__main__':Atlas(sys.argv[1]).print_cell(*map(int,sys.argv[2:5]))
