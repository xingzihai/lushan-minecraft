from PIL import Image,ImageDraw
from pathlib import Path
import io,zipfile,json,sys
modes=[('chisel','刻刀','Chisel','#fc754e'),('pencil','添格笔','Voxel pen','#57e6bc'),('brush','漆刷','Paintbrush','#ffc445'),('stamp','拓印章','Copy stamp','#78c7ff'),('turn','转盘','Quarter turn','#c994ef'),('history','回溯仪','Undo and redo','#afdfed')]
def icon(k,shade):
 im=Image.new('RGBA',(16,16));d=ImageDraw.Draw(im)
 edge='#17253a';brass='#ffd675';gold='#b26836';wood='#873d22';light='#fff8bd'
 def poly(points,c):d.polygon(points,c)
 def line(points,c):d.line(points,c)
 def box(a,c):d.rectangle(a,c)
 if k in ('pencil','chisel','brush'):
  poly([(2,12),(9,5),(11,7),(4,14)],wood);line([(2,12),(9,5)],brass);line([(3,12),(10,5)],gold)
  poly([(6,7),(7,6),(10,9),(9,10)],brass);line([(6,7),(9,10)],gold)
  box((2,12,4,14),shade);d.point((2,12),light)
  if k=='brush':
   poly([(8,5),(12,1),(14,1),(14,6),(11,8)],shade);line([(8,5),(10,3)],light);line([(11,8),(14,5)],gold)
   box((13,11,14,12),shade)
  if k=='chisel':
   poly([(8,5),(11,2),(14,2),(14,5),(11,8)],'#819caa');poly([(8,5),(11,2),(14,2),(10,6)],'#d3edf0');line([(11,2),(14,5)],shade);d.point((12,4),light)
  if k=='pencil':
   poly([(8,5),(13,1),(14,2),(11,8)],shade);line([(8,5),(13,1)],light);line([(11,7),(14,2)],'#148a7e');d.point((14,1),light)
 elif k=='stamp':
  box((2,10,13,13),brass);box((2,12,13,13),gold);line([(3,14),(12,14)],shade)
  poly([(5,9),(6,6),(4,4),(5,2),(10,2),(11,4),(9,6),(10,9)],'#367897')
  poly([(5,9),(6,6),(4,4),(5,2),(8,2),(7,4),(7,9)],shade)
  line([(5,3),(8,3)],light)
 else:
  d.ellipse((2,2,13,13),shade);d.ellipse((4,4,11,11),edge);d.ellipse((5,5,10,10),'#264263')
  if k=='history':
   box((1,2,4,6),None if False else shade);poly([(1,3),(1,7),(6,7)],shade);line([(7,5),(7,8),(9,9)],light)
   line([(6,2),(9,2)],light)
  else:
   poly([(10,5),(14,1),(14,5)],shade);poly([(1,10),(5,10),(1,14)],shade);box((6,6,9,9),brass);box((7,7,8,8),gold)
 mask=im.copy()
 for x in range(16):
  for y in range(16):
   if not mask.getpixel((x,y))[3] and any(mask.getpixel((u,v))[3] for u,v in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)] if 0<=u<16 and 0<=v<16):d.point((x,y),edge)
 return im
def package():
 old=Path(sys.argv[1]);r={}
 with zipfile.ZipFile(old)as f:
  for k in f.namelist():
   if k.endswith('.class') or k.startswith('META-INF'):continue
   r[k]=f.read(k)
 m=json.loads(r['fabric.mod.json']);m.update(version='0.3.0-alpha.1',name='Lushan Quarters · 寸景',description='Creative quarter-block editing and compatible Yunwu tea-house blocks.');r['fabric.mod.json']=m
 for folder in ['classes','assets']:
  for f in Path(folder).rglob('*'):
   if f.is_file():r[str(f.relative_to(folder))]=f.read_bytes()
 base='assets/lushan_quarters/';dat='data/lushan_quarters/function/';ns='lushan_quarters:'
 r[base+'blockstates/sculpt.json']={'variants':{'':{'model':'minecraft:block/stone'}}}
 r[base+'blockstates/terrain.json']=r[base+'blockstates/sculpt.json']
 tools=[];sheet=Image.new('RGBA',(16*6,16))
 for i,(k,zh,en,color)in enumerate(modes):
  im=icon(k,color);sheet.paste(im,(i*16,0))
  buf=io.BytesIO();im.save(buf,'PNG')
  r[base+'textures/item/'+k+'.png']=buf.getvalue()
  r[base+'models/item/'+k+'.json']={'parent':'minecraft:item/'+('handheld' if i<3 else 'generated'),'textures':{'layer0':ns+'item/'+k}}
  r[base+'items/'+k+'.json']={'model':{'type':'minecraft:model','model':ns+'item/'+k}}
  tools.append('give @s '+ns+k+' 1')
 sheet.resize((768,128),Image.Resampling.NEAREST).save('out/icons.png')
 for lang,idx in [('zh_cn',1),('en_us',2)]:
  path=base+'lang/'+lang+'.json';a=json.loads(r[path])
  for row in modes:a['item.lushan_quarters.'+row[0]]=row[idx]
  a['block.lushan_quarters.sculpt']='寸景 · 雕刻方块' if idx==1 else 'Sculpture'
  a['block.lushan_quarters.terrain']='寸景 · 山野' if idx==1 else 'Lushan landscape'
  r[path]=a
 r[dat+'tools.mcfunction']='\n'.join(tools+['function lushan_quarters:help'])+'\n'
 helptext=['寸景  ·  创造模式  /  主手持工具右击，第二种操作为潜行右击','刻刀  凿除 / 取样           添格笔  添格 / 填满本格当前层的空位','漆刷  换材 / 本格同材替换     拓印章  粘贴至邻格 / 复制','转盘  顺转 / 逆转           回溯仪  撤销 / 重做','把原版方块放副手指定材料，或清空副手用取样。按 F 可以交换双手。']
 r[dat+'help.mcfunction']=''.join('tellraw @s '+json.dumps({'text':t,'color':'gold'if i==0 else 'aqua' if i<4 else 'white'},ensure_ascii=False)+'\n'for i,t in enumerate(helptext))
 from quick import inject
 inject(r,dat)
 with zipfile.ZipFile('out/Lushan-Quarters-0.3.0-alpha.1+1.21.4.jar','w')as z:
  for k,v in sorted(r.items()):
   e=zipfile.ZipInfo(k,(2026,1,1,0,0,0));e.compress_type=zipfile.ZIP_DEFLATED
   z.writestr(e,json.dumps(v,ensure_ascii=False,separators=(',',':'))if isinstance(v,dict)else v)
if __name__=='__main__':package()
