"""Publish verified studies and isolated trials from a consistent SQLite snapshot."""
from contextlib import closing
import csv
from dataclasses import asdict
from datetime import UTC, datetime
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform
import shutil
import sqlite3
import tempfile
import tomllib

from repolens.reporting.figures import render_figures
from repolens.reporting.tables import TABLE_COLUMNS, export_tables
from repolens.statistics import cochange, rq2
from repolens.statistics.comparison import compare
from repolens.statistics.monthly import monthly
from repolens.storage import writer
from repolens.storage.reader import StorageReader
from .bundle import mapping_rules, reporting_window
from .preflight import _digest
from .study import run_paths


def read_db(path):
    return closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True))


def completed(study_id, repo_id, limit=None):
    if not repo_id:
        raise ValueError("choose a repository with --repo")
    paths = run_paths(".repolens", study_id, repo_id, limit)
    directory = paths.directory
    spec = json.loads((directory / "freeze.json").read_bytes())
    cfg = json.loads((directory / "effective.json").read_bytes())
    run_id = spec.pop("run_id")
    if (spec["limit"] != limit or _digest(spec) != run_id or _digest(cfg) != spec["config_digest"]
            or (spec["study_id"], spec["repo_id"]) != (study_id, repo_id)):
        raise ValueError("invalid frozen inputs")
    with read_db(paths.database) as db:
        status, checkpoint, stored, url = db.execute(
            "SELECT status,checkpoint_seq,config_json,upstream_url FROM analysis_runs "
            "JOIN repositories USING(repo_id) WHERE run_id=? AND study_id=? AND repo_id=?",
            (run_id, study_id, repo_id)).fetchone() or (None, None, None, None)
    if checkpoint != spec["change_count"] or json.loads(stored) != cfg:
        raise ValueError("inconsistent checkpoint")
    return dict(spec, status=status, run_id=run_id, paths=paths, cfg=cfg, url=url)


def collect(record, database):
    rid, repo, cfg = record["run_id"], record["repo_id"], record["cfg"]
    reader = StorageReader(rid, database)
    with read_db(database) as db:
        db.row_factory = sqlite3.Row

        def query(sql):
            return [dict(row) for row in db.execute(sql, (rid,))]

        revisions = query("""
            SELECT r.*,parent_count>1 AS is_merge,sum(added) AS added,sum(deleted) AS deleted,
                   count(change_no) AS file_count
            FROM revisions r LEFT JOIN file_changes USING(run_id,seq)
            WHERE run_id=? GROUP BY r.seq ORDER BY r.seq""")
        events = query("""
            SELECT e.*, flags_json AS flags, a.qualified_name AS old_qualified_name,
                   a.start_line AS old_start_line,a.cc AS old_cc,
                   b.qualified_name AS new_qualified_name,b.start_line AS new_start_line,b.cc AS new_cc
            FROM function_events e
            LEFT JOIN function_defs a ON (a.analysis_id,a.local_key)=(old_analysis_id,old_local_key)
            LEFT JOIN function_defs b ON (b.analysis_id,b.local_key)=(new_analysis_id,new_local_key)
            WHERE e.run_id=?""")
        diagnostics = query("SELECT * FROM diagnostics WHERE run_id=?")
        months = [monthly(reader, rid, row["month"], row["seq"]) for row in query(
            "SELECT month,seq FROM snapshots WHERE run_id=? ORDER BY month")]
        saved = query("SELECT seq,lag3_status,lag3_match_sha FROM change_summary WHERE run_id=? ORDER BY seq")
    chain = [r["sha"] for r in revisions]
    if (_digest(chain) != record["chain_digest"] or chain !=
            (record["paths"].directory / "first-parent.txt").read_text().splitlines()):
        raise ValueError("history differs from freeze")
    start, quarter_start = reporting_window(record)
    end = datetime.fromtimestamp(record["end_utc"], UTC)
    if len(months) != (end.year-start.year)*12 + end.month-start.month:
        raise ValueError("missing snapshots")
    minimum = cfg["analysis"]["min_parse_ratio"]
    quarters = (rq2.rows(reader, rq2.QuarterSpec(rid, repo, quarter_start, end, minimum))
                if quarter_start < end else [])
    rows = cochange.cochange_rows(reader, cochange.CochangeSpec(rid, repo, mapping_rules(cfg, repo)))
    if len(saved) != len(chain)-1 or len(rows) != len(saved) or any(
            any(row[k] != v for k, v in stored.items()) for stored, row in zip(saved, rows)):
        raise ValueError("Lag replay differs")
    comparison = compare([dict(repo_id=repo, monthly=months, cochange=rows)],
                         dict(study_id=record["study_id"], period_start=months[0]["month"],
                              period_end=months[-1]["month"], min_parse_rate=minimum))
    bundle = dict(revisions=revisions, function_events=events, monthly_metrics=months,
                  quarterly_functions=[dict(asdict(q), modifications=q.modifications) for q in quarters],
                  cochange=rows, comparison=comparison, diagnostics=diagnostics)
    return bundle, [asdict(q) for q in rq2.summary(quarters)]


def validate(directory, bundle):
    rates = {}
    for name, columns in TABLE_COLUMNS.items():
        with (directory / (name + ".csv")).open(encoding="utf8", newline="") as stream:
            reader = csv.DictReader(stream)
            rows = list(reader)
            if tuple(reader.fieldnames) != tuple(columns) or len(rows) != len(bundle[name]):
                raise ValueError("invalid table " + name)
            if name == "cochange":
                rates["all"] = cochange.audit(rows)
                for item in bundle["monthly_metrics"]:
                    m = item["month"]
                    rates[m] = cochange.audit([r for r in rows if r["month"] == m])
    for prefix, result in zip(("sync", "lag3"), rates["all"]):
        if tuple(bundle["comparison"][0][prefix+"_"+k] for k in ("num","den","rate")) != result:
            raise ValueError("comparison rates differ")
    return rates


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def publish(record, out_dir):
    out = Path(out_dir)
    if out.exists():
        raise FileExistsError("choose a fresh output directory")
    paths = record["paths"]
    out.parent.mkdir(parents=True, exist_ok=True)
    local = paths.directory
    snapshot = local / "snapshot.sqlite"
    if not snapshot.exists():
        with tempfile.TemporaryDirectory(dir=local) as tmp:
            target = Path(tmp) / "snapshot.sqlite"
            with read_db(paths.database) as source, closing(sqlite3.connect(target)) as dest:
                source.backup(dest)
                dest.execute("PRAGMA journal_mode=DELETE")
                if dest.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                    raise ValueError("snapshot integrity failure")
            target.rename(snapshot)
            snapshot.chmod(0o444)
    tables, summary = collect(record, snapshot)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "package"
        export_tables(tables, stage)
        rates = validate(stage, tables)
        months = tables["monthly_metrics"]
        labels = [m["month"] for m in months]
        figures = [
            dict(name="complexity", series=[(key, labels, [m[key] for m in months])
                                            for key in ("cc_median", "cc_p90")]),
            dict(name="rates", series=[(key, labels, [rates[m][i][2] for m in labels])
                                       for i, key in enumerate(("sync", "lag3"))])]
        import matplotlib
        with matplotlib.rc_context({"svg.hashsalt": record["run_id"]}):
            render_figures(dict(figures=figures), stage / "figures")
        for fig in figures:
            for suffix in ("png", "svg", "csv"):
                path = stage / "figures" / (fig["name"] + "." + suffix)
                if not path.stat().st_size:
                    raise ValueError("empty figure")
                if suffix == "svg":
                    import re
                    text = re.sub(r"<dc:date>.*?</dc:date>", "", path.read_text(encoding="utf8"))
                    path.write_bytes(text.encode())
        for name in ("config.resolved.toml", "first-parent.txt", "freeze.json", "effective.json"):
            shutil.copyfile(local / name, stage / name)
        cfg = tomllib.loads((stage / "config.resolved.toml").read_text(encoding="utf8"))
        if "effective_map" in record["cfg"]:
            cfg["effective_map"] = record["cfg"]["effective_map"]
        if cfg != record["cfg"]:
            raise ValueError("resolved TOML differs")
        (stage / "summary.json").write_text(json.dumps(dict(rates=rates, quarters=summary),
                                                       indent=2), encoding="utf8")
        items = [dict(rel_path=p.relative_to(stage).as_posix(), sha256=checksum(p),
                      kind=p.suffix[1:]) for p in sorted(stage.rglob("*")) if p.is_file()]
        manifest = json.loads((stage / "freeze.json").read_bytes())
        if record["limit"] is not None:
            manifest["mode"] = "trial"
        manifest.update(url=record["url"], python=platform.python_version(),
                        versions={k: version(k) for k in ("libcst", "scipy", "matplotlib")},
                        module_map=cfg.get("effective_map", "no overrides"),
                        code_sha=(local / "code-sha.txt").read_text().strip(),
                        excluded=sum(not q["included"] for q in tables["quarterly_functions"]),
                        counts={k: len(v) for k, v in tables.items()}, artifacts=items)
        file = stage / "manifest.json"
        file.write_text(json.dumps(manifest, indent=2), encoding="utf8")
        items.append(dict(rel_path=file.name, kind="manifest", sha256=checksum(file)))
        if any(checksum(stage / i["rel_path"]) != i["sha256"] for i in items):
            raise ValueError("digest mismatch")
        stage.rename(out)
        try:
            writer.register_artifacts(record["study_id"], items,
                                      ctx=writer.RunContext(record["run_id"], paths.database))
        except Exception:
            out.rename(stage)
            raise
    return out / "manifest.json"
