package lu;
import java.util.*;
import net.minecraft.*;
public final class Live {
 private static final class Holder {
  static final class_2680[] states=makeStates();
  static final ThreadLocal<Terrain.Chunk> workers=ThreadLocal.withInitial(Terrain.Chunk::new);
  static class_2680[] makeStates(){
   class_2680[] states=new class_2680[Terrain.KEYS.length];
   for(int i=0;i<states.length;i++){
    String k=Terrain.KEYS[i];
    var block=class_7923.field_41175.method_63535(class_2960.method_60654("minecraft:"+k));
    var state=block.method_9564();
    if(k.endsWith("_leaves"))state=state.method_11657(class_2397.field_11200,Boolean.TRUE);
    states[i]=state;
   }
   return states;
  }
 }
 public static boolean matches(List<class_2680> layers,class_2791 chunk){
  if(chunk.method_31607()!=Terrain.MIN||chunk.method_31605()!=Terrain.HEIGHT||layers.size()!=3)return false;
  return layers.get(0)!=null&&layers.get(1)!=null&&layers.get(2)!=null&&layers.get(0).method_26204()==class_2246.field_9987
   &&layers.get(1).method_26204()==class_2246.field_10540
   &&(layers.get(2).method_26204()==class_2246.field_10441||layers.get(2).method_26204()==class_2246.field_10002);
 }
 public static void populate(class_2791 chunk,boolean high){
  var pos=chunk.method_12004();var c=Holder.workers.get();
  c.generate(pos.field_9181,pos.field_9180,high,null);
  var states=Holder.states;
  var all=chunk.method_12006();
  class_2826 solid=null;
  for(int j=0;j<all.length;j++){
   short[] v=c.sect[j];
   if(v==null&&j>=c.mint)continue;
   if(v==null&&solid!=null){all[j]=solid.method_61771();continue;}
   var sec=all[j];
   for(int i=0;i<4096;i++){
    int id=v==null?1:v[i];
    if(id!=0)sec.method_12256(i&15,i>>8,(i>>4)&15,states[id],false);
   }
   if(v==null)solid=sec;
  }
  class_2902.method_16684(chunk,EnumSet.of(class_2902.class_2903.field_13194,class_2902.class_2903.field_13195));
 }
}
