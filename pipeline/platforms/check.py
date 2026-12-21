"""Read-only menu syntax and link checks against a supplied unmodified save and mod."""
from pathlib import Path
import sys,zipfile,json
root=Path(__file__).resolve().parent
world=Path(sys.argv[1]) if len(sys.argv)>1 else root.parent/'world/rail/saves/Tea'
mod=Path(sys.argv[2]) if len(sys.argv)>2 else next((root.parent/'edition/out').glob('Lushan-Quarters*.jar'))
commands=[]
for fn in (root/'function').glob('*.mcfunction'):
 for l in fn.read_text().splitlines():
  if l.startswith('tellraw @s '):
   a=json.loads(l[11:]);commands+=[s['clickEvent']['value'] for s in a if isinstance(s,dict) and 'clickEvent' in s]
  if l.startswith('title @s actionbar '):json.loads(l[19:])
with zipfile.ZipFile(mod)as jar:
 for cmd in commands:
  ns,n=cmd.removeprefix('/function ').split(':')
  k='data/'+ns+'/function/'+n+'.mcfunction'
  if ns=='lushan_quarters':assert k in jar.namelist(),k
  else:assert (root/'function'/(n+'.mcfunction')).exists() or (world/'datapacks/lushan'/k).exists(),k
print(len(commands),'links resolved')
