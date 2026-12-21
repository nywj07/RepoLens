"""Rebuild cohorts from SQLite and recompute rank correlation independently."""
from collections import Counter
from datetime import datetime, UTC
import json
from math import isclose
from statistics import correlation, median

from .compare_metrics import connect
from .draw import BASE, REPOS
from .audit_m3 import require, rows, load


def average_ranks(values):
    positions = {}
    below = 0
    for value, n in sorted(Counter(values).items()):
        positions[value] = below+(n+1)/2
        below += n
    return [positions[v] for v in values]


def estimate(pairs, complete=True):
    if not complete:
        return None, "incomplete"
    if len(pairs) < 30:
        return None, "n_lt_30"
    x, y = zip(*pairs)
    if min(x) == max(x) or min(y) == max(y):
        return None, "constant"
    return correlation(average_ranks(x), average_ranks(y)), None


def cohort(db, start, stop):
    def last(t):
        return db.execute("SELECT max(seq) FROM revisions WHERE bucket_time<?", (t,)).fetchone()[0]
    a, b = last(start), last(stop)
    n, good = db.execute("""SELECT count(*),sum(status='ok') FROM file_intervals
        LEFT JOIN blob_analysis USING(analysis_id)
        WHERE role='source' AND start_seq<=? AND (end_seq IS NULL OR end_seq>?)""", (a,a)).fetchone()
    require(n and good/n >= .95, "invalid starting coverage")
    data = {}
    for uid, cc, size, path in db.execute("""SELECT lineage_id,cc,sloc,path FROM function_intervals
        JOIN function_defs USING(analysis_id,local_key)
        WHERE role='source' AND start_seq<=? AND (end_seq IS NULL OR end_seq>?)""", (a,a)):
        require(uid not in data, "duplicate identity")
        data[uid] = [cc, size, set(), "", path[:-3].replace("/", ".")]
    for seq, uid, method, change, path in db.execute("""SELECT seq,lineage_id,match_method,
            structural_change,new_path FROM function_events WHERE seq>? AND seq<=?
            ORDER BY seq,event_no""", (a,b)):
        if uid not in data:
            if uid and method == "added" and db.execute("""SELECT 1 FROM file_intervals
                    WHERE path=? AND role='source' AND start_seq<=?
                    AND (end_seq IS NULL OR end_seq>?)""", (path,seq,seq)).fetchone():
                data[uid] = [None,None,set(),"added",""]
            continue
        item = data[uid]
        if item[3]:
            continue
        if method in ("deleted","ambiguous","gap"):
            item[3] = method
        elif change is None:
            item[3] = "incomplete"
        elif change:
            item[2].add(seq)
    return data


def rebuild(repo):
    base = BASE/"requests-v2" if repo=="requests" else BASE/"A07"/repo
    exported = rows(base/"quarterly_functions.csv")
    reference = load(base/"summary.json")["quarters"]
    expected = {(r["quarter"],r["stratum"]):r for r in reference}
    require(len(expected) == len(reference) == 60, "strata")
    boundaries = [datetime(2023+i//4,1+3*(i%4),1,tzinfo=UTC).timestamp() for i in range(13)]
    result, counts = [], Counter()
    with connect(repo) as db:
        for i,(start,stop) in enumerate(zip(boundaries,boundaries[1:])):
            label = f"{2023+i//4}Q{i%4+1}"
            data = cohort(db, start, stop)
            records = [r for r in exported if r["quarter"] == label]
            require(len(data)==len(records) and set(data)=={r["lineage_id"] for r in records},
                    (repo,label,"membership"))
            for row in records:
                cc, size, seqs, reason, module = data[row["lineage_id"]]
                values = [str(cc or ""), str(size or ""), str(len(seqs)) if cc else "",
                          str(int(not reason)), reason, module]
                actual = [row[k] for k in ("start_cc","start_sloc","modifications","included","reason","module")]
                require(actual == values, (repo,label,row["lineage_id"],values,actual))
                counts[reason or "included"] += 1
                if not reason and not seqs:
                    counts["included_zero"] += 1
                if reason=="deleted":
                    counts["modifications_before_deletion"] += len(seqs)
            for band, low, high in (("all",0,0),("1-10",1,10),("11-30",11,30),
                                    ("31-60",31,60),("61+",61,float("inf"))):
                items = [r for r in data.values() if not low or (r[1] and low<=r[1]<=high)]
                pairs = [(cc,len(s)) for cc,_,s,why,_ in items if not why]
                exclusions = Counter(r[3] for r in items if r[3])
                rho, reason = estimate(pairs, not exclusions["incomplete"])
                ref = expected[label,band]
                require((len(pairs), reason, exclusions)==(ref["n"],ref["reason"],ref["exclusions"])
                        and (rho == ref["rho"] or (rho is not None and ref["rho"] is not None
                             and isclose(rho,ref["rho"],abs_tol=1e-12,rel_tol=0))), (repo,label,band))
                result.append(dict(quarter=label, stratum=band, n=len(pairs), rho=rho, reason=reason))
    valid = [r["rho"] for r in result if r["rho"] is not None and r["stratum"]=="all"]
    return dict(counts=counts, valid_quarters=len(valid), positive=sum(v>0 for v in valid),
                negative=sum(v<0 for v in valid), median=median(valid) if valid else None,
                unavailable=Counter(r["reason"] for r in result if r["reason"]), strata=result)


if __name__ == "__main__":
    print(json.dumps({repo:rebuild(repo) for repo in REPOS}, indent=2))
