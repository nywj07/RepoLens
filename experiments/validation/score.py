"""Edge scores against independent labels. None denotes an undecidable group."""


def ratio(a, b):
    return a/b if b else None


def score_links(gold, pred):
    """Score either a single edge set or mappings keyed by sample ID."""
    if not isinstance(gold, dict):
        gold, pred = {0: gold}, {0: pred}
    if set(gold) != set(pred):
        raise ValueError("prediction IDs differ from sample IDs")
    tp = fp = fn = exact = decided = 0
    for key, expected in gold.items():
        if expected is None:
            continue
        actual = set(pred[key])
        target = set(expected)
        decided += 1
        exact += actual == target
        tp += len(target & actual)
        fp += len(actual - target)
        fn += len(target - actual)
    return dict(tp=tp, fp=fp, fn=fn, decided=decided, undecidable=len(gold)-decided,
                exact=exact, accuracy=ratio(exact, decided), precision=ratio(tp, tp+fp),
                recall=ratio(tp, tp+fn), f1=ratio(2*tp, 2*tp+fp+fn))
