package org.lushan.quarters;
import java.nio.*;
import java.nio.channels.FileChannel;
import java.nio.file.*;
import java.util.*;
import java.io.*;
import java.util.zip.*;
import java.security.MessageDigest;

/** LUSHQ001 reference reader for Java 21. Can be placed in the mod package.
 * Absolute-position FileChannel reads are safe across workers. Cache returned Blocks by
 * world and chunk with a byte limit. Do not invoke file I/O on the game/render thread.
 */
public final class ColdReader implements AutoCloseable {
 private static final int HEADER=44, STEP=24, STRIDE=68, MAX=1520*256;
 private static final byte[] PALETTE=HexFormat.of().parseHex("8369ddb58b07c9efb31f1b5cf4223192c912bbba7d752273315390c90d234388");
 private record Entry(long offset,int size,int records){}
 private final FileChannel file;
 private final Map<Long,Entry> index=new HashMap<>();
 private static long key(int cx,int cz){return ((long)cx<<32)|(cz&0xffff_ffffL);}
 private ByteBuffer read(long pos,int size) throws IOException {
  var b=ByteBuffer.allocate(size).order(ByteOrder.BIG_ENDIAN);
  while(b.hasRemaining()){
   int n=file.read(b,pos+b.position());
   if(n<=0)throw new EOFException("unexpected EOF in LUSHQ001 file");
  }
  return b.flip();
 }
 public ColdReader(Path path)throws IOException {
  file=FileChannel.open(path,StandardOpenOption.READ);
  try {
   long length=file.size();
   var header=read(0,HEADER);
   long magic=header.getLong();int count=header.getInt();
   byte[] hash=new byte[32];header.get(hash);
   if(magic!=0x4c55534851303031L || !Arrays.equals(hash,PALETTE) || count<1 || count>1_000_000 || (long)count*STEP>length-HEADER)throw new IOException("bad magic or incompatible palette/index");
   var table=read(HEADER,count*STEP);
   int px=0,pz=0;
   for(int i=0;i<count;i++){
    int cx=table.getInt(),cz=table.getInt();
    long offset=table.getLong();int size=table.getInt(),records=table.getInt();
    if(i>0&&(cx<px||cx==px&&cz<=pz))throw new IOException("chunk keys out of order");
    if(offset<HEADER+(long)count*STEP || size<8 || size>MAX*STRIDE+65536 || offset>length-size || records<0 || records>MAX)throw new IOException("invalid extent");
    index.put(key(cx,cz),new Entry(offset,size,records));px=cx;pz=cz;
   }
   var entries=new ArrayList<>(index.values());entries.sort(Comparator.comparingLong(Entry::offset));
   long cursor=HEADER+(long)count*STEP;
   for(Entry e:entries){
    if(e.offset()!=cursor)throw new IOException("overlapping or gapped payloads");
    cursor+=e.size();
   }
   if(cursor!=length)throw new IOException("unexpected trailing bytes");
  } catch (IOException|RuntimeException ex){file.close();throw ex;}
 }
 public int count(){return index.size();}
 public boolean contains(int cx,int cz){return index.containsKey(key(cx,cz));}
 @Override public void close()throws IOException{file.close();}
 public Block load(int cx,int cz)throws IOException {
  Entry e=index.get(key(cx,cz));if(e==null)throw new FileNotFoundException("no surveyed chunk "+cx+","+cz);
  byte[] target=new byte[STRIDE*e.records()+1];
  Inflater inf=new Inflater();
  try {
   inf.setInput(read(e.offset(),e.size()).array());int used=0;
   while(!inf.finished()&&used<target.length){
    int n=inf.inflate(target,used,target.length-used);
    if(n==0&&!inf.finished())throw new IOException("incomplete zlib stream");
    used+=n;
   }
   if(!inf.finished()||inf.getRemaining()!=0||used!=target.length-1)throw new IOException("invalid zlib payload length");
  }catch(DataFormatException ex){throw new IOException("damaged zlib stream",ex);}
  finally{inf.end();}
  return new Block(cx,cz,target);
 }
 /** Raw records are immutable, kept packed. Reads from absent keys return null.
  * Missing keys do not imply air. Keep the base layer for ordinary blocks.
  */
 public static final class Block {
  public final int cx,cz;
  private final byte[] data;
  private final int count;
  private Block(int cx,int cz,byte[] data)throws IOException {
   this.cx=cx;this.cz=cz;this.data=data;this.count=data.length/STRIDE;
   int prev=-1;
   for(int i=0;i<count;i++){
    int key=keyAt(i);
    if(key<=prev||key>=MAX)throw new IOException("bad coordinate");
    prev=key;
    boolean mixed=false;int start=i*STRIDE+4;
    for(int j=start;j<start+64;j++){
     if((data[j]&255)>=195)throw new IOException("unknown source ID");
     if(data[j]!=data[start])mixed=true;
    }
    if(!mixed)throw new IOException("unexpected uniform cell");
   }
  }
  public int size(){return count;}
  public int byteSize(){return data.length;}
  public int keyAt(int i){
   int at=Objects.checkIndex(i,count)*STRIDE;
   return ((data[at]&255)<<24)|((data[at+1]&255)<<16)|((data[at+2]&255)<<8)|(data[at+3]&255);
  }
  public int xAt(int i){return cx*16+(keyAt(i)&15);}
  public int zAt(int i){return cz*16+((keyAt(i)>>>4)&15);}
  public int yAt(int i){return keyAt(i)>>>8;}
  public byte[] dataAt(int i){int at=Objects.checkIndex(i,count)*STRIDE+4;return Arrays.copyOfRange(data,at,at+64);}
  public int find(int x,int y,int z){
   if((x>>4)!=cx || (z>>4)!=cz || y<0 || y>=1520)return -1;
   int query=(y<<8)|((z&15)<<4)|(x&15),lo=0,hi=count-1;
   while(lo<=hi){
    int i=(lo+hi)>>>1,k=keyAt(i);
    if(k==query)return i;
    if(k<query)lo=i+1;else hi=i-1;
   }
   return -1;
  }
  public byte[] get(int x,int y,int z){int i=find(x,y,z);return i<0?null:dataAt(i);}
 }
 public static void main(String[] args)throws Exception{
  try(var f=new ColdReader(Path.of(args[0]))){
   Block b=f.load(Integer.parseInt(args[1]),Integer.parseInt(args[2]));
   var digest=MessageDigest.getInstance("SHA-256");
   for(int i=0;i<b.size();i++){
    int x=b.xAt(i),y=b.yAt(i),z=b.zAt(i);
    byte[] arr=b.get(x,y,z);
    if(b.find(x,y,z)!=i||!Arrays.equals(arr,b.dataAt(i))||b.get(x+16,y,z)!=null)throw new AssertionError(i);
    digest.update(ByteBuffer.allocate(12).putInt(x).putInt(y).putInt(z).array());digest.update(arr);
   }
   System.out.println("JAVA "+b.cx+" "+b.cz+" "+b.size()+" "+HexFormat.of().formatHex(digest.digest()));
  }
 }
}
