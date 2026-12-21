# C 进度记录

最后更新：2026-12-21

## 当前状态

- **C01–C05 已合并至 main**（PR #4）；**PR #12、PR #14、PR #17 已合并至 main**；main 到 `243e1b8`（A06.6/A06.7 **M2 pass** + A07.1 对照测试；B 的 b-m2 已全部合入），本地分支 `feat/c-m3` @ `23ac01b`（PR #18 待合并）
- A 的 `feat/a-m3`（`d1ce826`）正在准备 A07.2，pending；Flask/Click 双库正式结果尚未产出
- 个人分支 `feat/c-m3` 新增 `docs/checkpoints/C05.2-mapping.md`（按 M3 登记引用核对 Flask/Click 窗口、根目录与映射）
- 下一步：
  - **PR #18 待授权合并**（C05.2 映射交付文档，CI success）
  - A07.2 还等 B06.3 的独立预检历史；通过后等 A07 的 Flask/Click 正式结果，再做 C05.3 的 20 条核验与 C05.4/C05.5 三库对照
- M2 已判定 **pass**；Flask/Click 正式运行仍以 A07.2 接收检查通过为前提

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
- 2026-12-19 A 的 PR #15 合入 main（main `9c3001e` → `146c401`）：含 A06.4/A06.5、Requests v2 基准包，以及 B 的 b-m2 存储/Reader/性能提交；main 全量 **250/250 通过**；B 的 b-m2 剩 `1290e26`、`5dca643` 未合入
- 2026-12-19 C05.2 准备：用 pallets/flask、pallets/click 的三个窗口快照核对布局（迁移分别在 2019/2020，窗口内均为 `src/`），解析无 ambiguous；补充 `configs/module_map.toml` 的 Flask/Click 空覆盖表和注释；`test_mapping.py` 17/17，全量 **251/251**；提交 `e180d80`、`a596e5c` 到 `feat/c-m3`，PR #17
- 2026-12-19 用户授权后合并 PR #17（merge commit）：main `146c401` → `a4e671b`；PR CI 与 main CI 均 success；合并后 main 全量 251/251 通过
- 2026-12-21 A/B 更新：main 到 `243e1b8`（A06.6/A06.7 M2 **pass**、A07.1 三库可比性检查、B PR #13 的 B05 计时/快照）；b-m2/a-m2 已无未合入提交；`feat/a-m3` d1ce826 准备 A07.2（pending）；main 全量 **270/270 通过**
- 2026-12-21 C05.2 交付：按 M3-refs（Flask `49943b5`、Click `656c391`）核对窗口 baseline/tip/boundary、树布局（窗口内均 `src/`，`flask/`、`click/` 为 0）、映射（Flask 9/1/30→31、Click 7/1/13→22，ambiguous 0）；新增 `docs/checkpoints/C05.2-mapping.md`（commit `23ac01b`，PR #18）

## 当前可用接口

- `src/repolens/contracts/`：`models.py`、`ports.py`、`cochange.py`
- `statistics/cochange.py`：`classify`、`lag3`、`rate`、`audit`、`cochange_rows`
- `statistics/mapping.py`：`resolve`、`pairs_for_step`、`load_rules`
- `statistics/monthly.py`：`monthly`、`group_rates`、`quantile`、`size_bucket`
- `statistics/comparison.py`：`compare`、`sample_starts`
- `reporting/tables.py`：`export_tables`；`reporting/figures.py`：`render_figures`

## 未决项（全部需要上游输入）

- **A06.4/A06.5 已合入 main**：Requests v2 基准包在 `docs/checkpoints/requests-v2/`；C04.5 已完成；**M2 已由 A06.6/A06.7 判定 pass**；B05 计时/双快照已合入
- **A07 Flask/Click 双库结果尚未产出**：A07.1 三库可比性检查已合入 main；A07.2 在 `feat/a-m3`（`d1ce826`）pending，等 B06.3 独立预检历史；C05.2 映射交付文档在 PR #18；`configs/study.toml` 仍只有 requests，A07 接入时需增加 flask/click 仓库与 roots
- `tests/acceptance/test_micro_repo.py` 在 main 上 **11/11 全过（无跳过）**（B 的 M1 已合入 main）
- B 的 `feat/b-m2` 已全部合入 main；`storage/study.py` 仍无 `completed`/`export` 端口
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
- **PR #17 已合并入 main**：https://github.com/nywj07/RepoLens/pull/17 （feat/c-m3，`a596e5c`），合并提交 `a4e671b6cb1184c303158d546c81a7cfe9325d68`
  - PR CI：tests success；main CI：tests success（run 50489564505 / job 155788995708）
  - 合并后 main 全量 251/251 通过
  - 证据：`worklog/C/evidence/C05.2/mapping-prep.txt`、`worklog/C/evidence/2026-12-19-pr17-merge.txt`
- **新交付 PR #18**：https://github.com/nywj07/RepoLens/pull/18 （feat/c-m3，`23ac01b`）C05.2 映射交付文档，CI success、mergeable clean、**尚未合并**（等待用户授权或 A 评审）
  - 证据：`worklog/C/evidence/C05.2/reconcile.txt`

## 个人备份

- 目录：`D:\.aaa_Lesson_Homework\大三上\开源软件基础\RepoLens-backup_C`
- 分支：`backup_C`
- 状态：本轮 C05.2 核对记录待同步；推完后核对远端 SHA
