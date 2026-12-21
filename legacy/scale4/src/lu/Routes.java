package lu;
import java.io.*;
import java.util.*;
import static lu.Terrain.*;
import static java.lang.Math.*;

/** Projects each surface column onto the nearest piece of road. Coordinates in blocks. */
final class Routes {
 static final int SHIFT=6, DIM=1664, C=DIM/2;
 static final class Part{
  float x,z,dx,dz,d2,len,s;int r,style;
  Part(DataInputStream f)throws IOException {
   x=f.readFloat();z=f.readFloat();dx=f.readFloat()-x;dz=f.readFloat()-z;
   d2=dx*dx+dz*dz;len=(float)sqrt(d2);s=f.readFloat();int code=f.readInt();r=code&63;style=code>>>6;
  }
 }
 static final Part[][] cells=new Part[DIM*DIM][];
 static void load(DataInputStream input)throws IOException{
  int n=input.readInt();
  for(int i=0;i<n;i++){
   Part p=new Part(input);int pad=p.r+31;
   if(p.d2==0)continue;
   int left=max(0,((int)floor(p.x+min(0,p.dx)-pad)>>SHIFT)+C);
   int top=max(0,((int)floor(p.z+min(0,p.dz)-pad)>>SHIFT)+C);
   int right=min(DIM-1,((int)ceil(p.x+max(0,p.dx)+pad)>>SHIFT)+C);
   int bottom=min(DIM-1,((int)ceil(p.z+max(0,p.dz)+pad)>>SHIFT)+C);
   for(int a=left;a<=right;a++)for(int b=top;b<=bottom;b++){
    int j=a+b*DIM;var prev=cells[j];int k=prev==null?0:prev.length;
    var next=(prev==null?new Part[1]:Arrays.copyOf(prev,k+1));next[k]=p;cells[j]=next;
   }
  }
 }
 static final class Edge{
  float edge,side,s,cut;int width,style;
  void find(int x,int z){
   edge=30;cut=0;width=0;
   var list=cells[(x>>SHIFT)+C+((z>>SHIFT)+C)*DIM];
   if(list==null)return;
   for(Part p:list){
    float a=x-p.x,b=z-p.z;
    float t=max(0f,min(1f,(a*p.dx+b*p.dz)/p.d2));
    a-=t*p.dx;b-=t*p.dz;
    float d=a*a+b*b;
    if(edge+p.r<0||(edge+p.r)*(edge+p.r)<=d)continue;
    edge=(float)sqrt(d)-p.r;width=p.r;style=p.style;
    side=(a*p.dz-b*p.dx)<0?-1:1;s=p.s+t*p.len;
    cut=raw(round(x-a),round(z-b));
   }
  }
  // Positive values favor moss. Keep the patch boundary consistent across
  // the road shoulder, the dry drainage strip and the stone revetment.
  float patina(int x,int z){
   return .64f*noise(x+597,z-515,5)+.36f*noise(x,z,3);
  }
  // Use projected chainage rather than world X/Z, including around bends.
  // Natural surfaces and setts take priority over inferred paving.
  int paving(int x,int z,int k,int m){
   float damp=patina(x,z);
   int bin=floorDiv(m,112);
   int drain=floorMod(m,112)-(26+hash(bin,431)%60);
   int bank=side>0?1:-1;
   int run=floorDiv(m,4);
   int joint=hash(run,bank);
   if(style==1)return edge> -1&&damp>.26f?13:damp<-.25f?14:k%9==0?14:15;
   if(style==3)return edge> -1?52:floorMod(m,5)==0?27:25;
   if(style==2)return damp>.28f&&edge> -2?7:8;
   if(edge> -1.05f){
    if(damp>.35f)return joint%3==0?21:7;
    return joint%5<2?5:joint%5==2?20:22;
   }
   if(style==6)return 46;
   // A slightly recessed-looking, flush dark cross-drain. No collision
   // boxes or water, and no cuts into steep terrain.
   if(style!=4&&drain==0)return 4;
   if(style==4){
    int course=hash(floorDiv(m,2),41);
    if(edge> -2&&damp>.28f&&k%3!=0)return 21;
    return course%9<2?5:course%9==2?20:22;
   }
   if(style==5){
    float earth=noise(x+604,z,6);
    if(earth>.45f)return k%5==0?14:15;
    if(earth>.32f&&k%3==0)return 14;
    if(edge> -2&&damp>.24f)return 7;
    return joint%8<3?5:joint%8<5?1:joint%8<7?4:20;
   }
   // Stagger the center joint and the longitudinal bonds of adjacent slabs.
   int half=(width+edge)*bank>hash(run,723)%3-1?1:0;
   int slab=hash(floorDiv(m+half*2,4),half+34);
   if(damp>.35f&&edge> -2&&k%4>0)return 21;
   return slab%12<7?22:slab%12<10?5:20;
  }
  int shoulder(int x,int z,int k,float slope){
   float damp=patina(x,z);
   if(slope>.5f){
    if(edge<1.12f)return damp>.28f?7:4;
    return damp>.16f?21:5;
   }
   if(damp>.28f)return k%4==0?7:13;
   if(style==1||style==5)return k%4==0?14:15;
   return k%6==0?8:damp>-.18f?5:14;
  }
  void shape(Column c,int x,int z,int k,float natural){
   if(width==0)return;
   float r=edge;
   if(r>22 || c.b==19&&r>0)return;
   if(r<14) {
    float flat=cut+.045f*(natural-cut);
    c.y=round(lerp(flat,c.y,ease(max(0,min(1,(r-2.f)/12)))));
    if(c.b==19&&c.y<59)c.y=59;
   }
   if(r<3.8)c.species=0;
   if(r<=0){
    c.depth=0;
    int m=round(s);
    if(width<=6){
     c.b=paving(x,z,k,m);
    }else{
     float d=width+r;
     c.b=r> -1.3?22:width>=13?23:46;
     if(r<=-1.3 && r>=-2.36)c.b=50;
     if(width>=13&&d<.73f&&m%30<19)c.b=51;
    }
   }else if(r<1.8){
    c.b=width<=6?shoulder(x,z,k,natural-cut):k%6==0?21:20;
   }else if(r<13){
    float f=noise(x+109,z-118,4)+.44f*c.var;
    c.b=f>.52?13:f<-.63?12:11;
    if(r<4&&k%7==0)c.b=7;
    if(r>5&&c.species==2&&f>.02)c.species=1;
   }
  }
  void decorate(Chunk c,int p,int x,int z,int k,int y){
   if(edge<.1 || edge>21 || width==0)return;
   float r=edge,slope=raw(x,z)-cut;
   int m=round(s),q=floorMod(m,30);
   if(width>=10&&r>1.8&&r<3.1&&slope< -1.15){
    c.set(p,y+1,k%5==0?21:20);
    c.set(p,y+2,k%4==0?5:8);
    c.set(p,y+3,22);
    if(q<3)c.set(p,y+4,24);
    return;
   }
   if(r>=1.8&&r<3.2&&slope>1.5f){
    int h=min(8,1+round(slope*.81f));
    float damp=patina(x,z);
    // Offset masonry courses. Wet staining follows vertical seams and
    // broad bands at the foot, without changing the footprint or cap height.
    boolean seep=hash(floorDiv(m,3),17)%11==0;
    int cap=hash(floorDiv(m,4),43);
    for(int j=1;j<=h;j++){
     int row=(j-1)>>1;
     int unit=hash(floorDiv(m+((row&1)<<1),4),row);
     boolean wet=damp+(seep?.32f:0)+(j<=2?.22f:0)>.36f;
     int block=wet?(unit%3==0?21:7):unit%9<4?8:unit%9<6?5:unit%9<8?20:4;
     if(j==h)block=damp>.45f?7:cap%4==0?22:5;
     c.set(p,y+j,block);
    }
    if(k%4<2)c.set(p,y+h+1,45);
    return;
   }
   // Small lanterns, with a stone plinth, two light cells and a slate cap.
   if(r>1.6&&r<=3.6&&width<18&&floorMod(m+(side>0?0:86),172)<2&&s>16){
    for(int j=1;j<=6;j++)c.set(p,y+j,j<=2?20:j==3?52:j==6?54:53);
    return;
   }
   if(r<=2.6||c.top[p]<10||c.top[p]>15)return;
   float growth=noise(x-900,z+540,4)*.52f+noise(x,z,2)*.35f+noise(x,z,6)*.42f;
   int t=hash(x>>6,z>>6);
   if(growth>.26f&&r<15){
    int h=min(6,1+round((growth-.26f)*6));
    int bloom=t%5==0?59:t%5==1?55:t%5==2?56:t%5==3?57:58;
    boolean flowers=growth>.36f&&noise(x,z,7)>-.38f&&k%8<3;
    for(int u=1;u<h;u++)c.set(p,y+u,t%2==0?31:33);
    c.set(p,y+h,flowers?bloom:k%5==0?34:33);
   }else if(growth<-.43f&&r<10){
    int h=min(4,1+round((-growth-.43f)*6));
    for(int j=1;j<=h;j++)c.set(p,y+j,j==h&&k%3==0?7:k%3==0?4:5);
    if(k%3==0)c.set(p,y+h+1,45);
   }else if(k%6<2){
    c.set(p,y+1,k%5==0?37+t%8:k%4==0?35:36);
   }
  }
 }
}
