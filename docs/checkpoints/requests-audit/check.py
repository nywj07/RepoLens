"""Independent Requests labels, read only after fixing the Git evidence."""
import json
from pathlib import Path
import sqlite3
import sys


def check(database):
    here = Path(__file__).parent
    sample = json.loads((here / "sample.json").read_bytes())
    expected = [line.split("|") for line in (here/"independent.md").read_text(
        encoding="utf8").splitlines() if line.startswith("|")][2:]
    db = sqlite3.connect(database.resolve().as_uri()+"?mode=ro", uri=True)
    try:
        def seq(sha):
            (value,), = db.execute("SELECT seq FROM revisions WHERE sha=?", (sha,))
            return value

        month = seq(sample["sha"])
        move = seq(sample["move"])
        assert seq(sample["parent"]) == move-1
        assert db.execute("SELECT seq FROM snapshots WHERE month='2023-08'").fetchone() == (month,)
        differences = []
        for ref, label in zip(sample["sample"], expected, strict=True):
            path, name, start, end = ref
            assert name == label[1]
            row, = db.execute("""
                SELECT params,sloc,depth,cc,has_docstring,annotated_params,
                       has_return_annotation,fully_annotated,lineage_id,start_seq
                FROM function_intervals JOIN function_defs USING(analysis_id,local_key)
                WHERE path=? AND qualified_name=? AND start_line=? AND end_line=?
                  AND start_seq<=? AND (end_seq IS NULL OR end_seq>?)
            """, (path,name,start,end,month,month))
            hits = sorted(r[0] for r in db.execute(
                "SELECT rule_id FROM smell_hits WHERE lineage_id=? AND start_seq=?",row[-2:]))
            print(name, row, hits)
            if row[:8] != (*map(int,label[2:7]),0,0,0) or hits != label[7].split():
                differences.append(name)
            (old,), = db.execute("""SELECT lineage_id FROM function_intervals
                JOIN function_defs USING(analysis_id,local_key)
                WHERE path=? AND qualified_name=? AND start_line=? AND end_seq=?""",
                (path[4:],name,start,move))
            edge = db.execute("""SELECT old_path,new_path,structural_change,flags_json
                FROM function_events WHERE seq=? AND lineage_id=?""",(move,old)).fetchall()
            print(old,edge)
            if (old != row[-2] or len(edge) != 1 or edge[0][:3] != (path[4:],path,0)
                    or json.loads(edge[0][3]) != ["path_changed"]):
                differences.append(name+" move")
        doc = seq("d58d8aa2f45c3575268d6d5250745ef69f9cf8b7")
        edge, = db.execute("""SELECT flags_json,structural_change,lineage_id FROM function_events e
            JOIN function_defs a ON a.analysis_id=e.old_analysis_id AND a.local_key=e.old_local_key
            JOIN function_defs b ON b.analysis_id=e.new_analysis_id AND b.local_key=e.new_local_key
            WHERE seq=? AND a.qualified_name=b.qualified_name AND a.qualified_name='Session.request'
            AND a.start_line=500 AND b.start_line=500""",(doc,))
        print("Session.request", edge)
        if edge[1] != 0 or json.loads(edge[0]) != ["doc_changed"]:
            differences.append("Session.request")
        print("differences", differences)
        if differences:
            raise ValueError(differences)
    finally:
        db.close()


if __name__ == "__main__":
    check(Path(sys.argv[1]))
