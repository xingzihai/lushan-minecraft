from geo import *
from nbtlib import Compound,String
import io,struct,re,sys
rects=[
 (1,-1792,-18432,-897,-16641), # connector along Dalin Road
 (1,-896,-17792,319,-17345), # eastern slopes
 (1,-5376,-17920,-1793,-16001), # lake and valley
 (1,-1248,-19520,2431,-17793), # town
 (1,-2176,-20800,-801,-19457), # cable
 (1,960,-17152,2239,-15937), # villa
 (1,-1696,-14720,-513,-13441), # hall
 (1,-3072,-11008,-961,-9089), # lulin
 (0,19520,-16640,21695,-14977), # falls
 (1,4928,-6912,6079,-5569),
 (1,14528,-9088,15743,-7809),
 (1,16000,-10240,17279,-8961),
 (1,-8256,12256,-6977,13535),
 (1,1728,-7936,2943,-6721),
 (1,3200,-22720,4351,-21505),
 (1,4992,-24832,6143,-23617),
 (1,-6976,-16448,-5761,-15169),
 (1,-9984,-14144,-8769,-12865),
 (0,-11328,-12352,-9985,-11009),
 (1,-5376,-10752,-4161,-9537),
 (0,23232,4160,24447,5375),
 (0,-12608,-32128,-11393,-30849),
 (0,-14208,-32448,-13057,-31233),
 (0,1984,24576,3199,25791)]
# Mirror hand-built terrain in both elevation worlds across the two lower gorges.
rects += [(1,*rects[k][1:]) for k in (8,18)]
# Continuous Five Peaks landscape, including the previously unbuilt west saddle.
rects += [(1,13056,-9088,14527,-7169),(1,15744,-10240,15999,-7809),
          (1,14528,-7808,15743,-7169),(1,16000,-8960,17279,-7809)]
def assemble(order):
 from linknet import spans
 rects.extend(spans(rects))
 db=json.loads(Path('../data/generated/reports/blocks.json').read_text())
 keys=re.search('KEYS=\\("([^"]+)"',Path('src/lu/Terrain.java').read_text()).group(1).split()
 keys=[b+':persistent=true'if b.endswith('leaves')else b for b in keys]
 ids={b:i for i,b in enumerate(keys)}
 sites=[]
 for name in order:
  materials,locs,tot=json.loads(Path('gen/'+name+'.json').read_text())
  sites+=locs
  with open('gen/'+name+'.ref','wb') as f:
   f.write(struct.pack('>i',len(materials)))
   for m in materials:
    if m not in ids:ids[m]=len(keys);keys.append(m)
    f.write(struct.pack('>i',ids[m]))
 with open('gen/palette.bin','wb') as f:
  f.write(struct.pack('>i',len(keys)))
  for key in keys:
   n,_,prop=key.partition(':')
   name='minecraft:'+n
   d=db[name]
   opts=next(s for s in d['states'] if s.get('default')).get('properties',{}).copy()
   if prop:opts.update(dict(p.split('=')for p in prop.split(',')))
   assert any(s.get('properties',{})==opts for s in d['states']),key
   t=Compound(Name=String(name))
   if opts:t['Properties']=Compound({k:String(v)for k,v in opts.items()})
   a=io.BytesIO();t.write(a);v=a.getvalue();f.write(struct.pack('>i',len(v)));f.write(v)
 Path('gen/palette.json').write_text(json.dumps(keys))
 Path('gen/locations.json').write_text(json.dumps(sites,ensure_ascii=False,indent=2))
 Path('gen/order.txt').write_text('\n'.join(order))
 Path('gen/rects.txt').write_text('\n'.join(' '.join(map(str,v)) for v in rects))
 print('palette states',len(keys),'sites',len(sites))
if __name__=='__main__':assemble(sys.argv[1:])
