from pathlib import Path
import tempfile, subprocess, sys, io, zipfile, shutil, sqlite3, os
root=Path.cwd()
with tempfile.TemporaryDirectory(dir='tmp/A03.3',prefix='鑱旇皟 ') as td:
    p=Path(td).resolve()
    for ref, paths in [('360aa0e',['src','tests']),('5c4fdcd',['src/repolens/mining','src/repolens/storage','tests/fixtures/git']),('374d707',['src/repolens/statistics'])]:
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
        assert db.execute('pragma foreign_key_check').fetchall()==[]
        assert db.execute('select checkpoint_seq from analysis_runs').fetchone()==(4,)
        db.row_factory=sqlite3.Row
        result_rows=db.execute('select * from change_summary order by seq').fetchall()
        print([(r['seq'],r['lag3_status'],r['lag3_distance'],r['lag3_mapping_source']) for r in result_rows])
        assert [r['lag3_status'] for r in result_rows]==['hit','not_applicable','censored','not_applicable']
        assert result_rows[0]['lag3_match_sha']==ids['C2']
        assert result_rows[0]['lag3_distance']==1 and result_rows[0]['lag3_mapping_source']=='heuristic'
        for seq in range(5):
            db.row_factory=None
            found=db.execute("select lineage_id,qualified_name,cc from function_intervals i join function_defs d using(analysis_id,local_key) where role='source' and start_seq<=? and (end_seq is null or end_seq>?)",(seq,seq)).fetchall()
            print(seq,found)
            assert len(found)==1
            if seq==0: identity=found[0][0]
            assert found[0]==(identity,'total' if seq<2 else 'subtotal',1 if seq<3 else 2)
    finally: db.close()

    from repolens.storage import writer
    ctx=writer.RunContext(run_id='probe',db_path=p/'out.db')
    def read():
        con=sqlite3.connect(ctx.db_path)
        con.row_factory=sqlite3.Row
        try: return [dict(r) for r in con.execute('select c.*,r.sha from change_summary c join revisions r using(run_id,seq) order by seq')]
        finally: con.close()
    before=read()
    for r in before: print(r['seq'],r['reason'])
    rows=[dict(r,reason=reason) for r,reason in zip(before,[None,'lag3_den=0','censored+lag3_den=0','sync_den=0+lag3_den=0'])]
    writer.save_lag('probe',rows,ctx)
    assert before==read()
    print('repeat unchanged',before==read())
    for r in read(): print(r['seq'],r['reason'])
    for key,change in [('run_id','wrong'),('lag3_match_sha',ids['C3'])]:
        bad=[dict(r) for r in rows]
        bad[0][key]=change
        try: writer.save_lag('probe',bad,ctx)
        except (writer.WriteConsistencyError, ValueError) as e: print(key,'rejected',type(e))
        else: raise AssertionError(key)
        assert before==read()

