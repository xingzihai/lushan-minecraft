// Independent reverse check of pristine Anvil sectors. The generator implementation is not linked here.
#include <array>
#include <algorithm>
#include <cstring>
#include <cstdint>
#include <vector>
#include <string_view>
#include <unordered_map>
#include <stdexcept>
using B=uint8_t;using U=uint32_t;using I=uint16_t;
static constexpr U count=1728*256;
static U little(const B* p){return p[0]+(p[1]<<8)+(p[2]<<16)+(U(p[3])<<24);}
static U big(const B*p){return (U(p[0])<<24)+(p[1]<<16)+(p[2]<<8)+p[3];}
struct Cursor{
 const B*p,*end;
 const B* take(size_t n){if(size_t(end-p)<n)throw 11;auto s=p;p+=n;return s;}
 U u1(){return *take(1);}
 U u4(){return big(take(4));}
 uint64_t u8(){auto h=u4();auto l=u4();return (uint64_t(h)<<32)|l;}
 std::string_view str(){auto s=take(2);size_t n=256*s[0]+s[1];return {(const char*)take(n),n};}
 void name(U n,std::string_view s){if(u1()!=n||str()!=s)throw 12;}
 void palette_entry(){
  name(8,"Name");str();
  auto t=u1();
  if(t==10){
   if(str()!="Properties")throw 13;
   while((t=u1())){if(t!=8)throw 14;str();str();}
   t=u1();
  }
  if(t!=0)throw 15;
 }
};
using Table=std::unordered_map<std::string_view,int>;
static Table table;
extern "C" int prepare(const B *pal,const U *start,int n){
 table.clear();
 for(int i=0;i<n;i++){
  auto s=std::string_view((const char*)pal+start[i],start[i+1]-start[i]);
  if(!table.emplace(s,i).second)return 1;
 }
 return 0;
}
// Decode every original surveyed metre, verifying witnesses from the cold file at their own absolute positions.
static void source(const B *atlas,size_t len,int cx,int cz,const B *lights,const B *cold,int n,I *dest,U *stats){
 if(len<4104||int32_t(little(atlas))!=(cx>>3)||int32_t(little(atlas+4))!=(cz>>3))throw 21;
 std::fill_n(dest,count,0);std::fill_n(dest,256,2);std::fill_n(dest+256,256,212);std::fill_n(dest+512,256,211);
 std::fill_n(stats,10,0);
 U last=0;
 for(int i=0;i<n;i++){
  U k=big(cold+68*i);
  if(k>=1520*256||(i&&k<=last))throw 22;
  last=k;
 }
 for(int j=0;j<16;j++){
  int ox=j%4*4,oz=j/4*4;
  int xx=(cx*4+j%4)&31,zz=(cz*4+j/4)&31;
  U ptr=little(atlas+8+4*(xx+32*zz));
  if(!ptr)continue;
  if(ptr<4104||ptr>=len)throw 23;
  Cursor col{atlas+ptr,atlas+len};
  auto spec=col.u1();
  if(spec<1||spec>3)throw 24;
  stats[spec]++;
  int bottom=spec==2?508:0,top=spec==1?1008:1520;
  stats[0]+=(top-bottom)*16;
  for(int z=oz;z<oz+4;z++)for(int y=1;y<bottom+64;y++)std::fill_n(dest+y*256+16*z+ox,4,1);
  for(int y=bottom;y<top;y+=4){
   auto sec=col.u1();
   if(sec!=255){
    if(sec>=195)throw 25;
    if(sec)for(int z=oz;z<oz+4;z++)for(int dy=0;dy<4;dy++)std::fill_n(dest+(y+dy+64)*256+16*z+ox,4,sec);
    continue;
   }
   int low=0;
   for(int dy=0;dy<4;dy++)for(int z=oz;z<oz+4;z++)for(int x=ox;x<ox+4;x++){
    int k=(y+dy)*256+z*16+x;
    auto m=col.u1();
    if(m==255){
     auto bytes=col.take(64);auto mx=*std::max_element(bytes,bytes+64);
     if(mx>=195||std::all_of(bytes,bytes+64,[mx](B b){return b==mx;}))throw 26;
     int l=low,h=n;
     while(l<h){int mid=(l+h)/2;if(big(cold+mid*68)<U(k))l=mid+1;else h=mid;}
     if(l>=n||big(cold+l*68)!=U(k)||std::memcmp(bytes,cold+l*68+4,64))throw 27;
     low=l+1;
     int light=0;
     for(int q=0;q<64;q++)light=std::max(light,int(lights[bytes[q]]));
     m=195+light;stats[4]++;stats[5]+=light>0;
    }else if(m>=195)throw 28;
    dest[64*256+k]=m;
   }
  }
 }
 if(stats[4]!=U(n)||!stats[0])throw 29;
}
static void read_sections(Cursor& r,I* dest,U*stats){
 std::array<I,4096> pal;
 for(int sy=-4;sy<104;sy++){
  r.name(1,"Y");if(int8_t(r.u1())!=sy)throw 31;
  r.name(10,"biomes");r.name(9,"palette");
  if(r.u1()!=8||r.u4()!=1||r.str()!="minecraft:forest"||r.u1()!=0)throw 32;
  r.name(10,"block_states");r.name(9,"palette");
  if(r.u1()!=10)throw 33;
  int n=r.u4();if(n<1||n>4096)throw 34;
  for(int j=0;j<n;j++){
   auto start=r.p;r.palette_entry();
   auto it=table.find(std::string_view((const char*)start,r.p-start));
   if(it==table.end())throw 35;
   pal[j]=it->second;
  }
  const I *want=dest+(sy+4)*4096;
  if(n==1){
   if(want[0]!=pal[0]||std::memcmp(want,want+1,4095*sizeof(I)))throw 36;
  }else{
   r.name(12,"data");
   int bits=32-__builtin_clz(unsigned(n-1));bits=std::max(bits,4);
   int per=64/bits;U mask=(1u<<bits)-1,len=r.u4();if(len!=U((4095+per)/per))throw 37;
   int i=0;
   for(U w=0;w<len;w++){
    auto word=r.u8();
    for(int u=0;u<per&&i<4096;u++){
     int ix=word&mask;
     if(ix>=n||pal[ix]!=want[i])throw 38;
     word>>=bits;i++;
    }
    if(word)throw 39;
   }
   stats[8]++;
  }
  if(r.u1()!=0||r.u1()!=0)throw 40;
  stats[9]++;
 }
 if(r.p!=r.end)throw 41;
}
extern "C" int verify(const B *atlas,size_t len,int cx,int cz,const B *light,const B *cold,int n,const U *overlay,int no,const B* data,size_t nd,U *stats){
 thread_local std::vector<I> expected(count);
 try{
  source(atlas,len,cx,cz,light,cold,n,expected.data(),stats);
  for(int k=0;k<no;k++){
   auto j=overlay[k*2],m=overlay[k*2+1];
   if(j>=count||m>=table.size())throw 30;
   auto& t=expected[j];
   if(t!=m){stats[6]++;stats[7]+=t>=195&&t<211;t=m;}
  }
  Cursor r{data,data+nd};read_sections(r,expected.data(),stats);
 }catch(int e){return e;}
 return 0;
}
