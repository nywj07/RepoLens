"""Study orchestration for a bound miner, transactional writer and reader."""
import csv
from datetime import UTC, datetime
from pathlib import Path

from repolens.analysis.cst_features import CST_KEY, month_features
from repolens.analysis.parser import ParserRules
from repolens.contracts import COCHANGE_COLUMNS
from repolens.reporting.tables import TABLE_COLUMNS
from repolens.statistics import cochange, rq2
from repolens.statistics.mapping import MappingRules
from repolens.statistics.monthly import monthly
from .pipeline import run_pipeline
from .preflight import _digest


def check_columns(rows):
    expected = tuple(TABLE_COLUMNS["cochange"])
    if len(expected) != 25 or expected != COCHANGE_COLUMNS:
        raise ValueError("invalid cochange header")
    if any(set(row) != set(expected) for row in rows):
        raise ValueError("invalid cochange detail")


def check_export(directory):
    with (Path(directory) / "cochange.csv").open(encoding="utf-8-sig", newline="") as stream:
        if tuple(next(csv.reader(stream), ())) != COCHANGE_COLUMNS:
            raise ValueError("invalid cochange.csv column order")


def _end_month(start):
    return datetime(start.year + (start.month == 12), start.month % 12 + 1, 1, tzinfo=UTC)


def mapping_rules(config, repo_id):
    repo, = (r for r in config["repositories"] if r["id"] == repo_id)
    mapping = config.get("effective_map", {}).get(repo_id, {})
    options = config["cochange"]
    return MappingRules(
        repo=repo_id, roots=tuple(repo["source_roots"] + repo["test_roots"]),
        source_maps={repo_id: mapping.get("source", {})},
        test_maps={repo_id: mapping.get("test", {})},
        **{k: options[k] for k in ("test_name_prefixes", "test_name_suffixes",
                                   "shared_test_globs", "allow_unique_basename")})


def reporting_window(spec):
    """Keep month-end states but omit any incomplete initial quarter."""
    first = datetime.fromtimestamp(spec.get("slice_start_utc", spec["start_utc"]), UTC)
    month = first.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    quarter = month
    if spec.get("partial_history"):
        quarter = _end_month(month)
        while quarter.month not in (1, 4, 7, 10):
            quarter = _end_month(quarter)
    return month, quarter


class StudyRun:
    """The writer adapter binds the run context; reads see only committed revisions."""

    def __init__(self, spec, config, miner, store, reader):
        self.spec, self.config = spec, config
        self.miner, self.store, self.reader = miner, store, reader
        if (spec["config_digest"] != _digest(config) or spec["cst_key"] != CST_KEY
                or spec["parser_key"] != ParserRules().parser_key):
            raise ValueError("frozen settings differ")
        self.run_id = spec["run_id"]
        self.start = datetime.fromtimestamp(spec["start_utc"], UTC)
        self.end = datetime.fromtimestamp(spec["end_utc"], UTC)
        self.month, self.quarter_start = reporting_window(spec)
        self.cache = {}
        self.rules = mapping_rules(config, spec["repo_id"])
        self.checkpoint = store.read_checkpoint(self.run_id)
        if not -1 <= self.checkpoint <= spec["change_count"]:
            raise ValueError("checkpoint outside frozen history")

    def flush_before(self, boundary, seq, active):
        while _end_month(self.month) <= boundary:
            for blob in active.values():
                if blob.status != "ok":
                    continue
                key = (blob.blob_oid, blob.parser_key, CST_KEY)
                if key in self.cache:
                    continue
                storage_key = (self.spec["object_format"], *key)
                saved = self.store.get_blob(storage_key)
                if saved is not None and saved[0] != "not_run":
                    self.cache[key] = saved
                    continue
                list(month_features([(None, "source", blob)], self.miner.read_blob, self.cache))
                status, features = self.cache[key]
                self.store.save_cst(storage_key, features, status)
            label = self.month.strftime("%Y-%m")
            row = monthly(self.reader, self.run_id, label, seq)
            self.store.save_month(self.run_id, [row])
            self.month = _end_month(self.month)

    def finish_history(self, chain, active):
        if (len(chain) != self.spec["change_count"] + 1
                or _digest(chain) != self.spec["chain_digest"]
                or self.store.read_checkpoint(self.run_id) != len(chain)-1):
            raise ValueError("incomplete or mismatched study history")
        self.flush_before(self.end, len(chain)-1, active)

    def execute(self):
        return run_pipeline(self.spec, self.miner, self.store, cochange, study=self)

    def quarterly(self):
        if self.quarter_start >= self.end:
            return [], []
        data = rq2.rows(self.reader, rq2.QuarterSpec(
            self.run_id, self.spec["repo_id"], self.quarter_start, self.end,
            self.config["analysis"]["min_parse_ratio"]))
        return data, rq2.summary(data)


def run(spec):
    """Execute with explicitly bound adapters. The factory validates resume metadata."""
    store, reader = spec["open_run"](spec)
    study = StudyRun(spec, spec["config"], spec["miner"], store, reader)
    run_id = study.execute()
    spec["finish"](run_id, *study.quarterly())
    return run_id


def export_study(study_id, out_dir, *, completed, export, repo_id=None, limit=None):
    """Delegate table creation only after verifying completion of the requested run."""
    record = (completed(study_id, repo_id) if limit is None
              else completed(study_id, repo_id, limit))
    if not record or record["status"] != "complete" or record.get("limit") != limit:
        raise ValueError("export requires a completed matching run")
    artifacts = export(record, out_dir)
    check_export(out_dir)
    return artifacts


def validate_bundle(bundle) -> list[str]:
    """Compare full runs against the same study policy, allowing per-repo roots."""
    spec, members = bundle["spec"], bundle["members"]
    study = spec["study"]
    expected = {"study_id": study["id"]}
    for key in ("start_utc", "end_utc"):
        expected[key] = int(datetime.fromisoformat(study[key]).timestamp())

    errors = []
    runs, repos = set(), []
    for member in members:
        manifest, config = member.get("manifest", {}), member.get("config", {})
        repo = manifest.get("repo_id")
        repos.append(repo)
        if not any(r.get("id") == repo for r in config.get("repositories", [])):
            errors.append(f"{repo}: missing repository configuration")
        run = manifest.get("run_id")
        if not run or run in runs:
            errors.append(f"{repo}: missing or repeated run_id")
        runs.add(run)
        if manifest.get("limit") is not None or manifest.get("mode") == "trial":
            errors.append(f"{repo}: trial run")
        if manifest.get("config_digest") != _digest(config):
            errors.append(f"{repo}: config_digest")
        for key in ("parser_key", "cst_key"):
            expected.setdefault(key, manifest.get(key))
        for key, value in expected.items():
            if value in (None, "") or manifest.get(key) != value:
                errors.append(f"{repo}: {key}")
        for section in ("study", "analysis", "thresholds", "cochange"):
            if section not in config or _digest(config[section]) != _digest(spec[section]):
                errors.append(f"{repo}: {section}")
    if len(repos) != 3 or set(repos) != {"requests", "flask", "click"}:
        errors.append("expected repositories requests, flask and click exactly once")
    return errors
