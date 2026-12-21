package org.lushan.quarters;

import java.util.*;
import net.minecraft.*;
import net.fabricmc.fabric.api.event.player.*;
import static org.lushan.quarters.GridOps.*;
/** The server decides editability, occupancy, inventory selection, and undo ownership. */
public final class Editor {
 enum Mode {
  CHISEL(0xff744f),PENCIL(0x71f2c2),BRUSH(0xffd975),STAMP(0x94c9ff),TURN(0xe1aaff),HISTORY(0xbabdcb);
  final int rgb;Mode(int c){rgb=c;}
 }
 private static final class Tool extends class_1792 {
  final Mode mode;
  Tool(class_1792.class_1793 settings,Mode mode){super(settings);this.mode=mode;}
  @Override public boolean method_7885(class_2680 s,class_1937 w,class_2338 p,class_1657 u){return false;}
 }
 private record Frame(class_2680 state,byte[] data) {
  boolean same(Frame f){return f!=null&&f.state==state&&Arrays.equals(f.data,data);}
 }
 private record Change(class_2338 pos,Frame before,Frame after){}
 private static class Session {
  // Weak client/player keys; never store an entity or a world inside a history.
  class_5321<class_1937> dimension;
  byte[] stamp;
  int selected=63;
  final ArrayDeque<Change> undo=new ArrayDeque<>(),redo=new ArrayDeque<>();
  long tick=Long.MIN_VALUE;
 }
 private static final Map<class_1657,Session> sessions=new WeakHashMap<>();
 private record Aim(class_2338 pos,int index,int plane){}
 private static Tool held(class_1657 player){
  return player.method_6047().method_7909() instanceof Tool t?t:null;
 }
 public static int color(class_1657 player){var t=held(player);return t==null?0xffbb44:t.mode.rgb;}
 static Aim aim(class_3965 hit, Mode mode) {
  var p=hit.method_17777();var d=hit.method_17780();var v=hit.method_17784();
  int dx=d.method_10148(),dy=d.method_10164(),dz=d.method_10165();
  int x=pick(v.field_1352-p.method_10263(),dx),y=pick(v.field_1351-p.method_10264(),dy),z=pick(v.field_1350-p.method_10260(),dz);
  int i=index(x,y,z);
  if(mode==Mode.PENCIL){
   p=p.method_10069((x+dx)>>2,(y+dy)>>2,(z+dz)>>2);
   i=offset(i,dx,dy,dz);
  }
  return new Aim(p,i,dx!=0?3:dy!=0?48:12);
 }
 public static class_238 focus(class_1657 player,class_1937 world,class_3965 hit){
  var t=held(player);
  if(t==null||!player.method_7337()||t.mode==Mode.HISTORY)return null;
  Aim a=aim(hit,t.mode);var p=a.pos;int i=a.index;
  if(t.mode==Mode.TURN||t.mode==Mode.STAMP)
   return new class_238(t.mode==Mode.STAMP&&!player.method_5715()?p.method_10093(hit.method_17780()):p);
  double x=p.method_10263()+x(i)*.25,y=p.method_10264()+y(i)*.25,z=p.method_10260()+z(i)*.25;
  if(t.mode==Mode.PENCIL&&player.method_5715())return new class_238(
    a.plane==3?x:p.method_10263(),a.plane==48?y:p.method_10264(),a.plane==12?z:p.method_10260(),
    a.plane==3?x+.25:p.method_10263()+1,a.plane==48?y+.25:p.method_10264()+1,a.plane==12?z+.25:p.method_10260()+1);
  int h=2;
  if(t.mode!=Mode.PENCIL){
   Frame f=read(world,p);
   if(f!=null)h=Material.height(f.data[i]&255);
  }
  return new class_238(x,y+(h==3?.125:0),z,x+.25,y+(h==1?.125:.25),z+.25);
 }
 public static void register(){
  for(Mode mode:Mode.values()){
   var id=class_2960.method_60655("lushan_quarters",mode.name().toLowerCase(Locale.ROOT));
   var key=class_5321.method_29179(class_7924.field_41197,id);
   class_2378.method_39197(class_7923.field_41178,key,new Tool(new class_1792.class_1793().method_63686(key).method_7889(1),mode));
  }
  AttackBlockCallback.EVENT.register((player,w,hand,pos,face)->held(player)==null?class_1269.field_5811:class_1269.field_5814);
  UseBlockCallback.EVENT.register(Editor::use);
  UseItemCallback.EVENT.register((player,w,hand)->{
   var tool=held(player);
   if(tool==null||hand!=class_1268.field_5808)return class_1269.field_5811;
   if(!w.field_9236&&tool.mode==Mode.HISTORY)action(player,w,null,tool.mode);
   return class_1269.field_5812;
  });
 }
 private static class_1269 use(class_1657 player,class_1937 w,class_1268 hand,class_3965 hit){
  var tool=held(player);
  if(tool==null||hand!=class_1268.field_5808)return class_1269.field_5811;
  if(!w.field_9236)action(player,w,hit,tool.mode);
  return class_1269.field_5812;
 }
 private static boolean permitted(class_1657 u,class_1937 w,class_2338 p){
  return !w.method_31606(p)&&w.method_22340(p)&&w.method_8621().method_11952(p)
      &&u.method_56093(p,0.0)&&w.method_8505(u,p)&&u.method_36971((class_3218)w,p);
 }
 private static Frame read(class_1937 world,class_2338 pos){
  var s=world.method_8320(pos);
  if(Cold.is(s)){var v=Cold.read(pos);return v==null?null:new Frame(s,v);}
  if(s.method_26204()==Sculpture.BLOCK){
   var v=Sculpture.read(world,pos);
   return v==null?null:new Frame(s,v);
  }
  if(s.method_31709()||!s.method_26227().method_15769())return null;
  byte[] pattern=Material.pattern(s);
  if(pattern!=null)return new Frame(s,pattern);
  int mat=s.method_26215()?0:Material.source(s);
  if(mat<0)return null;
  byte[] v=new byte[64];
  if(mat>0)Arrays.fill(v,(byte)mat);
  return new Frame(s,v);
 }
 private static boolean clear(class_1937 w,class_2338 pos,byte[] bytes){
  return empty(bytes)||w.method_8611(null,Sculpture.collision(bytes).method_1096(pos.method_10263(),pos.method_10264(),pos.method_10260()));
 }
 private static void info(class_1657 u,String msg){u.method_7353(class_2561.method_43470("寸景  ·  "+msg),true);}
 static void action(class_1657 u,class_1937 w,class_3965 hit,Mode mode){
  if(!(w instanceof class_3218)||u.method_7325()||!u.method_7337()||!u.method_7294()){info(u,"请在创造模式使用");return;}
  Session s=sessions.computeIfAbsent(u,k->new Session());
  if(!Objects.equals(s.dimension,w.method_27983())){
   s.undo.clear();s.redo.clear();s.dimension=w.method_27983();s.tick=Long.MIN_VALUE;
  }
  if(s.tick==w.method_8510())return;
  s.tick=w.method_8510();
  boolean alt=u.method_5715();
  if(mode==Mode.HISTORY){history(u,w,s,alt);return;}
  if(hit==null||!permitted(u,w,hit.method_17777())){info(u,"无法编辑该位置");return;}
  Aim a=aim(hit,mode);class_2338 p=a.pos;int i=a.index;
  if(mode==Mode.STAMP&&!alt)p=p.method_10093(hit.method_17780());
  if(!permitted(u,w,p)){info(u,"请靠近目标，确认可在此建造");return;}
  Frame f=read(w,p);
  if(f==null){info(u,"目标受保护或材质暂不支持");return;}
  int old=f.data[i]&255;
  byte[] v=null;
  String msg="";
  switch(mode){
   case CHISEL -> {
    if(old==0){info(u,"请对准实心小格");return;}
    if(alt){s.selected=old;info(u,"已取样 "+Material.label(old)+"，副手留空即可使用");return;}
    v=changed(f.data,i,0,false,-1);msg="凿除一格";
   }
   case BRUSH,PENCIL -> {
    int mat=u.method_6079().method_7960()?s.selected:Material.fromItem(u.method_6079());
    if(mat<=0){info(u,"副手请放支持的原版方块，或留空使用取样");return;}
    boolean add=mode==Mode.PENCIL;
    if((old==0)!=add){info(u,add?"小格被占用，换材请用漆刷":"请对准实心小格");return;}
    v=changed(f.data,i,mat,!add&&alt,add&&alt?a.plane:-1);
    msg=(add?"添格  ":"换材  ")+Material.label(mat);
   }
   case TURN -> {v=rotated(f.data,alt);msg=alt?"逆时针 90°":"顺时针 90°";}
   case STAMP -> {
    if(alt){if(!empty(f.data)){s.stamp=f.data.clone();info(u,"已复制一米格，右击相邻空位粘贴");}return;}
    if(s.stamp==null){info(u,"先潜行右击复制一米格");return;}
    if(!f.state.method_26215()){info(u,"粘贴仅限整格空气");return;}
    v=s.stamp.clone();msg="已粘贴";
   }
   default -> {return;}
  }
  if(Arrays.equals(f.data,v)){info(u,"没有变化");return;}
  if(!clear(w,p,v)){info(u,"与实体重叠，未改动");return;}
  if(!Sculpture.write(w,p,v)){info(u,"未写入");return;}
  Frame after=read(w,p);
  if(after==null||!Arrays.equals(after.data,v)){info(u,"位置已发生变化，请核对");return;}
  s.redo.clear();s.undo.addLast(new Change(p,f,after));
  if(s.undo.size()>64)s.undo.removeFirst();
  info(u,msg+"  ·  可撤销 "+s.undo.size());
 }
 private static void history(class_1657 u,class_1937 w,Session s,boolean redo){
  var from=redo?s.redo:s.undo;var to=redo?s.undo:s.redo;
  Change step=from.peekLast();
  if(step==null){info(u,redo?"没有可重做的操作":"没有可撤销的操作");return;}
  var p=step.pos;
  if(!permitted(u,w,p)){info(u,"请回到上次编辑处 "+p.method_10263()+" "+p.method_10264()+" "+p.method_10260());return;}
  var expected=redo?step.before:step.after;
  if(!expected.same(read(w,p))){info(u,"方块已被改动，跳过本条记录");from.removeLast();return;}
  var target=redo?step.after:step.before;
  if(!clear(w,p,target.data)){info(u,"有人或实体占用，请先让开");return;}
  boolean ok=target.state.method_26204()==Sculpture.BLOCK?
      Sculpture.write(w,p,target.data):w.method_8652(p,target.state,3);
  if(ok&&target.same(read(w,p))){from.removeLast();to.addLast(step);info(u,redo?"已重做":"已撤销");}
  else info(u,"当前状态无法还原");
 }
}
