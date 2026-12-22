# C 进度记录

最后更新：2026-12-22

## 当前状态

- **C01–C05 已合并至 main**（PR #4、#12、#14、#17、#18、#19）；当前 `main` = `b1bc3a6`（A08.7 与 B07 已合入），本地在 `main` 且已同步
- A07.2–A07.5、A08.1–A08.7 已合入 main；A08.6 inventory 记录 **C 30/30 全部 match**
- B 的 B06/B07 证据（B06-snapshots.md、B06.3-preflight.md、B07 三库快照/环境/计时等）已进 main
- **M4 论文 C 分稿已完成并编译**：`RepoLens-LaTeX-v1/C/` 的 8 个 tex、refs.bib、sources.md（作者信息已填）与 10 个图/源表文件；`C.pdf` 16 页，编译日志干净（无 overfull/未定义引用/BibTeX 警告）
- **C05.2–C05.6 已完成并合入 main**（PR #18，合并提交 `41dd050`）
- **C·25 已完成并合入 main**（PR #19，合并提交 `ba6c6b1`）：A08 三十组评价独立复算一致
- 下一步：C 分稿完成并已用 `C.tex` 编译出 16 页 `C.pdf`；将 `RepoLens-LaTeX-v1/C/` 交 A 合稿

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
- 2026-12-21/22 A 更新：main 到 `ebbd52a`（A07.2–A07.5、A08.1–A08.5，含 Flask/Click 双库发布与 `A07/comparison.csv`）；`feat/a-m3` 0cd474c（A08.6）未合入
- 2026-12-22 C05.3：泛化 `requests_audit.py`，三库独立核验 30 条（各 10）全部 match；Requests 13/46、2/33，Flask 32/81、1/48，Click 54/72、1/18
- 2026-12-22 C05.4/C05.5：`m3_compare.py` 生成 `m3_comparison.csv`（与 A07 一致）、`m3_sensitivity.csv`、`m3_anomalies.csv` 和 5 张 RQ4 图（SVG/PNG/源 CSV）；异常月 Requests 2024-03、Flask 2023-02、Click 2024-11
- 2026-12-22 修复：M2 验收把 `experiments/cochange/audit.csv` 作为 10 条 Requests 冻结档案，30 条改存 `audit-m3.csv`，`audit.csv` 恢复原样；`test_m2.py` 5/5 恢复通过；全量 **299/299 通过**；C 模块定向分支覆盖率 89–100%（cochange 92/mapping 89/monthly 100/comparison 94/tables 93/figures 92）
- 2026-12-22 用户授权后合并 PR #18（merge commit）：main `ebbd52a` → `41dd050`；PR CI 与 main CI 均 success；合并后 main 全量 299/299 通过
- 2026-12-22 C·25：独立复算 A08.4 三十组关联评价（不导入 A score.py/link_audit.py），27/30 完全一致、TP27/FP0/FN3、P/R/F1=1/0.9/0.9474、放弃率 2/32=0.0625，7 项 checks 全 true；新增 `a08_recheck.py`、`a08-recheck.json`、`docs/checkpoints/C25-recheck.md`、2 个测试；提交 `834f00f`、`b749f12`，PR #19
- 2026-12-22 用户授权后合并 PR #19（merge commit）：main `41dd050` → `ba6c6b1`；PR CI 与 main CI 均 success；合并后 main 全量 301/301 通过
- 2026-12-22 A 合入 A08.6（`095aad7`）：main 全量 304/304 通过；复查 `experiments/validation/inventory.py` 读的是 M2 的 `audit.csv` 且 pending 写死 C05 20 条+图表，`A08.6.md` 仍记 C 10/30，需 A 更新以纳入 `audit-m3.csv`/`figures/`；`docs/paper/` 仍未发布
- 2026-12-22 A 修复 A08.6 inventory（`3469ed5`）：读取 `audit-m3.csv` 与 `figures/`，A08.6 记 **C 含源提交 30/30 全部 match**、五组图与三张汇总表已收到；pending 仅剩 B06 四份全扫；main 全量 **306/306 通过**；B `feat/b-m2` 新增 `b3910a1`（B06-snapshots.md）未合入
- 2026-12-22 B 的 B06.3/B06.4–6 证据进 main（`5a91e94`）：B06 六份快照 6/6；main 全量 306/306；A08.7（`eb01500`）判定 M3 工程验收通过，待合入 main；`docs/paper/` 仍未发布
- 2026-12-22 A 合入 A08.7 与 B07 实验数据（main `b1bc3a6`）：main 全量 **307/307 通过**；本地同步
- 2026-12-22 M4 论文 C 分稿：按《RepoLens 课程报告写作指南 v2》与 `RepoLens-LaTeX-v1` 模板完成 C/ 下全部 8 个 tex、refs.bib、sources.md、10 个图/源表文件；生成 RQ1 两张图并复制 RQ4 图；无 \Draft、引用/图/环境检查通过
- 2026-12-22 用户授权 Tectonic 编译与提供作者信息（罗婧礽/20242081471/软2413）：`C.pdf` 16 页；修复 BibTeX year、附录 overfull、图横轴刻度；重编译日志干净，仅 2.3 对 A 7.3 的交叉引用在个人预览显示 ??（预设标签，合稿解析）

## 当前可用接口

- `src/repolens/contracts/`：`models.py`、`ports.py`、`cochange.py`
- `statistics/cochange.py`：`classify`、`lag3`、`rate`、`audit`、`cochange_rows`
- `statistics/mapping.py`：`resolve`、`pairs_for_step`、`load_rules`
- `statistics/monthly.py`：`monthly`、`group_rates`、`quantile`、`size_bucket`
- `statistics/comparison.py`：`compare`、`sample_starts`
- `reporting/tables.py`：`export_tables`；`reporting/figures.py`：`render_figures`

## 未决项（全部需要上游输入）

- **A06.4/A06.5 已合入 main**：Requests v2 基准包在 `docs/checkpoints/requests-v2/`；**M2 已判定 pass**；B05 计时/双快照已合入
- **A07.2–A07.5、A08.1–A08.6 已合入 main**：Flask/Click 双库与 `a07-v2-52c2fab3-5f045446` 已发布；`A07/comparison.csv` 存在；main = `3469ed5`
- **A08.6 inventory 已更新**：`3469ed5` 纳入 `audit-m3.csv` 与 `figures/`，C 记录为 30/30；pending 仅 B06 四份全扫待 B/ A 汇入
- `tests/acceptance/test_micro_repo.py` 在 main 上 **11/11 全过（无跳过）**（B 的 M1 已合入 main）
- B 的 `feat/b-m2` 有 `b3910a1`（B06-snapshots.md，B06.4–6 四份全扫证据）尚未合入 main；`storage/study.py` 仍无 `completed`/`export` 端口
- `configs/study-flask.toml`、`configs/study-click.toml` 已存在；`configs/study.toml` 仍只有 requests
- `experiments/cochange/requests.csv` 仍是导出器合成样例；`audit.csv` 保持 M2 冻结的 10 条 Requests；`audit-m3.csv` 为 C05.3 30 条
- **PR #19 已合并**：`feat/c-m3` @ `b749f12`，合并提交 `ba6c6b1`（C·25 A08 复算）
- M4 论文分章（§2.3/§5.6–5.7/§6.3/§7.2/7.4/7.5/附录 B）待 A 发布 `docs/paper/` 入口与 STYLE 后推进
- **PR #18 已合并**：`feat/c-m3` @ `e8df713`，合并提交 `41dd050`（C05.2–C05.6）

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
- **PR #18 已合并入 main**：https://github.com/nywj07/RepoLens/pull/18 （feat/c-m3，`e8df713`），合并提交 `41dd0507bd6063cc3420ccb55a7fca8968ba1139`
  - PR CI：tests success（run 50842736051 / job 156918892870）；main CI：tests success（run 50850922590 / job 156947426228）
  - 合并后 main 全量 299/299 通过
  - 证据：`worklog/C/evidence/2026-12-22-pr18-merge.txt`、`worklog/C/evidence/C05.3-5/m3-results.txt`
- **PR #19 已合并入 main**：https://github.com/nywj07/RepoLens/pull/19 （feat/c-m3，`b749f12`），合并提交 `ba6c6b14eaa1209ec6362f0aa75fc119dba0c890`
  - PR CI：tests success（run 50968753297 / job 157348694701）；main CI：tests success（run 50969468006 / job 157351046521）
  - 合并后 main 全量 301/301 通过
  - 证据：`worklog/C/evidence/C25/recheck.txt`、`worklog/C/evidence/2026-12-22-pr19-merge.txt`
  - 证据：`worklog/C/evidence/C25/recheck.txt`、`docs/checkpoints/C25-recheck.md`
  - 证据：`worklog/C/evidence/C05.2/reconcile.txt`、`worklog/C/evidence/C05.3-5/m3-results.txt`

## 个人备份

- 目录：`D:\.aaa_Lesson_Homework\大三上\开源软件基础\RepoLens-backup_C`
- 分支：`backup_C`
- 状态：本轮 M4 分稿编译记录待同步；推完后核对远端 SHA
