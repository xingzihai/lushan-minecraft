import org.mtr.core.tool.Angle;
import org.mtr.core.data.*;
import org.mtr.libraries.it.unimi.dsi.fastutil.objects.ObjectArrayList;
import java.nio.file.*;
import java.util.*;
class Scenic {
 record Node(Position p,Angle a,String type){}
 static Node read(String line){
  var a=line.split(",");
  return new Node(new Position(Long.parseLong(a[0]),Long.parseLong(a[1]),Long.parseLong(a[2])),Angle.valueOf(a[3]),a[4]);
 }
 public static void main(String[]args)throws Exception {
  Locale.setDefault(Locale.ROOT);
  for(String f:args){
   var lines=Files.readAllLines(Path.of(f+".nodes"));
   Node b=read(lines.get(0));StringBuilder out=new StringBuilder();
   for(int j=1;j<lines.size();j++){
    Node a=b;b=read(lines.get(j));
    var mode=TransportMode.TRAIN;
    var style=new ObjectArrayList<String>();
    Rail r=a.type.equals("P")?
     Rail.newPlatformRail(a.p,a.a,b.p,b.a.getOpposite(),Rail.Shape.QUADRATIC,0,0,0,0,0,0,0,0,0,0,0,0,0,style,mode):
     Rail.newRail(a.p,a.a,b.p,b.a.getOpposite(),Rail.Shape.TWO_RADII,200,0,0,0,0,0,0,0,0,0,0,0,0,style,Integer.parseInt(a.type),Integer.parseInt(a.type),false,false,true,false,true,mode);
    if(!r.isValid()){System.out.println(f+" "+j+" INVALID ");continue;}
    var m=r.railMath;
    double len=m.getLength(),maxGrade=0,last=0;
    var z=m.getPosition(0,false);
    boolean reverse=Math.hypot(z.x()-.5-a.p.getX(),z.z()-.5-a.p.getZ())>2;
    int n=(int)Math.ceil(2*len);
    for(int i=0;i<=n;i++){
     double offset=i*len/n;var q=m.getPosition(offset,reverse);
     if(i>0)maxGrade=Math.max(maxGrade,Math.abs(q.y()-last)*n/len);
     last=q.y();
     out.append(j+","+offset+","+q.x()+","+q.y()+","+q.z()+"\n");
    }
    System.out.printf("%s  %d  %.2f  %.1f  %.1f  %.1f%n",f,j,len,m.getHorizontalRadii().leftDouble(),m.getHorizontalRadii().rightDouble(),1000*maxGrade);
   }
   Files.writeString(Path.of(f+".geom"),out);
  }
 }
}
