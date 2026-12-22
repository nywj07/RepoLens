#!/usr/bin/env python3
"""C·25 independent recheck of the A08 30-group link evaluation.

Recomputes group exact accuracy, TP/FP/FN, precision, recall, F1 and the
abstention rate from the frozen reference labels and the per-decision audit
details. Does not import the A-side score/link-audit implementation.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VALIDATION = ROOT / "experiments" / "validation"
EXPECTED_REFERENCE_SHA256 = "f9841c9a28575afe5b187519e7c810050cca543050e4e5659decdb9cb8cd74e6"


def ratio(a: int, b: int) -> float | None:
    return a / b if b else None


def recompute() -> dict[str, object]:
    reference_bytes = (VALIDATION / "reference-links.json").read_bytes().replace(b"\r\n", b"\n")
    reference_sha = hashlib.sha256(reference_bytes).hexdigest()
    if reference_sha != EXPECTED_REFERENCE_SHA256:
        raise ValueError("reference-links.json sha256 mismatch")
    reference = json.loads(reference_bytes.decode("utf-8"))
    audit = json.loads((VALIDATION / "link-audit.json").read_text(encoding="utf-8"))
    selection = json.loads((VALIDATION / "selection.json").read_text(encoding="utf-8"))

    details_by_id: dict[str, list[dict]] = {}
    for detail in audit["details"]:
        details_by_id.setdefault(detail["id"], []).append(detail)

    gold: dict[str, set[tuple[str, int, str, int]] | None] = {}
    predicted: dict[str, set[tuple[str, int, str, int]]] = {}
    exact = decided = tp = fp = fn = 0
    eligible = abstain = no_candidates = 0
    groups = []

    for group in reference:
        uid = group["id"]
        if uid in gold:
            raise ValueError(f"duplicate group id: {uid}")
        decisions = group["decisions"]
        details = details_by_id.get(uid, [])
        if len(details) != len(decisions):
            raise ValueError(f"{uid}: decision/detail length mismatch")
        gold_edges = None if group["edges"] is None else {
            tuple(edge) for edge in group["edges"]
        }
        gold[uid] = gold_edges
        pred: set[tuple[str, int, str, int]] = set()
        for decision, detail in zip(decisions, details):
            anchor = decision["anchor"]
            if (detail["path"], detail["line"]) != (anchor["path"], anchor["line"]):
                raise ValueError(f"{uid}: anchor mismatch")
            if detail["candidate_count"] != len(decision["candidates"]):
                raise ValueError(f"{uid}: candidate count mismatch")
            for target_path, target_line in detail["targets"]:
                pred.add((anchor["path"], anchor["line"], target_path, target_line))
            if decision["candidates"]:
                eligible += 1
                if not detail["targets"] and any(
                    method == "ambiguous" for method, _ in detail["methods"]
                ):
                    abstain += 1
            else:
                no_candidates += 1
        predicted[uid] = pred

        if gold_edges is None:
            groups.append({"id": uid, "undecidable": True, "exact": None})
            continue
        decided += 1
        is_exact = pred == gold_edges
        exact += is_exact
        tp += len(gold_edges & pred)
        fp += len(pred - gold_edges)
        fn += len(gold_edges - pred)
        groups.append({
            "id": uid,
            "undecidable": False,
            "exact": is_exact,
            "missing": sorted(gold_edges - pred),
            "extra": sorted(pred - gold_edges),
        })

    summary = {
        "tp": tp, "fp": fp, "fn": fn,
        "decided": decided, "undecidable": len(reference) - decided,
        "exact": exact, "accuracy": ratio(exact, decided),
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
    }
    computed = {
        "summary": summary,
        "abstain": abstain,
        "eligible": eligible,
        "no_candidates": no_candidates,
        "abstention_rate": ratio(abstain, eligible),
        "groups": groups,
        "reference_sha256": reference_sha,
        "group_count": len(reference),
        "selection_group_count": len(selection["groups"]),
    }
    reported_errors = {
        item["id"]: (
            sorted(tuple(edge) for edge in item["missing"]),
            sorted(tuple(edge) for edge in item["extra"]),
        )
        for item in audit["errors"]
    }
    computed_errors = {
        item["id"]: (item["missing"], item["extra"])
        for item in groups if not item["undecidable"] and not item["exact"]
    }
    checks = {
        "summary_matches": all(
            values_close(summary[key], audit["summary"].get(key))
            for key in summary
        ),
        "abstain_matches": abstain == audit["abstain"],
        "eligible_matches": eligible == audit["eligible"],
        "no_candidates_matches": no_candidates == audit["no_candidates"],
        "abstention_rate_matches": values_close(
            ratio(abstain, eligible), audit.get("abstention_rate")
        ),
        "errors_match": computed_errors == reported_errors,
        "group_count_matches": len(reference) == len(selection["groups"]),
    }
    computed["reported"] = {
        "summary": audit["summary"],
        "abstain": audit["abstain"],
        "eligible": audit["eligible"],
        "no_candidates": audit["no_candidates"],
        "abstention_rate": audit.get("abstention_rate"),
    }
    computed["checks"] = checks
    computed["all_match"] = all(checks.values())
    return computed


def values_close(a: object, b: object) -> bool:
    if a is None or b is None:
        return a is None and b is None
    return abs(float(a) - float(b)) <= 1e-12


def main() -> int:
    result = recompute()
    out = ROOT / "experiments" / "cochange" / "a08-recheck.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary = result["summary"]
    print(f"groups: {result['group_count']} (selection {result['selection_group_count']})")
    print(
        "summary:", {key: summary[key] for key in
                      ("tp", "fp", "fn", "decided", "undecidable", "exact",
                       "accuracy", "precision", "recall", "f1")}
    )
    print(
        "abstention:", result["abstain"], "/", result["eligible"],
        "no_candidates:", result["no_candidates"],
        "rate:", result["abstention_rate"],
    )
    print("checks:", result["checks"])
    print("all_match:", result["all_match"])
    return 0 if result["all_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
