# RepoLens · B 个人进度记录（feat/b-m2）

> 本目录被 `/worklog/` 忽略，**不进入主线**。正式代码、测试与配置随功能 PR 提交；
> 本记录仅用于个人进度、日志与证据，按 GUIDE_B「每卡交付操作」脱敏后备份到 `baceup_B`。

## 当前编号
- 正在：M2（B03–B05）B03/B04/B05.3/B05.4/B05.5 全部完成；仅剩向 A06 汇总并请签收 → M3
- 分支：`feat/b-m2`（已并入 origin/main 的 A06 集成 + 87fe318；已推送 origin）
- 测试：`.venv312` `python -m unittest discover -s tests` → 255 passed；coverage --branch 分支 84%（2026-12-21）

---

## M1（B01–B02）完成状态
- [x] B01 五版 Git 夹具 —— `tests/fixtures/git/build.py` + `mining/history.py` + `tests/unit/mining/test_history.py`
- [x] B02 SQLite 写入器 —— `storage/migrations/001_initial.sql`（14 表）+ `storage/writer.py`（open_run / apply_revision / read_checkpoint / active_at）
- [x] B02 Lag-3 回填三项修正（reason 幂等、run_id 校验、命中距离校验）—— `tests/integration/storage/test_save_lag.py`
- 状态：代码已随 M1 PR（fa07061）合入 main

## M2（B03–B05）完成状态
- [x] B03 真实历史采集（Requests 预检 / 全扫 / 计时脚本）—— `experiments/perf/`，`mining/history.py`
- [x] B04 只读 Reader、区间、月末快照、恢复 —— `storage/reader.py`、`storage/study.py`
- [x] B04 产物登记 —— `register_artifacts`（组长 abde48d 实现，本地产物测试）
- [x] B05.1 / B05.2 计时与全扫脚本、`test_bench.py`（三档计时字段 / 全扫一致性核对）—— commit 1290e26
- [x] full_scan.py 增强 `roots` 参数 —— commit 5dca643（已提）
- [x] **B05.3 三档冷/热实测（已完成，2026-12-20）** —— `experiments/perf/bench.py`（commit 8f7824b）18 轮；业务表行数与 requests-v2.sqlite 逐行一致（除 run_id）
- [x] **B05.4 两份快照独立全扫对照（已完成，2026-12-20）** —— 2023-01 / 2025-12，verify.py + full_scan roots，三清单全空 → pass；证据 `worklog/B/evidence/B05/`
- [x] **B05.5 验收（已完成，2026-12-21）** —— acceptance 23 + micro 11 + 全量 255 通过；coverage --branch 分支 84%（≥80% 达标）；证据 `worklog/B/evidence/B05/coverage-report.txt`

## 待办 / 恢复步骤
- 向 A06 汇总 M2 摘要（性能 runs.csv + 双快照对照 + 覆盖）；A 签收后进入 M3（B06）。
- 推送 `feat/b-m2`（已推送 origin/feat/b-m2 至 8f7824b）。
- 备份同步：GUIDE_B/ROADMAP_B/progress/run.log/evidence 待同步到 `backup_B`。

## 备份状态
- 备份目录：`RepoLens-backup_B`（standalone，远端 `backup_B` @ 79f12a9 已同步 B05 进度）
- 待同步：B05.5 coverage 证据、GUIDE/ROADMAP progress 最新状态
