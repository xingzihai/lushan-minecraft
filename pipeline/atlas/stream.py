from pathlib import Path
import ctypes as c,sys,struct,sqlite3,shutil,json,hashlib
out=Path(sys.argv[2])
assert not out.exists()
db=sqlite3.connect(out)
db.executescript("PRAGMA journal_mode=OFF;PRAGMA synchronous=OFF;CREATE TABLE region(x integer,z integer,raw_len integer,sha256 text,payload blob,PRIMARY KEY(x,z));CREATE TABLE info(key text primary key, value blob);")
for k in ('palette.json','palette.bin'):
 db.execute('INSERT INTO info VALUES(?,?)',(k,(Path(sys.argv[1])/'gen'/k).read_bytes()))
db.execute('INSERT INTO info VALUES(?,?)',('format','Lushan quarter-grid terrain v1. Cell and subcell index x+4*z+16*y. 0.25 m. Absolute grid. Not a playable save.'))
lib=c.CDLL('libzstd.so.1');lib.ZSTD_decompress.restype=c.c_size_t
stream=sys.stdin.buffer
for i in range(428):
 head=stream.read(8);raw,n=struct.unpack('<II',head)
 b=stream.read(n);buf=c.create_string_buffer(raw)
 assert len(b)==n and lib.ZSTD_decompress(buf,raw,b,n)==raw
 x,z=struct.unpack_from('<ii',buf,0)
 db.execute('INSERT INTO region VALUES(?,?,?,?,?)',(x,z,raw,hashlib.sha256(buf).hexdigest(),b))
 if i%24==0:
  db.commit()
  print(i+1,out.stat().st_size,flush=True)
  assert shutil.disk_usage(out.parent).free>150*1024*1024
assert stream.read()==b''
db.commit();print(db.execute('select count(*),sum(raw_len),sum(length(payload)) from region').fetchone());db.close()
