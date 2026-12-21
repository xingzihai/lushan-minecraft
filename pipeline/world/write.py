"""Stream frozen Lushan quarter-grid data to a new Fabric 1.21.4 instance."""
import argparse,sys,struct,time,gzip,json,io,ctypes as C,re,csv,hashlib,zlib,shutil,os,tempfile
from pathlib import Path
from collections import defaultdict
import numpy as np
import nbtlib as n
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'cold'))
from cold import open_source,palette_tags,DEFAULT,Cold,PALETTE,HEADER,ENTRY,RECORD,MAGIC
SOURCE=HERE/'template'
MATERIALS=HERE.parents[1]/'mod/assets/quarter-materials.tsv'
TERRAIN='lushan_quarters:terrain'
def raw(tag):
 out=io.BytesIO();tag.write(out);return out.getvalue()
def tag_of(name):
 if isinstance(name,bytes):return name
 m=re.fullmatch(r'([a-z0-9_.-]+:[a-z0-9_.\-/]+)(?:\[([^\]]+)\])?',name)
 if not m:raise ValueError('invalid block spec '+name)
 tag=n.Compound(Name=n.String(m[1]))
 if m[2]:
  props={}
  for pair in m[2].split(','):
   key,val=pair.split('=',1)
   if key in props or not re.fullmatch(r'[a-z0-9_.-]+',key) or not re.fullmatch(r'[a-z0-9_.-]+',val):raise ValueError(pair)
   props[key]=n.String(val)
  tag['Properties']=n.Compound(props)
 return raw(tag)
def initial_tags(db):
 tags=palette_tags(db)+[tag_of(f'{TERRAIN}[light={level}]')for level in range(16)]+[tag_of('minecraft:lapis_block'),tag_of('minecraft:obsidian')]
 if len(tags)!=213 or len(set(tags))!=213:raise ValueError('palette count/uniqueness')
 for i,tag in enumerate(tags[:195]):
  t=n.Compound.parse(io.BytesIO(tag))
  if t['Name'].endswith('_leaves') and str(t['Properties']['persistent'])!='true':raise ValueError('leaf decay')
  if raw(t)!=tag:raise ValueError('unsafe NBT palette round trip')
 return tags
def read_light(path):
 light=np.zeros(195,'u1')
 seen=set()
 for line in path.read_text().splitlines():
  f=line.split('\t');i=int(f[0])
  if not 0<i<195:continue
  if i in seen or not 0<=int(f[4])<=15:raise ValueError('bad material row')
  seen.add(i);light[i]=int(f[4])
 if len(seen)!=194:raise ValueError('incomplete state table')
 return light
def survey(db,rx,rz):
 b=db.get_region(rx,rz)
 starts=np.frombuffer(b,dtype='<u4',offset=8,count=1024).reshape(8,4,8,4)
 occupied=starts.any(axis=(1,3))
 for z,x in zip(*np.where(occupied)):yield int(rx*8+x),int(rz*8+z)
def selected(db,args):
 if args.all:regions=list(db.db.execute('SELECT x,z FROM region ORDER BY x,z')); req=None
 else:
  if args.chunk:req=set(map(tuple,args.chunk))
  else:
   x,z=args.center;rad=args.radius
   if not 0<=rad<=256:raise ValueError('invalid sample radius')
   req={(x+dx,z+dz)for dx in range(-rad,rad+1)for dz in range(-rad,rad+1)}
  regions=sorted({(x//8,z//8)for x,z in req})
 keys=set()
 for r in regions:
  try:keys.update(survey(db,*r))
  except KeyError:
   if args.all:raise
 if req is not None:
  if not req&keys:raise ValueError('no region overlaps surveyed columns')
  if req-keys:print('unmapped sample slots',len(req-keys),flush=True)
  keys &= req
 return sorted(keys,key=lambda q:(q[0]//32,q[1]//32,q[0]//8,q[1]//8,q[1],q[0]))
def csv_blocks(paths,tags,keys):
 keys=set(keys);changes=defaultdict(dict)
 lookup={t:i for i,t in enumerate(tags)}
 names={};exclusions=duplicates=0
 for path in paths:
  with (gzip.open if path.suffix=='.gz' else open)(path,'rt',encoding='utf-8-sig',newline='')as f:
   for j,l in enumerate(csv.reader(f)):
    if not l or l[0].startswith('#'):continue
    if j==0 and not re.fullmatch(r'-?\d+',l[0].strip()):continue
    x,y,z=map(int,l[:3]);t=l[3].strip()
    key=x//16,z//16
    if key not in keys:exclusions+=1;continue
    if not -61<=y<=1663:raise ValueError((path,j+1,'height',y))
    if t.isdigit():
     m=int(t)
     if not 0<=m<=194:raise ValueError((path,j+1,t))
    else:
     if t not in names:
      if t.startswith('lushan_quarters:'):raise ValueError('external config must not create new terrain placeholders')
      tag=tag_of(t)
      if tag not in lookup:lookup[tag]=len(tags);tags.append(tag)
      names[t]=lookup[tag]
     m=names[t]
    k=(y+64)*256+(z&15)*16+(x&15)
    old=changes[key].get(k)
    if old is not None:
     if old!=m:raise ValueError(('conflicting patches',path,j+1,x,y,z))
     duplicates+=1
    changes[key][k]=m
 return changes,exclusions,duplicates
def template(src):
 if (src/'chunk.nbt').exists():
  base=n.load(src/'chunk.nbt',gzipped=False)
 else:
  with open(src/'region/r.0.-10.mca','rb')as f:
   offsets=struct.unpack('>1024I',f.read(4096));o=next(k>>8 for k in offsets if k)
   f.seek(o*4096);size,mode=struct.unpack('>IB',f.read(5));assert mode==2
   base=n.File.parse(io.BytesIO(zlib.decompress(f.read(size-1))))
 if int(base['yPos'])!=-4 or len(base['sections'])!=108 or int(base['DataVersion'])!=4189:raise ValueError('wrong source world')
 base['sections']=n.List[n.Compound]([n.Compound(Y=n.Byte(-4))])
 for k in ('block_entities','block_ticks','fluid_ticks'):base[k]=n.List[n.Compound]()
 base['isLightOn']=n.Byte(0)
 for k in ('Heightmaps','CarvingMasks','UpgradeData','blending_data','below_zero_retrogen'):base.pop(k,None)
 start,end=raw(base).split(b'\x09\x00\x08sections\x0a\x00\x00\x00\x01\x01\x00\x01Y\xfc\x00')
 start+=b'\x09\x00\x08sections\x0a\x00\x00\x00\x6c'
 return bytearray(start),end,start.index(b'xPos')+4,start.index(b'zPos')+4
class Codec:
 def __init__(self,src,pal,materials,records=True):
  self.head,self.tail,self.px,self.pz=template(src)
  self.light=read_light(materials);self.pal=b''.join(pal)
  self.starts=np.array([0]+list(map(len,pal)),dtype='u4').cumsum(dtype='u4')
  self.lib=C.CDLL(str(HERE/'vox.so'))
  p=C.c_void_p;ii=C.c_int;size=C.c_size_t
  self.lib.decode.argtypes=[p,size,ii,ii,p,p,p,p];self.lib.decode.restype=ii
  self.lib.sections.argtypes=[p,p,p,ii,p,size];self.lib.sections.restype=ii
  self.world=np.empty(1728*256,'u2');self.counts=np.empty(6,'u4')
  self.buf=np.empty(4<<20,'u1');self.rec=np.empty(1520*256*68,'u1') if records else None
 def read(self,a,x,z):
  b=a.get_region(x//8,z//8)
  e=self.lib.decode(b,len(b),x,z,self.light.ctypes.data,self.world.ctypes.data,self.rec.ctypes.data if self.rec is not None else None,self.counts.ctypes.data)
  if e:raise ValueError(('bad region',x,z,e))
  return self.world
 def build(self,x,z,level):
  n=self.lib.sections(self.world.ctypes.data,self.pal,self.starts.ctypes.data,len(self.starts)-1,self.buf.ctypes.data,len(self.buf))
  if n<0:raise ValueError(('bad section',x,z,n))
  struct.pack_into('>i',self.head,self.px,x);struct.pack_into('>i',self.head,self.pz,z)
  obj=zlib.compressobj(level)
  b=obj.compress(self.head)+obj.compress(memoryview(self.buf)[:n])+obj.compress(self.tail)+obj.flush()
  return struct.pack('>IB',len(b)+1,2)+b
class Region:
 def __init__(self,filename):
  self.f=filename.open('xb');self.f.write(bytes(8192));self.h=bytearray(8192);self.epoch=int(time.time())
 def append(self,x,z,b):
  offset=self.f.tell()//4096;count=(len(b)+4095)//4096
  idx=((x&31)+32*(z&31))*4
  if self.h[idx+3] or count>255:raise ValueError(('occupied or oversized',x,z,count))
  struct.pack_into('>I',self.h,idx,offset*256+count);struct.pack_into('>I',self.h,4096+idx,self.epoch)
  self.f.write(b);self.f.write(bytes((-len(b))%4096))
 def close(self):
  length=self.f.tell();self.f.seek(0);self.f.write(self.h);self.f.close();return length
def header(src,target,keys,full):
 keys=set(keys)
 for key in ['icon.png']:shutil.copyfile(src/key,target/key)
 shutil.copytree(src/'datapacks',target/'datapacks')
 pack=target/'datapacks/lushan'
 d=n.load(src/'level.dat');v=d['Data']
 cfg=json.loads((pack/'data/lushan/dimension_type/metres.json').read_text())
 if (cfg['min_y'],cfg['height'],cfg['logical_height'])!=(-64,1728,1728):raise ValueError('bad dimension')
 v['LevelName']=n.String('庐山 · 寸景直转　|　'+('山城溪谷' if full else '茶庄样区'))
 v['GameType']=n.Int(1);v['Player']['playerGameType']=n.Int(1);v['allowCommands']=n.Byte(1)
 v['thundering']=v['raining']=n.Byte(0);v['clearWeatherTime']=n.Int(2147483647)
 for k in ('doDaylightCycle','doWeatherCycle','doFireTick','doMobSpawning','doVinesSpread','mobGriefing'):v['GameRules'][k]=n.String('false')
 v['GameRules']['randomTickSpeed']=n.String('0')
 for k in ('SpawnX','SpawnZ'):pass
 p=v['Player'];x,y,z=map(float,p['Pos'])
 if (int(v['SpawnX'])//16,int(v['SpawnZ'])//16)not in keys and (int(x//16),int(z//16))in keys:
  v['SpawnX']=n.Int(int(x//1));v['SpawnY']=n.Int(int(np.ceil(y)));v['SpawnZ']=n.Int(int(z//1))
 book=p['Inventory'][0]['components']['minecraft:written_book_content']
 for i,line in enumerate(book['pages']):
  book['pages'][i]=n.String(str(line).replace('四片试验区暂不相连。','请用书签跨区游览。'if full else '样区外暂不开放。'))
 d.save(target/'level.dat')
 folder=pack/'data/lushan/function'
 for f in folder.glob('*.mcfunction'):
  lines=f.read_text().splitlines()
  for l in lines:
   if l.startswith('execute in minecraft:overworld run tp @s '):
    t=l.split()
    if (int(float(t[6])//16),int(float(t[8])//16))not in keys:
     f.write_text('tellraw @s {"text":"试验范围以外，暂未开放","color":"gold"}\n')
     break
  else:f.write_text('\n'.join(lines).replace('寸景工坊','寸景直转')+'\n')
 if (9,-288) not in keys and (10,-289) in keys:
  (folder/'edge.mcfunction').write_text('execute in minecraft:overworld if block ~ -62 ~ minecraft:lapis_block run tp @s 161.125 1100.5 -4607.875 180 -13\n')
def execute(args):
 start=time.monotonic()
 if Path(args.name).name!=args.name or args.name in ('','.','..'):raise ValueError('unsafe save name')
 db=open_source(args.atlas);keys=selected(db,args)
 root=args.instance.resolve();target=root/'saves'/args.name;config=root/'config/lushan/terrain.lq'
 if target.exists():raise FileExistsError(target)
 if config.exists() and (not args.cold or not config.samefile(args.cold)):raise FileExistsError(config)
 if args.cold:
  bank=Cold(args.cold)
  if set(keys)-set(bank.index):raise ValueError('cold file missing selected chunks')
 tags=initial_tags(db)
 changes,skip,dups=csv_blocks(args.overlay,tags,keys)
 if args.all and skip and not args.allow_unmapped:raise ValueError(('patches outside survey',skip))
 engine=Codec(args.source,tags,args.materials,True)
 print('selected',len(keys),'chunks, affected',len(changes),'outside',skip,flush=True)
 stats=np.zeros(6,'u8')
 size=touched=overmixed=0
 root.mkdir(parents=True,exist_ok=True)
 (root/'saves').mkdir(exist_ok=True);config.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=root,prefix='.building-')as tmp:
  staging=Path(tmp)/'map';(staging/'region').mkdir(parents=True)
  header(args.source,staging,keys,args.all)
  if args.cold:
   size_cold=args.cold.stat().st_size;fin=args.cold.open('rb')
  else:
   fout=(Path(tmp)/'terrain.lq').open('xb')
   fout.write(HEADER.pack(MAGIC,len(keys),PALETTE));fout.seek(ENTRY.size*len(keys),1)
  positions={};active=None;region=None
  for i,(x,z)in enumerate(keys):
   r=(x//32,z//32)
   if r!=active:
    if region:size+=region.close()
    region=Region(staging/f'region/r.{r[0]}.{r[1]}.mca');active=r
   a=engine.read(db,x,z);stats+=engine.counts
   count=int(engine.counts[4]);records=memoryview(engine.rec)[:count*68]
   if args.cold:
    p,nb,n=bank.index[x,z]
    fin.seek(p)
    if n!=count or zlib.decompress(fin.read(nb))!=records:raise ValueError(('cold mismatch',x,z))
   else:
    b=zlib.compress(records,args.cold_level);positions[x,z]=(fout.tell(),len(b),count);fout.write(b)
   for j,m in changes.get((x,z),{}).items():
    if a[j]!=m:touched+=1;overmixed+=int(195<=a[j]<211);a[j]=m
   region.append(x,z,engine.build(x,z,args.level))
   if i%500==499:print(i+1,'chunks, elapsed',round(time.monotonic()-start,2),'s, free',shutil.disk_usage(root).free>>20,'MiB',flush=True)
  size+=region.close()
  if args.cold:fin.close()
  else:
   size_cold=fout.tell()
   fout.seek(HEADER.size)
   for key in sorted(keys):fout.write(ENTRY.pack(*key,*positions[key]))
   fout.flush();os.fsync(fout.fileno());fout.close()
  if not config.exists():os.link(args.cold or Path(tmp)/'terrain.lq',config)
  if target.exists():raise FileExistsError(target)
  staging.rename(target)
 report=dict(chunks=len(keys),columns=int(sum(stats[1:4])),counts=list(map(int,stats)),source_metres=int(stats[0]),mixed=int(stats[4]),lit=int(stats[5]),uniform=int(stats[0]-stats[4]),region_bytes=size,cold_bytes=size_cold,extra_states=len(tags)-213,modified=touched,modified_mixed=overmixed,unmapped_edits=skip,duplicates=dups,seconds=round(time.monotonic()-start,3))
 print(json.dumps(report),flush=True)
def opts():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--instance',required=True,type=Path);p.add_argument('--name',default='Tea')
 p.add_argument('--source',type=Path,default=SOURCE);p.add_argument('--materials',type=Path,default=MATERIALS)
 p.add_argument('--atlas',type=Path,default=DEFAULT);p.add_argument('--cold',type=Path)
 p.add_argument('--overlay',action='append',type=Path,default=[]);p.add_argument('--allow-unmapped',action='store_true')
 p.add_argument('--level',type=int,default=6,choices=range(10));p.add_argument('--cold-level',type=int,default=6,choices=range(10))
 s=p.add_mutually_exclusive_group(required=True);s.add_argument('--all',action='store_true');s.add_argument('--center',nargs=2,type=int);s.add_argument('--chunk',action='append',nargs=2,type=int)
 p.add_argument('--radius',type=int,default=6)
 return p.parse_args()
if __name__=='__main__':execute(opts())
