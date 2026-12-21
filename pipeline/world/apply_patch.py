"""Copy an unopened Lushan save, applying a reversible railway patch. Python 3.9+, standard library."""
import argparse, hashlib, json, os, re, shutil, struct, sys, tempfile, zipfile
from pathlib import Path

FORMAT='lushan-anvil-rail-1'
MTR=re.compile(r'mtr/minecraft/overworld/(?:signal-blocks|stations|settings|homes|depots|landmarks|routes|platforms|rails|lifts|sidings)/[A-F0-9]{2}/[A-F0-9]{16}(?:-[A-F0-9]{16}){0,5}')
REGION=re.compile(r'region/r\.(-?\d+)\.(-?\d+)\.mca')
def digest(data): return hashlib.sha256(data).hexdigest()
def filehash(path):
 h=hashlib.sha256()
 with path.open('rb') as source:
  for part in iter(lambda:source.read(1<<20),b''):h.update(part)
 return h.hexdigest()
def require(ok,reason):
 if not ok: raise ValueError(reason)
def slots(src):
 require(len(src)%4096==0 and len(src)>8192,'unaligned region file')
 offset=8192
 for slot,value in sorted(enumerate(struct.unpack_from('>1024I',src)),key=lambda t:t[1]):
  if not value: continue
  size=(value&255)*4096
  require(size>0 and (value>>8)*4096==offset and offset+size<=len(src),'missing/overlapping sectors')
  yield slot, memoryview(src)[offset:offset+size]
  offset+=size
 require(offset==len(src),'trailing sectors')
def payload(data):
 size,kind=struct.unpack_from('>IB',data)
 require(kind==2 and 1<size<=len(data)-4 and not any(data[size+4:]),'unexpected Anvil compression or padding')
 require(len(data)==((size+4099)//4096)*4096,'noncanonical sector size')
 return bytes(data[:size+4])
def transform(src,records,fetch,reverse=False):
 """Pack in original physical order. Copy all unchanged sectors and timestamps verbatim."""
 out=bytearray(src[:8192]);pending={r['slot']:r for r in records}
 require(len(records)==len(pending),'duplicate chunk')
 via='old' if reverse else 'new'
 for slot,span in slots(src):
  rec=pending.pop(slot,None)
  if rec is not None:
   a=payload(span)
   require(digest(a)==rec['new' if reverse else 'old'],'chunk changed since patch build')
   b=fetch(rec,via)
   require(digest(b)==rec[via] and len(b)<=255*4096,'replacement SHA or size mismatch')
   span=b+bytes(-len(b)%4096)
   require(payload(span)==b,'trailing chunk data')
  struct.pack_into('>I',out,slot*4,(len(out)//4096<<8)+(len(span)//4096))
  out.extend(span)
 require(not pending,'patch requests missing chunk')
 return out
def read_member(pack,key,limit):
 info=pack.getinfo(key)
 require(info.file_size<=limit,'entry too large '+key)
 return pack.read(info)
def list_files(root):
 for item in root.rglob('*'):
  require(not item.is_symlink(),'links in source save are unsupported')
  if item.is_dir():continue
  require(item.is_file(),'non-regular file in save')
  yield item.relative_to(root).as_posix(),item
def copy_checked(src,dst):
 dst.parent.mkdir(parents=True,exist_ok=True)
 shutil.copyfile(src,dst)
 require(filehash(dst)==filehash(src),'copy verification failed '+str(src))
def save_checked(data,dst,expect):
 dst.parent.mkdir(parents=True,exist_ok=True)
 with dst.open('xb')as out:out.write(data)
 require(filehash(dst)==expect,'write verification failed '+str(dst))
def apply(patch,base,instance=None,name=None,output=None,reverse=False,cold=None):
 base=Path(base).resolve(strict=True)
 require((base/'level.dat').is_file() and (base/'region').is_dir(),'base must be a save directory')
 cold=Path(cold or base.parent.parent/'config/lushan/terrain.lq').resolve(strict=True)
 require(not (instance and output),'choose one destination')
 target=Path(instance or output).resolve() if instance or output else None
 if instance:
  name=name or base.name
  require(name not in ('','.','..') and Path(name).name==name,'invalid world folder')
 if target:
  require(target!=base and base not in target.parents and not target.exists(),'destination must be new and outside source world')
 files=dict(list_files(base))
 with zipfile.ZipFile(patch)as package:
  plan=json.loads(read_member(package,'patch.json',16<<20))
  require(plan['format']==FORMAT,'unsupported patch format')
  require(filehash(cold)==plan['cold_sha256'],'wrong terrain.lq')
  regions=plan['regions'];db=plan['mtr']
  require(all(REGION.fullmatch(k) and k in files for k in regions),'unknown region file')
  require(all(MTR.fullmatch(k) for k in db),'invalid database path')
  if db:
   if reverse:require({k for k in files if k.startswith('mtr/')}==set(db),'MTR file set has changed')
   else:require(not (base/'mtr').exists(),'MTR database already present')
  def fetch(r,way):return read_member(package,f"chunks/{way}/{r['x']}.{r['z']}.bin",255*4096)
  def materialize(dest):
   for rel,spec in regions.items():
    raw=files[rel].read_bytes()
    require(digest(raw)==spec['new' if reverse else 'old'],'wrong base region '+rel)
    rx,rz=map(int,REGION.fullmatch(rel).groups())
    for r in spec['chunks']:
     require(r['x']//32==rx and r['z']//32==rz and r['slot']==r['x']%32+32*(r['z']%32),'bad region coordinates')
    new=transform(raw,spec['chunks'],fetch,reverse)
    expected=spec['old' if reverse else 'new']
    require(digest(new)==expected,'patched region does not match '+rel)
    if dest:save_checked(new,dest/rel,expected)
   for rel,checksum in db.items():
    b=read_member(package,rel,8<<20)
    require(digest(b)==checksum,'incorrect MTR data '+rel)
    if reverse:require(filehash(files[rel])==checksum,'MTR database has changed')
    elif dest:save_checked(b,dest/rel,checksum)
   if dest:
    for rel,src in files.items():
     if rel not in regions and rel not in db:copy_checked(src,dest/rel)
  if target is None:materialize(None)
  else:
   target.parent.mkdir(parents=True,exist_ok=True)
   with tempfile.TemporaryDirectory(prefix='.lushan-',dir=target.parent)as folder:
    stage=Path(folder)/'result'
    materialize(stage/'saves'/name if instance else stage)
    if instance:copy_checked(cold,stage/'config/lushan/terrain.lq')
    require(not target.exists(),'destination already exists')
    stage.rename(target)
  return dict(ok=True,reverse=reverse,readback=bool(target),destination=str(target or 'check-only'),**plan['counts'])
def cli():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--base',type=Path,required=True);p.add_argument('--cold',type=Path)
 p.add_argument('--patch',type=Path,default=Path(sys.argv[0]))
 p.add_argument('--reverse',action='store_true');p.add_argument('--name')
 g=p.add_mutually_exclusive_group(required=True)
 g.add_argument('--instance',type=Path);g.add_argument('--output',type=Path);g.add_argument('--check',action='store_true')
 a=p.parse_args()
 print(json.dumps(apply(a.patch,a.base,a.instance,a.name,a.output,a.reverse,a.cold),ensure_ascii=False))
if __name__=='__main__':cli()
