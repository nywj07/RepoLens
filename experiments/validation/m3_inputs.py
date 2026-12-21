"""A07.2 local preparation only. No Git collection or study registration."""
import json
from copy import deepcopy
from pathlib import Path
import re
import tomllib

from repolens.analysis.cst_features import CST_KEY
from repolens.analysis.parser import ParserRules
from repolens.app.preflight import _digest
from repolens.app.study import load_config


def prepare(spec, mapping, refs, frozen):
    common = {k: v for k, v in spec.items() if k not in ("repositories", "effective_map")}
    if (_digest(common) != refs["common_digest"] or spec["study"]["id"] != refs["study_id"]
            or refs["study_id"] != frozen["study_id"] or _digest(spec) != frozen["config_digest"]):
        raise ValueError("Requests configuration or common policy changed")
    if frozen["parser_key"] != ParserRules().parser_key or frozen["cst_key"] != CST_KEY:
        raise ValueError("parser version changed")
    candidates = {}
    for repo in ("flask", "click"):
        ref = refs["refs"][repo]
        if not re.fullmatch("[0-9a-f]{40}", ref):
            raise ValueError(f"{repo}: full reference required")
        if mapping.get(repo) != {"source": {}, "test": {}}:
            raise ValueError(f"{repo}: expected reviewed empty C05.2 overrides")
        cfg = deepcopy(common)
        cfg["repositories"] = [dict(id=repo, ref=ref, source_roots=[repo+"/", "src/"+repo+"/"],
                                    test_roots=["tests/"])]
        cfg["effective_map"] = {repo: deepcopy(mapping[repo])}
        candidates[repo] = dict(config=cfg, candidate_digest=_digest(cfg))
    return candidates


def inspect_inputs(root):
    base = root / "docs/checkpoints"
    frozen = json.loads((base / "requests-v2/freeze.json").read_bytes())
    refs = json.loads((base / "M3-refs.json").read_bytes())
    spec = load_config(root / "configs/study.toml")
    mapping = tomllib.loads((root / "configs/module_map.toml").read_text(encoding="utf8"))
    candidates = prepare(spec, mapping, refs, frozen)
    return dict(status="pending", common_digest=refs["common_digest"], candidates=candidates,
                remaining=["B06.3 independent history, baseline, tip and root verification",
                           "C05.2 reconcile mapping evidence with verified roots"])


if __name__ == "__main__":
    print(json.dumps(inspect_inputs(Path(".")), indent=2))
    raise SystemExit(2)
