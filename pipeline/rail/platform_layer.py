from common import *
def marks(name,a):
 if name=='R0':
  for x in inc(144,167):yield (x,1072,-4620 if x>148 else -4619),'north'
  for x in inc(24,47):yield (x,1072,-4656 if x>24 else -4657),'south'
 elif name=='C2':
  for (x,y,z),m in a.items():
   if m!='light_blue_concrete':continue
   if z<-5000:d='west' if x<-364 else 'east'
   else:d='north' if z<(-4642 if x<80 else -4618) else 'south'
   yield (x,y,z),d
 elif name=='W1':
  for (x,y,z),m in a.items():
   if m!='lime_concrete':continue
   yield (x,y,z),'north' if y in (1112,1045) else 'south' if y==1053 else 'east' if x%2 else 'south'
def with_mtr(name):
 a=load(name);n=0
 for k,d in marks(name,a):
  assert k in a and a[k]!='0',(k,a.get(k))
  a[k]='mtr:platform[door_type=none,facing='+d+',side=0]'
  n+=1
 export(name+'-mtr.csv.gz',[(*k,encoded(m))for k,m in sorted(a.items())])
 print(name,n,'platform tiles')
if __name__=='__main__':
 for name in sys.argv[1:]:with_mtr(name)
