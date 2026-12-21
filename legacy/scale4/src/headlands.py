"""Cliff gardens, wind-pruned pines and a quiet water margin. Absolute Y."""
from draw import *
import ast
from summits import _series

# Local origin of each of the six hand-shaped summits
ORIGINS=[(15115,-8394),(16617,-9614),(-7613,12899),(2356,-7310),(3782,-22115),(5563,-24226)]
P='spruce_leaves:persistent=true'
D='dark_oak_leaves:persistent=true'
A='azalea_leaves:persistent=true'
F='flowering_azalea_leaves:persistent=true'
C='cherry_leaves:persistent=true'
R=420
ROCK=['stone','andesite','tuff','smooth_basalt','mossy_cobblestone','diorite']
# x,z, height, horizontal reach at top in local x,z. On the high ridges the
# longest boughs point out of the slope rather than into the path.
PINES=[
 [(-45,34,26,-17,6),(29,16,31,14,-5),(-156,40,26,-18,-8),(-66,-20,21,-13,6),(-116,77,18,-14,5)],
 [(106,180,26,17,-8),(102,209,22,-13,8),(146,201,18,16,-5),(58,177,24,-19,7),(29,17,19,16,-4),(87,86,32,20,-9),(-13,159,23,-16,2)],
 [(-22,17,18,-15,2),(26,22,21,14,-6),(-76,20,17,-13,3),(-125,28,15,-12,3),(-95,61,20,-14,5)],
 [(55,-22,34,18,-3),(135,2,30,18,3),(-67,-63,26,-13,8),(-136,71,33,-18,1)],
 [(40,39,26,-7,-14),(-36,-31,29,-16,-10),(-11,35,24,-17,1)],
 [(-55,151,31,14,-17),(-10,151,25,9,-18),(-67,71,26,12,11),(9,79,27,2,15),(-96,91,27,15,9),(-81,143,18,9,-11)]]
# Anchors of the larger drifts, interspersed with smaller pockets along the climb
DRIFTS=[
 [(-82,27),(-58,13),(-52,32),(-24,31),(10,22),(21,12),(-158,47),(-136,44)],
 [(94,171),(100,178),(112,186),(119,195),(138,204),(160,205),(82,189),(94,201),(106,211),(119,218),(135,224),(28,132),(55,145),(76,116)],
 [(-111,40),(-63,28),(-19,22),(23,29),(32,43),(-12,39)],
 [(53,4),(80,1),(123,-17),(155,3),(179,16),(-135,69),(-70,58),(-43,-37)],
 [(41,38),(38,43),(15,43),(-29,16),(-25,-36)],
 [(-53,150),(-16,148),(-5,144),(-75,143),(8,86),(-88,95),(-61,71),(-36,46),(14,43),(-98,135)]]

class Garden:
    def __init__(self,i,site,ops,mats,fn):
        self.i=i
        self.x,self.z=x,z=ORIGINS[i]
        self.r=r=random.Random(15611+i*225)
        self.h=h=np.zeros((2*R+1,)*2,dtype='i4')
        g=ops[(abs(ops.f0-x)<R)&(abs(ops.f2-z)<R)]
        f=g[g.f4==-9999]
        a,b=f.f0-x,f.f2-z
        h[a,b]=f.f1
        surf=np.full_like(h,-1)
        surf[a,b]=f.f6
        self.rock=np.isin(surf,[mats.index(m) for m in ROCK])
        self.water=surf==mats.index('water')
        road=np.isin(surf,[mats.index(m) for m in ['polished_andesite','stone_bricks','cracked_stone_bricks','gravel']])
        # Preserve each full tread, including pebble/andesite infill and the
        # oblique path margins. Read original vertices directly without repainting.
        for node in ast.walk(fn):
            if isinstance(node,ast.Call) and getattr(node.func,'attr','')=='path':
                pts,rad=map(ast.literal_eval,node.args[:2])
                u,v=np.array(_series(pts)).T
                for j in range(-rad-1,rad+2):
                    for k in range(-rad-1,rad+2):
                        if j*j+k*k<=(rad+1)**2:road[u+j,v+k]=True
        self.road=road
        self.dist=ndi.distance_transform_edt(~np.roll(road,(R,R),axis=(0,1)))
        self.dist=np.roll(self.dist,(-R,-R),axis=(0,1))
        # Reserve built areas, low tree limbs, old rails and the arrival pad.
        used=np.zeros_like(road)
        e=g[(g.f4>=0)&~np.isin(g.f6,[mats.index(m) for m in ROCK+['fern','short_grass',A,F,'lily_pad']])]
        u,v=e.f0-x,e.f2-z
        used[u,v]=True
        for a,_,b,c,_,d,_ in e[(e.f0!=e.f3)|(e.f2!=e.f5)]:
            for j in range(a-x,c-x+1):
                for k in range(b-z,d-z+1):used[j,k]=True
        self.safe=safe=np.zeros_like(road)
        a,b=site['x']-x,site['z']-z
        for u in range(a-6,a+7):
            for v in range(b-6,b+7):safe[u,v]=True
        self.busy=ndi.maximum_filter(used,size=3,mode='wrap')|safe
        self.free=(h>0)&~(self.busy|self.water|road)
        self.floor=self.free.copy()
        self.blocks={}
        # Sight lines to the two inscriptions and the far end of the spur.
        # Allow low scrub in front, pulling taller plants to the flanks.
        self.limit=np.full_like(h,9999)
        if self.i<3:
            u,v,y=[(0,-8,5418),(156,220,5428),(-3,-4,5899)][self.i]
            for j,(c,d)in enumerate(_series([(a,b),(u,v)])):
                t=j/max(abs(u-a),abs(v-b))
                w=round(3+t*(6 if self.i==1 else 21))
                for m in range(-w,w+1):
                    q,l=(c,d+m) if self.i==1 else (c+m,d)
                    self.limit[q,l]=math.floor((site['y']+6.48)*(1-t)+y*t)-1
    def paint(self,u,y,v,m):
        if self.safe[u,v] or self.busy[u,v] or y<=self.h[u,v]:return
        if self.road[u,v] and y<=self.h[u,v]+12:return
        self.blocks[u,int(y),v]=m
        if y<self.h[u,v]+7:self.free[u,v]=False
    def pine(self,u,v,H,U,V):
        if not self.free[u,v]:
            choices=[(a*a+b*b,u+a,v+b)for a in range(-6,7)for b in range(-6,7) if self.free[u+a,v+b] and self.dist[u+a,v+b]>=4]
            if not choices:return
            _,u,v=min(choices)
        h=self.h[u,v];r=self.r
        def pt(t,a,b=0):
            return round(u+a*U-b*V),round(h+t*H),round(v+a*V+b*U)
        def timber(p,q,w=0):
            n=max(1,*[abs(a-b)for a,b in zip(p,q)])
            for j in range(n+1):
                x,y,z=[round(a+(b-a)*j/n)for a,b in zip(p,q)]
                for k,l in ([(0,0),(1,0),(0,1),(1,1)] if w else [(0,0)]):
                    self.paint(x+k,y,z+l,'spruce_wood' if r.random()<.78 else 'dark_oak_wood')
        def needles(p,radius):
            x,y,z=p
            n=math.ceil(radius*1.25)
            for a in range(-n,n+1):
                for b in range(-n,n+1):
                    t=(a*a+b*b*1.35)/radius**2
                    if t>r.uniform(.75,1.21):continue
                    hi=round((1-t)*radius*.29+r.random()*.6)
                    for j in range(-r.randint(0,1),hi+1):
                        self.paint(x+a,y+j,z+b,D if j<0 else P if r.random()<.92 else 'oak_leaves:persistent=true')
        # Crooked spine with a bare elbow. Branches dip, fork and lift at the
        # tips, forming several separated shelves instead of a conical crown.
        spine=[pt(0,0),pt(.24,.06),pt(.43,.4,-.07),pt(.56,.34,-.04),pt(.69,.58,.04),pt(.84,.88,0),pt(1,1,.09)]
        limbs=[]
        for j,side,reach,n in [(2,-.41,.12,.49),(2,.38,-.42,.48),(3,.1,.82,.55),(4,.48,.18,.72),(4,-.38,.45,.74),(5,.16,.52,.87),(5,-.27,-.31,.9)]:
            p=spine[j]
            a,b=reach+r.uniform(-.1,.1),side
            def offset(f,k,y):
                return round(p[0]+U*a*f-V*(b*f+k)),round(h+y*H),round(p[2]+V*a*f+U*(b*f+k))
            elbow=offset(.64,0,n-.12)
            limbs.append((p,elbow))
            for s in (-1,1):
                tip=offset(1,s*.13,n+r.uniform(-.03,.03))
                needles(tip,r.uniform(.135,.21)*H)
                limbs.append((elbow,tip))
        needles(spine[-1],.21*H)
        for p,q in limbs:timber(p,q)
        for j,(p,q)in enumerate(zip(spine,spine[1:])):timber(p,q,j<4)
        for j in range(5):
            a=u+round(4*math.cos(j*1.26));b=v+round(4*math.sin(j*1.26))
            if self.floor[a,b] and abs(self.h[a,b]-h)<5:timber((u,h+4,v),(a,self.h[a,b],b))
    def bank(self,u,v,w,flowers):
        if not self.free[u,v]:return
        r=self.r;h=self.h[u,v]
        wave=r.uniform(-.55,.55)
        for a in range(-w,w+1):
            for b in range(-w,w+1):
                x,z=u+a,v+b
                if not self.free[x,z]:continue
                y=self.h[x,z]
                if abs(y-h)>3:continue
                f=(a*a+2*(b+wave*a)**2)/w**2
                if f>r.uniform(.72,1.21):continue
                if self.limit[x,z]<=y:continue
                if flowers:
                    high=min(self.limit[x,z]-y,max(1,round((1-f)*w*.52+r.uniform(.2,1.5)-(y-h)*.4)))
                    for j in range(1,high+1):
                        m=r.choice([A,A,D])if j<high else r.choices([F,A,C,'pink_wool','red_wool'],[44,30,15,7,4])[0]
                        self.paint(x,y+j,z,m)
                else:
                    high=min(self.limit[x,z]-y,max(1,round((1-f)*w*.61+wave*a+r.uniform(.1,.9)-(y-h)*.65)))
                    for j in range(1,high+1):
                        m=('andesite','stone','stone','tuff','andesite','smooth_basalt','stone')[(j+y+(a-b)//4)%7]
                        self.paint(x,y+j,z,'mossy_cobblestone' if j==high and r.random()<.23 else m)
                    if r.random()<.24:self.paint(x,y+high+1,z,'moss_carpet')
    def bench(self,u,v,turn=False):
        def xy(a,b):return (u+b,v+a) if turn else (u+a,v+b)
        seats=[xy(a,b) for a in range(-5,6) for b in (-1,0,1)]
        if not all(self.free[p] for p in seats):return
        y=max(self.h[p] for p in seats)
        if any(self.h[p]<y-1 for p in seats):return
        for a in range(-5,6):
            for b in (-1,0,1):
                x,z=xy(a,b)
                if abs(a) in (3,4):
                    for l in range(self.h[x,z]+1,y+2):self.paint(x,l,z,'chiseled_stone_bricks')
                self.paint(x,y+2,z,'stripped_spruce_log:axis='+('z' if turn else 'x'))
        print('seat',self.i,u,v)
    def trailstone(self,x,z):
        # Short granite waystone, narrow vermilion blaze on both faces.
        where=[]
        for a in range(x-12,x+13):
            for b in range(z-12,z+13):
                if self.dist[a,b]<3 or self.dist[a,b]>5:continue
                ground=[self.h[a+j,b+k]for j in (-1,0,1)for k in (-1,0,1)]
                if max(ground)-min(ground)>3:continue
                if all(self.free[a+j,b+k]for j in (-1,0,1)for k in (-1,0,1)):
                    where.append(((x-a)**2+(z-b)**2,a,b,max(ground)))
        if not where:return
        _,a,b,y=min(where)
        for j in (-1,0,1):
            for k in (-1,0,1):
                u,v=a+j,b+k
                top=1 if j*k else 5 if j or k else 6
                for l in range(self.h[u,v]+1,y+top+1):
                    m='mossy_cobblestone' if l<=y else 'tuff' if l==y+1 else 'andesite'
                    if l==y+4:m='red_terracotta'
                    if l==y+5:m='polished_andesite'
                    self.paint(u,l,v,m)
    def prune(self):
        # Trim any disconnected tips where a canopy meets an existing object.
        trees={p for p,m in self.blocks.items() if m in (D,P,'oak_leaves:persistent=true','spruce_wood','dark_oak_wood')}
        live=[p for p in trees if p[1]==self.h[p[0],p[2]]+1]
        trees.difference_update(live)
        while live:
            a,b,c=live.pop()
            for x in range(a-1,a+2):
                for y in range(b-1,b+2):
                    for z in range(c-1,c+2):
                        p=(x,y,z)
                        if p in trees:
                            trees.remove(p)
                            live.append(p)
        for p in trees:del self.blocks[p]
    def shore(self):
        r=self.r
        # Small rafts of pads, with isolated white and rose blooms, confined to the shallows.
        depth=np.roll(ndi.distance_transform_edt(np.roll(self.water,(R,R),axis=(0,1))),(-R,-R),axis=(0,1))
        for u,v in [(-54,140),(-21,138),(-8,132),(-87,111),(-64,87),(3,99),(-75,128)]:
            for a in range(u-7,u+8):
                for b in range(v-5,v+6):
                    if not self.water[a,b] or depth[a,b]>12 or r.random()>.35:continue
                    self.paint(a,4687,b,r.choice(['lily_pad']*16+['white_carpet','pink_carpet']))
        for u,v in [(-51,148),(-64,140),(-13,141),(-5,136),(-92,126),(-76,85),(-46,76),(7,91)]:
            for j in range(46):
                a,b=u+r.randint(-7,7),v+r.randint(-5,5)
                if not self.free[a,b]:continue
                y=self.h[a,b]
                if y>4689:continue
                self.blocks[a,int(y),b]='moss_block'
                self.paint(a,y+1,b,r.choice(['fern','short_grass','azure_bluet','allium','lily_of_the_valley']))
    def plant(self):
        r=self.r
        for x,z in [[],[(154,206)], [(-3,44)],[(128,-16)],[],[(-64,158),(-78,148),(34,124)]][self.i]:
            self.bench(x,z,x==34)
        for p in PINES[self.i]:self.pine(*p)
        self.prune()
        for x,z in [[(-57,13),(-179,51),(-190,-117)],[(66,143),(-59,85),(-102,-129)],[(39,44),(192,58),(-95,52)],[(165,-14),(-76,92)],[(108,128)],[]][self.i]:
            self.trailstone(x,z)
        if self.i==5:self.shore()
        for x,z in DRIFTS[self.i]:
            for t in range(12):
                self.bank(x+r.randint(-8,8),z+r.randint(-5,5),r.randint(3,6),t%5!=4)
        # Broken outcrops and smaller, discontinuous pockets down each ascent.
        candidates=[(int(a)-R,int(b)-R) for a,b in zip(*np.nonzero(np.roll(self.free&(self.dist<=22),(R,R),axis=(0,1))))]
        r.shuffle(candidates)
        for a,b in candidates[:len(candidates)//89]:
            self.bank(int(a),int(b),r.randint(2,5),r.random() < (.28 if self.i==2 else .53))
        for a,b in candidates:
            if not self.free[a,b] or self.limit[a,b]<=self.h[a,b]:continue
            bias=math.sin(a*.18+b*.31)+math.sin(a*.27-b*.04)
            if r.random()>.095+.13*bias:continue
            y=int(self.h[a,b]);s=self.rock[a,b]
            if s and r.random()<.52:
                self.paint(a,y+1,b,'moss_carpet')
                continue
            if s or self.i in (0,1,2):
                m=r.choice(['dead_bush','short_grass','dandelion','fern','short_grass','fern'])
            else:m=r.choice(['short_grass','fern','fern','azure_bluet','lily_of_the_valley','short_grass'])
            if s or m=='dead_bush':self.blocks[a,y,b]='coarse_dirt' if m=='dead_bush' else 'moss_block'
            self.paint(a,y+1,b,m)
        for (a,y,b),m in self.blocks.items():
            assert not self.safe[a,b] and (not self.road[a,b] or y>self.h[a,b]+12)
            put(int(a)+self.x,y,int(b)+self.z,m)
        print(self.i,len(self.blocks))

def build():
    ops=np.fromfile('gen/summits.ops',dtype='>i4,>i4,>i4,>i4,>i4,>i4,>u2').view(np.recarray)
    mats,sites,_=json.load(open('gen/summits.json'))
    funcs={f.name:f for f in ast.parse(Path('src/summits.py').read_text()).body if isinstance(f,ast.FunctionDef)}
    for i,site in enumerate(sites):
        Garden(i,site,ops,mats,funcs[site['key']]).plant()
