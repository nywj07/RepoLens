from pathlib import Path
import subprocess as sp, tempfile, os, sys, hashlib, zipfile, io, re
root=Path.cwd()
ev=root/'worklog/A/evidence/A03.2'
def git(*args,data=None):
    return sp.check_output(['git','-c','safe.directory='+root.as_posix(),*args],input=data)
assert git('branch','--show-current').strip()==b'feat/a-m1' and git('rev-parse','HEAD').startswith(b'e8e4266')
assert not git('diff','--cached','--name-only')
files=['src/repolens/app/pipeline.py','src/repolens/cli.py','tests/acceptance/test_micro_repo.py']
allfiles=files+['src/repolens/app/pipeline.py']
def hashes():
    return ''.join(hashlib.sha256(Path(f).read_bytes()).hexdigest()+' '+f+'\n' for f in allfiles)
(ev/'before-push.sha256').write_text(hashes())
entry,cli,test=[Path(f).read_text(encoding='utf-8-sig') for f in files]
def cut(s,a,b):
    return s[:s.index(a)]+s[s.index(b,s.index(a)):]
entry=cut(entry,'class _WindowReader','def run_pipeline').replace('ChangeRow, ','').replace(', check_contributions','')
entry=cut(entry,'    reader =','    parent =')
entry=cut(entry,'    start, end','\n    def parse_side')
entry=cut(entry,'        if start is not None:', '        old =')
entry=cut(entry,'        if not rev.is_baseline:', '        parent = rev.sha')
entry=cut(entry,'    _finish_window','    return run_id')
cli=cli.split('    if not hasattr(writer')[0]+'''    ctx = writer.open_run(spec)
    store = SimpleNamespace(apply_revision=partial(writer.apply_revision, ctx=ctx))
    return run_pipeline(spec, miner, store, cochange)
'''
test=test.split('    def test_window_boundaries')[0]
test=cut(test,'            @staticmethod\n            def CochangeSpec','        class Store(MemoryStore):')
test=cut(test,'            def save_lag','            def apply_revision').replace(' + [("window", 4), ("save", 4)]','')
with tempfile.TemporaryDirectory(dir=root/'tmp/A03.2') as d:
    p=Path(d)
    zipfile.ZipFile(io.BytesIO(git('archive','--format=zip','HEAD'))).extractall(p)
    for f,s in zip(files,[entry,cli,test]):
        (p/f).write_bytes((s.rstrip()+'\n').encode())
    env=dict(os.environ,TEMP=d,TMP=d,PYTHONPATH=str(p/'src'))
    sp.run([sys.executable,'-m','venv','--without-pip','env'],cwd=p,env=env,check=True)
    site=p/'env/Lib/site-packages'
    (site/'repolens.pth').write_text("import sys; sys.path.insert(0, "+ascii(str(p/'src'))+")\n",encoding='ascii')
    for name,args,n in [('cli',['tests.acceptance.test_micro_repo'],7),('all',['discover','-s','tests'],80)]:
        r=sp.run([p/'env/Scripts/python.exe','-B','-m','unittest',*args,'-v'],cwd=p,env=env,stdout=sp.PIPE,stderr=sp.STDOUT)
        out=r.stdout.decode('utf8','replace').replace(d,'<isolated>').replace(str(root),'<project>')
        (ev/('push-'+name+'.txt')).write_text(str(args)+' exit='+str(r.returncode)+'\n'+out,encoding='utf8')
        print(out[-450:])
        assert r.returncode==0 and f'Ran {n} tests' in out and out.strip().endswith('OK')
    probe=(ev/'probe.py').read_text().replace("shutil.copy(root/", "shutil.copy(candidate/")
    exec(probe,dict(candidate=p))
    for f in files:
        oid=git('hash-object','-w','--stdin',data=(p/f).read_bytes()).decode().strip()
        git('update-index','--add','--cacheinfo','100644,'+oid+','+f)
assert hashes()==(ev/'before-push.sha256').read_text()
