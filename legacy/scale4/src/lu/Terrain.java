package lu;
import java.io.*;
import java.util.*;
import java.util.zip.GZIPInputStream;
import static java.lang.Math.*;
public final class Terrain {
 public static final String[] KEYS=("air stone bedrock deepslate tuff andesite diorite mossy_cobblestone cobblestone calcite dirt grass_block podzol moss_block coarse_dirt rooted_dirt gravel clay sand water stone_bricks mossy_stone_bricks polished_andesite gray_concrete smooth_stone spruce_log oak_log dark_oak_log birch_log spruce_leaves oak_leaves dark_oak_leaves birch_leaves azalea_leaves flowering_azalea_leaves short_grass fern red_tulip cornflower azure_bluet dandelion allium pink_tulip lily_of_the_valley white_tulip moss_carpet smooth_basalt light_gray_terracotta mud_bricks terracotta white_concrete yellow_concrete dark_oak_wood ochre_froglight polished_deepslate pink_wool magenta_wool white_wool red_concrete cherry_leaves").split(" ");
 public static final int ST=1,GR=11,WA=19,MIN=-2032,NS=254,HEIGHT=4064;
 public static final int UPPER=4048,LOWER=2000;
 static final int R=13248;
 static final short[] dem=new short[1224*1224];
 static final byte[] types=new byte[4080*4080],map=new byte[R*R];
 static final Shore[] shores=new Shore[2];
 static class Shore{
  int x,z,w,h,code;byte[] v;
  Shore(DataInputStream f)throws IOException{x=f.readInt();z=f.readInt();w=f.readInt();h=f.readInt();code=f.readInt();v=new byte[w*h];f.readFully(v);}
  int at(int X,int Z){int i=X-x,j=Z-z;return (i>=0 && i<w && j>=0&&j<h)?v[i+j*w]:-99;}
 }
 static {
  try(var in=new DataInputStream(new BufferedInputStream(new GZIPInputStream(Objects.requireNonNull(Terrain.class.getResourceAsStream("/lushan4.bin.gz"))),65536))){
   for(int i=0;i<dem.length;i++)dem[i]=in.readShort();
   in.readFully(types);in.readFully(map);
   shores[0]=new Shore(in);shores[1]=new Shore(in);Routes.load(in);
  }catch(IOException e){throw new UncheckedIOException(e);}
 }
 static int hash(int x,int z){
  int s=x*1140071481+z*673264597+264841;
  s^=s>>>16;s*=0x7feb352d;s^=s>>>15;s*=0x846ca68b;return (s^s>>>16)&0x7fffffff;
 }
 static float lerp(float a,float b,float t){return a+t*(b-a);}
 static float ease(float v){return v*v*(3-2*v);}
 static float noise(int x,int z,int bit){
  int a=x>>bit,b=z>>bit;
  float u=ease((x-(a<<bit))/(float)(1<<bit)), v=ease((z-(b<<bit))/(float)(1<<bit));
  return lerp(lerp(hash(a,b),hash(a+1,b),u),lerp(hash(a,b+1),hash(a+1,b+1),u),v)*(1f/1073741824)-1;
 }
 static float cr(float a,float b,float c,float d,float t){return b+0.5f*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a)));}
 static float row(int i,float u){return cr(dem[i-1],dem[i],dem[i+1],dem[i+2],u);}
 public static double lat(int z){return 540.0+z*(900./110850);}
 public static double lon(int x){return 630.0+x*(900./96960);}
 static float raw(int x,int z){
  double a=lon(x),b=lat(z);int i=(int)a+(int)b*1224;
  float u=(float)(a-(int)a),v=(float)(b-(int)b);
  return cr(row(i-1224,u),row(i,u),row(i+1224,u),row(i+2448,u),v)*.25f;
 }
 static int coverage(int x,int z){return types[(int)(lat(z)*10/3)*4080+(int)(lon(x)*10/3)];}
 static int mask(int x,int z){return map[((z+4>>3)+R/2)*R+(x+4>>3)+R/2];}
 public static int offset(boolean high){return high?UPPER:LOWER;}
 public static int base(boolean high){return MIN+offset(high);}
 public static class Column{
  public int y,b,depth,species;
  float var; Routes.Edge road=new Routes.Edge();
  public void sample(int x,int z,boolean detail){
   int hash=hash(x,z);
   int wc=coverage(x,z),kind=mask(x,z);
   float h=raw(x,z);
   float sx=(raw(x+12,z)-raw(x-12,z))/24,sz=(raw(x,z+12)-raw(x,z-12))/24;
   float s=(float)sqrt(sx*sx+sz*sz);
   float k=min(1,s*1.22f);
   var=noise(x,z,7)*.65f+noise(x+196,z,5)*.35f;
   float mass=noise(x+315,z,6),grain=noise(x,z,4),rift=noise(x+z/3,z,3);
   float shift=(mass*10+noise(x,z,5)*4.2f+grain*2.4f+rift*1.2f)*(.095f+k*.88f);
   float surface=h+shift;
   boolean cliff=s+.18*var+.13*grain>.81 || (s>.48&&var>.47);
   y=round(surface);
   b=cliff?rock(x,y,z,var,hash):GR;depth=0;species=0;
   if(s<.82&&wc!=80&&wc!=60)species=(wc==10||wc==20||y>2800&&wc!=50)?1:2;
   if(!cliff&&wc==10&&var<-.45)b=12;
   if(!cliff&&wc==10&&var>.3)b=13;
   if(wc==60&&h<130)b=18;
   if(wc==40&&y<1300&&!cliff){
    b=((x+z/2)&63)<5?14:((x+z/3)&15)<6?13:GR;
    species=0;
   }
   if(wc==50 && y<2100){b=(var>.3?GR:hash%11>1?16:14);species=2;}
   if((wc==80||kind==1)&&kind<3){
    b=WA;y=h<78?56:round(h)-1;depth=h<78?16+round(5*var):8;species=0;
   }
   if(kind==2){b=WA;y=round(h)-3;depth=4;species=0;}
   road.find(x,z); road.shape(this,x,z,hash,h);
   for(Shore sh:shores){
    int ds=sh.at(x,z);if(ds==-99)continue;
    int level=sh.code==6?4068:3936;
    if(ds>0){y=level;b=WA;depth=min(34,ds/2+3);species=0;}
    else if(ds==-100){y=level+4;b=GR;species=0;depth=0;}
    else if(ds>-70){
     if(b==WA||kind==6||kind==8){b=GR;depth=0;}
     float w=ease(min(1,(-ds-1)/53f));
     y=max(level+1,round(lerp(level+2-ds*.12f,y,w)));
     if(ds>-5){b=hash%5<=1?16:5;species=0;}
    }
   }

   // Compact summit corrections outside the original landscaped districts.
   // Decay both the offset and local crest constraint to zero by 88 m.
   if(b!=WA)for(int[] site:CRESTS){
    int dx=x-site[0];if(abs(dx)>=352)continue;
    int dz=z-site[1];if(abs(dz)>=352)continue;
    int d2=dx*dx+dz*dz;if(d2>=352*352)continue;
    float w=ease(1-(float)sqrt(d2)/352f);
    float adjusted=y+w*site[3];
    y=round(lerp(adjusted,min(adjusted,site[2]),w*w));
   }
  }
 }
 static final int[][] CRESTS={
  {5461,-32812,2787,-2}, // 排头山
  {-3145,-19772,4687,10}, // 大林峰
  {4902,-19552,5251,-7}, // 日照峰
  {19599,-18144,4115,18}, // 铁壁峰
  {9213,-16819,5811,17}, // 大月山
  {9681,-9664,5063,17}, // 景寅山
  {-3473,-9491,4299,34}, // 玉屏峰
  {13546,-7633,5163,-34}, // 一峰
  {8530,-7216,4675,26}, // 梭子岗
  {381,-7145,4911,16}, // 太乙峰
  {-13076,-6486,4035,-22}, // 南山
  {-850,-6053,5171,9}, // 犁头尖
  {-4615,-4823,5179,-3}, // 九奇峰
  {10221,-3914,3639,-29}, // 毛笔峰
  {-7988,-2620,5439,-13}, // 仰天坪
  {-17015,4117,4675,-2}, // 马耳峰
  {657,14794,4219,37}, // 七贤峰
  {-8050,15837,5751,37}, // 犀牛峰
  {-3536,16134,5295,9}, // 上双剑峰
  {-26327,16932,2655,14}, // 大步尖
  {-11585,19583,5271,23}, // 紫霄峰
  {3577,34980,2195,26}, // 东牯山
 };
 static int rock(int x,int y,int z,float v,int r){
  int band=(int)(y*.86+x*.37-z*.16+v*83+10*noise(x,z,4))&63;
  int joint=(int)(z*.54+x*.89-.19*y+v*21)&31;
  if(joint<2)return r%3==0?4:46;
  if(band<4)return r%9==0?9:6;
  if(band<18)return r%7==0?4:5;
  if(v>.18&&band>=40)return r%6==0?7:4;
  return r%14==1?5:1;
 }
 static int outcrop(int x,int y,int z,float fold,int seed){
  int across=(int)(.54*x+.79*z+32*fold);
  int along=(int)(.79*x-.54*z);
  int bed=(int)(y+.26*across+13*fold+3*noise(across,y,4));
  int unit=floorDiv(bed,17), facies=hash(unit,along>>8)%20;
  float fracture=noise(along+round(.29f*y),across,4);
  if(abs(fracture)<.034f && seed%5!=0)return 46;
  if(floorMod(bed,17)==0 && facies<8)return 5;
  if(facies<4)return 4;
  if(facies<10)return 5;
  return 1;
 }
 public interface Painting{
  boolean protectedAt(int x,int z);
  void apply(Chunk c,boolean surfaces);
 }
 public static final class Chunk {
  public int cx,cz,sx,sz,zero,mint,maxt;
  public final short[][] sect=new short[NS][];
  final short[][] spare=new short[NS][];
  public final int[] h=new int[256],top=new int[256],depth=new int[256],cover=new int[256];
  final boolean[] protectedCol=new boolean[256];
  final float[] var=new float[256];
  final Column sample=new Column();
  final Routes.Edge[] sides=new Routes.Edge[256];
  {for(int p=0;p<256;p++)sides[p]=new Routes.Edge();}
  public short[] section(int j){
   short[] b=sect[j];if(b!=null)return b;
   b=spare[j];if(b==null)spare[j]=b=new short[4096];
   Arrays.fill(b,(short)(j<mint?1:0));return sect[j]=b;
  }
  public void set(int p,int y,int b){int t=y-zero;if(t<1||t>=HEIGHT)return;section(t>>4)[p+((t&15)<<8)]=(short)b;}
  public int get(int p,int y){int t=y-zero;if(t<0||t>=HEIGHT)return 0;
   int j=t>>4;return sect[j]==null?(j<mint?1:0):sect[j][p+((t&15)<<8)];}
  void veg(int x,int y,int z,int b,boolean force){
   int X=x-sx,Z=z-sz,p=(Z<<4)+X;
   if((X|Z)<0||X>15||Z>15||y<=h[p]||(sides[p].width!=0&&sides[p].edge<=1.2&&y<=h[p]+13))return;
   if(cover[p]==0&&protectedCol[p])return;
   int old=get(p,y);
   if(old==0||old>=35&&old<=45||force&&old>=25&&old<=34)set(p,y,b);
  }
  void branch(int x,int y,int z,int u,int v,int w,int wood,int radius){
   int n=max(1,max(abs(u-x),max(abs(v-y),abs(w-z))));
   for(int i=0;i<=n;i++){
    int X=x+round((u-x)*i/(float)n),Z=z+round((w-z)*i/(float)n),Y=y+round((v-y)*i/(float)n);
    veg(X,Y,Z,wood,true);
    if(radius>0){veg(X+1,Y,Z,wood,true);veg(X,Y,Z+1,wood,true);veg(X+1,Y,Z+1,wood,true);}
   }
  }
  void canopy(int x,int y,int z,int r,int ry,int leaf,int seed){
   if(x+r<sx||z+r<sz||x-r>sx+15||z-r>sz+15)return;
   for(int i=max(sx,x-r);i<=min(sx+15,x+r);i++)for(int j=max(sz,z-r);j<=min(sz+15,z+r);j++){
    int b=hash(i+seed,j);float e=1f-((i-x)*(i-x)+(j-z)*(j-z))/(float)(r*r)+(b%23-11)*.016f;
    if(e<=0)continue;
    int dy=round((float)sqrt(e)*ry);
    for(int v=-dy;v<=dy;v++)if(abs(v)<dy-1||hash(b,v)%13>0)veg(i,y+v,j,leaf,false);
   }
  }
  // Rounded elastic leaf clusters. The lower half stays denser on the
  // shaded side. An unbroken core joins each tuft to its twig at dy=0.
  void tuft(int x,int y,int z,int r,int h,int leaf,int seed){
   if(x+r<sx||z+r<sz||x-r>sx+15||z-r>sz+15)return;
   float scale=1f/(r*r);
   for(int j=max(sz,z-r);j<=min(sz+15,z+r);j++)for(int i=max(sx,x-r);i<=min(sx+15,x+r);i++){
    int u=i-x,v=j-z, k=hash(i+seed,j);
    float m=1-(u*u+v*v)*scale;
    if(m<0 || m<.115f && (k&15)>6+76*m)continue;
    int half=round((float)sqrt(m)*h);
    int top=half+(((k>>>6)&15)==0?1:0);
    int below=max(0,half-(v>0?1:0));
    for(int a=-below;a<=top;a++)veg(i,y+a,j,leaf,false);
   }
  }

  // Six-connected branch centreline. Extra steps avoid loose diagonal logs.
  void limb(int x,int y,int z,int u,int v,int w,int wood,boolean thick){
   if(max(x,u)+1<sx||max(z,w)+1<sz||min(x,u)>sx+15||min(z,w)>sz+15)return;
   int n=max(1,max(abs(u-x),max(abs(v-y),abs(w-z))));
   int X=x,Y=y,Z=z;
   for(int i=0;i<=n;i++){
    int a=x+round((u-x)*i/(float)n),b=y+round((v-y)*i/(float)n),d=z+round((w-z)*i/(float)n);
    if(a!=X&&(b!=Y||d!=Z))veg(a,Y,Z,wood,true);
    if(b!=Y&&d!=Z)veg(a,b,Z,wood,true);
    veg(a,b,d,wood,true);
    if(thick){
     veg(a+1,b,d,wood,true);veg(a,b,d+1,wood,true);veg(a+1,b,d+1,wood,true);
    }
    X=a;Z=d;Y=b;
   }
  }

  // Common major axis, with a short root flare at mature trees.
  void bole(int x,int y,int z,int X,int Y,int Z,int wood,int key){
   int ht=Y-y;
   if(ht>=39){
    for(int k=0;k<4;k++){
     int a=hash(key,k),r=3+a%3;
     float angle=k*1.57f+(a>>5)%31*.04f;
     int u=x+round((float)cos(angle)*r),w=z+round((float)sin(angle)*r);
     limb(x,y+4+(a>>8)%4,z,u,y-3,w,wood,false);
    }
   }
   int j=y+ht/3,l=x+(X-x)/2,m=z+(Z-z)/2;
   limb(x,y-1,z,l,j,m,wood,ht>29);
   limb(l,j,m,X,Y,Z,wood,ht>57);
  }

  // Conifer spires. Individual descending tips and uneven whorl spacing.
  void spire(int x,int y,int z,int ht,int a,int key){
   int X=x+a%3-1,Z=z+key%3-1,T=y+ht;
   bole(x,y,z,X,T,Z,25,key);
   int ray=8+(a>>9)%5, end=ht*(54+(a>>13)%20)/100;
   for(int t=0;t<end;){
    int s=hash(a,t),r=min(ray,2+(t*ray)/max(10,4*end/5)),Y=T-t;
    int u=t>end/2?x:X,w=t>end/2?z:Z;
    tuft(u,Y,w,max(2,r-2),3,29,s);
    if(t>3)for(int j=0;j<5;j++){
     double ang=(s%16)*.42+j*1.256;
     int len=r-((s>>(j*2))&1);
     int U=u+round((float)cos(ang)*len),W=w+round((float)sin(ang)*len);
     int V=Y-1-(len>>2);
     limb(u,Y,w,U,V,W,25,false);
     tuft(U,V,W,2+(len>>3),2,29,key+j+t);
    }
    t+=3+(s&1);
   }
   tuft(X,T+1,Z,2,4,29,a);
  }

  // Huangshan pine silhouettes: a broken leader and raised lateral fans.
  // Exposed trees bear flattened crowns biased towards the lee.
  void pine(int x,int y,int z,int ht,int a,int key,boolean flag,float wind){
   int shift=flag?4+(a>>9)%4:1+(a>>9)%3;
   double yaw=flag?wind+(a%15-7)*.086:a%44;
   int X=x+round((float)cos(yaw)*shift),Z=z+round((float)sin(yaw)*shift),T=y+ht;
   int l=x-(X-x)/3,m=z-(Z-z)/3,H=y+ht*2/3;
   bole(x,y,z,l,H,m,25,key);
   limb(l,H,m,X,T,Z,25,ht>43);
   tuft(X,T,Z,flag?7:6,flag?3:5,29,a);
   int n=flag?7:10;
   for(int j=0;j<n;j++){
    int s=hash(key,91+j);
    double ang=yaw+j*2.399963+.08*(s%7);
    float dx=(float)cos(ang),dz=(float)sin(ang);
    int r=5+(s>>5)%6+(j>4?2:0);
    int V=T-1-j*max(6,ht*4/10)/n,drop=min(6,ht/6);
    int B=max(y+6,V-drop),p=max(0,B-H);
    int U=l+round((X-l)*p/(float)(T-H)),W=m+round((Z-m)*p/(float)(T-H));
    int bx=U+round(r*.63f*dx),bz=W+round(r*.63f*dz);
    int ex=U+round(r*dx),ez=W+round(r*dz);
    limb(U,B,W,bx,B+1,bz,25,ht>42&&j>4);
    limb(bx,B+1,bz,ex,V,ez,25,false);
    tuft(ex,V,ez,4+(s&1),flag?2:3,29,s);
    int side=(s&8)==0?3:-3;
    int q=bx+round(dz*side),v=bz-round(dx*side);
    limb(bx,B+1,bz,q,V-1,v,25,false);
    tuft(q,V-1,v,4,2,29,a+j);
   }
  }

  // Forked, tiered crowns. Lower branches reach farther into light gaps.
  void broad(int x,int y,int z,int ht,int a,int key,int wood,int leaf,boolean young){
   int X=x+(key>>8)%7-3,Z=z+(a>>6)%7-3,T=y+ht;
   bole(x,y,z,X,T,Z,wood,key);
   tuft(X,T,Z,young?5:8,young?4:7,leaf,key);
   int count=young?5:9+key%4;
   for(int j=0;j<count;j++){
    int s=hash(a,j);
    double ang=a%33+j*2.399963+(s%11)*.05;
    int r=young?3+s%4:6+s%7;
    int U=X+round((float)cos(ang)*r),W=Z+round((float)sin(ang)*r);
    int V=T-(j*ht*4)/(count*10)+(s>>6)%4;
    int B=V-min(ht/3,12);
    int l=x+(X-x)/2,m=z+(Z-z)/2,p=max(0,B-y-ht/3);
    int bx=l+round((X-l)*p/(float)(ht-ht/3)),bz=m+round((Z-m)*p/(float)(ht-ht/3));
    int u=(bx+U)/2,v=(bz+W)/2;
    limb(bx,B,bz,u,V-3,v,wood,!young&&j%3==0);
    limb(u,V-3,v,U,V,W,wood,false);
    tuft(U,V+1,W,young?4:6+(s>>11)%4,young?4:5+(s>>8)%4,leaf,s);
    if(!young)tuft(u,V+3,v,5,5,leaf,a+j);
   }
  }
  void woods(Painting art){
   // Source candidates are invariant across chunks, upper and lower worlds.
   // The largest crown extends 3+12+9 blocks from the root.
   final int G=24;
   for(int i=floorDiv(sx-24,G);i<=floorDiv(sx+39,G);i++)for(int j=floorDiv(sz-24,G);j<=floorDiv(sz+39,G);j++){
    int key=hash(i,j),a=hash(j-579,i);
    int x=i*G+key%23,z=j*G+a%23;
    if(abs(x)>52838||abs(z)>52838||x<sx-24||x>sx+39||z<sz-24||z>sz+39)continue;
    if(art!=null&&art.protectedAt(x,z))continue;
    sample.sample(x,z,false);int y=sample.y;
    if(sample.species==0||y<zero+8||y>zero+HEIGHT-96||sample.depth!=0)continue;
    boolean roadside=sample.road.width>0&&sample.road.edge<16;
    if(!roadside&&sample.species==2&&(key>>8)%100>=6)continue;

    // A local concavity / cool-aspect proxy for shelter and moisture,
    // evaluated on the ungraded DEM so that road cuts do not create gullies.
    float w=raw(x-68,z),e=raw(x+68,z),n=raw(x,z-68),s=raw(x,z+68);
    float crown=max(-1,min(1,(raw(x,z)-(w+e+n+s)*.25f)*.083f));
    float north=max(-1,min(1,(s-n)/84f));
    float stand=.64f*noise(x+320,z,9)+.36f*noise(x,z+127,7);
    float wet=.47f*north-.56f*crown+.44f*noise(x+500,z-151,8);
    float altitude=max(0,min(1,(y-2200)/2500f));
    float exposure=max(0,min(1,.63f*crown+.47f*altitude-.46f*wet+.001f*max(0,y-5080)));
    float density=roadside?96:94+13*sample.var+8*wet-23*exposure;
    if((key>>8)%100>=density)continue;
    int t=hash(x+31,z),q=t%100;
    boolean young=((t>>10)%100)<10+12*exposure;
    int growth=round(6*wet+4*sample.var-11*exposure);
    float pineLimit=max(4,8+18*altitude+50*exposure+25*stand-8*wet);
    float firShare=max(2,13+13*altitude+16*wet-36*stand-19*exposure);
    if(q<pineLimit){
     boolean flag=exposure>.55f||(exposure>.28f&&a%5==0);
     int ht=young?19+(a>>11)%10:max(22,43+growth+(a>>10)%20-(flag?7:0));
     pine(x,y,z,ht,a,key,flag,.72f+noise(x,z,9));
    }else if(q<pineLimit+firShare){
     int ht=young?24+(a>>12)%12:max(35,min(80,54+growth+(a>>9)%21));
     spire(x,y,z,ht,a,key);
    }else{
     int ht=young?18+(a>>11)%12:max(27,37+growth+(a>>10)%20);
     int species=(key>>15)%100;
     float cool=altitude*26+15*wet+14*stand;
     int wood=species<5+cool?28:species<58+cool*.34?27:26;
     int leaf=wood==28?32:wood==27?31:species>91?33:30;
     broad(x,y,z,ht,a,key,wood,leaf,young);
    }
   }
  }
  final Routes.Edge treeRoad=new Routes.Edge();
  // Moisture proxy at 2, 8 and 32 m scales. Each column grows from
  // its own ground, even on steep, irregular contours crossing a chunk.
  void understorey(int p,int x,int y,int z,int r,int b){
   Routes.Edge path=sides[p];
   if(path.width!=0&&path.edge<5.5f)return;
   float flank=(raw(x,z+16)-raw(x,z-16))*.021f;
   float bowl=(raw(x-32,z)+raw(x+32,z)+raw(x,z-32)+raw(x,z+32)-4*raw(x,z))*.038f;
   float damp=max(-1,min(1,flank+bowl+noise(x-361,z+775,7)*.56f+var[p]*.44f));
   float cohort=noise(x+712,z-249,5);
   float patch=.48f*cohort+.36f*noise(x-90,z,3)+.18f*noise(x,z+113,2);
   boolean grove=cover[p]==1;
   float f=patch+.22f*damp+(grove?.07f:-.16f);
   int die=r%100;
   // Tufts at the edge, deep azalea thickets with occasional flower heads.
   if(f>.385f){
    float sweep=noise(x+z/3,z,4);
    int n=min(7,1+(int)((f-.385f)*10+sweep*.65f+(r%5)*.15f));
    boolean alpine=y>4050+cohort*730;
    if(alpine)n=min(n,4);
    int leaf=alpine||sweep<.13f?33:cohort>.61f?30:31;
    boolean bloom=leaf==33&&noise(x-11,z,6)>(alpine?.25f:.56f);
    for(int u=1;u<=n;u++)set(p,y+u,u==n&&bloom&&die<23?34:leaf);
   }else if(f>.17f&&die<39||die<6+damp*4){
    set(p,y+1,grove&&damp+patch>-.14f?36:35);
   }else if(damp>.20f&&patch>-.17f&&die<42){
    set(p,y+1,45);
   }else if(!grove&&die==11&&patch>.03f&&r%3==0){
    set(p,y+1,37+hash(x>>5,z>>5)%8);
   }
  }
  public void generate(int X,int Z,boolean high,Painting art){
   cx=X;cz=Z;sx=X*16;sz=Z*16;zero=base(high);
   Arrays.fill(sect,null);
   for(int p=0;p<256;p++){
    int x=sx+(p&15),z=sz+(p>>4);
    if(abs(x)>52838||abs(z)>52838){h[p]=zero+1;top[p]=1;depth[p]=cover[p]=0;var[p]=0;sides[p].width=0;continue;}
    sample.road=sides[p];sample.sample(x,z,true);
    h[p]=sample.y;top[p]=sample.b;depth[p]=sample.depth;cover[p]=sample.species;var[p]=sample.var;
   }
   sample.road=treeRoad; if(art!=null)art.apply(this,true);
   for(int p=0;p<256;p++)protectedCol[p]=art!=null&&cover[p]==0&&art.protectedAt(sx+(p&15),sz+(p>>4));
   int low=HEIGHT,hi=0;
   for(int p=0;p<256;p++){
    if(h[p]<zero+5||h[p]>=zero+HEIGHT-3){cover[p]=0;depth[p]=0;top[p]=1;}
    h[p]=min(zero+HEIGHT-3,max(zero+5,h[p]));
    low=min(low,h[p]-zero-depth[p]);hi=max(hi,h[p]-zero);
   }
   mint=max(0,(low-10)>>4);maxt=hi>>4;
   Arrays.fill(section(0),0,256,(short)2);
   for(int p=0;p<256;p++){
    int x=sx+(p&15),z=sz+(p>>4),r=hash(x,z),b=top[p],y=h[p],dep=min(y-zero-2,depth[p]);
    int dirt=b>=10&&b<=15?10:1;
    int start=zero+max(1,16*mint);
    for(int u=start;u<y-dep;u++){
     int t=dirt==10&&u>=y-dep-4?10:1;
     if((b<=9||b==46)&&u>=y-9)t=rock(x,u,z,var[p],r);
     if(u>=y-72 && t==1 && (b<=9||b==46)) t=outcrop(x,u,z,var[p],r);
     set(p,u,t);
    }
    if(dep>0){set(p,y-dep,r%4==0?17:16);for(int j=1;j<dep;j++)set(p,y-j,19);}
    set(p,y,b);
    if(cover[p]!=0&&(b==11||b==12||b==13)){
     understorey(p,x,y,z,r,b);
    }
   }
   for(int p=0;p<256;p++){
    Routes.Edge edge=sides[p];if(edge.width==0||edge.edge<0||edge.edge>21||top[p]==19||h[p]<=zero+6||h[p]>zero+HEIGHT-12)continue;
    int x=sx+(p&15),z=sz+(p>>4);
    if(art!=null&&art.protectedAt(x,z))continue;
    edge.decorate(this,p,x,z,hash(x,z),h[p]);
   }
   woods(art);
   if(art!=null)art.apply(this,false);
  }
 }
}
