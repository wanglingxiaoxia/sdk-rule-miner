#!/usr/bin/env python3
from pathlib import Path
from collections import defaultdict,Counter
import argparse, subprocess,os,sys,json
parser=argparse.ArgumentParser(description="Mine candidate leading guard rules from public Kotlin functions. No repository edits.")
parser.add_argument('target',type=Path,help='one Kotlin file or source tree')
parser.add_argument('--json',action='store_true')
a=parser.parse_args()
base=a.target.resolve()
if not base.exists():parser.error('Source path does not exist')
files=[base] if base.is_file() else sorted(p for p in base.rglob("*.kt") if "build" not in p.relative_to(base).parts and not p.is_symlink())
if not files or any(p.suffix!='.kt' or '\n' in str(p) or '\t' in str(p) for p in files):parser.error('Select .kt input')
cache=Path(os.environ.get("GRADLE_USER_HOME",Path.home()/".gradle"))/"caches/modules-2/files-2.1"
cp=[]
for coordinate in Path(__file__).with_name('dependencies.txt').read_text().splitlines():
    if not coordinate.strip():
        continue
    group, artifact, ver = coordinate.strip().split(':')
    jars = sorted((cache / group / artifact / ver).glob('*/' + artifact + '-' + ver + '.jar'))
    if not jars:
        parser.error('Missing ' + coordinate + '. Run gradle prepareMiner in the sdk-rule-miner directory.')
    cp.append(str(jars[0]))
scopes=defaultdict(list)
for start in range(0,len(files),160):
    cmd=['java','-cp',os.pathsep.join(cp),str(Path(__file__).with_name('GuardScan.java').resolve())]+[str(f) for f in files[start:start+160]]
    res=subprocess.run(cmd,stdout=subprocess.PIPE,text=True)
    if res.returncode:sys.exit(res.returncode)
    for row in res.stdout.splitlines():
        if row.startswith('@file\t'):
            source=Path(row[6:]);continue
        scope,name,line,*guards=row.split('\t')
        entry=dict(method=name,source=str(source),line=int(line),guards=guards)
        scopes[(str(source),scope)].append(entry)
out=[]
for (source,scope),methods in scopes.items():
    for rule,num in Counter(g for m in methods for g in sorted(set(m['guards']))).most_common():
        if num<2:continue
        out.append(dict(scope=scope,source=source,guard=rule,
                        matches=[m for m in methods if rule in m['guards']],
                        inspect=[m for m in methods if rule not in m['guards']]))
if a.json:print(json.dumps(dict(files=len(files),candidates=out),ensure_ascii=False,indent=2))
else:
    print(f'# Kotlin 入口检查候选（扫描 {len(files)} 个文件，发现 {len(out)} 组重复写法）')
    print('\n仅比较同一文件同一类中有函数体的显式或默认公开函数。未匹配可能是有意例外、委托检查、不同写法或无关接口，不能据此判错。')
    for candidate in out:
        print('\n##',candidate['scope'],'\n\n来源',candidate['source'])
        print('\n重复条件与动作 `'+candidate['guard']+'`')
        for k,label in [('matches','直接匹配'),('inspect','待核对，不能自动补条件')]:
            methods=candidate[k]
            print('\n'+label+f'（{len(methods)}） '+', '.join(m['method']+'@L'+str(m['line']) for m in methods))
