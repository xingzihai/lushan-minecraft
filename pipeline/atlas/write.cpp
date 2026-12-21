// Specialised read-only parser for the frozen Xigu 1.21.4 save, not arbitrary NBT.
// Build command in run.sh. Requires libdeflate and xxHash runtime libraries.
#include <bits/stdc++.h>
#include <omp.h>
#include <zstd.h>
using namespace std;
namespace fs=std::filesystem;
using U=uint64_t;using B=uint8_t;
extern "C" void *libdeflate_alloc_decompressor();
extern "C" int libdeflate_zlib_decompress(void*,const void*,size_t,void*,size_t,size_t*);
extern "C" U XXH3_64bits(const void*,size_t);
static int be2(const B*p){return p[0]*256+p[1];}
static int be4(const B*p){return be2(p)*65536+be2(p+2);}
static U be8(const B*p){U q;memcpy(&q,p,8);return __builtin_bswap64(q);}
vector<B> datafile(fs::path p){
 if(!fs::exists(p))return vector<B>(4096);
 ifstream f(p,ios::binary|ios::ate);assert(f);vector<B> v(f.tellg());f.seekg(0);f.read((char*)v.data(),v.size());assert(f);return v;
}
unordered_map<string_view,int> mat;
struct Count{
 vector<B> meter;
 void output(){
   vector<B> z(ZSTD_compressBound(meter.size()));
   size_t n=ZSTD_compress(z.data(),z.size(),meter.data(),meter.size(),4);
   assert(!ZSTD_isError(n));
   vector<B> tmp(meter.size());
   assert(ZSTD_decompress(tmp.data(),tmp.size(),z.data(),n)==tmp.size()&&tmp==meter);
   vector<B> head;
   auto vint=[&](unsigned int x){for(int i=0;i<4;i++)head.push_back(x>>(i*8));};
   vint(meter.size());vint(n);
   #pragma omp critical
   {
    cout.write((char*)head.data(),8);
    cout.write((char*)z.data(),n);
    assert(cout);
   }
 }
 U air=0,single=0,mixed=0,gap=0,dense=0,sections=0,pure=0,partialSingle=0;
 U high=0,low=0,both=0;
 U whole[256]={};
 vector<U> ids;
 vector<B> raw=vector<B>(2<<20);
 void *dec=libdeflate_alloc_decompressor();
 void section(const B* p,int count,const B *pal){
  int bits=max(4,32-__builtin_clz(count-1)),k=64/bits;
  int n=(4096+k-1)/k;
  assert(be4(p)==n);p+=4;
  meter.push_back(255); B block[4120];
  int mask=(1<<bits)-1,cur=0;
  for(int i=0;i<n;i++){
   U t=be8(p+8*i);
   for(int j=0;j<k;j++){block[cur++]=pal[t&mask];t>>=bits;}
  }
  for(int y=0;y<16;y+=4)for(int z=0;z<16;z+=4)for(int x=0;x<16;x+=4){
   B v[64];for(int j=0;j<4;j++)for(int i=0;i<4;i++)memcpy(v+j*16+i*4,block+256*(y+j)+16*(z+i)+x,4);
   B b=v[0];
   if(!memcmp(v,v+1,63)){meter.push_back(b);whole[b]++;if(b)single++;else air++;continue;}
   mixed++;meter.push_back(255);meter.insert(meter.end(),v,v+64);
   if(auto a=(B*)memchr(v,0,64)){
    gap++;
    B s=0;bool one=true;
    for(B t:v)if(t){if(s&&s!=t){one=false;break;}s=t;}
    if(one)partialSingle++;
   }else dense++;

  }
 }
 void chunk(const B* input,int start,int end){
  size_t len=0;assert(input[4]==2);
  int code=libdeflate_zlib_decompress(dec,input+5,be4(input)-1,raw.data(),raw.size(),&len);
  assert(!code);
  const B* p=(const B*)memmem(raw.data(),len,"\1\0\1Y\x81\12\0\6biomes",14);assert(p);
  for(int i=0;i<end;i++){
   bool take=i>=start;
   assert(p+80<raw.data()+len && p[0]==1 && p[3]=='Y' && p[4]==B(i-127));
   // Frozen section format. Biomes have exactly one entry, whose length may vary.
   p+=29;int l=be2(p);p+=2+l;
   assert(p[0]==0 && p[1]==10 && p[16]==9);
   p+=27; int n=be4(p);p+=4;assert(n>=1&&n<=195);
   B pal[256]={};
   for(int j=0;j<n;j++){
    auto s=p;assert(p[0]==8);p+=9+be2(p+7);
    if(p[0]){
     assert(p[0]==10);p+=13;
     while(p[0]){p+=3+be2(p+1);p+=2+be2(p);}p++;
    }
    p++;
    if(take){auto it=mat.find(string_view((const char*)s,p-s));assert(it!=mat.end());pal[j]=it->second;}
   }
   if(take)sections++;
   if(n==1){
    if(take){meter.push_back(pal[0]);pure++;whole[pal[0]]+=64;if(pal[0])single+=64;else air+=64;}
   }else{
    assert(p[0]==12);p+=7;
    if(take)section(p,n,pal);
    p+=4+8*be4(p);
   }
   assert(!p[0]&&!p[1]);p+=2;
  }
 }
};
int main(int argc,char**argv){
 fs::path root=argv[1],lo=root/"out/Lushan4/dimensions/lushan/foothills/region",hi=root/"out/Lushan4/region";
 auto v=datafile(root/"gen/palette.bin");int m=be4(v.data());assert(m==195);size_t off=4;
 for(int i=0;i<m;i++){int n=be4(v.data()+off);off+=4;mat[string_view((char*)v.data()+off,n)]=i;off+=n;}
 set<string> names;
 for(auto d:{lo,hi})for(auto f:fs::directory_iterator(d))if(f.path().extension()==".mca")names.insert(f.path().filename().string());
 vector<string> files(names.begin(),names.end());
 Count A[2];atomic<int> done=0;auto begin=omp_get_wtime();
 #pragma omp parallel for schedule(dynamic,1) num_threads(2)
 for(size_t i=0;i<files.size();i++){
  auto& a=A[omp_get_thread_num()];
  a.meter.clear();a.meter.reserve(4<<20);
  int x,z;assert(sscanf(files[i].c_str(),"r.%d.%d.mca",&x,&z)==2);
  auto put=[&](unsigned int v){for(int k=0;k<4;k++)a.meter.push_back(v>>(k*8));};
  put(x);put(z);a.meter.resize(8+1024*4,0);
  auto l=datafile(lo/files[i]),h=datafile(hi/files[i]);
  for(int idx=0;idx<4096;idx+=4){
   int p=be4(l.data()+idx)>>8,q=be4(h.data()+idx)>>8;
   if(!p&&!q)continue;
   if(p&&q)a.both++;else if(p)a.low++;else a.high++;
   auto addr=a.meter.size();assert(addr<(1ULL<<32));
   for(int k=0;k<4;k++)a.meter[8+idx+k]=addr>>(k*8);
   a.meter.push_back((p?1:0)|(q?2:0));
   if(p)a.chunk(l.data()+4096*p,2,q?194:254);
   if(q)a.chunk(h.data()+4096*q,p?66:1,254);
  }
  a.output();
  if(++done%25==0)cerr<<done<<" / "<<files.size()<<"  "<<omp_get_wtime()-begin<<"s\n";
 }
 auto &a=A[0],&b=A[1];
 #define val(x) (a.x+b.x)
 U mixed=val(mixed),air=val(air),single=val(single),total=air+single+mixed;
 assert(total==64*val(sections)&&mixed==val(gap)+val(dense));
 assert(val(sections)==val(high)*253+val(low)*252+val(both)*380);
 assert(mixed==25095346&&total==4418793920ULL);cerr<<total<<" cells "<<mixed<<" mixed, verified"<<endl;
}
