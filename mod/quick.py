import json
from pathlib import Path
def inject(r,folder):
 ns='lushan_quarters:'
 def line(text):return 'tellraw @s '+json.dumps(text,separators=(',',':'),ensure_ascii=False)+'\n'
 def link(text,target):
  return {'text':text,'color':'aqua','clickEvent':{'action':'run_command','value':'/function '+ns+target}}
 r[folder+'help.mcfunction']+=line(link('◆ 材料册  ·  点此浏览并领取材料','palette'))
 materials=(line.split('\t') for line in Path('assets/quarter-materials.tsv').read_text().splitlines())
 # Fluids have no corresponding block item. Never generate a broken /give command.
 blocks=list(dict.fromkeys(a[1] for a in materials if a[18]=='minecraft:'+a[1] and a[1]!='bedrock'))
 names=['土石','木植','砌体','木饰','屋面','石饰','窗棂','灯饰','石料','饰面','木料','色玻','彩饰']
 per=15
 def name(i):return 'palette/p%02d'%(i+1)
 r[folder+'palette.mcfunction']='function '+ns+name(0)+'\n'
 total=(len(blocks)+per-1)//per
 for i in range(total):
  lines=line({'text':'寸景  /  材料册   '+str(i+1)+' · '+str(total)+'　点击领取，选中后按 F','color':'gold'})
  for j in range(5):
   row=['']
   for b in blocks[(i*5+j)*3:(i*5+j)*3+3]:
    row.append({'text':'  ▪ ','color':'dark_aqua'})
    row.append({'translate':'block.minecraft.'+b,'color':'white','hoverEvent':{'action':'show_text','contents':{'text':b}},'clickEvent':{'action':'run_command','value':'/execute if entity @s[gamemode=creative] run give @s minecraft:'+b+' 1'}})
   if len(row)>1:lines+=line(row)
  lines+=line(['',link('◀ 上页   ',name((i-1)%total)),link('   下页 ▶   ',name((i+1)%total)),link('   工具说明','help')])
  r[folder+name(i)+'.mcfunction']=lines
 print('catalog',len(blocks),'items',total,'pages')
