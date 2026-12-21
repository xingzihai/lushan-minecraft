"""Exhaustively compare a newly generated pristine world with the source atlas, cold file and overlays."""
from write import *
from collections import Counter
from cold import cells,columns
def verify_keys(a,args):
 keys=set();column_count=0
 requested=None
 if not args.all:
  if args.center:
   cx,cz=args.center
   requested={(x,z)for x in range(cx-args.radius,cx+args.radius+1)for z in range(cz-args.radius,cz+args.radius+1)}
  else:requested=set(map(tuple,args.chunk))
 for rx,rz in a.db.execute('SELECT x,z FROM region ORDER BY x,z'):
  if requested is not None and all((x//8,z//8)!=(rx,rz)for x,z in requested):continue
  b=a.get_region(rx,rz)
  for j,ofs in enumerate(struct.unpack_from('<1024I',b,8)):
   if not ofs:continue
   x=rx*32+j%32;z=rz*32+j//32;k=x//4,z//4
   if requested is not None and k not in requested:continue
   column_count+=1;keys.add(k)
 if not keys:raise ValueError('empty survey')
 return sorted(keys,key=lambda k:(k[0]//32,k[1]//32,k[0]//8,k[1]//8,k[1],k[0])),column_count
def region_index(chunkfile):
 size=chunkfile.stat().st_size
 if size%4096 or size<=8192:raise ValueError(('unaligned',chunkfile,size))
 with chunkfile.open('rb')as f:
  loc=struct.unpack('>1024I',f.read(4096))
 entries={};prev=8192
 for i,v in sorted(enumerate(loc),key=lambda pair:pair[1]):
  if not v:continue
  start=(v>>8)*4096;span=(v&255)*4096
  if start!=prev or span==0 or start+span>size:raise ValueError(('invalid sector allocation',i))
  entries[i]=start,span;prev=start+span
 if prev!=size:raise ValueError('trailing sectors')
 return entries
def inflate(data):
 r=zlib.decompressobj()
 b=r.decompress(data,32*1024**2)
 if not r.eof or r.unused_data or r.unconsumed_tail:raise ValueError('invalid zlib extent')
 return b
def check_tag(tag,x,z):
 if int(tag['xPos'])!=x or int(tag['zPos'])!=z or int(tag['yPos'])!=-4 or str(tag['Status'])!='minecraft:full' or int(tag['DataVersion'])!=4189:raise ValueError(('bad header',x,z))
 if tag['block_entities'] or tag['block_ticks'] or tag['fluid_ticks'] or tag['isLightOn']:raise ValueError('non-pristine chunk')
 if len(tag['PostProcessing'])!=108 or [int(section['Y'])for section in tag['sections']]!=list(range(-4,104)):raise ValueError('bad section span')
def independent_sample(db,x,z,cold,raw_chunk,changes,tags,light):
 # Slow, high-level third path. Validate both stored cold byte arrays and every Anvil cell in selected chunks.
 nbt=n.File.parse(io.BytesIO(raw_chunk));check_tag(nbt,x,z)
 expected=np.zeros((1728,16,16),'u2');expected[0]=2;expected[1]=212;expected[2]=211
 for a,b,regions in columns(db,x,z):
  expected[1:64+min(regions),b:b+4,a:a+4]=1
 w=expected.ravel()
 # Read in source order independent of the sorted file records.
 pairs={}
 for j,v in cells(db,x,z):
  if isinstance(v,bytes):
   pairs[j]=v;value=195+int(max(light[idx]for idx in v))
  else:value=v
  w[64*256+j]=value
 if dict(RECORD.iter_unpack(cold))!=pairs:raise ValueError('different source records')
 for j,v in changes.items():w[j]=v
 lookup={t:i for i,t in enumerate(tags)}
 for j,s in enumerate(nbt['sections']):
  state=s['block_states'];pal=[lookup[raw(t)]for t in state['palette']];q=max(4,(len(pal)-1).bit_length());actual=[]
  if len(pal)>1:
   for word in state['data']:
    word=int(word)
    actual.extend(pal[(word>>(q*t))&((1<<q)-1)]for t in range(64//q))
  else:actual=[pal[0]]*4096
  if not np.array_equal(w[j*4096:j*4096+4096],np.asarray(actual[:4096])):raise ValueError(('Python mismatch',x,z,j))
def main(args):
 start=time.monotonic();db=open_source(args.atlas)
 keys,ncol=verify_keys(db,args)
 root=args.instance;target=root/'saves'/args.name
 bankpath=args.cold or root/'config/lushan/terrain.lq'
 bank=Cold(bankpath)
 if not set(keys)<=bank.index.keys() or args.all and set(keys)!=set(bank.index):raise ValueError('wrong cold index')
 tags=initial_tags(db)
 changes,skip,dups=csv_blocks(args.overlay,tags,keys)
 if args.all and skip and not args.allow_unmapped:raise ValueError(('unmapped overlays',skip))
 v=n.load(target/'level.dat')['Data'];src=n.load(args.source/'level.dat')['Data']
 if v['DataVersion']!=4189 or v['GameType']!=1 or v['Player']['playerGameType']!=1 or not v['allowCommands']:raise ValueError('wrong world type')
 if v['Player']['Pos']!=src['Player']['Pos'] or v['Player']['Rotation']!=src['Player']['Rotation']:raise ValueError('initial pose')
 if v['GameRules']['randomTickSpeed']!='0' or any(v['GameRules'][k]!='false' for k in ('doDaylightCycle','doWeatherCycle','doFireTick','doMobSpawning','doVinesSpread','mobGriefing')):raise ValueError('wrong gamerules')
 cfg=json.loads((target/'datapacks/lushan/data/lushan/dimension_type/metres.json').read_text())
 if (cfg['min_y'],cfg['height'],cfg['logical_height'])!=(-64,1728,1728) or v['WorldGenSettings']['dimensions']['minecraft:overworld']['type']!='lushan:metres':raise ValueError('dimension')
 region=target/'region'
 expected={region/f'r.{x//32}.{z//32}.mca'for x,z in keys}
 if set(region.glob('*.mca'))!=expected:raise ValueError('wrong set of region files')
 head,tail,px,pz=template(args.source)
 lib=C.CDLL(str(HERE/'inspect-world.so'));p=C.c_void_p;ii=C.c_int;size=C.c_size_t
 lib.prepare.argtypes=[p,p,ii];lib.prepare.restype=ii
 lib.verify.argtypes=[p,size,ii,ii,p,p,ii,p,ii,p,size,p];lib.verify.restype=ii
 pal=b''.join(tags);offsets=np.array([0]+list(map(len,tags)),'u4').cumsum(dtype='u4')
 if lib.prepare(pal,offsets.ctypes.data,len(tags)):raise ValueError('duplicated table')
 light=read_light(args.materials)
 stats=np.zeros(10,'u4');tot=np.zeros(10,'u8');opened=None;path=None;index={};secondary=0
 bytecount=all_air=empty=boundary=0
 with bankpath.open('rb')as store:
  for i,(x,z) in enumerate(keys):
   file=region/f'r.{x//32}.{z//32}.mca'
   if file!=path:
    if index:raise ValueError(('extra chunks',path,len(index)))
    if opened:opened.close()
    index=region_index(file);opened=file.open('rb');path=file;bytecount+=file.stat().st_size
   offset,span=index.pop(x%32+z%32*32)
   opened.seek(offset);data=opened.read(span);size,mode=struct.unpack_from('>IB',data)
   if mode!=2 or size+4>span or any(data[4+size:]):raise ValueError(('bad compression header',x,z))
   chunk=inflate(data[5:4+size])
   struct.pack_into('>i',head,px,x);struct.pack_into('>i',head,pz,z)
   if not chunk.startswith(head) or not chunk.endswith(tail):raise ValueError(('header/metadata mismatch',x,z))
   p,nb,nrec=bank.index[x,z];store.seek(p);records=inflate(store.read(nb))
   if len(records)!=68*nrec:raise ValueError('bad cold payload')
   patch=changes.get((x,z),{});edits=np.asarray(list(patch.items()),'u4')
   a=db.get_region(x//8,z//8);seg=chunk[len(head):-len(tail)]
   e=lib.verify(a,len(a),x,z,light.ctypes.data,records,nrec,edits.ctypes.data,len(edits),seg,len(seg),stats.ctypes.data)
   if e:raise ValueError(('native verification',e,x,z))
   tot+=stats;empty+=int(nrec==0);boundary+=int(stats[1:4].sum()<16)
   if i==0 or (x,z)==(10,-289) or i==len(keys)-1:
    independent_sample(db,x,z,records,chunk,patch,tags,light);secondary+=1
   if i%1000==999:print('verified',i+1,'elapsed',round(time.monotonic()-start,3),'s',flush=True)
 if index:raise ValueError('unused region entries')
 opened.close()
 if int(tot[1:4].sum())!=ncol or int(tot[9])!=108*len(keys):raise ValueError('incorrect column count or coverage')
 report=dict(ok=True,regions=len(expected),chunks=len(keys),negative_chunks=sum(x<0 or z<0 for x,z in keys),no_mixed_chunks=empty,boundary_chunks=boundary,source_columns=ncol,source_metres=int(tot[0]),uniform=int(tot[0]-tot[4]),mixed=int(tot[4]),mixed_lit=int(tot[5]),modified=int(tot[6]),modified_mixed=int(tot[7]),unmapped_edits=skip,duplicates=dups,nonflat_sections=int(tot[8]),sections=int(tot[9]),anvil_cells=int(tot[9])*4096,source_subcells=int(tot[0])*64,nbtlib_samples=secondary,region_bytes=bytecount,cold_bytes=bankpath.stat().st_size,seconds=round(time.monotonic()-start,3))
 print(json.dumps(report),flush=True)
if __name__=='__main__':main(opts())
