"""Local installation test, always in a new temporary directory below ab/tour."""
import sys
sys.dont_write_bytecode=True
import install as t
import json, tempfile, shutil, argparse
from pathlib import Path

def exercise(src):
 with tempfile.TemporaryDirectory(dir=t.HERE,prefix='.test-')as tmp:
  root=Path(tmp)
  pilot=root/'saves/Tea'; bank=root/'config/lushan'
  bank.mkdir(parents=True);shutil.copy(src.parent.parent/'config/lushan/terrain.lq',bank)
  shutil.copytree(src,pilot)
  inv=lambda p:[t.raw(v)for v in t.n.load(p/'level.dat')['Data']['Player']['Inventory']if int(v['Slot'])!=0]
  inventory=inv(pilot)
  a=argparse.Namespace(save=pilot,atlas=t.DEFAULT,materials=t.MATERIALS,dry_run=False,report=None)
  result=t.run(a)
  assert result['bookmarks']==5 and inv(pilot)==inventory
  assert '茶庄样区' in (pilot/'datapacks/lushan/pack.mcmeta').read_text()
  fn=pilot/'datapacks/lushan/data/lushan/function'
  assert len(list(fn.glob('*.mcfunction')))==16
  assert all(not(fn/(k+'.mcfunction')).exists()for k in ('falls','rill','lane1','summit','xiufeng'))
  assert 'lapis_block' in (fn/'edge.mcfunction').read_text()
  assert (fn/'recover.mcfunction').read_text().splitlines()[0]==(fn/'home.mcfunction').read_text().splitlines()[0]
  try:t.run(a)
  except ValueError as e:assert 'already installed'in str(e)
  else:raise AssertionError('reinstall guard')
  print('Pilot installer, unchanged tool bytes, pilot-only links, rescue command, reinstall guard OK')
  # Rehearse the long book and metadata package on a disposable metadata-only copy.
  full=root/'saves/MetadataOnly'; full.mkdir()
  shutil.copytree(src/'datapacks',full/'datapacks');shutil.copy(src/'level.dat',full)
  data=t.n.load(full/'level.dat');data['Data']['LevelName']=t.n.String(t.FULL);data.save(full/'level.dat')
  pilot_flag,level=t.pristine(full);assert not pilot_flag
  points,groups=t.definitions(False);content=t.book(points,groups,False);commands=t.pack(points,groups,False,content)
  t.update(level,False,content);t.commit(full,level,commands,False)
  assert inv(full)==inventory
  book=t.n.load(full/'level.dat')['Data']['Player']['Inventory'][0]['components']['minecraft:written_book_content']
  assert book==content and len(book['pages'])==12
  assert len(list((full/'datapacks/lushan/data/lushan/function').glob('*.mcfunction')))==54
  assert all('四片试验区'not in s and '寸景工坊'not in s for s in commands.values())
  print('Full metadata rehearsal, 12-page NBT roundtrip, 54 functions, unchanged tool bytes, obsolete names removed OK')

if __name__=='__main__':exercise(Path(sys.argv[1])if len(sys.argv)>1 else t.AB/'world/tea/saves/Tea')
