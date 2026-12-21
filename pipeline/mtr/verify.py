"""Independent, read-only MessagePack checks. Use only with a freshly staged database."""
import argparse, csv, gzip, json, zipfile
from pathlib import Path
from collections import Counter
import msgpack
from prepare import A, material

def require(ok,key):
    if not ok:raise ValueError(key)
def xyz(p):
    return tuple(p[i] for i in 'xyz')
def ends(r):
    return xyz(r['position1']), xyz(r['position2'])
def inside(area,p):
    return all(a<=x<=b for a,b,x in zip(*ends(area),p))
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def run(args):
    root=Path(__file__).resolve().parent
    src=args.stage/'mtr/minecraft/overworld'
    def load(k):
        return [msgpack.unpackb(p.read_bytes(),raw=False) for p in sorted((src/k).glob('*/*')) if p.is_file()]
    day=86_400_000
    now,=load('settings')
    deps={d['name']:d for d in load('depots')}
    lines=set(deps)
    require(lines in [{'R0'},{'R0','C2'},{'R0','C2','W1'}],lines)
    nodes={}
    for lid in sorted(lines):
        batch=read(root/(lid+'-nodes.csv'))
        for n in batch:
            p=tuple(map(int,xyz(n)));require(p not in nodes,p);nodes[p]=n['material']
        if args.civil:
            C=args.civil
            reserve={tuple(map(int,xyz(n))) for n in read(C/(lid+'-air.csv')) if n['material']=='0'}
            require(reserve=={tuple(map(int,xyz(n))) for n in batch},lid+' reserve')
            count=0
            with gzip.open(C/(lid+'-mtr.csv.gz'),'rt',newline='') as f:
                rows=csv.reader(f);next(rows)
                for x,y,z,m in rows:
                    require((int(x),int(y),int(z)) not in reserve,(lid,x,y,z,m))
                    count+=m.startswith('mtr:platform[')
            require(count>0,lid+' platform')
            print(lid,'civil reservations OK',len(reserve),'platform blocks',count)
    tracks=[r for r in read(root/'tracks.csv') if r['line'] in lines]
    rails=load('rails');record={ends(r):r for r in rails}
    require(len(record)==len(rails)==len(tracks),'rail count')
    expected={}
    locations={}
    for t in tracks:
        edge=tuple(tuple(int(t[a+i]) for a in 'xyz') for i in '12')
        r=record[edge]
        require(r['transportMode']=='TRAIN' and r['styles']==['default'],('rail style',edge))
        for i,p in zip('12',edge):
            az=t['angle'+i];expected[p]=material(A.index(az)%8)
            require(r['angle'+i]==az and nodes[p]==expected[p],('node',edge,az))
        require(r['shape']=={'Q':'QUADRATIC','T':'TWO_RADII'}[t['shape']] and r['verticalRadius']==int(t['radius']),('profile',edge))
        mode=t['mode']
        require(r['isPlatform']==(mode=='P') and r['isSiding']==(mode=='D'),('type',edge))
        if mode.isdigit():require((r['speedLimit1'],r['speedLimit2'])==(int(mode),int(mode) if t['line']=='W1' else 0),('speed',edge))
        if mode=='P':locations[edge]=t['station']
    require(nodes==expected,'node layer')
    if len(lines)==3:require({tuple(map(int,xyz(n))):n['material'] for n in read(root/'nodes.csv')}==nodes,'nodes.csv')
    stations=load('stations');require({s['name'] for s in stations}==set(locations.values()),'stations')
    by_id={}
    for p in load('platforms'):
        edge=ends(p)
        linked=[s['name'] for s in stations if all(inside(s,x) for x in edge)]
        require(linked==[locations[edge]],('station bounds',p))
        by_id[p['id']]=edge
    require(set(by_id.values())==set(locations),'platforms')
    rt={r['routeNumber']:r for r in load('routes')}
    yards={s['name']:s for s in load('sidings')}
    if args.jar:
        with zipfile.ZipFile(args.jar) as jar:
            spec=next(c for c in json.loads(jar.read('assets/mtr/mtr_custom_resources.json'))['vehicles'] if c['id']=='sp1900_mini_cab_1')
    for line in ('R0','C2','W1'):
        if line not in lines:continue
        d=deps[line];r=rt[line];s=yards[line+'-D1']
        require(d['routeIds']==[r['id']] and d['lastGeneratedStatus']=='SUCCESSFUL' and d['path'],(line,'path'))
        require(all(inside(d,p) for p in ends(s)) and record[ends(s)]['isSiding'],(line,'yard'))
        require(s['maxVehicles']==1 and len(s['vehicles'])==1 and s['vehicles'][0]['speed']==0,(line,'vehicle'))
        car,=s['vehicleCars'];require(car['vehicleId']=='sp1900_mini_cab_1',(line,'car'))
        if args.jar:
            for k in ['length','width','bogie1Position','bogie2Position','couplingPadding1','couplingPadding2']:
                require(car[k]==spec[k],(line,k))
        platforms=[by_id[p['platformId']] for p in r['routePlatformData']]
        seq=[locations[e] for e in platforms]
        first=[t['station'] for t in tracks if t['line']==line and t['mode']=='P']
        require(seq==first+({'R0':first[:1],'C2':[],'W1':first[::-1]}[line]),(line,seq))
        times=d['realTimeDepartures']
        gaps=Counter((b-a)%day for a,b in zip(times,times[1:]+times[:1]))
        require(d['useRealTime'] and not d['repeatInfinitely'] and min((x-now['lastSimulationMillis'])%day for x in times)==7000,(line,'phase'))
        require(gaps=={'R0':{240000:360},'C2':{540000:160},'W1':{840000:90,900000:12}}[line],(line,gaps))
        print(line, 'stations',' → '.join(seq),'daily',len(times),'gaps(ms)',dict(gaps))
    print('OK',args.stage,'rails',len(rails),'nodes',len(nodes),'stations',len(stations),'platforms',len(by_id),'depots',len(deps))
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('stage',type=Path)
    parser.add_argument('--jar',type=Path)
    parser.add_argument('--civil',type=Path)
    run(parser.parse_args())
