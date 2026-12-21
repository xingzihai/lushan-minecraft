"""Walk a calibrated 4x avatar from the sidewalk to the counter and upstairs."""
import read4
from guling import LOTS,TRADES,_Frame
import math
def verify(block=read4.block):
    for x,y,z,angle,w,d,sty,lv,name in LOTS:
        if name not in TRADES:continue
        a=_Frame(x,y,z,angle)
        u=-w+8
        vertices=[(0,13),(0,-d+15),(0,-8),(u,-8),(u,-31),(0,-31),(0,-9)]
        fails=[];samples=0;prev=None
        for leg,((i,j),(I,J)) in enumerate(zip(vertices,vertices[1:])):
            n=max(abs(i-I),abs(j-J))*3
            for h in range(n+1):
                U=i+(I-i)*h/n; V=j+(J-j)*h/n
                xx=x+a.co*U-a.si*V+.5; zz=z+a.si*U+a.co*V+.5
                if leg<3:target=y+(0 if V>3 else 2)
                elif leg==3:target=y+max(2,min(21,round(-V)-7))
                else:target=y+21
                levels=[]
                for X in range(math.floor(xx-1.1999),math.floor(xx+1.1999)+1):
                    for Z in range(math.floor(zz-1.1999),math.floor(zz+1.1999)+1):
                        g=next((q for q in range(target+2,target-4,-1) if block(X,q,Z,True)!='air'),None)
                        if g==None:fails.append(('gap',X,Z,leg,h));continue
                        levels.append(g)
                if not levels:continue
                top=max(levels)
                if prev is not None and abs(top-prev)>3:fails.append(('jump',top,prev,leg,h))
                prev=top;samples+=1
                for X in range(math.floor(xx-1.1999),math.floor(xx+1.1999)+1):
                    for Z in range(math.floor(zz-1.1999),math.floor(zz+1.1999)+1):
                        for Y in range(top+1,top+10):
                            mat=block(X,Y,Z,True)
                            if mat!='air':fails.append((leg,h,X-x,Y-y,Z-z,mat))
        print(name,x,y,z,'cross sections',samples,'issues',len(fails),fails[:5])
        assert not fails
if __name__=='__main__':verify()
