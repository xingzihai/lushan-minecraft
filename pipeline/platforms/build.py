from pathlib import Path
from functools import lru_cache
import nbtlib as n,io,struct,zlib,csv,gzip,json,math,sys,hashlib
root=Path(__file__).resolve().parent; base=root.parent
world=Path(sys.argv[1]) if len(sys.argv)>1 else base/'world/rail/saves/Tea'
dst=root/'function';dst.mkdir(exist_ok=True)
source=world/'datapacks/lushan/data/lushan/function/tour.mcfunction'
@lru_cache(None)
def chunk(x,z):
 with (world/f'region/r.{x//32}.{z//32}.mca').open('rb')as f:
  f.seek((x%32+32*(z%32))*4);p=int.from_bytes(f.read(3),'big');assert p
  f.seek(p*4096);s,k=struct.unpack('>IB',f.read(5));assert k==2
  a=n.File.parse(io.BytesIO(zlib.decompress(f.read(s-1))))
  return {int(v['Y']):v['block_states']for v in a['sections']if 'block_states' in v}
def block(x,y,z):
 sec=chunk(x//16,z//16).get(y//16)
 if sec is None:return 'minecraft:air'
 p=sec['palette'];b=max(4,(len(p)-1).bit_length());per=64//b
 i=(y%16)*256+(z%16)*16+x%16
 idx=0 if len(p)==1 else (int(sec['data'][i//per])>>(i%per*b))&((1<<b)-1)
 return str(p[idx]['Name'])
def span(text,color='white',cmd='',tip=''):
 a=dict(text=text,color=color)
 if cmd:a['clickEvent']=dict(action='run_command',value='/function lushan:'+cmd)
 if tip:a['hoverEvent']=dict(action='show_text',contents=dict(text=tip,color='white'))
 return a
def say(*parts):
 return 'tellraw @s '+json.dumps(['',*parts],ensure_ascii=False,separators=(',',':'))
def save(name,lines):
 (dst/(name+'.mcfunction')).write_text('\n'.join(lines)+'\n')
a={}
for line in ['R0','C2','W1']:
 with gzip.open(base/f'rail/{line}-mtr.csv.gz','rt') as f:
  for row in list(csv.reader(f))[1:]:a[tuple(map(int,row[:3]))]=row[3].split('[')[0]
specs={
'R0':[('去花荫巷',1,0,0,1),('去牯岭街',-1,0,0,-1)],
'C2':[('去牯岭街',0,1,1,0),('去牯岭街',1,0,0,-1),('到站',1,0,0,-1),('去索道',-1,0,0,1),('去索道',-1,0,0,1),('到站',0,-1,-1,0)],
'W1':[('去花径东',-1,0,0,1),('去花径东',-1,1,-1,-1),('去花径东',-1,0,0,-1),('去花荫巷',-1,0,0,1),('去花荫巷',1,0,0,-1),('去花荫巷',1,-1,-1,-1),('到站',1,0,0,1)]}
colors={'R0':'gold','C2':'aqua','W1':'green'}
head={'R0':'R0  牯岭环线  ·  4 分钟一班','C2':'C2  索道通勤  ·  9 分钟一班','W1':'W1  如琴湖观景  ·  14–15 分钟一班'}
rows=list(csv.reader((base/'mtr/首班实测.csv').read_text(encoding='utf-8-sig').splitlines()))[1:]
report=[];links={}
for line,order,station,second,hx,h,hz in rows:
 no=int(order)-1
 if no>=len(specs[line]):continue
 way,dx,dz,nx,nz=specs[line][no];name='train_'+line.lower()+order
 hx,h,hz=float(hx),int(float(h)),float(hz);d=math.hypot(dx,dz)
 tx=hx-6.5*dx/d;tz=hz-6.5*dz/d
 opts=[]
 for x in range(math.floor(tx)-6,math.floor(tx)+7):
  for z in range(math.floor(tz)-6,math.floor(tz)+7):
   u=x+.5-tx;v=z+.5-tz
   cross=(u*nx+v*nz)/d;along=(u*dx+v*dz)/d
   if not (2.7<=cross<=3.9 and abs(along)<=1.8):continue
   if a.get((x,h,z)) not in ('minecraft:spruce_planks','minecraft:smooth_stone','minecraft:polished_diorite','minecraft:yellow_concrete'):continue
   if any(block(x,h+i,z)!='minecraft:air'for i in (1,2)):continue
   if block(x,h,z)!=a[x,h,z]:continue
   candidates=[(x-i,h,z-k)for i,k in [(nx,nz),(nx,0),(0,nz)] if a.get((x-i,h,z-k))=='mtr:platform'and block(x-i,h,z-k)=='mtr:platform']
   if not candidates:continue
   opts.append((abs(along)+abs(cross-3),x,z,candidates[0]))
 assert opts,(line,no,tx,tz)
 _,x,z,p=min(opts);x+=.5;z+=.5
 yaw=round(math.degrees(math.atan2(x-tx,tz-z)),2)
 report.append([line,order,station,way,x,h+1,z,yaw,round(tx,2),round(tz,2),*p,second])
 title=f'{line}  {station}  ·  {way}'
 msg='此侧为终到，请从菜单选择返程候车点。' if way=='到站' else '面向停车区，候车请留在台缘内侧。'
 save(name,[f'execute in minecraft:overworld run tp @s {x} {h+1} {z} {yaw} 7','title @s actionbar '+json.dumps(span(title,colors[line]),ensure_ascii=False),say(span(msg,'gray'),span('  [换乘]','aqua','trains'))])
 tip=title+'  ·  首班模拟开门约 '+str(round(float(second)))+' 秒后（自模拟启动起）'
 links[line,no]=span('['+station+' · '+way+'] ',colors[line],name,tip)
 print(line,order,x,h+1,z,yaw,p)
menu=[say(span('庐山  ·  站台直达   ','gold'),span('[选景]','aqua','tour'))]
for line,groups in [('R0',[[0,1]]),('C2',[[0,1],[3,4],[2,5]]),('W1',[[0,1],[2,3],[4,5],[6]])]:
 menu.append(say(span(head[line],colors[line])))
 for g in groups:menu.append(say(*[links[line,k]for k in g]))
menu.append(say(span('点选站台。到站为终点，班距按模拟时钟计算。','gray')))
save('trains',menu)
hook=say(span('◆ 铁路站台  ·  R0 / C2 / W1','green','trains','查看三线站台、去向与班距'))
tour=source.read_text().splitlines()
if not any('/function lushan:trains' in x for x in tour):tour.append(hook)
save('tour',tour)
with (root/'verified.csv').open('w',newline='',encoding='utf-8-sig')as f:
 w=csv.writer(f);w.writerow('线路 序 站名 方向 X Y Z 朝向 目标X 目标Z 台缘X 台缘Y 台缘Z 首班秒'.split());w.writerows(report)
