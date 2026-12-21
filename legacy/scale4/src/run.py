import draw,sys,importlib,json
name=sys.argv[1]
draw.setup(name)
importlib.import_module(name).build()
db=json.load(open('../data/generated/reports/blocks.json'))
for entry in draw.names:
 b,_,s=entry.partition(':')
 d=db.get('minecraft:'+b)
 if not d:print('Unknown',entry);continue
 if s and not any(all(v['properties'].get(k)==w for k,w in (p.split('=')for p in s.split(','))) for v in d['states']):print('Bad state',entry)
for p in draw.sites:print(p)
