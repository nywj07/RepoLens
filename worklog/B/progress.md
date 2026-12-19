# RepoLens · B 个人进度记录（feat/b-m2）

> 本目录被 `/worklog/` 忽略，**不进入主线**。正式代码、测试与配置随功能 PR 提交；
> 本记录仅用于个人进度、日志与证据，按 GUIDE_B「每卡交付操作」脱敏后备份到 `baceup_B`。

## 当前编号
- 正在：M2（B03–B05），B03/B04 代码已完成，B05 脚本就绪，真实实测等 A06
- 分支：`feat/b-m2`（已推送 origin/feat/b-m2）
- 最近合并结果：本地已对齐组长 `origin/feat/b-m2`（含 `register_artifacts`、`finish_run`、快照/回读修复）
- 测试：`.venv312` `python -m unittest discover -s tests` → 244 passed（2026-12-16 曾 240，后续补 test_bench 后为 244）

---

## M1（B01–B02）完成状态
- [x] B01 五版 Git 夹具 —— `tests/fixtures/git/build.py` + `mining/history.py` + `tests/unit/mining/test_history.py`
- [x] B02 SQLite 写入器 —— `storage/migrations/001_initial.sql`（14 表）+ `storage/writer.py`（open_run / apply_revision / read_checkpoint / active_at）
- [x] B02 Lag-3 回填三项修正（reason 幂等、run_id 校验、命中距离校验）—— `tests/integration/storage/test_save_lag.py`
- 状态：代码已随 M1 PR（fa07061）合入 main；测试 113+ 项通过

## M2（B03–B05）进行中
- [x] B03 真实历史采集（Requests 预检 / 全扫 / 计时脚本）—— `experiments/perf/`，`mining/history.py`
- [x] B04 只读 Reader、区间、月末快照、恢复 —— `storage/reader.py`、`storage/study.py`
- [x] B04 产物登记 —— `register_artifacts`（组长 abde48d 实现，本地产物测试）
- [x] B05.1 / B05.2 计时与全扫脚本、`test_bench.py`（三档计时字段 / 全扫一致性核对）—— commit 1290e26
- [x] full_scan.py 增强 `roots` 参数（对齐基准库 source 口径，供 B05.4 对账）—— 本地未提交
- [~] B05.3 三档冷/热实测 —— **pending 待测**（等 A06 基准包 + 真实 Requests）
- [ ] B05.4 两份快照（早晚两月末）独立全扫对照 —— 待 B05.3 实测通过后做

## 待办 / 恢复步骤
- M2 真实三档（100/500/完整）冷/热缓存实测：等 A06 发布 Requests 基准包后执行，不能把微仓当热跑。
- 两份快照（早晚两月末）独立全扫对照：M2 实测通过后做。
- full_scan.py 的 roots 增强待提交到 `feat/b-m2`（本地未提交改动）。
- 备份同步：`baceup_B` 远端已有内容（backup_B @ 0de296d），worklog/B 与 GUIDE/ROADMAP 副本待同步。

## 备份状态
- 备份目录：`RepoLens-baceup_B` → 实际为 `RepoLens-backup_B`（standalone，远端 `backup_B` @ 0de296d 已有 B00–B02 快照与 progress/run.log）
- 已更新待同步：GUIDE_B-v8.md、ROADMAP_B-v2.md、progress.md、run.log、evidence/ —— 本次会话同步（2026-12-19）
