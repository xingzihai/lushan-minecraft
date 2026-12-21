from geo import *
import gzip,struct,io
M=13248;C=M//2
def pts(p):return [(round(x/8)+C,round(z/8)+C) for x,z in p]
paths=Image.new('L',(M,M))
d=ImageDraw.Draw(paths)
for t,p in ways:
 if t.get('natural')=='water' and p[0]==p[-1]:d.polygon(pts(p),1)
 if t.get('waterway') in ['river','stream','canal']:d.line(pts(p),2,width=3 if t['waterway']=='river' else 1)
d.polygon(pts(outer),6);d.polygon(pts(isle),7);d.polygon(pts(lulin),8)
# Small high resolution shore raster for the two large mountain lakes
def zone(p,tag):
 a,b=np.min(p,0)-120
 c,e=np.max(p,0)+121
 w,h=int(c-a),int(e-b)
 shore=Image.new('L',(w,h));q=ImageDraw.Draw(shore)
 q.polygon([(x-a,z-b)for x,z in p],tag)
 if tag==6:q.polygon([(x-a,z-b) for x,z in isle],7)
 q=np.array(shore)
 dst=ndi.distance_transform_edt(q==0)
 wet=ndi.distance_transform_edt(q==tag)
 m=np.where(q==tag,np.minimum(60,wet+1),np.maximum(-70,-dst-1))
 m[q==7]=-100
 return struct.pack('>5i',int(a),int(b),w,h,tag)+m.astype('i1').tobytes()
with gzip.open('gen/lushan4.bin.gz','wb',compresslevel=4) as out:
 out.write(np.rint(dem*16).astype('>i2').tobytes())
 out.write(np.load('../data/cover.npy').tobytes())
 paths=paths.tobytes();out.write(paths)
 out.write(zone(outer,6));out.write(zone(lulin,8))

 import roadnet
 roadnet.pack(out)
