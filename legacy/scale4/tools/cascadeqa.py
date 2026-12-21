"""Verify six-connected, explicitly water-only streams from generated Anvil files.
Run with PYTHONPATH=src after exporting both worlds. No old save required.
"""
from read4 import blocks, slices
from scipy import ndimage as ndi
import numpy as np

def read_volume(X,Y,Z,w,h,d,high):
    assert not any(v%16 for v in (X,Y,Z,w,h,d))
    a=np.zeros((h,d,w),np.uint8)
    for i in range(0,w,16):
        for j in range(0,d,16):
            for y,b in slices((X+i)>>4,(Z+j)>>4,high,Y,Y+h):
                a[y-Y:y-Y+16,j:j+16,i:i+16]=b
    return a

def test(a,X,Y,Z,high):
    jets=a==blocks.index('water:level=8')
    water=jets|(a==blocks.index('water'))
    labels,_=ndi.label(water)
    # x,y,z at the lip and y in the pool's surface layer.
    cases=[(20302,3336,-15943,3208),(20340,3208,-15964,3116),
           (20382,3116,-15967,2716)] if not high else [(5489,3800,-6258,3640)]
    x,y,z,base=cases[0]
    key=labels[y-Y-1,z-Z,x-X-2] if not high else labels[y-Y-1,z-Z-2,x-X]
    assert key!=0 and np.all(labels[jets]==key)
    for x,y,z,base in cases:
        idx=y-Y
        # Propagate in horizontal slices, allowing only forward moves in
        # gravity. The spine must reach every successive water elevation.
        reach=np.zeros(jets.shape[1:],bool)
        if high:reach[z-Z-1,x-X-5:x-X+6]=True
        else:reach[z-Z-5:z-Z+6,x-X-1]=True
        reach&=water[idx]
        assert reach.any()
        n=0;thin=100000
        for k in range(idx,base-Y,-1):
            mask=jets[k].copy()
            # The downstream lip shares a row with the preceding basin.
            if k==idx:
                if high:mask[:z-Z]=False
                else:mask[:,:x-X]=False
                mask|=reach
            reach=ndi.binary_propagation(reach&mask,mask=mask)
            wetted=reach&jets[k]
            assert wetted.any(),(x,y,z,'gap at',k+Y)
            thin=min(thin,int(wetted.sum()));n+=1
            reach=wetted
        contact=reach&water[base-Y]
        assert contact.any()
        depth=np.sum(water[base-Y-11:base-Y+1,contact],axis=0)
        assert int(depth.min())>=2
        print('Dakou' if high else 'Sandie',y,'to',base,'continuous',n,'rows',
              'min jet width by area',thin,'contact cells',int(contact.sum()),
              'contact depth',int(depth.min()),int(depth.max()))
    print('connected water jet blocks',int(jets.sum()))

if __name__=='__main__':
    for x,y,z,w,h,d,high in [(20256,2688,-16048,256,672,176,False),
                              (5392,3616,-6320,176,208,176,True)]:
        test(read_volume(x,y,z,w,h,d,high),x,y,z,high)
