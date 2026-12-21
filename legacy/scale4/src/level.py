import os
EDITION=os.environ.get('EDITION','山城溪谷')
from geo import *
from nbtlib import *
from pathlib import Path
import time
root=Path('out/Lushan4')
sites=json.load(open('gen/locations.json'))
for a in json.load(open('gen/lane.json')):
 a['y']=a['abs'];sites.append(a)
for k,n,x,y,z,yaw,pitch,desc in [
 ('post','茶庄门前',644,4403,-18451,-99,-4,'沿绿篷茶桌向前。街灯那边有老邮筒和一辆单车。'),
 ('tea','岛上茶席',-3843,4073,-16799,118,3,'到树下坐坐，沿小路向西找湖上的重檐亭。'),
 ('rill','石隙听泉',20757,3078,-16037,107,1,'向西沿栈道走，右手是岩缝流泉，左边的挑灯通往高台。'),
 ('moon','书院西廊',23734,443,4784,-90,-5,'向东穿月洞门，隔着竹丛看松下的花枝。')]:
 sites.append(dict(key=k,name=n,x=x,y=y,z=z,yaw=yaw,pitch=pitch,desc=desc))
for a in sites:
 a['high']=a['key'] not in ('academy','donglin','pagoda','xiufeng','bridge','falls','rill','moon')
 a['dimension']='minecraft:overworld' if a['high'] else 'lushan:foothills'
 a['abs']=a['y']
 a['y']-=4048 if a['high'] else 2000
Path('gen/locations-local.json').write_text(json.dumps(sites,ensure_ascii=False,indent=2))
site={a['key']:a for a in sites}
pack=root/'datapacks'/'lushan'
fn=pack/'data'/'lushan'/'function'
fn.mkdir(exist_ok=True,parents=True)
def js(t):return json.dumps(t,ensure_ascii=False,separators=(',',':'))
(pack/'pack.mcmeta').write_text(js({'pack':{'pack_format':61,'description':'庐山  4∶1  ·  云深处 · '+EDITION}}))
def savef(name,l):
 (fn/(name+'.mcfunction')).write_text('\n'.join(l)+'\n')
def label(s,c=None,cmd=None,tip=None):
 a={'text':s}
 if c:a.update(color=c)
 if cmd:a.update(clickEvent={'action':'run_command','value':'/function lushan:'+cmd})
 if tip:a.update(hoverEvent={'action':'show_text','contents':{'text':tip}})
 return a
def chat(x):return 'tellraw @s '+js(x)
routes=[
 ('大林漫步',['lane1','lane2','lane3','lane4']),
 ('路边小景',['post','tea','rill','moon']),
 ('湖山春色',['lake','garden','lulin','trees']),
 ('山城旧影',['town','meilu','hall','cable']),
 ('西线寻幽',['valley','cave','cliff','bridge']),
 ('飞瀑层峦',['falls','dakou','four','wulao']),
 ('登高远眺',['sunrise','summit','wangjiang','tianchi']),
 ('山麓古迹',['academy','donglin','pagoda','xiufeng'])]
for a in sites:
 key=a['key']
 savef(key,[
  "scoreboard players set @s l4last "+str(sites.index(a)+1),
  "execute in %s run tp @s %.1f %d %.1f %d %d"%(a['dimension'],a['x']+.5,a['y'],a['z']+.5,a['yaw'],a['pitch']),
  'title @s times 8 56 14','title @s subtitle '+js(label('庐  山     /     '+str(sites.index(a)+1).zfill(2),'yellow')),
  'title @s title '+js(label(a['name'],'white')),
  chat(['',label(a['desc']+' ','gray'),label(' [导览]','aqua','tour')])])
menu=[chat(label('庐  山    /    点击地名传送','gold'))]
pages=[]
for i,(r,group) in enumerate(routes):
 row=['',label(r+'  ','gray')]
 pg=['',label(r+'\n\n','dark_red')]
 for key in group:
  a=site[key]
  row+=[label(a['name'].replace('五老峰 · ','')+'  ','aqua' if i%2==0 else 'yellow',key,a['desc'])]
  pg+=[label('◆ '+a['name']+'\n','dark_aqua',key,a['desc']),label('  %d  %d  %d\n\n'%(a['x'],a['y'],a['z']),'dark_gray')]
 menu.append(chat(row));pages.append(pg)
light=['',label('时辰    ','gray')]
for key,title,t in [('morning','朝霞',23000),('day','晴昼',2400),('evening','晚照',12000),('night','月夜',17500)]:
 savef(key,['time set '+str(t),'weather clear'])
 light.append(label(title+'    ','gold',key))
menu.append(chat(light))
menu.append(chat(['',label('沿路声景  ','gray'),label('开启   ','aqua','listen'),label('关闭','yellow','quiet')]))
savef('tour',menu)
savef('walk',[menu[0],menu[1],menu[2],menu[-1]])
savef('quiet',['tag @s add lushan_quiet',chat(label('已关沿路水声与微光。','gray'))])
savef('listen',['tag @s remove lushan_quiet',chat(label('已开沿路水声与微光。','aqua'))])
savef('size',['attribute @s minecraft:scale base set 4','attribute @s minecraft:step_height base set 3','attribute @s minecraft:jump_strength base set 0.9','attribute @s minecraft:movement_speed base set 0.27','attribute @s minecraft:block_interaction_range base set 16','attribute @s minecraft:entity_interaction_range base set 12'])
savef('normal',['attribute @s minecraft:scale base set 1','attribute @s minecraft:step_height base set 0.6','attribute @s minecraft:jump_strength base set 0.42','attribute @s minecraft:movement_speed base set 0.1','attribute @s minecraft:block_interaction_range base set 4.5','attribute @s minecraft:entity_interaction_range base set 3'])
savef('welcome',['tag @s add lushan_visited','function lushan:size','scoreboard players set @s l4last 25','title @s times 14 95 25','title @s subtitle '+js(label('大林路   ·   沿青绿石纹走向如琴湖','yellow')),'title @s title '+js(label('庐   山','white')),chat(['',label('双击空格飞行。按 T 后点击 ','white'),label('[庐山导览]','aqua','tour'),label('  或输入 /function lushan:tour','gray')])])
savef('back',['execute if score @s l4last matches '+str(i+1)+' run function lushan:'+a['key'] for i,a in enumerate(sites)]+[chat(['',label('已到预建景区边界，返回上个景点。','gold'),label(' [选景]','aqua','tour')])])
savef('init',['scoreboard objectives add l4last dummy','scoreboard players set #beat l4last 0'])
# Play to the walker only. No world weather, render distance or audio settings are altered.
flow=[]
for up,x,y,z,r in [(1,-1626,4133,-17372,91),(0,20742,3078,-16037,72),(1,5531,3753,-6150,75),(1,-6410,3828,-15790,65),(1,-3650,4074,-16718,88),(0,23828,445,4924,54)]:
 dim='minecraft:overworld'if up else 'lushan:foothills'
 yy=y-(4048 if up else 2000)
 base=f'execute if dimension {dim} positioned {x} {yy} {z} if entity @s[distance=..{r}]'
 flow.append(base+' run playsound minecraft:block.water.ambient ambient @s ~ ~ ~ 2.2 0.88 0.16')
savef('flow',flow)
savef('glimmer',['execute if dimension minecraft:overworld if entity @s[x=-3620,y=-7,z=-18800,dx=3900,dy=385,dz=2130] run particle minecraft:glow ~ ~4 ~ 9 3 9 0.004 2 normal @s'])

# Check the full envelope of a player at scale 4. Trigger only near the ends of the overlap.
def mirror(dim):
 return 'lushan:foothills' if dim=='minecraft:overworld' else 'minecraft:overworld'
up='minecraft:overworld';down=mirror(up)
safe=pack/'data/lushan/tags/block'
safe.mkdir(exist_ok=True,parents=True)
(safe/'passable.json').write_text(js({'values':['minecraft:'+k for k in ('air','cave_air','void_air','water','short_grass','fern','red_tulip','cornflower','azure_bluet','dandelion','allium','pink_tulip','lily_of_the_valley','white_tulip','poppy')]}))
savef('pulse',[
 f'execute if dimension {up} if block ~ -2030 ~ minecraft:lapis_block run return run function lushan:back',
 f'execute if dimension {down} if block ~ -2030 ~ minecraft:redstone_block run return run function lushan:back',
 f'execute if dimension {up} if entity @s[y=-2048,dy=179] in {down} positioned ~ ~2048 ~ run return run function lushan:cross',
 f'execute if dimension {down} if entity @s[y=1720,dy=500] in {up} positioned ~ ~-2048 ~ run return run function lushan:cross'])
# Load corner chunks for a short time, and release only tickets newly issued by this pack.
corners=[(u,v)for u in (-2,2)for v in (-2,2)]
load=['execute if data storage lushan:gate job run return 0',
      'data modify storage lushan:gate job set value {}',
      'data modify storage lushan:gate job.dim set from entity @s Dimension',
      f'execute if dimension {up} run data modify storage lushan:gate job.dim set value "{up}"',
      f'execute if dimension {down} run data modify storage lushan:gate job.dim set value "{down}"',
      'execute store result storage lushan:gate job.x int 1 run data get entity @s Pos[0] 1',
      'execute store result storage lushan:gate job.z int 1 run data get entity @s Pos[2] 1']
release=[]
for i,(x,z) in enumerate(corners):
 load.append(f'execute store success storage lushan:gate job.c{i} int 1 run forceload add ~{x} ~{z}')
 release.append(f'$execute if data storage lushan:gate job{{c{i}:1}} in $(dim) positioned $(x) 0 $(z) run forceload remove ~{x} ~{z}')
savef('warm',load+['schedule function lushan:cleanup 80t replace'])
savef('release',release)
savef('cleanup',['execute if data storage lushan:gate job run function lushan:release with storage lushan:gate job','data remove storage lushan:gate job'])
savef('recover',[chat(label('另一层没有足够的落脚空间，已返回上次游览的位置。','yellow'))]+['execute if score @s l4last matches '+str(i+1)+' run return run function lushan:'+a['key'] for i,a in enumerate(sites)]+['function lushan:lane1'])
cross=[f'execute unless loaded ~{x} ~ ~{z} run return run function lushan:warm'for x,z in corners]
cross.extend(['execute if block ~ -2030 ~ minecraft:lapis_block run return run function lushan:back','execute if block ~ -2030 ~ minecraft:redstone_block run return run function lushan:back'])
for i in (-1.2,-.4,.4,1.2):
 for j in (-1.2,-.4,.4,1.2):
  for k in (*range(8),7.2):
   cross.append(f'execute unless block ~{i} ~{k} ~{j} #lushan:passable run return run function lushan:recover')
savef('cross',cross+['tp @s ~ ~ ~'])
savef('tick',['execute as @a[tag=!lushan_visited] at @s run function lushan:welcome','execute as @a at @s run function lushan:pulse',
 'scoreboard players add #beat l4last 1',
 'execute if score #beat l4last matches 1 as @a[tag=!lushan_quiet] at @s run function lushan:flow',
 'execute if score #beat l4last matches 20 store result score #light l4last run time query daytime',
 'execute if score #light l4last matches 12100..22800 if score #beat l4last matches 15..32 as @a[tag=!lushan_quiet] at @s run function lushan:glimmer',
 'execute if score #beat l4last matches 100.. run scoreboard players set #beat l4last 0'])
tag=pack/'data/minecraft/tags/function';tag.mkdir(parents=True,exist_ok=True)
for t,v in [('tick','tick'),('load','init')]:
 (tag/(t+'.json')).write_text(js({'values':['lushan:'+v]}))
pages.insert(0,['',label('      庐山山路游记\n\n','dark_red'),label('大林路出发\n\n双击空格飞行\n空格升高，潜行下降\n\n翻页选景\n点击青色地名传送\n\n','dark_gray'),label('◆ 全部景点和时辰','dark_aqua','tour')])
pages.append(['',label('日暮朝晖\n\n','dark_red')]+[label(a['text'].strip()+'\n\n','dark_aqua',a['clickEvent']['value'].split(':')[1])for a in light[2:]])
def st(s):return String(s)
book=Compound(Slot=Byte(0),id=st('minecraft:written_book'),count=Int(1),components=Compound({'minecraft:written_book_content':Compound(title=st('庐山游记'),author=st('庐山导览'),resolved=Byte(1),generation=Int(0),pages=List[String]([st(js(a))for a in pages]))}))
a=site['lane1'];x,y,z=a['x'],a['y'],a['z']
player=Compound(DataVersion=Int(4189),Dimension=st('minecraft:overworld'),Health=Float(20),foodLevel=Int(20),foodSaturationLevel=Float(5),Air=Int(300),Fire=Short(-20),FallDistance=Float(0),Score=Int(0),SelectedItemSlot=Int(0),OnGround=Byte(1),playerGameType=Int(1),previousPlayerGameType=Int(-1),Inventory=List[Compound]([book]),EnderItems=List[Compound](),Pos=List[Double]([Double(x+.5),Double(y),Double(z+.5)]),Rotation=List[Float]([Float(a['yaw']),Float(a['pitch'])]),Motion=List[Double]([Double(0),Double(0),Double(0)]),abilities=Compound(flying=Byte(0),mayfly=Byte(1),mayBuild=Byte(1),invulnerable=Byte(1),instabuild=Byte(1),flySpeed=Float(.145),walkSpeed=Float(.1)))
def dimension(high):
 key='uplands' if high else 'lowlands'
 setting=dict(ultrawarm=False,natural=True,piglin_safe=False,respawn_anchor_works=False,bed_works=True,has_raids=False,has_skylight=True,has_ceiling=False,coordinate_scale=1.0,ambient_light=.045,min_y=-2032,height=4064,logical_height=4064,infiniburn='#minecraft:infiniburn_overworld',effects='minecraft:overworld',monster_spawn_block_light_limit=0,monster_spawn_light_level=0)
 p=pack/'data/lushan/dimension_type';p.mkdir(exist_ok=True,parents=True)
 (p/(key+'.json')).write_text(js(setting))
 gen=dict(type='lushan:'+key,generator=dict(type='minecraft:flat',settings=dict(biome='minecraft:forest',layers=[dict(block='minecraft:'+k,height=1)for k in ('bedrock','obsidian','lapis_block' if high else 'redstone_block')],structure_overrides=[],lakes=False,features=False)))
 dest=pack/('data/minecraft/dimension/overworld.json' if high else 'data/lushan/dimension/foothills.json')
 dest.parent.mkdir(exist_ok=True,parents=True);dest.write_text(js(gen))
 return parse_nbt(js(gen))
over=dimension(True)
low=dimension(False)
def noise(t,setting,preset):
 return Compound(type=st('minecraft:'+t),generator=Compound(type=st('minecraft:noise'),settings=st('minecraft:'+setting),biome_source=Compound(type=st('minecraft:multi_noise'),preset=st('minecraft:nether')) if preset else Compound(type=st('minecraft:the_end'))))
wg=Compound(seed=Long(29500833115955),generate_features=Byte(0),bonus_chest=Byte(0),dimensions=Compound({'minecraft:overworld':over,'lushan:foothills':low,'minecraft:the_nether':noise('the_nether','nether',True),'minecraft:the_end':noise('the_end','end',False)}))
rules={'doDaylightCycle':'false','doWeatherCycle':'false','doFireTick':'false','doMobSpawning':'false','doPatrolSpawning':'false','doTraderSpawning':'false','doInsomnia':'false','mobGriefing':'false','randomTickSpeed':'0','keepInventory':'true','spawnRadius':'0','sendCommandFeedback':'false','spectatorsGenerateChunks':'false','announceAdvancements':'false','doVinesSpread':'false'}
D=Compound(DataVersion=Int(4189),Version=Compound(Id=Int(4189),Name=st('1.21.4'),Snapshot=Byte(0),Series=st('main')),version=Int(19133),LevelName=st('庐山  4∶1  ·  云深处 · '+EDITION),LastPlayed=Long(int(time.time()*1000)),GameType=Int(1),hardcore=Byte(0),allowCommands=Byte(1),initialized=Byte(1),Difficulty=Byte(0),DifficultyLocked=Byte(0),SpawnX=Int(x),SpawnY=Int(y),SpawnZ=Int(z),SpawnAngle=Float(a['yaw']),Time=Long(2200),DayTime=Long(2200),raining=Byte(0),thundering=Byte(0),thunderTime=Int(90000),rainTime=Int(90000),clearWeatherTime=Int(90000),MapFeatures=Byte(0),WorldGenSettings=wg,WasModded=Byte(0),ServerBrands=List[String]([st('vanilla')]),DataPacks=Compound(Enabled=List[String]([st('vanilla'),st('file/lushan')]),Disabled=List[String]()),GameRules=Compound({k:st(v)for k,v in rules.items()}),BorderSize=Double(105664),BorderSizeLerpTarget=Double(105664),BorderSizeLerpTime=Long(0),BorderCenterX=Double(0),BorderCenterZ=Double(0),BorderWarningBlocks=Double(5),BorderWarningTime=Double(15),BorderSafeZone=Double(5),BorderDamagePerBlock=Double(.2),Player=player)
File({'Data':D},gzipped=True).save(root/'level.dat')
print(len(sites),len(pages),'pages',len(list(fn.iterdir())),'functions')
