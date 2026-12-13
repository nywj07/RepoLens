PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA busy_timeout = 5000;

CREATE TABLE repositories (
  repo_id TEXT PRIMARY KEY NOT NULL, upstream_url TEXT NOT NULL,
  local_path TEXT NOT NULL, object_format TEXT NOT NULL
    CHECK(object_format IN ('sha1','sha256'))
);

CREATE TABLE analysis_runs (
  run_id TEXT PRIMARY KEY NOT NULL, study_id TEXT NOT NULL,
  repo_id TEXT NOT NULL REFERENCES repositories(repo_id),
  ref_name TEXT NOT NULL, tip_sha TEXT NOT NULL, baseline_sha TEXT NOT NULL,
  start_utc INTEGER NOT NULL, end_utc INTEGER NOT NULL CHECK(end_utc>start_utc),
  config_hash TEXT NOT NULL, config_json TEXT NOT NULL, tool_version TEXT NOT NULL,
  status TEXT NOT NULL, checkpoint_seq INTEGER NOT NULL DEFAULT -1,
  created_at INTEGER NOT NULL, finished_at INTEGER, error_code TEXT
);

CREATE TABLE revisions (
  run_id TEXT NOT NULL REFERENCES analysis_runs(run_id),
  seq INTEGER NOT NULL CHECK(seq>=0), sha TEXT NOT NULL, first_parent TEXT,
  parent_count INTEGER NOT NULL CHECK(parent_count>=0),
  committed_at INTEGER NOT NULL, bucket_time INTEGER NOT NULL,
  is_baseline INTEGER NOT NULL CHECK(is_baseline=(seq=0)),
  PRIMARY KEY(run_id,seq), UNIQUE(run_id,sha)
);

CREATE TABLE file_changes (
  run_id TEXT NOT NULL, seq INTEGER NOT NULL, change_no INTEGER NOT NULL,
  kind TEXT NOT NULL CHECK(kind IN ('A','D','M','R','T')),
  old_path TEXT, new_path TEXT, old_oid TEXT, new_oid TEXT,
  old_role TEXT, new_role TEXT, old_mode TEXT, new_mode TEXT,
  added INTEGER, deleted INTEGER, rename_score INTEGER, mode_only INTEGER NOT NULL,
  PRIMARY KEY(run_id,seq,change_no),
  FOREIGN KEY(run_id,seq) REFERENCES revisions(run_id,seq),
  CHECK(old_path IS NOT NULL OR new_path IS NOT NULL)
);

CREATE TABLE blob_analysis (
  analysis_id INTEGER PRIMARY KEY, object_format TEXT NOT NULL,
  blob_oid TEXT NOT NULL, parser_key TEXT NOT NULL, status TEXT NOT NULL,
  file_sloc INTEGER, parse_error TEXT, analyzer_version TEXT NOT NULL,
  cst_key TEXT, cst_status TEXT NOT NULL DEFAULT 'pending', cst_error TEXT,
  UNIQUE(object_format,blob_oid,parser_key)
);

CREATE TABLE function_defs (
  analysis_id INTEGER NOT NULL REFERENCES blob_analysis(analysis_id),
  local_key TEXT NOT NULL, qualified_name TEXT NOT NULL, occurrence INTEGER NOT NULL,
  start_line INTEGER NOT NULL, end_line INTEGER NOT NULL CHECK(end_line>=start_line),
  signature TEXT NOT NULL, decorators_json TEXT NOT NULL DEFAULT '[]',
  content_hash TEXT NOT NULL, struct_hash TEXT NOT NULL, doc_hash TEXT,
  cc INTEGER NOT NULL CHECK(cc>=1), depth INTEGER NOT NULL, sloc INTEGER NOT NULL,
  params INTEGER NOT NULL, test_candidate INTEGER NOT NULL,
  cst_aligned INTEGER, has_docstring INTEGER, annotated_params INTEGER,
  has_return_annotation INTEGER, fully_annotated INTEGER,
  PRIMARY KEY(analysis_id,local_key)
);

CREATE TABLE file_intervals (
  run_id TEXT NOT NULL, path TEXT NOT NULL, start_seq INTEGER NOT NULL,
  end_seq INTEGER, role TEXT NOT NULL, blob_oid TEXT NOT NULL,
  analysis_id INTEGER REFERENCES blob_analysis(analysis_id),
  PRIMARY KEY(run_id,path,start_seq),
  FOREIGN KEY(run_id,start_seq) REFERENCES revisions(run_id,seq),
  FOREIGN KEY(run_id,end_seq) REFERENCES revisions(run_id,seq),
  CHECK(end_seq IS NULL OR end_seq>start_seq)
);

CREATE TABLE function_intervals (
  run_id TEXT NOT NULL, lineage_id TEXT NOT NULL, start_seq INTEGER NOT NULL,
  end_seq INTEGER, path TEXT NOT NULL, role TEXT NOT NULL,
  analysis_id INTEGER NOT NULL, local_key TEXT NOT NULL, match_state TEXT NOT NULL,
  PRIMARY KEY(run_id,lineage_id,start_seq),
  FOREIGN KEY(analysis_id,local_key) REFERENCES function_defs(analysis_id,local_key),
  FOREIGN KEY(run_id,start_seq) REFERENCES revisions(run_id,seq),
  FOREIGN KEY(run_id,end_seq) REFERENCES revisions(run_id,seq),
  CHECK(end_seq IS NULL OR end_seq>start_seq)
);

CREATE TABLE function_events (
  run_id TEXT NOT NULL, seq INTEGER NOT NULL, event_no INTEGER NOT NULL,
  lineage_id TEXT, old_path TEXT, new_path TEXT,
  old_analysis_id INTEGER, old_local_key TEXT, new_analysis_id INTEGER, new_local_key TEXT,
  flags_json TEXT NOT NULL, match_method TEXT NOT NULL,
  candidate_count INTEGER NOT NULL, structural_change INTEGER, evidence_json TEXT,
  PRIMARY KEY(run_id,seq,event_no),
  FOREIGN KEY(run_id,seq) REFERENCES revisions(run_id,seq),
  FOREIGN KEY(old_analysis_id,old_local_key) REFERENCES function_defs(analysis_id,local_key),
  FOREIGN KEY(new_analysis_id,new_local_key) REFERENCES function_defs(analysis_id,local_key),
  CHECK((old_analysis_id IS NULL)=(old_local_key IS NULL)),
  CHECK((new_analysis_id IS NULL)=(new_local_key IS NULL))
);

CREATE TABLE smell_hits (
  run_id TEXT NOT NULL, lineage_id TEXT NOT NULL, start_seq INTEGER NOT NULL,
  rule_id TEXT NOT NULL, threshold REAL NOT NULL, observed REAL NOT NULL,
  PRIMARY KEY(run_id,lineage_id,start_seq,rule_id),
  FOREIGN KEY(run_id,lineage_id,start_seq)
    REFERENCES function_intervals(run_id,lineage_id,start_seq)
);

CREATE TABLE change_summary (
  run_id TEXT NOT NULL, seq INTEGER NOT NULL CHECK(seq>0),
  S INTEGER NOT NULL CHECK(S IN (0,1)), T INTEGER NOT NULL CHECK(T IN (0,1)),
  source_churn INTEGER, ast_complete INTEGER NOT NULL,
  structural_change INTEGER, test_def_changed INTEGER, is_merge INTEGER NOT NULL,
  lag3_status TEXT CHECK(lag3_status IN ('not_applicable','censored','unmapped','hit','miss')),
  lag3_distance INTEGER, lag3_match_sha TEXT, lag3_mapping_source TEXT,
  matched_module TEXT, source_path TEXT, test_path TEXT, reason TEXT,
  PRIMARY KEY(run_id,seq),
  FOREIGN KEY(run_id,seq) REFERENCES revisions(run_id,seq),
  FOREIGN KEY(run_id,lag3_match_sha) REFERENCES revisions(run_id,sha),
  CHECK(CASE WHEN lag3_status='hit' THEN
    lag3_distance IS NOT NULL AND lag3_distance BETWEEN 1 AND 3
    AND lag3_mapping_source IS NOT NULL AND lag3_mapping_source IN ('explicit','heuristic')
    AND lag3_match_sha IS NOT NULL AND matched_module IS NOT NULL
    AND source_path IS NOT NULL AND test_path IS NOT NULL
    ELSE lag3_distance IS NULL AND lag3_match_sha IS NULL AND lag3_mapping_source IS NULL
    AND matched_module IS NULL AND source_path IS NULL AND test_path IS NULL END)
);

CREATE TABLE snapshots (
  run_id TEXT NOT NULL, month TEXT NOT NULL, seq INTEGER NOT NULL,
  source_files INTEGER NOT NULL, parsed_files INTEGER NOT NULL,
  source_sloc INTEGER NOT NULL, source_functions INTEGER NOT NULL,
  test_sloc INTEGER, test_defs INTEGER, cc_median REAL, cc_p90 REAL,
  high_cc_count INTEGER NOT NULL, smell_count INTEGER NOT NULL,
  smelly_functions INTEGER NOT NULL, parse_ratio REAL,
  cst_aligned_count INTEGER NOT NULL, doc_count INTEGER NOT NULL,
  annotated_count INTEGER NOT NULL, quality_note TEXT,
  PRIMARY KEY(run_id,month),
  FOREIGN KEY(run_id,seq) REFERENCES revisions(run_id,seq)
);

CREATE TABLE diagnostics (
  diagnostic_id INTEGER PRIMARY KEY, run_id TEXT NOT NULL REFERENCES analysis_runs(run_id),
  seq INTEGER, path TEXT, stage TEXT NOT NULL, code TEXT NOT NULL,
  reason TEXT NOT NULL, affects_stats INTEGER NOT NULL
);

CREATE TABLE artifacts (
  artifact_id INTEGER PRIMARY KEY, study_id TEXT NOT NULL,
  run_id TEXT REFERENCES analysis_runs(run_id), kind TEXT NOT NULL,
  rel_path TEXT NOT NULL, sha256 TEXT NOT NULL, created_at INTEGER NOT NULL
);

CREATE UNIQUE INDEX one_live_file ON file_intervals(run_id,path) WHERE end_seq IS NULL;
CREATE UNIQUE INDEX one_live_func ON function_intervals(run_id,lineage_id) WHERE end_seq IS NULL;
CREATE INDEX by_event ON function_events(run_id,lineage_id,seq);
CREATE INDEX by_path ON file_changes(run_id,new_path,seq);
CREATE INDEX by_time ON revisions(run_id,bucket_time);
CREATE INDEX by_snapshot ON function_intervals(run_id,start_seq,end_seq);
CREATE UNIQUE INDEX artifact_one ON artifacts(study_id,ifnull(run_id,''),rel_path);
PRAGMA user_version = 1;
