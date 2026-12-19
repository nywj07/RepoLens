import sqlite3, json, sys, tempfile, shutil, time
from pathlib import Path
from contextlib import closing
root=Path.cwd()
folder=root/'docs/checkpoints/requests-v2'
m=json.loads((folder/'manifest.json').read_bytes())
source=folder
with tempfile.TemporaryDirectory() as tmp:
    target=Path(tmp)/'.repolens'/m['study_id']/'requests/full'
    target.mkdir(parents=True)
    for name in ['config.resolved.toml','effective.json','freeze.json','first-parent.txt']:
        shutil.copyfile(source/name,target/name)
    (target/'code-sha.txt').write_text(m['code_sha'])
    shutil.copyfile(Path(sys.argv[1]),target/'analysis.sqlite')
    with closing(sqlite3.connect(target/'analysis.sqlite')) as db:
        counts=db.execute("""select sum(S*T),sum(S),sum(lag3_status='hit'),
        sum(lag3_status in ('hit','miss')) from change_summary join revisions using(run_id,seq)
        where strftime('%Y-%m',bucket_time,'unixepoch')='2023-08'""").fetchone()
        if counts != (1,3,1,2):
            raise ValueError(counts)
        print("August 2023", counts)
        # Only the disposable copy gets a fresh artifact registry. Environment-specific
        # manifest and figure hashes can differ across Python versions.
        db.execute('DELETE FROM artifacts WHERE run_id=?', (m['run_id'],))
        db.commit()
    start=time.perf_counter()
    from contextlib import chdir
    from repolens.cli import main
    with chdir(tmp):
        if main(['export','--study',m['study_id'],'--repo','requests','--out','package']):
            raise ValueError('export failed')
    print('export seconds',time.perf_counter()-start)
    for p in folder.glob('*.csv'):
        if p.read_bytes() != (Path(tmp)/'package'/p.name).read_bytes():
            raise ValueError(p.name)
    print('7 CSV byte identical')
