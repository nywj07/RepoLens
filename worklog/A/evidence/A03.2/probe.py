from pathlib import Path
import tempfile, subprocess, sys, io, zipfile, shutil, sqlite3, os
root=Path.cwd()
with tempfile.TemporaryDirectory(dir='tmp/A03.2',prefix='联调 ') as td:
    p=Path(td).resolve()
    for ref, paths in [('360aa0e',['src','tests']),('922e88d',['src/repolens/mining','src/repolens/storage','tests/fixtures/git']),('374d707',['src/repolens/statistics'])]:
        raw=subprocess.check_output(['git','-c','safe.directory='+root.as_posix(),'archive','--format=zip',ref,*paths])
        zipfile.ZipFile(io.BytesIO(raw)).extractall(p)
    for f in ['__main__.py','cli.py','app/pipeline.py']:
        shutil.copy(root/'src/repolens'/f,p/'src/repolens'/f)
    sys.path[:0]=[str(p/'src'),str(p)]
    from tests.fixtures.git.build import build_micro_repo
    ids=build_micro_repo(str(p/'micro'))
    print(ids)
    (p/'study.toml').write_text(f"""[study]
id="test"
run_id="probe"
db_path="out.db"
start_utc="2023-01-01T00:00:00Z"
end_utc="2023-02-01T00:00:00Z"
[[repositories]]
id="micro"
path="micro"
ref="{ids['C4']}"
baseline_sha="{ids['B0']}"
""")
    result=subprocess.run([sys.executable,'-B','-m','repolens','run','--config','study.toml','--repo','micro'],cwd=p,env=dict(os.environ,PYTHONPATH=str(p/'src')),capture_output=True,text=True,timeout=120)
    print(result.returncode,result.stdout,result.stderr)
    assert result.returncode==0 and result.stdout.strip()=='probe'
    db=sqlite3.connect((p/'out.db').as_uri()+'?mode=ro',uri=True)
    try:
        rows=db.execute('select seq,S,T,structural_change from change_summary order by seq').fetchall()
        print(rows)
        assert rows==[(1,1,0,0),(2,1,1,0),(3,1,0,1),(4,0,1,0)]
        assert [r[0] for r in db.execute('select sha from revisions order by seq')]==[ids[k] for k in ('B0','C1','C2','C3','C4')]
        print('Git + CLI + SQLite verified')
    finally: db.close()
