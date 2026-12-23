# RepoLens · B 个人进度记录（feat/b-m2）

> 本目录被 `/worklog/` 忽略，**不进入主线**。正式代码、测试与配置随功能 PR 提交；
> 本记录仅用于个人进度、日志与证据，按 GUIDE_B「每卡交付操作」脱敏后备份到 `baceup_B`。

## 当前编号
- 正在：M4（B07）**数据已备、模板已收到，正文待 A 的 paper/STYLE 落地**
- 分支：`feat/b-m2`（已融合最新 origin/main 的 A07/A08 + B07 数据；已推送 origin）
- 测试：`.venv312` `python -m unittest discover -s tests` → **306 passed**（2026-12-22，含微仓 11）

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
- M2 已由 A 签收（A06.6/A06.7 合入 main）。M3 三库结果（A07/A08）已合入 origin/main。
- **B06（M3 主卡）已完成**：独立重跑 Flask/Click 生成 analysis.sqlite（run_id 与 A 一致，36 月 0 差异）；
  B06.3 预检 `docs/checkpoints/B06.3-preflight.md`、B06.4–6 六份快照总表 `docs/checkpoints/B06-snapshots.md` 已入 main。
- **B·26 已核**：A08 30 组样本全 resolve 到冻结 SHA/路径，1 处为 Requests src/ 迁移（d63e94f，已归一化）。
- **B·27/B·19 已备**：`docs/checkpoints/B07-data.md`（三库快照差异、机器/版本、时长、缓存、恢复、附录 A）已随 `b1bc3a6` 入 main。
- **B·31 已跑**：微仓 11 + 全套 306 pass（2026-12-22 合并树）。
- **论文模板已收到**：`docs/RepoLens-LaTeX-v1(1).zip` + `docs/RepoLens-课程报告写作指南-v2(1).md`。B 负责 `B/`：2.1、5.1–5.2、6.1、6.4、附录 A。
- 接续：B07 正文分章待 A 发布 `docs/paper/` 与 STYLE.md 后撰写（可分章先行草稿）；随后 B·33 复核 A09、备份同步。

## 备份状态
- 备份目录：`RepoLens-backup_B`（standalone，远端 `backup_B`）
- 待同步：B06/B07 证据、GUIDE/ROADMAP/progress/run.log 最新状态（个人，不进主线）
