from ast import literal_eval
from pathlib import Path

for name in ("acceptance", "all"):
    lines = Path(__file__).with_name(name + ".txt").read_text(encoding="utf-8-sig").splitlines()
    assert "OK" in lines
    i, = [i for i, line in enumerate(lines) if line.startswith("[(1, 1, 0") and "'hit'" in line]
    rows = literal_eval(lines[i])
    chain = literal_eval(lines[i-2])
    assert len(chain) == 5 and len(rows) == 4
    assert all(len(sha) == 40 and (not seq or parent == chain[seq-1][1]) for seq, sha, parent in chain)
    assert rows[0][7] == chain[2][1]
    active = [literal_eval(line)[0] for line in lines[i+1:i+6]]
    assert len({row[0] for row in active}) == 1
    assert [r[2] for r in active] == [1,1,1,2,2]
    print(name, chain, active)
    for k in (1,3):
        pair = sum(r[k]*r[2] for r in rows), sum(r[k] for r in rows)
        assert pair == ((1,3) if k == 1 else (0,1))
        print("source" if k == 1 else "structure", pair)
    states = [r[5] for r in rows]
    hits = states.count("hit")
    lag = hits, hits + states.count("miss"), states.count("censored")
    assert lag == (1,1,1)
    print("Lag-3 hits, eligible, censored", lag)
