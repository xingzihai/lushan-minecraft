"""Read-only audit of a generated pack, its local references and (optional) second game log."""
import argparse,json,hashlib,re
from pathlib import Path
from zipfile import ZipFile
from migrate import DEFAULT,broken,require,PACK

def check(args):
    expected=broken(args.log)
    with ZipFile(args.jar)as src,ZipFile(args.pack)as pack,ZipFile(args.client)as client,ZipFile(args.tags) as tags:
        version=json.loads(client.read('version.json'))
        require((version['id'],version['pack_version']['data'])==('1.21.4',PACK['pack']['pack_format']),'Bad Minecraft version')
        require(json.loads(pack.read('pack.mcmeta'))==PACK,'Pack metadata mismatch')
        paths={f'data/mtr/recipe/{n}.json'for n in expected}
        require(paths=={n for n in pack.namelist()if n.startswith('data/')},'Recipe path mismatch')
        entries=set().union(*(z.namelist()for z in (src,client,tags)))
        refs=set()
        for n in paths:
            obj=json.loads(pack.read(n));original=json.loads(src.read(n))
            refs.add(obj['result']['id'])
            def expand(v):
                refs.add(v)
                return {'tag':v[1:]}if v.startswith('#')else {'item':v}
            if 'ingredients' in obj:obj['ingredients']=[expand(v)for v in obj['ingredients']]
            else:obj['key']={k:expand(v)for k,v in obj['key'].items()}
            require(obj==original,'Unexpected change in '+n)
        for ref in sorted(refs):
            ns,name=ref.removeprefix('#').split(':')
            file=f'data/{ns}/tags/item/{name}.json'if ref.startswith('#')else f'assets/{ns}/items/{name}.json'
            require(file in entries,'Missing resource '+file)
        report={'equivalent_recipes':len(paths),'item_resources':sum(not x.startswith('#')for x in refs),
                'item_tags':sum(x.startswith('#')for x in refs),'source_jar_sha256':hashlib.sha256(args.jar.read_bytes()).hexdigest(),
                'output_sha256':hashlib.sha256(args.pack.read_bytes()).hexdigest()}
        if args.retest:
            def counts(log):
                text=log.read_text(encoding='utf8',errors='replace')
                matched=re.findall(r'Loaded (\d+) recipes',text)
                require(matched,'No completed recipe reload in '+str(log))
                return int(matched[-1]),text.count("Couldn't parse data file 'mtr:")
            before,old_errors=counts(args.log)
            after,new_errors=counts(args.retest)
            report.update({'before_recipes':before,'after_recipes':after,'before_mtr_errors':old_errors,
                           'after_mtr_errors':new_errors,'same_profile_retest_ok':new_errors==0 and after-before==len(paths)})
    return report

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('jar','log','client','tags'):ap.add_argument(n,type=Path)
    ap.add_argument('--pack',type=Path,default=Path(DEFAULT))
    ap.add_argument('--retest',type=Path)
    result=check(ap.parse_args())
    print(json.dumps(result,indent=2))
    if not result.get('same_profile_retest_ok',True):raise SystemExit(2)
