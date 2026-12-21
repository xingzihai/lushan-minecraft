"""Second pass over the existing authored gorges, with no DEM or road writes.

Local frame: u downstream, v across stream, y absolute blocks. Reconstruct the
existing rock and path volumes from their operation tapes. No client resources.
"""
from pathlib import Path
from math import pi, sin, cos, hypot, sqrt, exp
import json
import numpy as np
from scipy import ndimage as ndi
from falls import Gorge, hsh
from draw import box

AIR,JET,WATER,WHITE,BLUE,CYAN=range(6)
ROCK=9
MATS=['air','water:level=8','water','white_stained_glass','light_blue_stained_glass',
      'cyan_stained_glass',None,None,None,None,
      'tuff','dark_prismarine','andesite','clay','gravel','diorite','mossy_cobblestone',
      'deepslate','smooth_basalt','stone','calcite']
TAPE=np.dtype([('p','>i4',6),('b','>u2')])
def tape(name,g):
    pal=json.loads(Path('gen/'+name+'.json').read_text())[0]
    a=np.memmap('gen/'+name+'.ops',mode='r',dtype=TAPE)
    x,y,z,X,Y,Z=a['p'].T
    u,v,U,V=(x-g.x0,z-g.z0,X-g.x0,Z-g.z0) if g.big else (z-g.z0,g.x0-X,Z-g.z0,g.x0-x)
    sel=(U>=g.l)&(u<=g.r)&(V>=g.s)&(v<=g.f)
    return pal,np.stack([np.maximum(u[sel],g.l)-g.l,np.maximum(v[sel],g.s)-g.s,
                         np.minimum(U[sel],g.r)-g.l,np.minimum(V[sel],g.f)-g.s,
                         y[sel],Y[sel],a['b'][sel]],axis=1)

class Cascade(Gorge):
    def __init__(self,big):
        super().__init__(big)
        self.l,self.r,self.s,self.f=(-142,193,-88,103) if big else (-106,130,-73,122)
        self.low=self.base-75
        shape=(self.f-self.s+1,self.r-self.l+1)
        self.a3=np.zeros((self.top+16-self.low,*shape),'u1')
        self.water=np.full(shape,-9999,'i2')
        pal,a=tape('falls',self)
        h=np.full(shape,self.top+16,'i2')
        for u,v,U,V,y,Y,b in a[a[:,5]==-9999].tolist():
            h[v:V+1,u:U+1]=y
            if pal[b]=='water':self.water[v:V+1,u:U+1]=y
        for i in range(self.a3.shape[0]):
            y=self.low+i
            self.a3[i,h>=y]=ROCK
            self.a3[i,(self.water>=y)&(self.water<y+12)]=WATER
        for name in ['bonegorge','falls','ravine']:
            if name!='falls':pal1,a1=tape(name,self)
            else:pal1,a1=pal,a
            keys=[MATS.index(b) if name=='falls' and b in MATS[:5] else ROCK for b in pal1]
            for u,v,U,V,y,Y,b in a1[(a1[:,5]>=self.low)&(a1[:,4]<=self.top+15)].tolist():
                self.a3[max(0,y-self.low):Y-self.low+1,v:V+1,u:U+1]=keys[b]
        self.initial=self.a3.copy()
        # Peel back old spindrift only. Existing source layers, enclosing
        # bedrock, explicit plants, the trail, rails, springs and shore stay.
        k,j,i=np.nonzero((self.a3==JET)|(self.a3==WHITE)|(self.a3==BLUE))
        self.a3[k,j,i]=np.where(k+self.low<=self.water[j,i],WATER,AIR)
        self.notes=[]

    def riverbed(self):
        # All new bed relief is submerged. Preserve the original water level,
        # leaving the central scour hole 3 m deep and grading gravel bars
        # to shallower shelves at the bank. The edge taper vanishes upstream.
        mask=self.water>0
        distances=ndi.distance_transform_edt(mask)
        pools=[(t+run,c+shift,y-drop,w,run) for (t,c,y,drop,run,w),shift in
                zip(self.drops,[-3,-2,6] if self.big else [5])]
        for j,i in zip(*mask.nonzero()):
            j=int(j);i=int(i)
            u,v=i+self.l,j+self.s
            y=int(self.water[j,i])
            smooth=min(i,j,mask.shape[0]-i-1,mask.shape[1]-j-1)
            if smooth<4:continue
            wet=distances[j,i]
            band=sin(.11*u-.073*v)+.55*cos(.17*u+.19*v)+.27*sin(.73*u-.46*v)
            fine=(hsh(u,v)%13-6)/13
            edge=1-min(1.,wet/10)
            depth=6.1+1.6*band+.68*sin(.044*u-.21*v)+fine-3.4*edge
            turbulent=0
            for a,b,Y,w,run in pools:
                if abs(y-Y)>2:continue
                radius=min(29,w*1.75+run*.3)
                d=hypot((u-a)*1.14,v-b)/radius+.034*band
                turbulent=max(turbulent,exp(-.8*d*d))
                depth+=7*exp(-.68*d*d)+.65*cos(10*d)
            depth=round(12+min(1.,(smooth-4)/16.)*(max(2,min(depth,12))-12))
            depth=min(depth,11)
            p=band+.33*sin(u*.63+v*.27)+fine*.67
            if turbulent>.58:mat=17 if p<-.48 else 11 if p<.5 else 18
            elif depth<5:mat=16 if p<-.7 else 14 if p<.44 else 12 if p<1.3 else 13
            else:mat=10 if p<-.5 else 13 if p<-.25 else 19 if p<.34 else 12 if p<1.25 else 15
            if hsh(u,v,37)%191==0:mat=20
            column=self.a3[y-self.low-11:y-self.low-depth+1,j,i]
            if not len(column) or not (column==WATER).all(): continue
            column[:-1]=19 if depth>5 else 10
            column[-1]=mat

    def layer(self,layer,spec):
        # A sheet composed of individually accelerating streams. Difference
        # in launch velocity pulls the ribbons apart. A waist precedes the
        # splash fan. At each level adjacent footprints overlap the previous
        # section, including at the high horizontal speed of the first metre.
        t,c,y,drop,run,w=spec
        btm=y-drop
        shift=([-3,-2,6][layer] if self.big else 5)
        # source offset, half-breadth, side throw, along-flow speed, twist
        sets=[
            [(-.76,.25,-.45,.84,1.1),(-.1,.52,-.32,1.05,2.3),(.62,.36,.26,.94,3.9)],
            [(-.74,.29,-.46,.94,3.2),(.05,.56,.14,1.06,2.1),(.79,.23,.59,.85,5.3)],
            [(-.89,.16,-1.03,.72,.94),(-.5,.3,-.65,1.03,4.56),(.074,.34,-.17,1.085,3.32),(.62,.33,.31,.97,.69),(.93,.13,1.02,.82,3.22)],
            [(-.86,.17,-.84,.81,2.1),(-.44,.39,-.18,1.,.72),(.39,.335,.49,1.08,3.57),(.84,.185,.72,.9,3.2)]
        ][layer if self.big else 3]
        fronts=[]
        for part,(frac,radius,throw,speed,phase) in enumerate(sets):
            prev={}
            for i in range(drop):
                a=i/drop;root=sqrt(a);q=sin(pi*a)
                jet_speed=speed-.11*a*a
                reach=t+run*root*jet_speed
                offset=shift*root+w*(frac+throw*(.55*root+.45*q))
                sway=(sin(.052*i+phase)+.6*sin(.116*i-phase))*.65
                center=c+offset+root*sway
                r=max(1.,w*radius*(1-.21*q+.10*root+.72*a**5)+.32*sin(phase+.24*i))
                lo0=round(center-r);hi0=round(center+r)
                last=prev;prev={}
                for v in range(lo0,hi0+1):
                    if not i and self.water[v-self.s,t-1-self.l]!=y:continue
                    j=v-self.s;g=(v-center)/r
                    rough=(1.05*sin(v*.61-.027*i)+.52*cos(1.37*v+.092*i)+.54*sin(.24*v+.058*i+phase))
                    x=round(reach+min(1,root*4)*(rough-1.42*g*g))
                    dx=max(t,x)
                    thick=max(1,round((3.3+4.5*radius)*(1-.42*g*g)*(1-.24*q)+.5*cos(.164*i+g)))
                    low=max(t,dx-thick+1)
                    if i==0:dx=low=t
                    if v in last:
                        l,h=last[v]
                        low=min(low,h);dx=max(dx,l)
                    prev[v]=(low,dx)
                    sl=self.a3[y-i-self.low,j,low-self.l:dx-self.l+1]
                    sl[sl==AIR]=JET
                    if self.a3[y-i-self.low,j,dx-self.l]!=JET:continue
                    front=dx
                    # Feathered spindrift is advected with each stream, not
                    # a screen-space noise texture. Limit bright areas to
                    # thin streaks except for the final white-water splash.
                    trail=.66*sin(6.2*g+phase+.017*i)+.32*sin(v*1.5+.088*i)+.31*sin(.13*i+g*2.5)
                    lace=abs(g)>.79 or trail>.39 or a>.964
                    if lace:
                        mat=WHITE if trail>.73 or a>.978 or abs(g)>.94 else BLUE
                        fronts.append((y-i-self.low,j,front-self.l,mat))
        for k,j,l,mat in fronts:
            if self.a3[k,j,l+1]!=AIR:continue
            if hsh(j,k,l)%13<(6 if k<btm-self.low+19 else 2):continue
            self.a3[k,j,l+1]=mat
            if mat==WHITE and hsh(k,l,j)%13==0:self.a3[k,j,l+2]=BLUE if self.a3[k,j,l+2]==AIR else self.a3[k,j,l+2]
        self.splash(btm,t+run,c+shift,layer)

    def splash(self,y,u0,v0,layer):
        k=y-self.low
        # Join the water spine all the way into the bowl. The centreline
        # stays real water, as do the diverging channels between foam rings.
        core=(self.a3[k+1]==JET)&(self.water==y)
        dist=ndi.distance_transform_edt(~core)
        size=14 if self.big and layer<2 else 37 if self.big else 32
        for j,i in zip(*np.where((self.water==y)&(dist<size+5))):
            i=int(i);j=int(j);u=i+self.l;v=j+self.s
            if self.a3[k,j,i]!=WATER or self.a3[k+1,j,i]!=AIR:continue
            a=u-u0;b=v-v0
            flow=.5*sin(.53*a+.72*b)+.33*sin(.81*a-.28*b)+.23*sin(.15*a-.39*b)
            d=max(0.,dist[j,i]+flow*1.4)
            rim=(hypot(.91*a,b*.82)+.7*sin(a*.41)+1.27*cos(.34*b)+flow*.76)/size
            r=hsh(u,v,y)/65536
            bank=sin(.41*a+.19*b)*cos(.2*b-.16*a)
            # White knuckles follow the individual impact zones. Quieter,
            # incomplete concentric arcs thin into blue glass on the surface.
            crest=(.65+.35*cos(.38*b+.53*a+.17*y))*max(0.,sin(.91*b-.35*a+bank))
            cap=round(max(0,(3.5+2*bank+flow+crest*6.2-2.8*r)*exp(-.062*d*d)))
            if cap>=1:
                for height in range(1,cap+1):
                    if self.a3[k+height,j,i]!=AIR:break
                    self.a3[k+height,j,i]=WHITE if height==cap or height>1 and bank>.35 else BLUE
            elif d<9 and r<.55*exp(-d*.116):
                self.a3[k+1,j,i]=WHITE if r<.15 or d<6 else BLUE
            elif (abs(rim-.79)<.029 or abs(rim-1.11)<.018) and r<.56+bank*.46 or r<.23*exp(-d*.095):
                # Farther from impact the foam is flush with the surface.
                # Keep the first submerged water layer open underneath.
                if self.a3[k-1,j,i]==WATER:self.a3[k,j,i]=WHITE if r<.23 else BLUE
        self.notes.append((u0,v0,y,int(core.sum())))

    def clean(self):
        # The six-neighbour source-connected component is authoritative.
        # Discard rogue drops or foam detached by jagged cliff silhouettes.
        channels=(self.a3==WATER)|(self.a3==JET)
        labels,n=ndi.label(channels)
        t,c,y,_,_,_=self.drops[0]
        key=labels[y-self.low-1,c-self.s,t-self.l-2]
        assert key
        rogue=(labels!=key)&(self.a3==JET)
        self.a3[rogue]=AIR
        for u,v,Y,count in self.notes:
            assert labels[Y-self.low-1,v-self.s,u-self.l]==key and count>0,(u,v,Y,count)
        foam=(self.a3>=WHITE)&(self.a3<=CYAN)
        allwater,_=ndi.label((labels==key)|foam)
        self.a3[foam&(allwater!=allwater[y-self.low-1,c-self.s,t-self.l-2])]=AIR
        assert np.all(self.a3[self.initial==ROCK]==ROCK)
        print(self.key,'impact cells',self.notes,'jet',int((self.a3==JET).sum()),'foam',int(foam.sum()),
              'bed',int((self.a3>=10).sum()),'detached jet removed',int(rogue.sum()),flush=True)

    def emit(self):
        # Emit deltas as vertical runs; no grade operation may enter this pass.
        v=self.a3.transpose(1,2,0)
        a,b,k=np.where(v!=self.initial.transpose(1,2,0))
        ids=v[a,b,k]
        ends=np.flatnonzero(np.r_[(ids[1:]!=ids[:-1])|(np.diff(k)!=1)|(np.diff(a)!=0)|(np.diff(b)!=0),True])
        for s,e in zip(np.r_[0,ends[:-1]+1],ends):
            x,z=self.world(int(b[e])+self.l,int(a[e])+self.s)
            box(x,int(k[s])+self.low,z,x,int(k[e])+self.low,z,MATS[ids[e]])

    def build(self):
        self.riverbed()
        for idx,spec in enumerate(self.drops):self.layer(idx,spec)
        self.clean()
        self.emit()

def build():
    for big in [True,False]:Cascade(big).build()
