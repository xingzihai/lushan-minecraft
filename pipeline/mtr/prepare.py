"""Build MTR 4 node block overrides + normalized rail rows from engineering tables, outside saves."""
import csv, argparse
from pathlib import Path
from collections import Counter
A = "E SEE SE SSE S SSW SW SWW W NWW NW NNW N NNE NE NEE".split()
ROOT = Path(__file__).resolve().parent / 'inputs'
def get(path):
    with path.open(encoding='utf-8-sig', newline='') as f: return list(csv.reader(f))
def rev(v):return A[(A.index(v)+8)%16]
def data(args):
    for i, *coords, mode in get(args.r0)[1:]:
        name={'平台A':'牯岭街','平台B':'花荫巷'}.get(mode,'')
        yield ['R0',*coords,'P' if name else 'D' if mode=='车库S1' else mode,'Q',0,name]
    for i,*other in get(args.c2):
        if i=='区间编号':continue
        yield ['C2',*other[:7],rev(other[7]),*other[8:12]]
    rows = get(args.w1)
    ls = iter(['花荫巷','听泉北','如琴湖南岸','花径东'])
    for p,q in zip(rows,rows[1:]):
        mode=p[4]; flat=mode in {'D','P'}
        yield ['W1',*p[:4],*q[:3],rev(q[3]),mode,'Q' if flat else 'T',0 if flat else 200,next(ls) if mode=='P' else '']
    if next(ls,None): raise ValueError('W1 platform count')
def material(idx):
    return f'mtr:rail[facing={idx<4},is_22_5={bool(idx&1)},is_45={bool(idx&2)},is_connected=true,waterlogged=false]'.lower()
def write(path,header,rows):
    with path.open('w',encoding='utf-8',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(header); writer.writerows(rows)
def run(args):
    dest=args.dest
    dest.mkdir(parents=True,exist_ok=True)
    lines=['R0','C2','W1']
    edges=list(data(args))
    counts=Counter(e[0] for e in edges)
    if counts!={'R0':16,'C2':35,'W1':19}:raise ValueError(counts)
    nodes={}
    for e in edges:
        line=e[0]
        if e[9] not in ['D','P','20','40','60'] or e[10] not in ['Q','T']:raise ValueError(e)
        for i in (1,5):
            xyz=tuple(int(c) for c in e[i:i+3]); idx=A.index(e[i+3])%8
            if nodes.setdefault(xyz,(idx,line))!=(idx,line):raise ValueError(('conflicting node',xyz,e))
    write(dest/'tracks.csv','line,x1,y1,z1,angle1,x2,y2,z2,angle2,mode,shape,radius,station'.split(','),edges)
    for lid in ['*']+lines:
        rows=[(*p,material(i)) for p,(i,l) in nodes.items() if l==lid or lid=='*']
        write(dest/('nodes.csv' if lid=='*' else f'{lid}-nodes.csv'),['x','y','z','material'],rows)
        print(lid, 'nodes',len(rows),'rails',counts[lid] if lid!='*' else len(edges))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--r0',type=Path,default=ROOT/'R0-rails.csv')
    p.add_argument('--c2',type=Path,default=ROOT/'C2-节点.csv')
    p.add_argument('--w1',type=Path,default=ROOT/'W1.trial')
    p.add_argument('--dest',type=Path,default=Path('.'))
    run(p.parse_args())
