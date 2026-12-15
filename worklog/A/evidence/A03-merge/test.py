import subprocess as sp,sys,zipfile,io,tempfile,os,venv
from pathlib import Path
root=Path.cwd()
with tempfile.TemporaryDirectory(dir=root/'tmp') as td:
    cmd=['git','-c','safe.directory='+root.as_posix()]
    for ref in sys.argv[1:]:
        raw=sp.check_output(cmd+['archive','--format=zip',ref])
        zipfile.ZipFile(io.BytesIO(raw)).extractall(td)
    v=Path(td)/'venv'
    venv.EnvBuilder(with_pip=False).create(v)
    (v/'Lib/site-packages/local.pth').write_bytes(b"import sys; sys.path[:0]="+ascii([td+'/src',str(Path(sys.prefix)/'Lib/site-packages')]).encode()+b"\n")
    sys.exit(sp.call([str(v/'Scripts/python.exe'),'-B','-X','utf8','-m','unittest','discover','-s','tests','-v'],cwd=td,env=dict(os.environ,PYTHONPATH=td+'/src',TEMP=td,TMP=td)))
