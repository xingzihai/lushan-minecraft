package lu;
import java.io.*;
import java.nio.*;
import java.nio.channels.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.zip.*;
import static java.lang.Math.*;
public class Export implements Terrain.Painting {
 static class ListInt{
  int[] values=new int[16];int n;
  long[] guard=new long[4];
  void add(int v){if(n==values.length)values=Arrays.copyOf(values,n+n/2);values[n++]=v;}
 }
 static int code(int x,int z){return (x&8191)|((z&8191)<<13);}
 final HashMap<Integer,ListInt> index=new HashMap<>();
 final ByteBuffer[] buffers=new ByteBuffer[64];
 final int[][] keys=new int[64][];
 int files,trail=-1;
 void load(String path) throws IOException{
  int count=files++;if(path.equals("peakpath"))trail=count;
  try(var f=new DataInputStream(new FileInputStream("gen/"+path+".ref"))){
   keys[count]=new int[f.readInt()];
   for(int j=0;j<keys[count].length;j++)keys[count][j]=f.readInt();
  }
  try(FileChannel file=FileChannel.open(Path.of("gen/"+path+".ops"))){
   long size=file.size();
   if(size/26>=67108864)throw new Error("oversized file");
   ByteBuffer b=buffers[count]=file.map(FileChannel.MapMode.READ_ONLY,0,size);
   int n=(int)size/26;
   for(int i=0,t=0;i<n;i++,t+=26){
    int x=b.getInt(t),z=b.getInt(t+8),u=b.getInt(t+12),v=b.getInt(t+20),j=b.getInt(t+16);
    for(int a=x>>4;a<=u>>4;a++)for(int d=z>>4;d<=v>>4;d++){
     ListInt m=index.computeIfAbsent(code(a,d),cc->new ListInt());
     m.add((count<<26)|i);
     if(j<0)for(int r=max(x,a*16);r<=min(u,a*16+15);r++)for(int s=max(z,d*16);s<=min(v,d*16+15);s++){
      int p=((s&15)<<4)+(r&15);m.guard[p>>6]|=1L<<p;
     }
    }
   }
   System.out.println(path+" ops "+n+" art chunks cumulative "+index.size());
  }
 }
 public boolean protectedAt(int x,int z){
  var m=index.get(code(x>>4,z>>4));if(m==null)return false;
  int p=((z&15)<<4)+(x&15);return (m.guard[p>>6]&(1L<<p))!=0;
 }
 public void apply(Terrain.Chunk c,boolean surfaces){
  var m=index.get(code(c.cx,c.cz));if(m==null)return;
  for(int i=0;i<m.n;i++){
   int k=m.values[i],file=k>>>26,t=(k&0x3ffffff)*26;ByteBuffer b=buffers[file];
   int w=b.getInt(t+16);
   if((w<0)!=surfaces)continue;
   int y=b.getInt(t+4),mat=keys[file][b.getShort(t+24)&65535];
   int left=max(0,b.getInt(t)-c.sx),right=min(15,b.getInt(t+12)-c.sx),near=max(0,b.getInt(t+8)-c.sz),far=min(15,b.getInt(t+20)-c.sz);
   for(int v=near;v<=far;v++)for(int u=left;u<=right;u++){
    int p=v*16+u;
    if(surfaces){
     // The trail clears 12 blocks with explicit air. Keep the high canopy
     // intact above it while the root guard still excludes new trunks.
     c.cover[p]=file==trail?-1:0;
     if(w==-9999){c.h[p]=y;c.top[p]=mat;c.depth[p]=(mat==19?12:0);}
    }else{
     for(int j=y;j<=w;j++)c.set(p,j,mat);
    }
   }
  }
 }
 static byte[][] pal;
 static class N extends ByteArrayOutputStream{
  N(){super(65536);} void feed(Deflater d){d.setInput(buf,0,count);}
  void reserve(int n){if(count+n>=buf.length)buf=Arrays.copyOf(buf,max(buf.length*2,count+n+1));}
  void u(int a){reserve(1);buf[count++]=(byte)a;}
  void s(int a){reserve(2);buf[count++]=(byte)(a>>8);buf[count++]=(byte)a;}
  void i(int a){s(a>>16);s(a);}
  void l(long a){i((int)(a>>>32));i((int)a);}
  void str(String n){s(n.length());reserve(n.length());for(int k=0;k<n.length();k++)buf[count++]=(byte)n.charAt(k);}
  void tag(int t,String name){u(t);str(name);}
  void integer(String name,int num){tag(3,name);i(num);}
  void comp(String name){tag(10,name);}
  void list(String name,int type,int n){tag(9,name);u(type);i(n);}
  void blob(byte[] b){reserve(b.length);System.arraycopy(b,0,buf,count,b.length);count+=b.length;}
  void end(){u(0);}
  void packed(short[] v,int n,int bits){
   int step=64/bits;i((n+step-1)/step);
   for(int k=0;k<n;k+=step){long a=0;for(int j=min(n-k,step)-1;j>=0;j--)a=(a<<bits)|v[k+j];l(a);}
  }
 }
 static byte[][] single;
 static byte[] biome,ending;
 static void setup()throws IOException{
  try(var in=new DataInputStream(new FileInputStream("gen/palette.bin"))){
   pal=new byte[in.readInt()][];
   for(int i=0;i<pal.length;i++)pal[i]=in.readNBytes(in.readInt());
  }
  single=new byte[2][];
  for(int b=0;b<2;b++){
   N n=new N();n.comp("block_states");n.list("palette",10,1);n.blob(pal[b]);n.end();single[b]=n.toByteArray();
  }
  N n=new N();n.comp("biomes");n.list("palette",8,1);n.str("minecraft:forest");n.end();biome=n.toByteArray();
  n.reset();n.list("block_entities",10,0);n.list("block_ticks",10,0);n.list("fluid_ticks",10,0);
  n.list("PostProcessing",9,Terrain.NS);for(int j=0;j<Terrain.NS;j++){n.u(2);n.i(0);}
  n.comp("structures");n.comp("starts");n.end();n.comp("References");n.end();n.end();n.end();ending=n.toByteArray();
 }
 static class Worker{
  final Deflater def=new Deflater(4);
  final byte[] compressed=new byte[1024*1024];
  final Terrain.Chunk c=new Terrain.Chunk();
  final N n=new N();
  final short[] index=new short[pal.length],ids=new short[pal.length],v=new short[4096];
  int encode(){
   n.reset();n.comp("");n.integer("DataVersion",4189);n.integer("xPos",c.cx);n.integer("yPos",Terrain.MIN/16);n.integer("zPos",c.cz);
   n.tag(8,"Status");n.str("minecraft:full");n.tag(4,"InhabitedTime");n.l(0);n.tag(4,"LastUpdate");n.l(0);
   n.tag(1,"isLightOn");n.u(0);
   n.list("sections",10,Terrain.NS);
   for(int j=0;j<Terrain.NS;j++){
    n.tag(1,"Y");n.u(j+Terrain.MIN/16);n.blob(biome);
    short[] b=c.sect[j];
    if(b==null)n.blob(single[j<c.mint?1:0]);
    else{
     int num=0;
     for(int k=0;k<4096;k++){
      short t=b[k];
      if(index[t]==0){ids[num++]=t;index[t]=(short)num;}
      v[k]=(short)(index[t]-1);
     }
     n.comp("block_states");n.list("palette",10,num);
     for(int k=0;k<num;k++){index[ids[k]]=0;n.blob(pal[ids[k]]);}
     if(num>1){n.tag(12,"data");n.packed(v,4096,max(4,32-Integer.numberOfLeadingZeros(num-1)));}
     n.end();
    }
    n.end();
   }
   n.blob(ending);
   def.reset();n.feed(def);def.finish();int size=def.deflate(compressed,5,compressed.length-5);
   if(!def.finished())throw new Error();
   int len=size+1;
   for(int j=0;j<4;j++)compressed[j]=(byte)(len>>(24-8*j));
   compressed[4]=2;
   int bytes=(size+5+4095)&~4095;
   Arrays.fill(compressed,size+5,bytes,(byte)0);return bytes;
  }
 }
 static class Region{
  int x,z;boolean upper;BitSet bits=new BitSet(1024);
  Region(int a,int b,boolean u){x=a;z=b;upper=u;}
 }
 static final ThreadLocal<Worker> w=ThreadLocal.withInitial(Worker::new);
 static final AtomicInteger done=new AtomicInteger(),chunks=new AtomicInteger();
 static Path root=Path.of("out/Lushan4");
 void save(Region r){
  var wr=w.get();Path dir=r.upper?root.resolve("region"):root.resolve("dimensions/lushan/foothills/region");
  try{
   Files.createDirectories(dir);
   try(var out=new RandomAccessFile(dir.resolve("r."+r.x+"."+r.z+".mca").toFile(),"rw")){
    out.setLength(0);out.seek(8192);int sector=2;
    ByteBuffer header=ByteBuffer.allocate(8192);
    for(int i=r.bits.nextSetBit(0);i>=0;i=r.bits.nextSetBit(i+1)){
     int x=r.x*32+(i&31),z=r.z*32+(i>>5);
     wr.c.generate(x,z,r.upper,this);int bytes=wr.encode();
     out.write(wr.compressed,0,bytes);header.putInt(i*4,(sector<<8)+(bytes>>12));header.putInt(4096+4*i,(int)(System.currentTimeMillis()/1000));sector+=bytes>>12;
    }
    out.seek(0);out.write(header.array());
   }
   int n=done.incrementAndGet(),m=chunks.addAndGet(r.bits.cardinality());
   if(n%10==0)System.out.println(n+" regions, "+m+" chunks");
  }catch(Exception e){throw new RuntimeException(e);}
 }
 public static void main(String[] args)throws Exception{
  setup();Export e=new Export();
  for(String a:Files.readAllLines(Path.of("gen/order.txt")))e.load(a);
  Map<String,Region> regs=new LinkedHashMap<>();
  for(String rect:Files.readAllLines(Path.of("gen/rects.txt"))){
   var p=Arrays.stream(rect.split(" ")).mapToInt(Integer::parseInt).toArray();
   for(int z=p[2]>>4;z<=p[4]>>4;z++)for(int x=p[1]>>4;x<=p[3]>>4;x++){
    int a=x>>5,b=z>>5;
    regs.computeIfAbsent(p[0]+","+a+","+b,k->new Region(a,b,p[0]==1)).bits.set((x&31)+32*(z&31));
   }
  }
  System.out.println("Total "+regs.size()+" regions "+regs.values().stream().mapToInt(r->r.bits.cardinality()).sum()+" chunks");
  if(Boolean.getBoolean("increment"))regs.keySet().retainAll(Files.readAllLines(Path.of("gen/select.txt")));
  if(args.length>0){
   int n=Integer.parseInt(args[0]);if(args.length>1)root=Path.of(args[1]);
   regs.values().stream().limit(n).parallel().forEach(e::save);
  }else regs.values().parallelStream().forEach(e::save);
  System.out.println("Complete "+chunks);
 }
}
