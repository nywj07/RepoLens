import ast,random,subprocess,json
from pathlib import Path
def git(*args):
    return subprocess.check_output(['git','-C','repos/requests',*args]).decode()
root=Path("tmp/requests-audit")
root.mkdir(exist_ok=True, parents=True)
move='d63e94f552ebf77ccf45d97e5863ac46500fa2c7'
parent=git('rev-parse',move+'^1').strip()
sha=git('rev-list','--first-parent','-1','--before=2023-09-01T00:00:00Z','76dfda3dbbe33933fa68700320ad889a3b97aa6a').strip()
pool=[[] for i in range(5)]
for path in git('ls-tree','-r','--name-only',sha,'src/requests').splitlines():
    if not path.endswith('.py'):continue
    raw=git('show',sha+':'+path)
    tree=ast.parse(raw)
    for scope in [tree]+[n for n in tree.body if isinstance(n,ast.ClassDef)]:
        for n in scope.body:
            if not isinstance(n,ast.FunctionDef) or n.name=='to_native_string': continue
            name=('' if scope is tree else scope.name+'.')+n.name
            span=n.end_lineno-n.lineno+1
            group=0 if span<=5 else 1 if span<=12 else 2 if span<=20 else 3 if span<=40 else 4
            pool[group].append((path,name,n.lineno,n.end_lineno))
r=random.Random(20261216)
picked=[r.choice(sorted(p)) for p in pool]
print(sha,parent,[len(p) for p in pool])
lines=[]
for path,name,start,end in picked:
    old=path[4:]
    blobs=[git('rev-parse',c+':'+p).strip() for c,p in [(parent,old),(move,path),(sha,path)]]
    lines.append(f'{path} {name} {blobs}')
    raw=git('show',sha+':'+path).splitlines()
    lines.extend(f'{i} {raw[i-1]}' for i in range(start,end+1))
(root/'raw.txt').write_text('\n'.join(lines),encoding='utf8')
(root/'sample.json').write_text(json.dumps(dict(sha=sha,parent=parent,move=move,sample=picked),indent=2))
print('\n'.join(lines))
