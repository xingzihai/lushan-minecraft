"""Generate static Fabric blocks for a 4 by 4 by 4 catalog, ordered x + 4*z + 16*y."""
import json, zipfile, re, sys, collections
from pathlib import Path
V='0.1.0'
N='lushan_quarters'
out=Path('out/Lushan-Quarters-'+V+'+1.21.4.jar')
d=json.loads(Path(sys.argv[1] if len(sys.argv)>1 else 'shapes.json').read_text())
p=d['palette']
p={k:({'texture':v} if isinstance(v,str) else v) for k,v in p.items()}
shapes=d['shapes']
layers=['solid','cutout','translucent']
titles={}
def example(name,title,f):
    assert name not in shapes
    shapes[name]=[f(x,y,z) for y in range(4) for z in range(4) for x in range(4)]
    titles[name]=title
p['@s']={'texture':'minecraft:block/polished_andesite'}
p['@g']={'texture':'minecraft:block/mossy_stone_bricks'}
p['@w']={'texture':'minecraft:block/spruce_planks'}
p['@b']={'texture':'minecraft:block/deepslate_tiles'}
for direction,fn in [('east',lambda x,z:x),('west',lambda x,z:3-x),('south',lambda x,z:z),('north',lambda x,z:3-z)]:
    example('tread_'+direction,'青石小阶 · 升向'+dict(east='东',west='西',south='南',north='北')[direction],
        lambda x,y,z:'@s' if y==fn(x,z) else '@g' if y<fn(x,z) else None)
example('curb','青石路缘',lambda x,y,z:'@s' if y==0 else '@b' if z==3 and y==1 else None)
example('garden_rail','松木花栏',lambda x,y,z:'@g' if y==0 and z>=2 else '@w' if z==3 and (y==3 or x%2==0) else None)
example('bench','林下长凳',lambda x,y,z:'@w' if (y==1 and z>0 or z==3 and y>1) else '@b' if x in (0,3) and y==0 and z>=1 else None)
example('step','青石薄板',lambda x,y,z:'@s' if y==0 else None)
def volumes(a):
    v={}
    for i,k in enumerate(a):
        if k is None:continue
        x,y,z=i%4,i//16,(i%16)//4;m=p[k];b=m.get('base',0);h=m.get('height',1)
        assert 0<=b and h>0 and b+h<=1 and b in (0,.5) and h in (.5,1)
        for t in range(int(b*2),int((b+h)*2)): v[x,2*y+t,z]=k
    return v
def merge(v):
    v=v.copy()
    while v:
        x,y,z=next(iter(v)); m=v[x,y,z]
        e=x+1
        while v.get((e,y,z))==m:e+=1
        n=z+1
        while all(v.get((i,y,n))==m for i in range(x,e)):n+=1
        h=y+1
        while all(v.get((i,h,j))==m for i in range(x,e) for j in range(z,n)):h+=1
        for i in range(x,e):
            for j in range(z,n):
                for k in range(y,h):del v[i,k,j]
        yield m,(x,y,z,e,h,n)
def encoded(v,kind):
    return ','.join(''.join(map(str,box)) for _,box in merge({pos:1 for pos,k in v.items() if p[k].get(kind,True)})) or '-'
def make_model(v):
    tx={}
    elements=[]
    faces={ 'west':(-1,0,0),'east':(1,0,0),'north':(0,0,-1),'south':(0,0,1),'up':(0,1,0),'down':(0,-1,0)}
    for m,box in merge(v):
        a,b,c,i,j,k=box
        element={'from':[4*a,2*b,4*c],'to':[4*i,2*j,4*k],'faces':{}}
        spec=p[m]
        for face,(dx,dy,dz) in faces.items():
            # Delete faces buried within the same volume or behind opaque material.
            def interval(lo,hi,t):
                return range(lo,hi) if not t else (lo-1,) if t<0 else (hi,)
            adj=[v.get((x,y,z)) for x in interval(a,i,dx) for y in interval(b,j,dy) for z in interval(c,k,dz)]
            if all(r is not None and (r==m or spec.get('alpha','solid')=='solid' and p[r].get('alpha','solid')=='solid') for r in adj):continue
            tex=spec.get(face,spec.get('top' if dy==1 else 'bottom' if dy==-1 else 'side',spec['texture']))
            key=tx.setdefault(tex,'t'+str(len(tx)))
            part={'texture':'#'+key}
            if (a==0 and dx<0 or i==4 and dx>0 or b==0 and dy<0 or j==8 and dy>0 or c==0 and dz<0 or k==4 and dz>0):
                part['cullface']=face
            element['faces'][face]=part
        if element['faces']:elements.append(element)
    return {'parent':'minecraft:block/block','textures':{'particle':next(iter(tx)),**{v:k for k,v in tx.items()}},'elements':elements}
z=zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=5)
def put(name,s):
    entry=zipfile.ZipInfo(str(name),(2026,1,1,0,0,0));entry.compress_type=zipfile.ZIP_DEFLATED
    z.writestr(entry,json.dumps(s,ensure_ascii=False,separators=(',',':')) if isinstance(s,dict) else s)
for f in sorted(Path('build/classes/org/lushan/quarters').glob('*.class')):put(f.relative_to('build/classes'),f.read_bytes())
put('fabric.mod.json',{'schemaVersion':1,'id':N,'version':V,'name':'Lushan Quarters · 庐山小方块','description':'Metre-scale static voxel catalog for the independent Lushan test map.','environment':'*','entrypoints':{'main':['org.lushan.quarters.Quarters'],'client':['org.lushan.quarters.Visual']},'depends':{'fabricloader':'>=0.16.10','minecraft':'1.21.4','java':'>=21','fabric-api':'*'}})
registry=[];lang={};en={};counts=collections.Counter();elements=0
a='assets/'+N+'/'
data='data/'+N+'/'
for k,row in sorted(shapes.items()):
    assert re.fullmatch('[a-z0-9_]+',k) and len(row)==64
    v=volumes(row)
    assert v
    light=max(p[m].get('light',0) for m in set(v.values()))
    assert isinstance(light,int) and 0<=light<=15
    layer=max((p[m].get('alpha','solid') for m in set(v.values())),key=layers.index)
    registry.append(f"{k} {layer} {light} {encoded(v,'outline')} {encoded(v,'collision')}")
    counts[layer]+=1
    full=N+':'+k; model=N+':block/'+k
    obj=make_model(v);elements+=len(obj['elements'])
    put(a+'models/block/'+k+'.json',obj)
    put(a+'blockstates/'+k+'.json',{'variants':{'':{'model':model}}})
    put(a+'items/'+k+'.json',{'model':{'type':'minecraft:model','model':model}})
    put(data+'loot_table/blocks/'+k+'.json',{'type':'minecraft:block','pools':[{'rolls':1,'entries':[{'type':'minecraft:item','name':full}],'conditions':[{'condition':'minecraft:survives_explosion'}]}]})
    lang['block.'+N+'.'+k]=titles.get(k,'庐山组合 · '+k)
    en['block.'+N+'.'+k]='Lushan · '+k.replace('_',' ').title()
put('lushan_quarters.catalog','\n'.join(registry)+'\n')
put(a+'lang/zh_cn.json',lang)
put(a+'lang/en_us.json',en)
put(data+'function/kit.mcfunction',''.join('give @s '+N+':'+name+' 4\n' for name in titles))
layout={(0,2):'step',(1,2):'tread_east',(2,2):'tread_west',(3,2):'step',(0,3):'curb',(1,3):'bench',(2,3):'bench',(3,3):'garden_rail'}
place=''.join(f'setblock ~{x} ~ ~{z} {N}:{name} keep\n' for (x,z),name in layout.items())
check=''.join(f'execute unless block ~{x} ~{dy} ~{z} minecraft:air run return fail\n' for x,z in layout for dy in range(3))
put(data+'function/sample.mcfunction',check+place)
z.close()
print(out,dict(counts),len(shapes),'blocks',elements,'model elements')
