# C 进度记录

最后更新：2026-12-17

## 当前状态

- **C01–C05 已合并至 main**（PR #4）；**PR #12、PR #14 已合并至 main**；当前 `main` = `9c3001e`，本地在 `main` 且已同步
- A 的 `feat/a-m2` 更新到 `2afdca0`（A06.4 发布冻结 Requests v2 基准包，标签 `requests-v2-0b5f1b05`；A06.5 audit），尚未合入 main
- B 的 `feat/b-m2` 更新到 `1290e26`（Reader/save_cst/save_month/性能脚本/测试），尚未合并
- **C04.5 Requests 首批 10 条独立核验已完成并合入 main**（PR #14，合并提交 `9c3001e`）
- 下一步：
  - 等 A 合并 `feat/a-m2` 与 B 的 `feat/b-m2`，A06.4 基准包（含 SQLite Release）到位后做 M2 正式运行
  - 等 A07 的 Flask/Click 双库结果 → C05.2 真实映射、C05.3 另外 20 条核验、C05.4/C05.5 三库对照
- M2 未签收前，不启动 Flask/Click 正式扩库

## 已完成

- 2026-12-12 克隆仓库到 `D:\.aaa_Lesson_Homework\大三上\开源软件基础\RepoLens`
- C00.1 仓库核对：分支、远端、工作区干净；`.gitignore` 已含 `/worklog/`；个人记录未被跟踪
- C00.1 Git 身份：`<GitHub用户名> / <GitHub邮箱>`（仓库本地配置；上传备份时脱敏）
- C00.2 Python 3.12.4；`.venv` 建好，按 `requirements.lock` 安装依赖并 `pip install -e .`
- C00.3 功能分支 `feat/c-m1`；备份改名 `RepoLens-backup_C` / `backup_C`
- 2026-12-14 `feat/c-m1` 从 `c547b2a` 快进到 `360aa0e`（A 的 PR #2）
- C01：`classify` / `lag3` / `rate` / `audit`、四行 micro 样例；17 用例；`d6e392a`、`c895f14`
- C02：`mapping.py`（显式覆盖、共享辅助、最长根、唯一末段）、`configs/module_map.toml`；16 用例；`4aaad41`、`2068c57`
- C03：`monthly.py`（SLOC、CC 中位数/P90、异味、解析率、CST 覆盖）、`cochange_rows` 25 列、`group_rates`；18 用例；`ff2c3aa`、`0d88379`
- C04：`tables.py` 七表、`figures.py` SVG/PNG/图源、合成 `experiments/cochange/requests.csv`；9 用例；`1d0a5bb`、`ea03f1f`
- C05：`comparison.py` 同期对照、`sample_starts`、`experiments/cochange/audit.py`、合成 `audit.csv`；11 用例；`2ea7e3f`、`374d707`
- 全量测试：**144 项全部通过**，exit 0
- 分支覆盖率：**95%**（1241 statements / 470 branches；目标 80%）
- 2026-12-15 检查 B 更新：`feat/b-m1` 到 `922e88d`（已合 `main`、适配 contracts）。临时 worktree 合并 C+B：无冲突，**158/158 测试通过**；用 B 的真实 B0–C4 微仓 + `MinerImpl` 跑 C 的 `cochange_rows`，得到 hit/not_applicable/censored/not_applicable、同步率 1/3、Lag-3 1/1，符合预期；发现 `FileChange.added/deleted` 为 None 导致 `source_churn` 为空
- 2026-12-15 复查 B 再次更新：`feat/b-m1` 到 `cbd27fe`（storage 支持 Lag-3 事务回填）；临时 worktree 合并 C+B：无冲突，**173/173 测试通过**；added/deleted 与 Reader 仍未补，main/A03/A06.4 未变
- 2026-12-15 正式交付：`feat/c-m1`（374d707，10 提交，22 文件）→ PR #4 → 合并至 main（`615b9d9`）；PR CI 与 main CI 均 success；合并前后本地各跑 144/144 测试通过
- 2026-12-15 A 更新：main 到 `482d7f3`（PR #5/#6：CLI、app、Lag-3 回填、A03 验收测试）；本地同步后 155 测试 OK（2 skipped）。B 到 `d4953c6`。临时 worktree 合并 main+B：**195/195 测试通过，验收 11/11 全过（含真实微仓与合并 CLI）**；临时 worktree 已清理
- 2026-12-16 C02.5/C04.4：用 psf/requests 真实三个快照核对布局迁移（d63e94f，Move to src directory），确认无显式覆盖需求；清理 `configs/module_map.toml` 演示条目并更新 `test_mapping.py`；C04.4 `check_columns`/`check_export` 通过；提交 `a1392ce` 到 `feat/c-m2`，PR #12 CI success，待授权合并
- 2026-12-16 用户授权后合并 PR #12（merge commit）：main `801d7ba` → `38c63d1`；PR CI 与 main CI 均 success；合并后 187 tests OK（skipped=2）
- 2026-12-16 B 的 PR #3 合入 main（main 到 `fa07061`）：main 全量 **227/227 通过**，验收 **11/11 全过（无跳过）**；临时合并 `feat/b-m2`（`f2ca5de`）后 **237/237 通过**，临时 worktree 已清理
- 2026-12-17 A/B 更新：A `feat/a-m2` 到 `2afdca0`（A06.4 冻结 Requests v2 基准包 + A06.5 audit）；B `feat/b-m2` 到 `f6929eb`
- 2026-12-17 C04.5：独立审计脚本从 Git 原文重算冻结 Requests v2 全链 136 提交，同步 13/46、Lag-3 2/33 与基准包一致；种子 20261217 抽样 10 条（sync 3 / source_only_merge 3 / source_only_nonmerge 2 / migration 1 / tail 1）**10/10 verified=match**；新增 `requests_audit.py`、真实 `audit.csv`、5 个单测；全量 232/232 通过；提交 `d4cf32f`、`a54b967`，PR #14 CI success
- 2026-12-17 用户授权后合并 PR #14（merge commit）：main `fa07061` → `9c3001e`；PR CI 与 main CI 均 success；合并后 main 全量 232/232 通过
- 2026-12-17 检查 B 更新：`feat/b-m2` 到 `1290e26`（新增 test_bench）；临时合并 main+b-m2：**249/249 通过**，临时 worktree 已清理；study.py 仍无 completed/export 端口

## 当前可用接口

- `src/repolens/contracts/`：`models.py`、`ports.py`、`cochange.py`
- `statistics/cochange.py`：`classify`、`lag3`、`rate`、`audit`、`cochange_rows`
- `statistics/mapping.py`：`resolve`、`pairs_for_step`、`load_rules`
- `statistics/monthly.py`：`monthly`、`group_rates`、`quantile`、`size_bucket`
- `statistics/comparison.py`：`compare`、`sample_starts`
- `reporting/tables.py`：`export_tables`；`reporting/figures.py`：`render_figures`

## 未决项（全部需要上游输入）

- **A06.4 基准包在 feat/a-m2 未合入 main**：A06.4/A06.5 已发布冻结 Requests v2 包（标签 `requests-v2-0b5f1b05`）；C04.5 已完成；M2 正式运行需 A 合并 `feat/a-m2`、B 合并 `feat/b-m2` 及 Release 的 `requests-v2.sqlite`
- **A07 Flask/Click 双库结果缺失**：C05.2 的真实映射、C05.3 的另外 20 次核验、C05.4/C05.5 三库对照无法完成
- `tests/acceptance/test_micro_repo.py` 在 main 上 **11/11 全过（无跳过）**（B 的 M1 已合入 main）
- B 的 `feat/b-m2`（`f6929eb`，含 Reader、save_cst/save_month、性能脚本与修复）尚未合并到 main；`storage/study.py` 的 `completed`/`export` 端口需复核
- `FileChange.added/deleted` 在 b-m2 已接入 numstat；b-m1（已合入 main）仍为 None，合入 b-m2 后生效
- `experiments/cochange/requests.csv` 仍是导出器合成样例（仅用于测试）；`audit.csv` 已替换为 10 条真实 Requests 核验记录

## 正式交付

- 状态：**PR #4 已合并入 main** —— 合并提交 `615b9d94d86528979c248eace65311a185bd1ef8`
- PR：https://github.com/nywj07/RepoLens/pull/4 （merged=True，merge commit）
- PR CI：tests success；main CI：tests success（run 49536210090 / job 152513046934）
- 后续 A 合入 PR #5/#6/#11 后，main 当前为 `38c63d1`
- 证据：`worklog/C/evidence/2026-12-15-delivery/delivery.txt`
- **PR #12 已合并入 main**：https://github.com/nywj07/RepoLens/pull/12 （feat/c-m2，`a1392ce`），合并提交 `38c63d1ac12b218a025f4fd1f4bd34a97ba201f8`
  - PR CI：tests success；main CI：tests success（run 49721288317 / job 153165227573）
  - 合并后 main 全量 187 tests OK（skipped=2）
- 证据：`worklog/C/evidence/2026-12-16-mapping-config.txt`、`worklog/C/evidence/2026-12-16-pr12-merge.txt`
- **PR #14 已合并入 main**：https://github.com/nywj07/RepoLens/pull/14 （feat/c-m2，`a54b967`），合并提交 `9c3001ebf3886238108400c7f793c8ffa9c84e0c`
  - PR CI：tests success；main CI：tests success（run 49981773421 / job 154064289037）
  - 合并后 main 全量 232/232 通过
  - 证据：`worklog/C/evidence/C04.5/audit-result.txt`、`worklog/C/evidence/2026-12-17-pr14-merge.txt`

## 个人备份

- 目录：`D:\.aaa_Lesson_Homework\大三上\开源软件基础\RepoLens-backup_C`
- 分支：`backup_C`
- 状态：已同步，远端 `backup_C` = `d54d9e4`（本地新增本行后，下一次备份会追上）
