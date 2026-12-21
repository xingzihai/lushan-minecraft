import math, numpy as np, json, random
from pathlib import Path
from PIL import Image,ImageDraw
from scipy import ndimage as ndi
Image.MAX_IMAGE_PIXELS=None
def P(x,z):return (int(round((x-115.975)*96960*4)),int(round((29.53-z)*110850*4)))
def Q(x,z):return round(x*17.2),round(z*17.2)
def LL(x,z):return 115.975+x/(96960*4),29.53-z/(110850*4)
dem=np.load('../data/ele.npy')
def dem4(x,z):
 lon,lat=LL(x,z)
 return round(4*ndi.map_coordinates(dem,[[float((29.68-lat)*3600)],[float((lon-115.8)*3600)]],order=1)[0])
nodes,ways=json.load(open('../data/osmdata.json'))
ways=[(t,[P(*pair) for pair in p]) for t,p in ways]
nodes=[(t,*P(x,z)) for t,x,z in nodes]
for t,q in json.load(open('../data/extra.json')):
 if t.get('name')=='如琴湖':
  for p,r in q:
   if r=='outer':outer=[P(*u) for u in p]
   else:isle=[P(*u) for u in p]
lulin=next(p for t,p in ways if t.get('name')=='芦林湖')
if __name__=='__main__':
 for s in open('../data/pois'):
  x,z,n,*_=s.split()
  if n in ['东林寺','西林寺','三叠泉','美庐别墅','汉阳峰','庐山会议旧址','如琴湖','芦林湖','白鹿洞书院','三宝树','龙首崖','花径','白居易草堂','秀峰寺','仙人洞','望江亭','庐山索道','四峰','五老峰','小天池','大口瀑布','含鄱口','庐山恋影院','庐山博物馆']:
   x,z=P(float(x),float(z));print(n,x,z,dem4(x,z))
 print('RQ',np.min(outer,0),np.max(outer,0),isle)
 print('lulin',lulin)
 for t,p in ways:
  x,z=p[0]
  if ('highway'in t and any(-3850<x<-3400 and -16900<z<-16600 for x,z in p) and len(p)<25) or t.get('name')in('庐山交通索道','牯岭街') or (t.get('waterway')=='stream' and x>5600 and z<-12000 and z>-15000) or (t.get('name') in ['美庐别墅','庐山会议旧址'] and 'building'in t):
   print(t.get('name',''),t.get('highway',''),p if len(p)<50 else [(x,z,dem4(x,z)) for x,z in p if 19000<x<21800])
