#!/usr/bin/env python3
"""Install the Lushan quarter-grid guide in pristine worlds produced by pipeline/world/write.py."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
HERE=Path(__file__).resolve().parent
AB=HERE.parent
sys.path.insert(0,str(AB/'cold'))
import nbtlib as n
from cold import open_source,Cold,DEFAULT,palette_tags
from functools import lru_cache
from math import ceil,floor,sin,cos,radians
import argparse,json,re,struct,io,zlib,tempfile,os,shutil
MATERIALS=AB.parent/'mod/assets/quarter-materials.tsv'
PILOT='庐山 · 寸景直转　|　茶庄样区'
FULL='庐山 · 寸景直转　|　山城溪谷'
EXTRA={
 'home': ('茶庄街口',[161.125,1100.5,-4607.875,180,-13],'沿正前方的绿篷往里走，是云雾茶庄。进门后绕过橱窗可以上楼。'),
 'mail': ('庐山邮局',[167.625,1100.75,-4599.625,-5,-5],'穿过门廊，看看这座山城里的老邮局。'),
 'books':('新华书店',[335.375,1103,-4584.625,-5,-5],'走进街边的书店，顺楼梯上二层。'),
 'sample':('花荫巷草地',[32.5,1088.25,-4645.5,180,10],'这里是花荫巷旁的草地。先在空处试刻，再用回溯仪撤销。')
}
PRACTICE=('林坡草地',[91.75,1106.25,-4604,180,12],'这片草地在茶庄西边。先在空处试刻，再用回溯仪撤销。')
GROUPS=[
 ('街巷与院落','town post mail books meilu hall'),
 ('大林路与湖岸','lane1 lane2 lane3 lane4 lake garden tea'),
 ('山脊与云海','cable wangjiang tianchi sunrise four wulao summit'),
 ('西谷与古树','valley cave cliff bridge trees lulin'),
 ('溪谷与书院','falls rill dakou academy moon'),
 ('山麓古寺','donglin pagoda xiufeng')]
def definitions(pilot):
 points={p['key']:p for p in json.loads((HERE/'original.json').read_text())}
 if len(points)!=32:raise ValueError('expected 32 scenic points')
 for key,(name,pos,tip) in (EXTRA|({'sample':PRACTICE}if pilot else{})).items():
  points[key]=dict(key=key,name=name,source=pos,tip=tip)
 # Orient toward the actual tea-house entrance, rather than east along the street.
 points['post']['source'][3:]=[180,-5]
 points['post']['tip']='面向绿篷走进云雾茶庄。出门斜过街，能找到邮局。'
 groups=[('茶庄与街巷','home town post mail sample')] if pilot else GROUPS+[('起点与练习','home sample')]
 expected=[k for _,keys in groups for k in keys.split()]
 if len(set(expected))!=len(expected) or (not pilot and set(expected)!=set(points)):raise ValueError('group membership')
 return {k:points[k]for k in expected},groups

def raw(tag):
 out=io.BytesIO();tag.write(out);return out.getvalue()
class Stored:
 """Read only the generated chunks used by the landing and sightline tests."""
 def __init__(self,save,atlas):
  self.save=save
  self.tags={v:i for i,v in enumerate(palette_tags(atlas))}
  self.bank=Cold(save.parent.parent/'config/lushan/terrain.lq')
 @lru_cache(maxsize=6)
 def chunk(self,cx,cz):
  path=self.save/f'region/r.{cx//32}.{cz//32}.mca'
  with path.open('rb')as f:
   f.seek(4*((cx&31)+32*(cz&31)));loc=struct.unpack('>I',f.read(4))[0]
   if not loc:raise KeyError(('unbuilt',cx,cz))
   f.seek((loc>>8)*4096);size,mode=struct.unpack('>IB',f.read(5))
   if mode!=2 or size<2 or size+4>(loc&255)*4096:raise ValueError('bad Anvil record')
   chunk=n.File.parse(io.BytesIO(zlib.decompress(f.read(size-1))))
   if (int(chunk['xPos']),int(chunk['zPos']))!=(cx,cz):raise ValueError('chunk identity')
   return {int(t['Y']):t['block_states'] for t in chunk['sections']},self.bank.block(cx,cz)
 def data(self,x,y,z):
  sections,mixed=self.chunk(x//16,z//16)
  states=sections[y//16];pal=states['palette'];i=(y&15)*256+(z&15)*16+(x&15)
  b=max(4,(len(pal)-1).bit_length());per=64//b
  idx=0 if len(pal)==1 else (int(states['data'][i//per])>>(b*(i%per)))&((1<<b)-1)
  block=pal[idx]
  if block['Name']=='lushan_quarters:terrain':return mixed[y*256+(z&15)*16+(x&15)]
  tag=self.tags.get(raw(block))
  if tag is None:raise ValueError(('Overlay intersects landing zone',x,y,z,block['Name']))
  return bytes([tag])*64

class Terrain:
 def __init__(self,atlas,save,materials):
  self.atlas=open_source(atlas)
  self.stored=Stored(save,self.atlas)if save else None
  self.boxes={0:[]}
  for line in materials.read_text().splitlines():
   f=line.split('\t');self.boxes[int(f[0])]=[]if f[16]=='-'else[tuple(map(float,b.split(','))) for b in f[16].split(';')]
  self.checked=set()
 @lru_cache(maxsize=2048)
 def cell(self,x,y,z):
  source=self.atlas.cell(x,y,z)
  if self.stored:
   if self.stored.data(x,-62,z)!=bytes([1])*64:raise ValueError(('void marker',x,z))
   if source!=self.stored.data(x,y,z):raise ValueError(('generated differs from atlas',x,y,z))
  self.checked.add((x,y,z))
  return source
 def shapes(self,x,y,z):
  v=self.cell(x,y,z)
  if v.count(v[0])==64:
   for b in self.boxes[v[0]]:yield v[0],tuple(axis+d for axis,d in zip((x,y,z)*2,b))
   return
  for k,m in enumerate(v):
   if not m:continue
   corner=x+(k&3)*.25,y+(k>>4)*.25,z+((k>>2)&3)*.25
   for b in self.boxes[m]:yield m,tuple(axis+d*.25 for axis,d in zip(corner*2,b))
 def test(self,x,y,z,r=.30,height=2.05):
  # All boxes from wall posts up to 1.5 blocks tall are included.
  feet=[];hits=[];wet=False
  for xx in range(floor(x-r),floor(x+r)+1):
   for zz in range(floor(z-r),floor(z+r)+1):
    for yy in range(floor(y)-2,floor(y+height)+1):
     for m,(x0,y0,z0,x1,y1,z1)in self.shapes(xx,yy,zz):
      a,b,c,d=max(x-r,x0),min(x+r,x1),max(z-r,z0),min(z+r,z1)
      if a>=b or c>=d:continue
      if y0<y+height and y1>y:hits.append(m)
      if abs(y1-y)<1e-7:feet.append((m,a,b,c,d))
  for yy in range(floor(y*4),ceil((y+height)*4)):
   for xx in range(floor((x-r)*4),ceil((x+r)*4)):
    for zz in range(floor((z-r)*4),ceil((z+r)*4)):
     wet|=self.cell(xx//4,yy//4,zz//4)[(yy&3)*16+(zz&3)*4+(xx&3)] in (19,146)
  # Union area of clipped contact rectangles, with no double counting.
  axis=sorted({v for row in feet for v in row[1:3]})
  area=0
  for l,h in zip(axis,axis[1:]):
   intervals=sorted((c,d)for m,a,b,c,d in feet if a<=l and b>=h)
   frontier=z-r
   for a,b in intervals:
    area+=(h-l)*max(0,b-max(a,frontier));frontier=max(frontier,b)
  return round(area/(4*r*r),5),sorted(set(i[0]for i in feet)),sorted(set(hits)),wet
 def sight(self,x,y,z,yaw,pitch):
  a,b=radians(yaw),radians(pitch)
  for j in range(1,49):
   # 1/8 metre ray to six metres, conservatively stop even at partial voxels.
   t=j*.125;xx=floor(4*(x-sin(a)*cos(b)*t));zz=floor(4*(z+cos(a)*cos(b)*t));yy=floor(4*(y+1.62-sin(b)*t))
   m=self.cell(xx//4,yy//4,zz//4)[(yy&3)*16+(zz&3)*4+(xx&3)]
   if self.boxes[m]:return t
  return 6
 def measure(self,p):
  x,y,z,yaw,pitch=p['source']
  area,mats,hits,wet=self.test(x,y,z)
  return dict(position=[x,y,z,yaw,pitch],coverage=area,support=mats,obstructions=hits,water=wet,sight=self.sight(x,y,z,yaw,pitch))
def compact(value):
 return json.dumps(value,ensure_ascii=False,separators=(',',':'))
def text(s,color='gray',bold=False):
 out={'text':s,'color':color}
 if bold:out['bold']=True
 return out
def link(s,key,tip='',color='aqua'):
 name=key if ':'in key else 'lushan:'+key
 obj=text(s,color)
 obj['clickEvent']={'action':'run_command','value':'/function '+name}
 if tip:obj['hoverEvent']={'action':'show_text','contents':text(tip,'white')}
 return obj
def tell(*parts):return 'tellraw @s '+compact(['',*parts])
def onpaper(s,key,tip=''):return link(s,key,tip,'dark_aqua')
def heading(s):return text(s+'\n\n','dark_red',True)
def paper(s):return text(s,'dark_gray')
def place(p):
 return '  '.join(f'{x:g}' if x==int(x) else str(x) for x in p['source'][:3])
def hover(p):return p['tip']+'\n落点  '+place(p)
def book(points,groups,pilot):
 pages=[]
 def page(*parts):
  combined=''.join(p['text']for p in parts)
  if len(combined.splitlines())>13:raise ValueError(combined)
  for s in combined.splitlines():
   # 116 px book text column at the vanilla font, allow a margin for bold.
   if sum(6 if ord(c)<128 else 10 for c in s)>114:raise ValueError(('too wide',s))
  page=compact(['',*parts])
  if len(page)>16384:raise ValueError('page too large')
  pages.append(n.String(page))
 page(heading('庐山 · 寸景手记'),paper(('茶庄样区  五处书签'if pilot else'山城溪谷  三十六景')+'\n\n'),
      onpaper('◆ 打开选景菜单\n','tour'),onpaper('◆ 回到茶庄街口\n','home'),onpaper('◆ 去练习草地\n','sample'),
      onpaper('◆ 打开选材册\n','lushan_quarters:palette'),paper('\n向后翻看景点。\n点击青色文字传送。'))
 for name,keys in groups:
  parts=[onpaper('◆ '+points[k]['name']+'\n',k,hover(points[k]))for k in keys.split()]
  page(heading(name),*parts,paper('\n'),onpaper('回到选景菜单','tour'))
 page(heading('在山里散步'),
      paper('原图每米四格，\n现在每格一米。\n小格边长二十五厘米。\n\n'+
            ('只开放茶庄附近。\n'if pilot else'景区之间有留白。\n')+
            '走出范围会回街口。\n传送后稍等地形加载。\n水面供观赏。\n\n'),onpaper('回到街口','home'))
 page(heading('创造模式 · 工具'),paper('右击和潜行右击\n\n刻刀  凿除 / 取样\n添笔  添格 / 铺面\n漆刷  换材 / 同材\n拓印  粘贴 / 复制\n转盘  顺转 / 逆转\n回溯  撤销 / 重做\n\n'),
      onpaper('查看详细操作','lushan_quarters:help'))
 page(heading('试一试'),
      paper('选好材料，按 F\n把方块放在副手。\n主手持添格笔右击。\n清空副手可用取样。\n改造前先备份存档。\n\n'),
      onpaper('◆ 选材册\n','lushan_quarters:palette'),onpaper('◆ 补领六件工具\n','lushan_quarters:tools'),onpaper('◆ 去练习草地','sample'))
 page(heading('一日光景'),onpaper('朝霞     ','morning'),onpaper('晴昼\n\n','day'),onpaper('晚照     ','evening'),onpaper('月夜\n\n','night'),
      paper('丢了手记时输入\n/function\nlushan:guide\n两行间留一个空格。\n\n'),onpaper('返回选景菜单','tour'))
 return n.Compound(title=n.String('寸景手记'),author=n.String('庐山导览'),resolved=n.Byte(1),generation=n.Int(0),pages=n.List[n.String](pages))

def pack(points,groups,pilot,content):
 result={}
 def put(key,*lines):
  if key in result:raise ValueError(key)
  result[key]='\n'.join(lines)+'\n'
 banner='茶庄样区'if pilot else'山城溪谷'
 tools=tell(link('选材册  ','lushan_quarters:palette'),link('工具说明  ','lushan_quarters:help'),link('补领手记  ','guide'),link('调时','light'))
 back=link('  [选景]','tour')
 overview=[tell(text('庐山  ·  '+banner+'    ','gold',True),link('回到街口','home'))]
 for i,(name,items) in enumerate(groups):
  rows=[tell(text(name,'gold',True),back)]
  for key in items.split():
   p=points[key]
   coords=' '.join(str(v)for v in p['source'])
   put(key,'execute in minecraft:overworld run tp @s '+coords,
       'title @s actionbar '+compact(text('庐山   /   '+p['name'],'gold')),
       tell(text(p['name']+'  ','gold'),text(p['tip']),back))
   rows.append(tell(link('◆ '+p['name'],key,hover(p)),text('    '+place(p),'gray')))
  rows.append(tools)
  if pilot:overview.extend(rows[1:-1])
  else:
   slug='route'+str(i+1)
   put(slug,*rows)
   overview.append(tell(link('◆ '+name,slug,'、'.join(points[k]['name']for k in items.split())),text('    '+str(len(items.split()))+' 处')))
 put('tour',*overview,tools)
 put('walk','function lushan:'+('tour'if pilot else'route2'))
 put('light',tell(text('山间时辰   ','gold'),link('朝霞   ','morning'),link('晴昼   ','day'),link('晚照   ','evening'),link('月夜','night'),back))
 for key,label,t in [('morning','朝霞',23000),('day','晴昼',5000),('evening','晚照',12000),('night','月夜',18000)]:
  put(key,'time set '+str(t),tell(text('山间  ·  '+label,'gold'),link('  [调时]','light'),back))
 # The same guard covers void chunks made by the flat generator and blank columns
 # within an otherwise populated chunk. Check only in the overworld, once per player.
 put('tick','execute as @a at @s if dimension minecraft:overworld run function lushan:edge')
 put('edge','execute if entity @s[y=-2048,dy=1988] run return run function lushan:recover',
     'execute if loaded ~ -62 ~ if block ~ -62 ~ minecraft:lapis_block run function lushan:recover')
 put('recover','execute in minecraft:overworld run tp @s '+' '.join(str(v)for v in points['home']['source']),
     tell(text('前方没有铺设地形，已回到茶庄街口。','gold'),back))
 put('guide','give @s minecraft:written_book[minecraft:written_book_content='+content.snbt()+'] 1')
 validate(result,points,content)
 return result

def validate(result,points,content):
 commands=set()
 def walk(node):
  if isinstance(node,list):
   for v in node:walk(v)
  if isinstance(node,dict):
   if 'clickEvent'in node:
    click=node['clickEvent'];prefix='/function '
    if click['action']!='run_command'or not click['value'].startswith(prefix):raise ValueError(click)
    commands.add(click['value'][len(prefix):])
   for v in node.values():walk(v)
 for p in content['pages']:walk(json.loads(str(p)))
 if not {'lushan:'+key for key in points}.issubset(commands):raise ValueError('book misses a destination')
 for key,s in result.items():
  for line in s.splitlines():
   if not line or len(line)>32000:raise ValueError(('command length',key))
   if line.startswith('tellraw @s '):walk(json.loads(line[len('tellraw @s '):]))
   elif line.startswith('title @s actionbar '):json.loads(line[len('title @s actionbar '):])
   elif 'run tp @s 'in line:
    dest=key if key!='recover'else'home'
    if list(map(float,line.split('run tp @s ')[1].split()))!=points[dest]['source']:raise ValueError(('destination mismatch',key))
   elif line.startswith('give @s '):
    item=n.parse_nbt(line.split('written_book_content=',1)[1].removesuffix('] 1'))
    if item!=content:raise ValueError('book recovery roundtrip')
   elif 'function 'in line:commands.add(line.rsplit('function ',1)[1])
   elif not line.startswith('time set '):raise ValueError(line)
 missing=commands-{'lushan:'+k for k in result}-{'lushan_quarters:'+k for k in ['palette','tools','help']}
 if missing:raise ValueError(('unresolved links',missing))

def pristine(save):
 # Accept only a new, closed output of write.py, before first play. Never
 # remove another pack's functions or overwrite a player's edited guide.
 level=save/'level.dat';packdir=save/'datapacks/lushan';fn=packdir/'data/lushan/function'
 if save.parent.name!='saves'or save.is_symlink()or level.is_symlink()or any((save/k).exists() for k in ('session.lock','level.dat_old','playerdata','stats','advancements')):
  raise ValueError('Use a pristine generated save under instance/saves, before first play')
 for file in (packdir,fn,packdir/'pack.mcmeta'):
  if not file.resolve().is_relative_to(save.resolve())or file.is_symlink():raise ValueError('unexpected symlink')
 root=n.load(level);data=root['Data']
 if str(data['LevelName'])not in (PILOT,FULL)or int(data['DataVersion'])!=4189 or data['Player']['Dimension']!='minecraft:overworld':raise ValueError('not a new quarter-grid save')
 pilot=str(data['LevelName'])==PILOT
 old={k+'.mcfunction'for k in 'edge falls lane1 post rill sample summit tick tour town xiufeng'.split()}
 if {p.name for p in fn.iterdir()}!=old or any(p.is_symlink()for p in fn.iterdir()):raise ValueError('unexpected or already installed functions')
 if json.loads((packdir/'data/minecraft/tags/function/tick.json').read_text())['values']!=['lushan:tick']:raise ValueError('tick tag')
 layers=json.loads((packdir/'data/minecraft/dimension/overworld.json').read_text())['generator']['settings']['layers']
 if [c['block']for c in layers[:3]]!=['minecraft:bedrock','minecraft:obsidian','minecraft:lapis_block']or not all(c['height']==1 for c in layers[:3]):raise ValueError('missing void sentinel')
 inv={int(i['Slot']):i for i in data['Player']['Inventory']}
 if inv[0]['id']!='minecraft:written_book'or [str(inv[i]['id'])for i in range(1,7)]!=['lushan_quarters:'+k for k in 'chisel pencil brush stamp turn history'.split()]:raise ValueError('tool layout differs')
 return pilot,root

def update(root,pilot,content):
 data=root['Data'];player=data['Player']
 for item in player['Inventory']:
  if int(item['Slot'])==0:
   item['components']['minecraft:written_book_content']=content
 # The first login and rescue use the same sub-block position. The world spawn
 # is separately tested at the half-block center and rounded up to integer Y.
 x,y,z,yaw,pitch=EXTRA['home'][1]
 player['Pos']=n.List[n.Double]([x,y,z]);player['Rotation']=n.List[n.Float]([yaw,pitch])
 for k,v in zip(('SpawnX','SpawnY','SpawnZ'),(floor(x),ceil(y),floor(z))):data[k]=n.Int(v)
 data['SpawnAngle']=n.Float(yaw)
 data['GameRules']['spawnRadius']=n.String('0')
 data['allowCommands']=n.Byte(1)

def commit(save,root,files,pilot):
 packdir=save/'datapacks/lushan';fn=packdir/'data/lushan/function'
 with tempfile.TemporaryDirectory(dir=save,prefix='.guide-')as tmp:
  temp=Path(tmp);stage=temp/'function';stage.mkdir()
  for key,s in files.items():(stage/(key+'.mcfunction')).write_text(s,encoding='utf-8')
  meta=json.loads((packdir/'pack.mcmeta').read_text())
  meta['pack']['description']='庐山 · 寸景手记  /  '+('茶庄样区' if pilot else '山城溪谷')
  (temp/'pack.mcmeta').write_text(compact(meta)+'\n',encoding='utf-8')
  root.save(temp/'level.dat')
  if n.load(temp/'level.dat')!=root:raise ValueError('NBT roundtrip')
  if (save/'session.lock').exists():raise ValueError('world is open')
  saved=[]
  try:
   for original in (fn,packdir/'pack.mcmeta',save/'level.dat'):
    backup=temp/('old-'+original.name)
    original.rename(backup);saved.append((original,backup))
    (temp/original.name).rename(original)
  except BaseException:
   for original,backup in reversed(saved):
    if original.exists():original.rename(temp/('failed-'+original.name))
    backup.rename(original)
   raise

def run(args):
 save=args.save
 if save:
  pilot,root=pristine(save)
 else:
  pilot=args.survey=='pilot'
 points,groups=definitions(pilot)
 terrain=Terrain(args.atlas,save,args.materials)
 report={'scope':'pilot'if pilot else 'full','comparison':'Atlas + Anvil + terrain.lq'if save else'Atlas','points':{}}
 for k,p in points.items():
  res=terrain.measure(p)
  if res['coverage']!=1 or res['obstructions']or res['water']or res['sight']<2:raise ValueError(('unsafe',k,res))
  report['points'][k]={'name':p['name'],**res}
 x,y,z=EXTRA['home'][1][:3]
 area,mats,hits,wet=terrain.test(floor(x)+.5,y,floor(z)+.5,height=ceil(y)-y+2.05)
 if area!=1 or not mats or hits or wet:raise ValueError('world spawn')
 content=book(points,groups,pilot);files=pack(points,groups,pilot,content)
 report.update(functions=len(files),book_pages=len(content['pages']),checked_metres=len(terrain.checked),bookmarks=len(points))
 if save:
  update(root,pilot,content)
  if not args.dry_run:commit(save,root,files,pilot)
 if args.report:args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps({**report,'points':list(points),'installed':bool(save and not args.dry_run)},ensure_ascii=False))
 return report
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('save',type=Path,nargs='?',help='New instance/saves/Tea generated by pipeline/world/write.py')
 p.add_argument('--survey',choices=('pilot','full'),help='Atlas-only geometry checks, without a generated save')
 p.add_argument('--dry-run',action='store_true',help='Verify the generated world without writing any files in it')
 p.add_argument('--report',type=Path,help='Optional JSON landing audit saved alongside the build logs')
 p.add_argument('--atlas',type=Path,default=DEFAULT)
 p.add_argument('--materials',type=Path,default=MATERIALS)
 args=p.parse_args()
 if bool(args.save)==bool(args.survey):p.error('provide either a fresh save path or --survey')
 if args.report and args.save and args.report.resolve().is_relative_to(args.save.resolve()):p.error('keep report outside the save')
 run(args)
if __name__=='__main__':main()
