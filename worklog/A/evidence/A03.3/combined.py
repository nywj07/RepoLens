import subprocess as sp,sys,zipfile,io,tempfile,os,shutil
from pathlib import Path
root=Path.cwd()
with tempfile.TemporaryDirectory(dir=root/'tmp/A03.3') as td:
    for ref,paths in [('71af17b',[]),('5c4fdcd',['src','tests'])]:
        cmd=['git','-c','safe.directory='+root.as_posix()]
        if paths:
            paths=sp.check_output(cmd+['diff','--diff-filter=AM','--name-only','360aa0e',ref,'--',*paths],text=True).splitlines()
        raw=sp.check_output(cmd+['archive','--format=zip',ref,*paths])
        zipfile.ZipFile(io.BytesIO(raw)).extractall(td)
    for file in ['src/repolens/app/pipeline.py','src/repolens/cli.py','tests/acceptance/test_micro_repo.py']:
        shutil.copy(root/file,Path(td)/file)
    import venv
    v=Path(td)/'venv'
    venv.EnvBuilder(with_pip=False).create(v)
    (v/'Lib/site-packages/local.pth').write_bytes(b"import sys; sys.path[:0]="+ascii([td+'/src',str(Path(sys.prefix)/'Lib/site-packages')]).encode()+b"\n")
    sys.exit(sp.call([str(v/'Scripts/python.exe'),'-B','-m','unittest','discover','-s','tests','-v'],cwd=td,env=dict(os.environ,PYTHONPATH=td+'/src',TEMP=td,TMP=td)))

