import sys,os
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'cold'))
from reader import Atlas
atlas=Atlas(os.environ.get('ATLAS',str(Path(__file__).resolve().parents[2]/'local/Lushan-Quarter-Atlas.sqlite')))
OK={0,1,3,4,5,6,9,46,*range(10,19)}
def free(x,z,Y=1073,H=1152):
 for h in range(H,Y,-1):
  b=set(atlas.cell(x,h,z))
  if not b<=OK: return -1
  if b=={0}:continue
  return h
 return -2
if __name__=='__main__':
 print(list(enumerate(atlas.palette))[:47])
 for z in range(-5082,-5033):
  print(z,' '.join(f"{free(x,z):4}" for x in range(-367,-360)))
