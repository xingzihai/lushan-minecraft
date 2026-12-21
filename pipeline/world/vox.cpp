// Transform only surveyed columns; preserve all 64 source bytes for every non-uniform cell.
#include <array>
#include <algorithm>
#include <vector>
#include <string>
#include <cstring>
#include <cstdint>
#include <stdexcept>
using B=uint8_t; using I=uint16_t;
constexpr int kSize=1728*256, kBottom=64*256, kLimit=1520*256;
constexpr int kTerrain=195, kLapis=211, kObsidian=212;
static int32_t i32(const B *p) { int32_t t;std::memcpy(&t,p,4);return t; }
static void u32(B *d,uint32_t u){d[0]=u>>24;d[1]=u>>16;d[2]=u>>8;d[3]=u;}
extern "C" int decode(const B* base,size_t n,int cx,int cz,const B *light,I* dest,B *records,uint32_t *counts){
 if(n<4104||i32(base)!=(cx>>3)||i32(base+4)!=(cz>>3))return -1;
 std::fill(dest,dest+kSize,0);
 std::fill(dest,dest+256,2);
 std::fill(dest+256,dest+2*256,kObsidian);
 std::fill(dest+512,dest+3*256,kLapis);
 I *main=dest+kBottom;
 std::memset(counts,0,sizeof(uint32_t)*6);
 thread_local std::vector<const B*> arr; arr.clear();
 const B *end=base+n;
 int hi=0;
 for(int z=0;z<4;z++)for(int x=0;x<4;x++){
  int offset=i32(base+8+4*(x+4*(cx&7)+32*(z+4*(cz&7))));
  if(!offset)continue;
  if(offset<4104||(size_t)offset>=n)return -2;
  const B *p=base+offset;
  int mode=*p++;if(mode<1||mode>3)return -3;
  counts[mode]++;
  int lo=mode==2?508:0,top=mode==1?1008:1520;
  counts[0]+=(top-lo)*16;
  int idx=4*x+64*z;
  for(int y=-63;y<lo;y++)for(int j=0;j<4;j++)std::fill_n(main+y*256+idx+j*16,4,I(1));
  for(int y=lo;y<top;y+=4){
   if(p>=end)return -4;
   int start=y*256+idx;
   int v=*p++;
   if(v!=255){
    if(v>=195)return -5;
    if(v)for(int t=0;t<4;t++)for(int j=0;j<4;j++)std::fill_n(main+start+256*t+16*j,4,I(v));
    continue;
   }
   for(int j=0;j<64;j++){
    if(p>=end)return -6;
    int k=start+(j&3)+((j&12)<<2)+((j&48)<<4);
    int m=*p++;
    if(m!=255){if(m>=195)return -7;main[k]=m;continue;}
    if(end-p<64)return -8;
    int maxLight=0;
    bool diff=false;
    for(int t=0;t<64;t++){
     if(p[t]>=195)return -9;
     diff|=p[t]!=p[0];
     maxLight=std::max(maxLight,int(light[p[t]]));
    }
    if(!diff||maxLight>15)return -10;
    main[k]=kTerrain+maxLight;
    if(records){
     if(arr.empty())arr.resize(kLimit,nullptr);
     arr[k]=p;hi=std::max(hi,k+1);
    }
    p+=64;
    counts[4]++;
    counts[5]+=maxLight!=0;
   }
  }
 }
 if(!counts[0])return -11;
 if(records){
  uint32_t used=0;
  for(int i=0;i<hi;i++)if(arr[i]){
   u32(records+68*used,i);
   std::memcpy(records+68*used+4,arr[i],64);used++;
  }
  if(used!=counts[4])return -12;
 }
 return 0;
}
// Serialize each section's standard, non-straddling Java Edition block-state arrays.
struct Out{
 B *p,*end;
 void add(const void *s,size_t n){if(size_t(end-p)<n)throw std::runtime_error("overflow");std::memcpy(p,s,n);p+=n;}
 void i4(uint32_t n){B a[4];u32(a,n);add(a,4);}
 void i8(uint64_t n){i4(n>>32);i4(n);}
 void byte(int n){if(p==end)throw std::runtime_error("overflow");*p++=n;}
};
extern "C" int sections(const I *world,const B *pal,const uint32_t *offsets,int palSize,B *dst,size_t cap){
 if(palSize<213||palSize>65535)return -1;
 thread_local std::vector<int> id;id.assign(palSize,-1);
 std::array<I,4096> active,indices;
 Out w{dst,dst+cap};
 try{
  for(int s=-4;s<104;s++){
   static const char prefix[]="\1\0\1Y";
   static const char rest[]="\12\0\6biomes\11\0\7palette\10\0\0\0\1\0\20minecraft:forest\0\12\0\14block_states\11\0\7palette\12";
   static const char data[]="\14\0\4data";
   w.add(prefix,sizeof(prefix)-1);w.byte(s);w.add(rest,sizeof(rest)-1);
   const I *a=world+(s+4)*4096;
   if(!std::memcmp(a,a+1,4095*sizeof(I))){
    if(a[0]>=palSize)return -2;
    w.i4(1);w.add(pal+offsets[a[0]],offsets[a[0]+1]-offsets[a[0]]);w.byte(0);w.byte(0);continue;
   }
   int count=0;
   for(int j=0;j<4096;j++){
    if(a[j]>=palSize)return -3;
    if(id[a[j]]<0){id[a[j]]=count;active[count++]=a[j];}
    indices[j]=id[a[j]];
   }
   w.i4(count);
   for(int i=0;i<count;i++){auto k=active[i];id[k]=-1;w.add(pal+offsets[k],offsets[k+1]-offsets[k]);}
   int bits=4;
   while((1<<bits)<count)++bits;
   int per=64/bits;
   w.add(data,sizeof(data)-1);w.i4((4096+per-1)/per);
   for(int j=0;j<4096;j+=per){
    uint64_t r=0;
    for(int i=0;i<per&&i+j<4096;i++)r|=uint64_t(indices[i+j])<<(bits*i);
    w.i8(r);
   }
   w.byte(0);w.byte(0);
  }
 }catch(...){return -4;}
 return w.p-dst;
}
