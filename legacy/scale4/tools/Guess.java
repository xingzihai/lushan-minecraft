import java.io.*;
class Guess {
 public static void main(String[] args)throws Exception{
  var c=new lu.Terrain.Column();
  var in=new DataInputStream(new BufferedInputStream(System.in));var out=new DataOutputStream(new BufferedOutputStream(System.out));
  for(int i=0;i<Integer.parseInt(args[0]);i++){c.sample(in.readInt(),in.readInt(),true);out.writeInt(c.y);}
  out.flush();
 }
}
