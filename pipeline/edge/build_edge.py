"""Standalone W1 diagonal platform lip, for an unopened Lushan rail copy. No game access."""
from pathlib import Path
import argparse,io,struct,zlib,hashlib,json,collections
import nbtlib as n
HERE=Path(__file__).resolve().parent
FILENAME='r.-1.-9.mca'
DEFAULT=HERE.parent/'world/rail/saves/Tea/region'/FILENAME
TAG='lushan_quarters:sculpt'
TILES=[(-406-j,1087,-4416+j) for j in range(18)]
def slot(x,y,z):return x//16%32+z//16%32*32
def cell(x,y,z):return x%16+z%16*16+y%16*256
def tagdata():
 data=bytearray(64)
 for z in range(4):
  for x in range(4):
   if x+z>2:continue
   for y in range(4):data[x+4*z+16*y]=(51 if x+z==2 else 24) if y==3 else 22
 return bytes(data)
def unpack(bs):
 pal=bs['palette']
 if len(pal)==1:return [0]*4096
 size=max(4,(len(pal)-1).bit_length());count=64//size;mask=(1<<size)-1
 return [(int(bs['data'][i//count])>>(i%count*size))&mask for i in range(4096)]
def pack(bs,indices):
 size=max(4,(len(bs['palette'])-1).bit_length());count=64//size
 data=[0]*((4095//count)+1)
 for i,j in enumerate(indices):data[i//count]|=int(j)<<(i%count*size)
 bs['data']=n.LongArray([v-(1<<64) if v>>63 else v for v in data])
def payload(b,idx):
 p=struct.unpack_from('>I',b,idx*4)[0]
 off=(p>>8)*4096;cap=(p%256)*4096
 assert off>=8192 and 0<cap<1048576 and off+cap<=len(b)
 return off,cap,b[off:off+cap]
def chunk(r):
 size,k=struct.unpack_from('>IB',r)
 assert k==2 and size+4<=len(r)
 return n.File.parse(io.BytesIO(zlib.decompress(r[5:size+4])))
def section(root):
 return next(v for v in root['sections']if int(v['Y'])==67)['block_states']
def raw(root):
 buf=io.BytesIO();root.write(buf);return buf.getvalue()
def state(root,p):
 x,y,z=p
 s=next(v for v in root['sections']if int(v['Y'])==y//16)['block_states']
 return str(s['palette'][unpack(s)[cell(*p)]]['Name'])
def patch(r,targets):
 root=chunk(r)
 assert int(root['DataVersion'])==4189 and not root['isLightOn'] and 'Heightmaps' not in root
 assert not root['block_entities']
 s=section(root);p=s['palette'];data=unpack(s)
 assert all(str(a['Name'])!=TAG for a in p)
 assert {str(a['Name']) for a in p}>={'mtr:platform'}
 p.append(n.Compound(Name=n.String(TAG),Properties=n.Compound(light=n.String('0'))))
 for x,y,z in targets:
  assert (x//16,z//16)==(int(root['xPos']),int(root['zPos']))
  assert state(root,(x,y,z))=='minecraft:air'
  assert state(root,(x,y-1,z)) in {'minecraft:smooth_basalt','minecraft:polished_andesite','minecraft:polished_blackstone','minecraft:polished_deepslate_slab'}
  assert all(state(root,(x,y+d,z))=='minecraft:air'for d in (1,2))
  data[cell(x,y,z)]=len(p)-1
  root['block_entities'].append(n.Compound(id=n.String(TAG),x=n.Int(x),y=n.Int(y),z=n.Int(z),v=n.Int(1),cells=n.ByteArray(list(tagdata()))))
 pack(s,data)
 b=zlib.compress(raw(root),8);out=struct.pack('>IB',len(b)+1,2)+b
 return out+bytes((-len(out))%4096)
def verify(before,after):
 changed=collections.defaultdict(list)
 for p in TILES:changed[slot(*p)].append(p)
 seen=[]
 for idx in range(1024):
  if idx not in changed:
   if before[4*idx:4*idx+4]==bytes(4):assert after[4*idx:4*idx+4]==bytes(4)
   else:assert payload(before,idx)[2]==payload(after,idx)[2]
   continue
  c0=chunk(payload(before,idx)[2]);c1=chunk(payload(after,idx)[2])
  s0=section(c0);s1=section(c1);p=s1['palette'];d0=unpack(s0);d1=unpack(s1)
  assert p[-1]['Name']==TAG and p[-1]['Properties']['light']=='0' and p[:-1]==s0['palette']
  assert {i for i in range(4096) if d0[i]!=d1[i]}=={cell(*k)for k in changed[idx]}
  for e in c1['block_entities']:
   point=tuple(int(e[n])for n in 'xyz')
   assert point in changed[idx] and state(c1,point)==TAG
   assert e['id']==TAG and int(e['v'])==1 and bytes(e['cells'])==tagdata()
   seen.append(point)
  c1['block_entities']=c0['block_entities']
  s1['palette']=s0['palette'];s1['data']=s0['data']
  assert raw(c1)==raw(c0)
 assert sorted(seen)==sorted(TILES)
 return changed
def main():
 p=argparse.ArgumentParser()
 p.add_argument('--region',type=Path,default=DEFAULT);p.add_argument('--dest',type=Path,default=HERE/'copy/region')
 opt=p.parse_args();src=opt.region;fn=opt.dest/FILENAME
 assert src.name==FILENAME and not fn.exists() and src.resolve()!=fn.resolve()
 b=src.read_bytes();assert len(b)%4096==0 and len(b)<10*1024**2
 edits=collections.defaultdict(list)
 for k in TILES:edits[slot(*k)].append(k)
 out=bytearray(b[:8192])
 for i in sorted((i for i in range(1024)if b[4*i:4*i+4]!=bytes(4)),key=lambda j:b[4*j:4*j+3]):
  off,cap,part=payload(b,i)
  if i in edits:part=patch(part,edits[i])
  struct.pack_into('>I',out,4*i,(len(out)//4096)*256+len(part)//4096)
  out.extend(part)
 assert len(out)<12*1024**2
 verify(b,bytes(out));fn.parent.mkdir(parents=True,exist_ok=True)
 with fn.open('xb') as f:f.write(out)
 check=fn.read_bytes();assert check==out and src.read_bytes()==b
 report=dict(filename=FILENAME,source_sha256=hashlib.sha256(b).hexdigest(),patched_sha256=hashlib.sha256(out).hexdigest(),source_bytes=len(b),patched_bytes=len(out),changed_chunks=len(edits),targets=TILES,sculpt_count=len(TILES),occupied_quarters_per_tile=sum(i!=0 for i in tagdata()))
 (opt.dest.parent/'edge.json').write_text(json.dumps(report,indent=2)+'\n')
 print(report)
if __name__=='__main__':main()
