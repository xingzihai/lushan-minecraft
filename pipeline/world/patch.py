"""Build a reversible railway patch from a pristine converted save, without touching the input."""
from write import *
import zipfile
import apply_patch as install
sys.path.insert(0,str(HERE))
from verify import inflate,independent_sample
from apply_patch import require,digest,filehash

class Inspector:
 def __init__(self,engine,tags):
  self.lib=C.CDLL(str(HERE/'inspect-world.so'))
  p=C.c_void_p;ii=C.c_int;size=C.c_size_t
  self.lib.prepare.argtypes=[p,p,ii];self.lib.prepare.restype=ii
  self.lib.verify.argtypes=[p,size,ii,ii,p,p,ii,p,ii,p,size,p];self.lib.verify.restype=ii
  require(not self.lib.prepare(engine.pal,engine.starts.ctypes.data,len(tags)),'duplicate block')
  self.engine=engine
 def check(self,db,x,z,records,edits,packed):
  g=self.engine;a=db.get_region(x//8,z//8)
  raw=inflate(packed[5:]);stats=np.empty(10,'u4')
  require(raw.startswith(g.head) and raw.endswith(g.tail),'invalid chunk properties')
  body=raw[len(g.head):-len(g.tail)]
  err=self.lib.verify(a,len(a),x,z,g.light.ctypes.data,records,len(records)//68,edits.ctypes.data,len(edits),body,len(body),stats.ctypes.data)
  require(not err,('independent check failed',err,x,z))
  return stats,raw
def world_keys(save):
 keys=set()
 for f in (save/'region').glob('*.mca'):
  rx,rz=map(int,install.REGION.fullmatch('region/'+f.name).groups())
  with f.open('rb')as src:
   for j,v in enumerate(struct.unpack('>1024I',src.read(4096))):
    if v:keys.add((32*rx+j%32,32*rz+j//32))
 require(keys,'empty save')
 return keys
def build(args):
 start=time.monotonic()
 base=args.base.resolve(strict=True);out=args.out.resolve()
 require(base not in out.parents and not out.exists(),'patch must be a new file outside source save')
 require((base/'level.dat').is_file(),'not a world directory')
 if args.instance:require(not args.instance.exists() and base not in args.instance.resolve().parents,'instance must be new')
 cold=args.cold or base.parent.parent/'config/lushan/terrain.lq'
 bank=Cold(cold);db=open_source(args.atlas);tags=initial_tags(db)
 keys=world_keys(base)
 require(keys<=set(bank.index),'cold index incomplete')
 changes,skip,dup=csv_blocks(args.overlay,tags,keys)
 require(not skip or args.allow_unmapped,('overlay outside world',skip))
 require(changes and len(tags)<65536,'empty overlay or palette too large')
 engine=Codec(args.source,tags,args.materials,False);inspector=Inspector(engine,tags)
 byregion=defaultdict(list)
 for x,z in changes:byregion[x//32,z//32].append((x,z))
 print('Overlay',len(changes),'chunks in',len(byregion),'regions',flush=True)
 plan=dict(format=install.FORMAT,cold_sha256=filehash(cold),regions={},mtr={},overlays=[dict(name=p.name,sha256=filehash(p)) for p in args.overlay])
 count=modified=mixed=0
 out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=out.parent,prefix='.patch-')as tmp:
  fn=Path(tmp)/'patch.zip'
  with zipfile.ZipFile(fn,'x')as pkg,cold.open('rb')as store:
   pkg.write(HERE/'apply_patch.py','__main__.py')
   for (rx,rz),chunks in sorted(byregion.items()):
    rel=f'region/r.{rx}.{rz}.mca'
    original=(base/rel).read_bytes();spans=dict(install.slots(original))
    saved={};recs=[]
    for x,z in sorted(chunks,key=lambda k:(k[0]//8,k[1]//8,k[1],k[0])):
     slot=(x%32)+32*(z%32);old=install.payload(spans[slot])
     offset,length,nrec=bank.index[x,z]
     store.seek(offset);records=inflate(store.read(length))
     require(len(records)==nrec*68,'wrong quarter record count')
     cells=engine.read(db,x,z)
     struct.pack_into('>i',engine.head,engine.px,x);struct.pack_into('>i',engine.head,engine.pz,z)
     inspector.check(db,x,z,records,np.empty((0,2),'u4'),old)
     edits=np.asarray(list(changes[x,z].items()),dtype='u4')
     loc=edits[:,0];want=edits[:,1];before=cells[loc]
     altered=int(np.count_nonzero(before!=want))
     if not altered:continue
     cells[loc]=want
     new=engine.build(x,z,args.level)
     stats,raw=inspector.check(db,x,z,records,edits,new)
     require(int(stats[6])==altered and int(stats[9])==108,'bad edit count')
     if count==0:independent_sample(db,x,z,records,raw,changes[x,z],tags,engine.light)
     modified+=altered;mixed+=int(stats[7]);count+=1
     recs.append(dict(x=x,z=z,slot=slot,old=digest(old),new=digest(new),modified=altered,mixed=int(stats[7])))
     for kind,b in [('old',old),('new',new)]:
      saved[slot,kind]=b;pkg.writestr(f'chunks/{kind}/{x}.{z}.bin',b)
    if recs:
     def fetch(rec,way):return saved[rec['slot'],way]
     railway=install.transform(original,recs,fetch)
     require(install.transform(railway,recs,fetch,True)==original,'lossy inverse transform')
     plan['regions'][rel]=dict(old=digest(original),new=digest(railway),chunks=recs)
   require(count,'all requested edits are already present')
   if args.mtr:
    require(not (base/'mtr').exists() and args.mtr.is_dir(),'MTR tree missing or database already exists')
    for key,path in sorted(install.list_files(args.mtr)):
     rel='mtr/'+key
     require(install.MTR.fullmatch(rel) and path.stat().st_size<=8<<20,'unexpected MTR file '+rel)
     data=path.read_bytes();plan['mtr'][rel]=digest(data)
     pkg.writestr(rel,data,compress_type=zipfile.ZIP_DEFLATED)
    require(plan['mtr'],'empty MTR database')
   plan['counts']=dict(regions=len(plan['regions']),chunks=count,modified=modified,modified_mixed=mixed,duplicates=dup,skipped=skip,unchanged_chunks=len(keys)-count,mtr_files=len(plan['mtr']))
   pkg.writestr('patch.json',json.dumps(plan,ensure_ascii=False,indent=1).encode(),compress_type=zipfile.ZIP_DEFLATED)
  with zipfile.ZipFile(fn)as test:require(test.testzip() is None,'corrupt patch archive')
  os.link(fn,out)
 print('Patch saved',out,'bytes',out.stat().st_size,'elapsed',round(time.monotonic()-start,2),flush=True)
 result=install.apply(out,base,instance=args.instance,name=args.name,cold=cold)
 result.update(patch_sha256=filehash(out),seconds=round(time.monotonic()-start,3))
 print(json.dumps(result,ensure_ascii=False),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['base','out']:p.add_argument('--'+key,required=True,type=Path)
 for key in ['cold','instance','mtr']:p.add_argument('--'+key,type=Path)
 p.add_argument('--name')
 p.add_argument('--overlay',required=True,action='append',type=Path)
 p.add_argument('--source',type=Path,default=SOURCE);p.add_argument('--materials',type=Path,default=MATERIALS)
 p.add_argument('--atlas',type=Path,default=DEFAULT);p.add_argument('--level',type=int,choices=range(10),default=6)
 p.add_argument('--allow-unmapped',action='store_true')
 build(p.parse_args())
