#!/usr/bin/env python3
"""Convert only MTR ingredient objects listed in a Minecraft 1.21.4 error log."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parent
DEFAULT='Lushan-MTR-Recipes-1.21.4.zip'
MIT='https://github.com/Minecraft-Transit-Railway/Minecraft-Transit-Railway/blob/master/LICENSE'
LICENSE_BLOB='eb50b6cb20ef3615ee196fb0ea443bde1a06b1f7'
RECIPE_ERROR=re.compile(r"Couldn't parse data file 'mtr:([a-z0-9_./-]+)' from 'mtr:recipe/([a-z0-9_./-]+)\.json': DataResult\.Error\[(.*)\]")
IDENTIFIER=re.compile(r'[a-z0-9_.-]+:[a-z0-9_./-]+')
PACK={'pack':{'pack_format':61,'description':'庐山 · MTR 4.1.0-beta.2 配方兼容包 · Java 1.21.4'}}

def require(ok,reason):
    if not ok:raise ValueError(reason)

def broken(log):
    errors={}
    with log.open(encoding='utf-8',errors='replace')as f:
        for line in f:
            m=RECIPE_ERROR.search(line)
            if not m:continue
            name,filename,message=m.groups()
            require(name==filename and not name.startswith('/') and not set(name.split('/'))&{'','.','..'},'Invalid recipe path')
            if 'Map entry ' in message and 'Not a string:' in message:
                kind='minecraft:crafting_shaped'
            elif 'List is too short: 0, expected range [1-9]' in message:
                kind='minecraft:crafting_shapeless'
            else:continue
            require(errors.get(name,kind)==kind,'Conflicting logs for '+name)
            errors[name]=kind
    require(errors,'No matching 1.21.4 ingredient errors in the supplied log')
    return errors

def update(original,kind,counts):
    require(original['type']==kind,'Mismatched recipe type')
    result=original['result']
    require(IDENTIFIER.fullmatch(result['id']) and 1<=result.get('count',1)<=64,'Invalid recipe output')
    def compact(v):
        require(isinstance(v,dict) and set(v.keys())in ({'tag'},{'item'}),'Unexpected ingredient '+str(v))
        key=next(iter(v))
        require(isinstance(v[key],str) and IDENTIFIER.fullmatch(v[key]),'Invalid ingredient '+str(v))
        counts[key]+=1
        return ('#'if key=='tag'else '')+v[key]
    def expand(v):return {'tag':v[1:]}if v.startswith('#')else {'item':v}
    updated=deepcopy(original)
    proof=deepcopy(original)
    if kind=='minecraft:crafting_shaped':
        rows=original['pattern']
        require(1<=len(rows)<=3 and 1<=len(rows[0])<=3 and all(len(row)==len(rows[0])for row in rows),'Bad crafting pattern')
        require(set(''.join(rows))-{' '}==set(original['key']),'Key mismatch')
        updated['key']={k:compact(v)for k,v in original['key'].items()}
        proof['key']={k:expand(v)for k,v in updated['key'].items()}
    elif kind=='minecraft:crafting_shapeless':
        require(1<=len(original['ingredients'])<=9,'Invalid ingredient count')
        updated['ingredients']=[compact(v)for v in original['ingredients']]
        proof['ingredients']=[expand(v)for v in updated['ingredients']]
    else:raise ValueError('Unsupported crafting type')
    require(original==proof and original['result']==updated['result'],'Ingredient round trip failed')
    counts[kind]+=1
    return updated

def encode(data):
    return (json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode()

def build(jar,log,out):
    require(out.suffix=='.zip' and not out.exists(),'Choose an unused output .zip path')
    errors=broken(log)
    counts=Counter()
    files={'pack.mcmeta':encode(PACK),'LICENSE-MTR.txt':(ROOT.parents[1]/'docs/LICENSE-MTR.txt').read_bytes()}
    with ZipFile(jar)as source:
        mod=json.loads(source.read('fabric.mod.json'))
        require((mod['id'],mod['version'],mod['depends']['minecraft'],mod['license'])==
                ('mtr','4.1.0-beta.2','1.21.4','MIT'),'Expected the MIT-licensed MTR Fabric 4.1.0-beta.2 for 1.21.4')
        if 'LICENSE' in source.namelist():files['LICENSE-JAR.txt']=source.read('LICENSE')
        for name,kind in sorted(errors.items()):
            key='data/mtr/recipe/'+name+'.json'
            files[key]=encode(update(json.loads(source.read(key)),kind,counts))
    files['NOTICE.txt']=(
        'Minecraft Transit Railway for Fabric 4.1.0-beta.2 | Minecraft Java 1.21.4\n'
        'MTR by Jonathan Ho, distributed under the MIT License.\n'
        'Official license source '+MIT+'\nGit blob '+LICENSE_BLOB+'\n'
        'The original JAR root license is retained separately when present.\n'
        f'This independent compatibility pack changes only legacy ingredient objects in {len(errors)} recipes.\n'
        'All recipe identifiers, ingredient identities, patterns, and crafting results are preserved.\n'
        'Install only with this version of MTR. Remove the pack when upgrading.\n').encode()
    with ZipFile(out,'x')as z:
        for key,data in files.items():
            info=ZipInfo(key,(2026,1,1,0,0,0))
            info.compress_type=ZIP_DEFLATED
            z.writestr(info,data)
    with ZipFile(out)as z:
        require(z.testzip()is None and set(z.namelist())==set(files),'ZIP verification failed')
        for key,expected in files.items():require(z.read(key)==expected,'Changed entry '+key)
    return {'pack':out.name,'pack_format':61,'recipes':len(errors),**counts,
            'sha256':hashlib.sha256(out.read_bytes()).hexdigest()}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('jar',type=Path)
    parser.add_argument('log',type=Path)
    parser.add_argument('--out',type=Path,default=Path(DEFAULT))
    args=parser.parse_args()
    print(json.dumps(build(args.jar,args.log,args.out),indent=2))
