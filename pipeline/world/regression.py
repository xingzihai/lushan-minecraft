"""Self-test the reversible patch tool using the existing single-chunk test world only."""
import sys,zlib,struct,subprocess,tempfile,hashlib,os
from pathlib import Path
from apply_patch import require,digest,slots,transform,filehash
HERE=Path(__file__).resolve().parent
def identities(root):
 return {f.relative_to(root).as_posix():filehash(f)for f in root.rglob('*')if f.is_file()}
def sector(data):
 b=zlib.compress(data)
 return struct.pack('>IB',len(b)+1,2)+b
def many():
 # Inject a growing and a shrinking chunk among untouched neighbors. Preserve timestamps.
 header=bytearray(4096)+bytearray(os.urandom(4096))
 records=[];blobs={};order=(4,17,0,333,947,501,1023,31,41)
 for i,s in enumerate(order):
  old=sector(os.urandom(1700*i+111))
  n=(len(old)+4095)//4096
  struct.pack_into('>I',header,s*4,(len(header)//4096)*256+n)
  header.extend(old+bytes((-len(old))%4096))
  if s in [4,947,31]:
   new=sector(os.urandom(19007-i*2000))
   records.append(dict(slot=s,old=digest(old),new=digest(new)))
   blobs[s,'old']=old;blobs[s,'new']=new
 def fetch(r,way):return blobs[r['slot'],way]
 branch=transform(header,records,fetch)
 require(header[4096:8192]==branch[4096:8192],'timestamps')
 require(len(branch)!=len(header),'fixture needs changed offsets')
 restored=transform(branch,records,fetch,True)
 require(restored==header,'full inverse')
 old=dict(slots(header));new=dict(slots(branch))
 require(all(new[k]==old[k]for k in old if (k,'new')not in blobs),'untouched sectors changed')
 print('PASS mixed sector lengths · 9 slots · 3 changed · 6 unchanged · timestamps intact',flush=True)
def actual(base):
 orig=identities(base);python=sys.executable
 with tempfile.TemporaryDirectory(dir=HERE)as d:
  tmp=Path(d);mtr=tmp/'mtr';branch=tmp/'RailCase';reversed_case=tmp/'Restored'
  fixture=mtr/'minecraft/overworld/rails/AA'/('-'.join(['A'*16]*6))
  fixture.parent.mkdir(parents=True);fixture.write_bytes(b'fixture only')
  overlay=tmp/'changes.csv';patch=tmp/'Case.zip'
  overlay.write_text('x,y,z,material\n160,1100,-4624,0\n161,1072,-4617,"mtr:rail[facing=true,is_22_5=false,is_45=false,is_connected=true,waterlogged=false]"\n162,1200,-4617,0\n162,1200,-4617,0\n')
  def run(tool,*args,fail=False):
   result=subprocess.run([python,str(tool),*map(str,args)],capture_output=True,text=True)
   if fail:
    require(result.returncode and fail in result.stderr,('expected rejection',fail,result.stderr))
   else:
    require(not result.returncode,result.stderr)
    print(result.stdout.strip(),flush=True)
  run(HERE/'patch.py','--base',base/'saves/Tea','--out',patch,'--overlay',overlay,'--mtr',mtr,'--instance',branch,'--name','Rail')
  run(patch,'--base',base/'saves/Tea','--check')
  run(HERE/'verify.py','--instance',branch,'--name','Rail','--chunk',10,-289,'--overlay',overlay)
  run(patch,'--base',branch/'saves/Rail','--instance',reversed_case,'--reverse','--name','Tea')
  require(identities(reversed_case)==orig,'inverse file map')
  for f in orig:require(not (base/f).samefile(reversed_case/f),'shared inode')
  run(patch,'--base',base/'saves/Tea','--instance',branch,fail='destination must be new')
  run(patch,'--base',base/'saves/Tea','--output',base/'saves/Tea/subdir',fail='destination must be new')
  extra=tmp/'changed.lq';extra.write_bytes(b'changed')
  run(patch,'--base',base/'saves/Tea','--cold',extra,'--check',fail='wrong terrain.lq')
  region=next((reversed_case/'saves/Tea/region').glob('*.mca'))
  with region.open('r+b')as f:
   f.seek(4096);b=f.read(1);f.seek(-1,1);f.write(bytes([b[0]^1]))
  run(patch,'--base',reversed_case/'saves/Tea','--output',tmp/'reject',fail='wrong base region')
  require(not (tmp/'reject').exists(),'failed install left output')
  require(identities(base)==orig,'base changed')
  print('PASS inverse SHA · source unchanged · separate files · rejected existing/nested output, wrong cold layer and changed region',flush=True)
if __name__=='__main__':
 many()
 actual(Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'check')
