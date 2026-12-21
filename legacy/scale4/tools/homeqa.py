"""Continuous swept path from the Meilu spawn to the upper loggia and side rooms.
Use raw Java save blocks, treating decorative solids as full-height obstacles.
"""
import sys,os
from pathlib import Path
import json
import numpy as np
import math

preview='--preview' in sys.argv
here=Path.cwd()
if preview:os.chdir('../forest')
import read4
if preview:
    read4.root=read4.root.resolve()
    os.chdir(here)
from town import _Frame
a=_Frame(1579,4260,-16509,1.09)
def pos(u,v):
    return (a.x+.5+a.co*u-a.si*v,a.z+.5+a.si*u+a.co*v)
def ribbon(path):
    for (x,z),(u,v) in zip(path,path[1:]):
        n=math.ceil(5*math.hypot(x-u,z-v))
        for j in range(n):
            yield x+(u-x)*j/n,z+(v-z)*j/n
    yield tuple(path[-1])
def load():
    d={}
    if preview:
        t=np.fromfile('gen/home.ops',dtype='>i4,>i4,>i4,>i4,>i4,>i4,>u2')
        mats=json.loads(Path('gen/home.json').read_text())[0]
        for x,y,z,w,v,q,b in t.tolist():
            assert x==w and z==q
            for i in range(y,v+1):d[x,i-4260,z]=mats[b]
    def mat(x,y,z):
        if (x,y,z) in d:return d[x,y,z]
        b=read4.block(x,y+4260,z,True)
        d[x,y,z]=b
        return b
    return mat
def check():
    mat=load()
    clear={'air','short_grass','fern','moss_carpet','white_carpet','red_carpet','brown_carpet'}
    count=0
    def scan(name,path,H):
        nonlocal count
        floors=set();delta=0;count0=count
        for u,v in ribbon(path):
            x,z=pos(u,v)
            # Scaled player width 2.4 blocks, centred with no clipping.
            cols=[(i,j)for i in range(math.floor(x-1.2),math.ceil(x+1.2))
                  for j in range(math.floor(z-1.2),math.ceil(z+1.2))]
            def fail(msg):
                raise AssertionError((name,msg,round(u,2),round(v,2),round(x,1),round(z,1),H))
            h=next((k for k in range(H+3,H-4,-1) if any(mat(i,k,j) not in clear for i,j in cols)),None)
            if h is None or abs(h-H)>2:fail('no ground')
            for i,j in cols:
                for k in range(h+1,h+9):
                    if mat(i,k,j) not in clear:fail((i,k,j,mat(i,k,j)))
            count+=1
            floors.add(h)
            delta=max(abs(h-H),delta);H=h
        print(name,count-count0,'steps, max step',delta,'height range',min(floors),max(floors),'end',H)
        return H
    garden=[(-17,113)]+[(round(-23*math.sin((v-52)/44))-1,v)for v in range(112,46,-1)]
    hall=[(5,46),(7,43),(7,28),(0,25),(0,10)]
    assert scan('garden',garden+hall,0)==6
    assert scan('salon',[(0,10),(-13,10),(-13,-16),(-19,-16),(-13,-16),(-13,-3),(0,-3)],6)==6
    assert scan('dining',[(0,10),(14,10),(15,4),(15,-3),(0,-3)],6)==6
    assert scan('stairs',[(0,10),(0,-17),(19,-17),(19,-22),(29,-22),(29,-0.5),(14,-0.5),(0,-3)],6)==22
    assert scan('bed',[(0,-3),(14,-3),(14,8)],22)==22
    assert scan('desk',[(0,-3),(-13,-3),(-13,10),(-26,10)],22)==22
    assert scan('balcony',[(0,-3),(0,26),(-28,26)],22)==22
    assert scan('studio',[(4,50),(23,50),(27,48.3),(47,48.3),(49,45),(52,33),(54,10),(55,2),(55,-13),(59,-21),(59,-31)],0)==6
    print('Meilu PASS',count)
if __name__=='__main__':check()
