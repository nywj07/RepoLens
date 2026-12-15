import subprocess as sp,sys,zipfile,io,tempfile,os
from pathlib import Path
root=Path.cwd()
with tempfile.TemporaryDirectory(dir=root/'tmp/A03.3') as td:
    raw=sp.check_output(['git','-c','safe.directory='+root.as_posix(),'archive','--format=zip','5c4fdcd'])
    zipfile.ZipFile(io.BytesIO(raw)).extractall(td)
    sys.exit(sp.call([sys.executable,'-B','-m','unittest','discover','-s','tests','-v'],cwd=td,env=dict(os.environ,PYTHONPATH=td+'/src',TEMP=td,TMP=td)))

