from draw import *
from math import sin,cos,atan2,pi,hypot,sqrt
import draw
from scipy.interpolate import PchipInterpolator
rng=random.Random(1949)
pick=rng.choice
road=next(p for t,p in ways if t.get('name')=='大林路' and len(p)>9)
bank=next(p for t,p in ways if (-3182,-16802)in p)
pts=[(224,-18722),(206,-18708)]+road[2:]+bank[-2:bank.index((-3530,-16713))-1:-1]
Q=np.array(pts,float)
for _ in range(4):
 prev=Q[:-1];nxt=Q[1:]
 w=np.minimum(.245,27/np.hypot(*(nxt-prev).T))[:,None]
 Q=np.vstack([Q[0],np.stack([prev+(nxt-prev)*w,nxt+(prev-nxt)*w],axis=1).reshape(-1,2),Q[-1]])
dist=np.r_[0,np.cumsum(np.hypot(*np.diff(Q,axis=0).T))]
L=round(dist[-1])
S=np.arange(L+1); X,Z=np.stack([np.interp(S,dist,a)for a in Q.T])
A=ndi.gaussian_filter1d(np.unwrap(np.arctan2(np.gradient(Z),np.gradient(X))),5)
UN,VN=-np.sin(A),np.cos(A)
v=ndi.map_coordinates(dem,[(29.68-29.53+Z/443400)*3600,(.175+X/387840)*3600],order=3)*4
Y=ndi.gaussian_filter1d(v.astype(float),42)
if __name__=='__main__':
 print(pts)
 for i in [*range(0,L,100),L]: print(i,round(X[i]),round(Z[i]),round(Y[i]),round((A[i]*180/pi-90)%360))
import lakes as lk
from PIL import ImageFont
leaf=':persistent=true'
ash='polished_andesite'; slab='smooth_stone';slate='deepslate_tiles';oak='dark_oak_wood';bark='oak_wood';copper='dark_prismarine';lamp='ochre_froglight';br='stone_bricks';az='azalea_leaves'+leaf;dark='dark_oak_leaves'+leaf
orb=lk._orb;branch=lk._branch
# The profile smooths GLO-30 along the lane and sits level on the lake parapet.
kn=[0,15,80,150,290,366,450,585,700,845,998,1190,1280,1420,1510,1630,1760,1840,2040,2160,2210,2250,2320,2370,2420,2470,2590,2720,2790,2880,3040,3130,3220,3300,3430,3580,3670,3780,3880,4020,4210,4400,4500,4576]
sy=[4373,4373,4359,4351,4355,4354,4338,4307,4290,4281,4274,4250,4240,4230,4215,4194,4183,4183,4158,4146,4142,4142,4144,4149,4144,4142,4120,4105,4105,4107,4102,4099,4095,4088,4079,4080,4085,4081,4074,4073,4074,4074,4077,4078]
H=np.rint(PchipInterpolator(kn,sy)(S)).astype(int)
# Each of the four vistas has a flat landing.
stops=[(90,'花荫巷','沿青绿石纹下坡，花墙和老路灯之间是大林路的起点。'),(1690,'杉影坡','穿过杉树与苔墙夹着的弯道，顺着石阶听水声。'),(2285,'听泉桥','过拱桥，朝右看水榭。深色石纹指向湖边。'),(3950,'临湖栈道','右手是如琴湖。沿岸走到曲桥，再往前可到花径。')]
for i,*_ in stops:H[i-6:i+7]=H[i]
def point(s,v=0):
 i=max(0,min(round(s),L));return round(X[i]+UN[i]*v),int(H[i]),round(Z[i]+VN[i]*v)
def p(s,v,h,b):
 x,y,z=point(s,v);put(x,y+h,z,b)
def col(x,y,z,r,h,b):box(x-r,y,z-r,x+r,y+h,z+r,b)
def root(s,v):
 x,y,z=point(s,v);return x,ground.get((x,z),y),z
def plane(x,y,z,s,d,seed):
 r=random.Random(seed);t=r.randint(30,43);tx=round(x-d*UN[s]*6);tz=round(z-d*VN[s]*6)
 stem=pick(['oak_wood','oak_wood','dark_oak_wood','spruce_wood'])
 branch(x,y,z,(x+tx)/2,y+13,(z+tz)/2,2,stem)
 for u in range(5):
  a=u*1.256+r.random()*.4
  branch(x,y+5,z,x+cos(a)*4,y,z+sin(a)*4,1,stem)
 crowns=[]
 for j in range(6):
  a=j*1.047+seed/7;dr=r.randint(8,16)
  a1=round(tx+dr*cos(a)*.66);c1=round(tz+dr*sin(a)*.66)
  b1=y+17+r.randint(0,7)
  branch((x+tx)/2,y+11,(z+tz)/2,a1,b1,c1,1,stem)
  for u in (-1,1):
   xx=round(tx+dr*cos(a+u*.39));zz=round(tz+dr*sin(a+u*.39));yy=y+t-r.randint(4,12)
   branch(a1,b1,c1,xx,yy,zz,0,stem)
   crowns.append((xx,yy,zz,r.randint(6,10)))
 crowns.extend([(tx,y+t-3,tz,10),(tx+4,y+t,tz-1,7)])
 shade=pick(['oak_leaves','oak_leaves','birch_leaves','azalea_leaves'])+leaf
 for u,v,w,k in crowns:
  orb(u,v,w,k,4,k,shade,1);orb(u+2,v+3,w,k-2,3,k-2,shade if r.random()<.75 else az,1)
  for m in range(2):
   a=r.random()*6.28
   orb(round(u+cos(a)*k*.84),v-1,round(w+sin(a)*k*.84),3,2,3,shade,1)
def lantern(x,y,z,high):
 col(x,y,z,1,2,br); col(x,y+3,z,1,0,ash)
 if high:
  col(x,y+4,z,0,11,oak);col(x,y+12,z,1,0,copper);y+=10
 else:col(x,y+4,z,0,1,ash)
 col(x,y+5,z,1,0,copper)
 col(x,y+6,z,1,2,lamp)
 for i in [-1,1]:
  for j in [-1,1]:
   col(x+i,y+6,z+j,0,2,oak)
 col(x,y+9,z,2,0,'deepslate_tile_slab:type=top');col(x,y+10,z,1,0,slate);put(x,y+11,z,'polished_blackstone_wall')
def azalea(x,y,z,r,palette):
 orb(x,y+1,z,r,2,r,az,1)
 orb(x,y+2,z,r-1,2,r-1,pick([az,'flowering_azalea_leaves'+leaf]),1)
 for k in range(r*2):
  a=rng.random()*6.28;rr=rng.uniform(.1,.86)*r
  u=x+round(cos(a)*rr);w=z+round(sin(a)*rr);m=y+round(4-rr/r*2)
  b=pick(palette);put(u,m,w,b);put(u,m+1,w,b)
  if rng.random()<.68:
   put(u+1,m+1,w,b);put(u,m+1,w+1,pick(palette))
# Shared with verandas.py so plant roots are attached to the same
# retaining slopes that the garden walls and belvederes will stand on.
courts=[
   (139,1,46,24,2,'山房',2),(211,-1,55,28,0,'山茶',2),(330,-1,48,27,5,'',1),
   (614,-1,51,28,7,'茶社',2),(736,1,52,24,4,'',1),(958,-1,49,27,3,'书屋',2),
   (1140,1,54,29,5,'',2),(1436,-1,58,26,2,'',1)]
niches=[2730,2830,3015,3320,3575]
def _aprons(xx,zz,k):
 # Clip the distance in each building's rotated frame, then taper outwards.
 # Keeping the footprint square avoids rounding off the corners of the deck.
 target=np.zeros(len(k),'f')
 strength=target.copy()
 def pad(s,off,width,start,end,raise_by,r):
  sel=np.flatnonzero(abs(k-s)<width+r+42)
  x,y,z=point(s,off)
  co,si=cos(A[s]),sin(A[s])
  u=(xx[sel]-x)*co+(zz[sel]-z)*si
  v=((zz[sel]-z)*co-(xx[sel]-x)*si)*(-1 if off>0 else 1)
  dist=np.hypot(np.maximum(0,abs(u)-width),np.maximum(0,np.maximum(start-v,v-end)))
  influence=1-_ease(np.clip((dist-.8)/r,0,1))
  choose=influence>strength[sel]
  ids=sel[choose]
  target[ids]=y+raise_by
  strength[ids]=influence[choose]
 for s,d,off,w,*_ in courts:pad(s,d*off,w+6,-1,21,3 if d<0 else 0,11)
 for s in niches:pad(s,17,12,-7,5,0,12)
 return {(xx[i],zz[i]):(target[i],strength[i]) for i in np.flatnonzero(strength>0)}

def _ease(q):
 return q*q*(3-2*q)
def _shore_grade(xx,zz):
 # Sample the same shoreline and road interpolator used to export the
 # world. The DEM alone can sit 30-40 blocks above the gravel shore.
 import subprocess,tempfile
 sampler="""
import lu.Terrain;
import java.io.*;
class Lane {
 public static void main(String[] args)throws Exception{
  Terrain.Column c=new Terrain.Column();
  var in=new DataInputStream(new BufferedInputStream(System.in,262144));
  try(var out=new DataOutputStream(new BufferedOutputStream(System.out,262144))){
   for(int n=Integer.parseInt(args[0]);n>0;n--){
    c.sample(in.readInt(),in.readInt(),true);
    out.writeShort(c.y);
   }
  }
 }
}
"""
 with tempfile.TemporaryDirectory() as td:
  f=Path(td)/'Lane.java'
  f.write_text(sampler)
  refs=subprocess.check_output(['java','-XX:ActiveProcessorCount=1','-Xmx540m','-cp','build:build/mod',str(f),str(len(xx))],input=np.c_[xx,zz].astype('>i4').tobytes())
 result=np.frombuffer(refs,dtype='>i2').astype('f')
 # Match the new cut-and-fill surface where the route leaves Kuling.
 a,b=-1120,-18850
 town=np.zeros((950,1520),'i')
 for name in ('town','suburbs','street'):
  rows=np.memmap('gen/'+name+'.ops',mode='r',dtype=[('p','>i4',(6,)),('b','>u2')])['p']
  x,y,z,u,v,t=rows.T
  for x,y,z,u,v,t in rows[(v==-9999)&(u>=a)&(x<a+1520)&(t>=b)&(z<b+950)].tolist():
   town[max(z-b,0):t+1-b,max(x-a,0):u+1-a]=y
 sel=(xx>=a)&(xx<a+1520)&(zz>=b)&(zz<b+950)
 h=town[zz[sel]-b,xx[sel]-a]
 result[sel]=np.where(h>0,h,result[sel])
 return result

def _pond(xx,zz,k,v):
 # Distance from the irregular pool rim, even on the inside of the bend.
 # The former grading ended at a straight cutoff through the toe of the hill.
 x0,z0=-1900,-17700
 dry=np.ones((600,570),bool)
 wet=(np.abs(k-(2370+10*np.sin(v*.055))) < 21+14*(1+np.cos(v/10))*.52+np.abs(v)*.31)&(np.abs(v)<81+5*np.sin(k*.12))
 dry[zz[wet]-z0,xx[wet]-x0]=False
 shore=ndi.distance_transform_edt(dry)
 z,x=np.nonzero((shore>0)&(shore<35))
 d=shore[z,x];x=x+x0;z=z+z0
 natural=ndi.map_coordinates(dem,[(.15+z/443400)*3600,(.175+x/387840)*3600],order=3)*4
 h=np.rint(4129+(natural-4129)*_ease(d/35)).astype(int)
 # Feather onto the hillside outside the old 87-block envelope, and
 # retain the rooted shoreline under the feeder cascade and the pavilion.
 shade=random.Random(1021)
 rim={}
 for i,j,y,u,t in zip(x.tolist(),z.tolist(),h.tolist(),natural.tolist(),d.tolist()):
  rim[i,j]=y
  if y==round(u):continue
  b=shade.choice(['grass_block']*7+['moss_block','podzol','rooted_dirt'])
  if t<5:b=shade.choice(['mossy_cobblestone','andesite','gravel','tuff'])
  floor(i,j,y,b)
 return rim

def build():
 rng.seed(1949);lk._R.seed(428)
 global ground
 ground={}
 # Rasterize by distance then project the measurement along the tangent.
 xmin,zmin=-3650,-18850
 xx,zz=np.rint(X).astype(int)-xmin,np.rint(Z).astype(int)-zmin
 q=np.full((2240,4000),-1,'i');q[zz,xx]=S
 dis,ix=ndi.distance_transform_edt(q<0,return_indices=True)
 j,i=np.nonzero(dis<88)
 s=q[ix[0,j,i],ix[1,j,i]]
 xx=i+xmin;zz=j+zmin
 dv=(xx-X[s])*UN[s]+(zz-Z[s])*VN[s]
 ds=(xx-X[s])*VN[s]-(zz-Z[s])*UN[s]
 s=np.clip(s+np.rint(ds).astype('i'),0,L)
 mask=(np.abs(ds)<1.4)|(np.abs(ds)<12)&(s>6)&(s<L-6)
 mask&=(np.abs(dv)<np.where(s<40,10+np.maximum(0,s-10)*.92, np.where(s>L-25,7+(L-s)*.4,43)))|((s>2120)&(s<2590))
 # Fill the tapered ends of the lane outside the hand-planted footprint.
 # Use the distance to the last valid point for the semicircular endcaps.
 ends=((s<50)|(s>L-42))&(dis[j,i]<38)
 ex,ez,ek,ed=xx[ends],zz[ends],s[ends],dis[j[ends],i[ends]]
 xx=xx[mask];zz=zz[mask];s=s[mask];dv=dv[mask]
 del q,ix,dis,i,j
 sarr=s
 raw=ndi.map_coordinates(dem,[(.15+zz/443400)*3600,(.175+xx/387840)*3600],order=3)*4
 abut,foot=np.split(_shore_grade(np.r_[xx,ex],np.r_[zz,ez]),[len(xx)])
 pond=_pond(xx,zz,s,dv)
 apron=_aprons(xx,zz,s)
 width=np.minimum(12,8+ek*.18)
 width=np.where(ek>L-42,np.minimum(9,6+(L-ek)*.15),width)
 weight=_ease(np.clip((ed-width)/20,0,1))
 end_h=np.rint(H[ek]+(foot-H[ek])*weight).astype(int)
 ends={}
 for i,j,n,y,v0 in zip(ex.tolist(),ez.tolist(),ek.tolist(),end_h.tolist(),foot.tolist()):
  if 22<=n<=L-27:continue
  ends[i,j]=y
  if round(v0)!=y and v0>4068:floor(i,j,y,'grass_block' if v0>4072 else 'gravel')
 # Respect villas already standing along the old lane.
 occ=Image.new('1',(4100,2450));d=ImageDraw.Draw(occ)
 plots=np.memmap('gen/suburbs.ops',mode='r',dtype=[('p','>i4',(6,)),('b','>u2')])['p']
 for x,y,z,u,v,w in plots[plots[:,4]==-9998]:
  d.rectangle((x+10-xmin,z+10-zmin,u-10-xmin,w-10-zmin),fill=1)
 blocked=np.array(occ)
 busy=lambda x,z:blocked[z-zmin,x-xmin]
 def stones():
  return pick(['andesite','stone','tuff','mossy_cobblestone','cobblestone','stone_bricks','tuff'])
 for x,z,k,v,alt,base in zip(xx.tolist(),zz.tolist(),s.tolist(),dv.tolist(),raw.tolist(),abut.tolist()):
  h=int(H[k]);a=abs(v);w=12 if k<2030 else 10 if k<3480 else 9
  if k<30:w=min(w,8+k*.18)
  if k>L-30:w=min(w,6+(L-k)*.15)
  a0=a-w;side=1 if v>0 else -1
  if a0>0 and busy(x,z):continue
  bridge=2321<=k<=2418
  board=(3845<k<4350)
  water=abs(k-(2370+10*sin(v*.055))) < 21+14*(1+cos(v/10))*.52 + (abs(v)>.5 and abs(v)*.31)
  water=water and abs(v)<81+5*sin(k*.12)
  if a0<=0:
   if a0> -1.6:b=ash if not board else oak
   elif a0> -2.7:b='polished_tuff'
   elif k<1300:b=('stone_bricks' if k%10==0 or round(v+(k//10%2)*2)%5==0 else pick([slab]*12+[ash,'polished_diorite']))
   elif board:b='spruce_planks' if k%6!=1 else 'stripped_spruce_wood'
   else:b=pick([ash]*4+['andesite',slab,'stone_bricks']) if k%6 else 'polished_tuff'
   if (abs(v)<1.5 and k%45 in (0,1,2))or abs(v)+abs(k%45-6)<2.7:b=copper
   if bridge:
    lift=round(11*sqrt(max(0,1-((k-2370)/42)**2)))
    floor(x,z,4128 if water else 4130,'water' if water else 'cobblestone')
    box(x,h-14+lift,z,x,h-1,z,'stone_bricks' if a0< -1.5 else stones())
    put(x,h,z,b)
   else:floor(x,z,h,b)
   # Walkable crown and double-height kerb.
   if -1.75<a0<0 and 24<k<L-18:
    if bridge or (board and v>0) or (v>0 and 2690<k<3300):
     material='dark_oak_wood' if not bridge else 'polished_andesite'
     box(x,h+1,z,x,h+1,z,material)
     if k%12<3:box(x,h+2,z,x,h+5,z,material)
     put(x,h+4,z,'spruce_wood'if not bridge else 'polished_diorite')
     if k%12<3:put(x,h+6,z,'stone_bricks'if bridge else copper)
    elif a0> -1.15 and not 55<k%143<78:put(x,h+1,z,ash)
   continue
  if water:
   floor(x,z,4128,'water')
   if abs(v)>18 and rng.random()<.014:put(x,4129,z,pick(['lily_pad','lily_pad','white_carpet']))
   continue
  if 2250<=k<=2490 and abs(v)<87:
   if (x,z) in pond:
    alt2=pond[x,z]
    if v>18 and abs(k-2320)<36 and v<74:
     mix=_ease(min(1.,(36-abs(k-2320))/12,(74-v)/12,(v-18)/9))
     alt2+=mix*(4135-alt2)
   else:alt2=base
   if not bridge:
    mix=_ease(min(1.,a0/15))
    alt2=h+(alt2-h)*mix
   y=round(alt2)
  elif a0>28 or k<=10 or k>=L-6:continue
  elif v>0 and k>3720:
   y=round(h+(max(4069,base)-h)*min(1.,a0/10))
   if a0>10:continue
  else:
   g=_ease(min(1.,max(0,(a0-5)/22)))
   u=h+max(-6,min(8,(alt-h)*.6))*(min(1,a0/11))
   y=round(u*(1-g)+base*g)
   if k>2530:
    # Ramp the entire shore-facing verge to the lake contour.
    # Match its toe before the planted margin ends, including inside bends.
    blend=_ease(min(1.,(k-2530)/80))
    width=10 if v>0 and k>=3720 else 26
    if v>0 and 3650<k<3720:width-=16*_ease((k-3650)/70)
    f=min(1.,max(0.,(a0-2)/(width-2)))
    if v>0 and k>2800:
     y=round(h+(max(4070,base)-h)*(.58*f+.42*_ease(f)))
    else:y=round(y+blend*(h+(base-h)*_ease(f)-y))
   if a0<4:y=h
  if (x,z) in ends:y=ends[x,z]
  if (x,z) in apron:
   top,mix=apron[x,z]
   mix*=min(1.,max(0.,(a0-3)/5))
   y=round(y+(top-y)*mix)
   if (k>2500 or k<100) and a0>18:
    # Keep the toe at the natural shoreline even on a narrow inside bend.
    y=round(y+(base-y)*_ease(min(1.,(a0-18)/10)))
  wall=(k<2150 and side==-1 and 140<k and k%257>34) or (k>2650 and side==-1 and k<3450 and k%197<144)
  b='grass_block'
  if a0<3 and not wall:b=pick(['gravel','andesite','moss_block','mossy_cobblestone','rooted_dirt'])
  if a0>4 and rng.random()<.27:b=pick(['moss_block','grass_block','podzol','rooted_dirt'])
  if wall and 3<a0<6.2:
   y=h
   ht=(5 if k<1300 else 7) + int(sin(k/30)*1.5)
   box(x,y+1,z,x,y+ht,z,stones())
   put(x,y+ht+1,z,ash if k<1300 else pick(['moss_block','polished_tuff','mossy_cobblestone']))
   if k%45<4 and k<1300:box(x,y+ht+1,z,x,y+ht+3,z,'stone_bricks')
   if k>=1300 and rng.random()<.45:
    n=rng.randint(1,4);box(x,y+ht+2,z,x,y+ht+2-n,z,pick([az,dark]))
  if k>3820 and v>0 and a0>6:b=stones()
  if a0<2 and not 2250<k<2490:y=h
  floor(x,z,y,b);ground[(x,z)]=y
  if b in ['moss_block','grass_block','podzol','rooted_dirt'] and rng.random()<.17:put(x,y+1,z,pick(['short_grass','short_grass','fern','fern','azure_bluet','lily_of_the_valley']))
 # Planted avenues open up towards the water. The taller trunks lean over the lane.
 for d in (-1,1):
  i=60 if d>0 else 83
  while i<L-26:
   s=i;i+=rng.randint(28,43) if i<2180 else rng.randint(37,57)
   if 2220<s<2505 or d>0 and (2960<s<3050 or s>3720):continue
   v=d*rng.randint(21,29)
   x,y,z=root(s,v)
   if busy(x,z) or (x,z)not in ground:continue
   if s<1290:plane(x,y,z,s,d,s+73*d)
   elif s<2220 or s>3490:
    lk._blossom(x,y,z,rng.randint(34,47),'pine' if s<2220 else ('cherry' if s%5<2 else 'oak'),(round(-d*9*UN[s]),round(-d*9*VN[s])))
    if s<2220:
     h=rng.randint(40,63);a,b,c=root(s+6,v+6*d)
     if (a,c) in ground:
      col(a,b,c,1,h-2,'spruce_wood')
      for j in range(2,h*2//3,4):
       rr=min(10,1+j//3);orb(a,b+h-j,c,rr,2,rr,'spruce_leaves'+leaf,1)
   elif s>3150:lk._blossom(x,y,z,32,'oak')
   elif rng.random()<.29:plane(x,y,z,s,d,s//2)
 for s in range(2590,3190,9):
  if s%127<36:continue
  for k in range(rng.randint(2,6)):
   x,y,z=root(s+rng.randrange(-5,6),-rng.randint(19,34))
   if (x,z)not in ground:continue
   h=rng.randint(24,49);lean=rng.randint(-7,8)
   for i in range(h):
    a=x+round(lean*(i/h)**2);b=y+i
    put(a,b,z,'moss_block' if i%6==0 else 'bamboo_block')
    if i>h*.61 and i%4==1:
     u=rng.choice([-1,1]);branch(a,b,z,a+u*4,b+3,z,0,az);orb(a+u*4,b+3,z,rng.randint(2,4),1,rng.randint(1,3),az,1)
 # Drifts of hydrangea are irregular and change colour between bends.
 palettes=[['light_blue_wool','light_blue_wool','white_wool','purple_wool'],['pink_wool','pink_wool','magenta_wool','white_wool'],['white_wool','light_blue_wool'],['red_concrete','pink_wool','pink_wool']]
 for d in [-1,1]:
  s=62
  while s<L-55:
   l=rng.randint(15,54);pal=pick(palettes)
   for i in range(s,s+l,rng.randint(4,8)):
    if (d>0 and (i>3700 or 2950<i<3050))or 2220<i<2500:continue
    x,y,z=root(i,d*(rng.randint(16,20) if d>0 or i>3420 else rng.randint(18,24)))
    if (x,z)not in ground:continue
    if (i//250)%3==1 or 1450<i<2120:lk._stone(x,y,z,rng.randint(4,9))
    elif i<1350 or d>0 or i>3300:azalea(x,y,z,rng.randint(3,5),pal)
    else:lk._bush(x,y,z,3,True)
   s+=l+rng.randint(12,52)
 for s in range(72,L-40,74):
  d=1 if s//74%2==0 else -1
  if 2220<s<2500 or 2930<s<3080:continue
  if s>3700:d=-1
  w=12 if s<2030 else 10 if s<3480 else 9
  x,y,z=root(s,d*(w+2))
  if (x,z)in ground:lantern(x,y,z,s<1200)
 # Special bridge, feeder cascade and lakeside timber pavilion.
 for s in [2324,2415]:
  for d in [-1,1]:
   x,y,z=point(s,d*9);col(x,y,z,1,4,ash);lantern(x,y+2,z,False)
 x,h,z=point(2314,41)
 clear(x-32,z-32,x+32,z+32)
 lk._pavilion(x,4138,z,pi/3,base=4126)
 for i in range(9,31):
  for j in range(-6,7):
   a,b,c=point(2314+j,i);box(a,4126,c,a,4144-min(6,(i-8)//3),c,br)
   put(a,4145-min(7,(i-8)//3),c,ash)
 for side in (-1,1):
  for i in range(100):
   s=round(2370+side*rng.randint(40,76));v=rng.choice([-1,1])*rng.randint(21,75)
   if v>0 and side<0:continue
   a,b,c=root(s,v)
   if (a,c)not in ground:continue
   if i%16==0:lk._blossom(a,b,c,rng.randint(24,35),'cherry' if side>0 else 'willow')
   elif i%4==0:azalea(a,b,c,3,pick(palettes))
   else:lk._stone(a,b,c,rng.randint(3,8))
 for i in range(53):
  a,b,c=point(2368+rng.randint(-30,29),-rng.randint(64,86))
  lk._stone(a,4127,c,rng.randint(10,24))
 for i in range(-8,9):
  for v in range(-80,-47):
   a,b,c=point(2370+i,v);t=4130+int(max(0,(-v-51)/2.1))+int(3*cos(i/4))
   box(a,4128,c,a,t-1,c,'andesite');put(a,t,c,'light_blue_stained_glass' if i%4 else 'white_stained_glass')
   if rng.random()<.2:put(a,t+1,c,'white_stained_glass')
 # A path-width clearance pass includes enough headroom for the fourfold player.
 for x,z,k,v in zip(xx.tolist(),zz.tolist(),sarr.tolist(),dv.tolist()):
  if abs(v)<=6.25:
   h=int(H[k]);box(x,h+1,z,x,h+12,z,'air')
   put(x,h,z,copper if (abs(v)<1.5 and k%45 in (0,1,2))or abs(v)+abs(k%45-6)<2.7 else ('spruce_planks'if k%6 else 'stripped_spruce_wood')if 3845<k<4350 else (ash if k%7==0 else pick([slab]*9+[ash,'polished_diorite']))if k<1300 else pick([ash]*5+['andesite','stone_bricks',slab]) if k%7 else 'polished_tuff')
 spots=[]
 for i,n,desc in stops:
  x,y,z=point(i)
  box(x-3,y,z-3,x+3,y,z+3,ash);box(x-3,y+1,z-3,x+3,y+13,z+3,'air')
  yaw=round(atan2(Z[i+40]-Z[i],X[i+40]-X[i])*180/pi-90)
  spots.append(dict(key='lane'+str(len(spots)+1),name=n,x=x,abs=y+1,z=z,yaw=80 if i==2285 else (yaw+180)%360-180,pitch=-4 if i==2285 else -5 if i<2000 else -2,desc=desc,high=True))
 Path('gen/lane.json').write_text(json.dumps(spots,ensure_ascii=False,indent=2))
 np.save('gen/walk.npy',np.c_[X,H,Z])
 print('walk',L,len(ground))
