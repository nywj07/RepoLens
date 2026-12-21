"""Compare locked Git references with the active intervals across each revision."""
import json
from hashlib import sha256

from .compare_metrics import connect
from .sample import HERE, requests_samples
from .score import ratio, score_links


def evaluate():
    payload = (HERE/"reference-links.json").read_bytes().replace(b"\r\n", b"\n")
    if sha256(payload).hexdigest() != "f9841c9a28575afe5b187519e7c810050cca543050e4e5659decdb9cb8cd74e6":
        raise ValueError("reference changed")
    old_labels = requests_samples()["groups"]
    gold, pred, details = {}, {}, []
    eligible = abstain = no_candidates = 0
    for group in json.loads(payload):
        uid = group["id"]
        if uid in gold:
            raise ValueError(uid)
        edges = group["edges"]
        gold[uid] = None if edges is None else set(map(tuple, edges))
        if uid in old_labels and gold[uid] != set(map(tuple, old_labels[uid]["edges"])):
            raise ValueError("M2 mismatch")
        pred[uid] = set()
        with connect(group["repo"]) as db:
            (seq,), = db.execute("SELECT seq FROM revisions WHERE sha=? AND first_parent=?",
                                 (group["sha"], group["parent"]))
            for d in group["decisions"]:
                a = d["anchor"]
                (identity,), = db.execute("""SELECT lineage_id FROM function_intervals
                    JOIN function_defs USING(analysis_id,local_key)
                    WHERE path=? AND start_line=? AND start_seq<? AND (end_seq IS NULL OR end_seq>=?)""",
                    (a["path"], a["line"], seq, seq))
                targets = db.execute("""SELECT path,start_line FROM function_intervals
                    JOIN function_defs USING(analysis_id,local_key)
                    WHERE lineage_id=? AND start_seq<=? AND (end_seq IS NULL OR end_seq>?)""",
                    (identity, seq, seq)).fetchall()
                methods = db.execute("""SELECT match_method,candidate_count FROM function_events e
                    JOIN function_defs d ON d.analysis_id=e.old_analysis_id AND d.local_key=e.old_local_key
                    WHERE seq=? AND old_path=? AND d.start_line=?""", (seq,a["path"],a["line"])).fetchall()
                for path, line in targets:
                    pred[uid].add((a["path"], a["line"], path, line))
                if d["candidates"]:
                    eligible += 1
                    if not targets and any(method=="ambiguous" for method, _ in methods):
                        abstain += 1
                else:
                    no_candidates += 1
                details.append(dict(id=uid, path=a["path"], line=a["line"], methods=methods,
                                    targets=targets, candidate_count=len(d["candidates"])))
    summary = score_links(gold, pred)
    errors = [dict(id=uid, missing=sorted(edges-pred[uid]), extra=sorted(pred[uid]-edges))
              for uid, edges in gold.items() if edges is not None and edges != pred[uid]]
    return dict(summary=summary, abstain=abstain, eligible=eligible, no_candidates=no_candidates,
                abstention_rate=ratio(abstain,eligible), errors=errors, details=details)


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
