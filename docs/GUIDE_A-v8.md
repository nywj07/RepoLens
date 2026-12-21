# RepoLens｜A 操作手册 v8

**当前进度 38/51 · M2**　2026-12-21T17:55:48+08:00 A06.6 通过，38/51。207d503 复验 Requests 12/12、微仓 11/11、全量 260/260，分支 902/1114。七表、18 轮、双快照及 C 10 条一致。B05 已合入 main 41fc842。未合并 1 步，下一步 A06.7。

**每个编号子步骤当轮更新日志、清单并同步两条分支（本人已授权）**　每轮及时追加日志和证据、更新清单，受阻或失败也当轮备份，不等卡末。通过后复测并核对正式文件，独立提交、推送到当前阶段功能分支（M2 使用 `feat/a-m2`），再将脱敏的进度、日志、证据和对应快照提交、推送到 backup_A。分别核对远端 SHA，记录同步状态。无正式改动只核对功能分支，不做空提交。待复测成果仅作标记清楚的备份。每卡通过后再按授权办理 PR 和主线合并。


**项目仓库**　[nywj07/RepoLens](https://github.com/nywj07/RepoLens)　默认分支 `main`。

**工作目录**　`<RepoLens>`。首次规划后直接在此目录执行 A00.1，核对 `origin`，无需重复初始化或克隆。

**任务范围**　`contracts/`、`analysis/`、`tracking/`、`app/`、`cli.py`、`__main__.py`、`statistics/rq2.py`、集成测试与实验包。

**可以参考的发给 Agent的提示词**

> 读取 RepoLens-项目总体技术设计方案-v3.md、TEAM_WORKLOAD-v2.md、ROADMAP_A-v2.md 和 GUIDE_A-v8.md 了解项目情况以及我所承担的任务，梳理好执行顺序及思路。

>执行任务时注意以下几点（本次对话仅作要求说明，不要直接开始执行任务）：每张卡保留独立的代码变更、测试命令和结果。缺真实输入先做本地样例与脚本，遇到阶段等待点时写清已完成内容、缺少哪份产物和从哪个步骤恢复。本人自检项由我填写，可把同一段的核对材料一次列给我。不要逐卡请求队友确认，不代填实验和人工结论，不擅自推送或发消息。过程中如果有不确定的地方及时询问我，不要擅自做决定。
>要求保留执行日志，以便及时了解每轮任务进行后的任务更新情况和回溯。

>从首个未完成步骤开始完成当前可做的任务，每完成一个步骤就停止本轮对话，把状态和完成情况返回给我，出现问题之后及时返回问题情况让我来进行决定。过程中如果有不确定的地方及时询问我，不要擅自做决定。及时更新日志和任务清单。

**每轮返回**　当前编号及状态 → 结果与证据路径 → 下一步编号及操作。受阻时列出缺项、来源和恢复条件。卡末另列主线和备份状态。仅在本步通过时勾选并进入下一编号，缺输入或需复测时保留当前编号。

| 阶段 | 任务顺序 | 结束时应得到 |
| --- | --- | --- |
| 准备 | A00 | 开发环境、进度清单和独立备份目录 |
| 一 · M1 | A01 → A02 → A03 | 协议样例、真实微仓验收结果 |
| 二 · M2 | A04 → A05 → A06 | Requests 基准包与扩库状态 |
| 三 · M3 | A07 → A08 | 三库实验包和函数追踪评价 |

## 开始前　准备环境

### A00　确认项目目录和运行环境

- [x] **A00.1**　确认正式项目，隔离个人记录

在 RepoLens 项目根目录核对仓库、分支、远端和账号，保留已有改动。若 GitHub 项目尚未建立，由 A 创建仓库、初始化 `main` 并邀请 B、C。

```powershell
git rev-parse --show-toplevel
git branch --show-current
git remote get-url origin
git config --get user.name
git config --get user.email
git status --short
git ls-files -- worklog/
```

| 文件 | 保存位置 | 交付方式 |
| --- | --- | --- |
| 协议、分析与追踪、RQ2、CLI、集成测试和复现说明 | 正式开发目录 | 功能分支发起 PR，合入 `main` |
| 验收必需的配置、脱敏样例、运行命令、结果摘要和大文件获取说明 | 正式开发目录 | 随对应功能一起合入 `main` |
| 进度、日志、草稿、个人手册副本、排错截图、原始对照表、临时脚本和未定稿文件 | `worklog/A/` | 筛选并脱敏后单独备份到 `backup_A` |
| 令牌、私钥、含隐私的原件、虚拟环境、缓存、数据库和第三方仓库副本 | 本地隔离目录 | 两边都不上传。确需共享的大型实验包按约定渠道交付，记录版本与校验值 |

在 A01 的工程初始化提交中，将 `/worklog/` 和实际使用的本地临时输出目录加入项目根 `.gitignore`。避免用 `*.csv`、`*.png` 等宽泛规则误排除正式样例。共享规则生效前，在正式仓库的本地排除文件（`git rev-parse --git-path info/exclude`）中按需追加 `/worklog/`，保留已有内容。先执行 `git check-ignore -v -- worklog/A/progress.md`，确认命中后再写入。

若 `worklog/` 已被跟踪，先备份，再对确认需移出的文件执行 `git rm --cached -- <具体路径>`，单独提交修正。未合并的历史中含临时文件时，暂停 PR，从干净基线重新整理正式变更。发现凭据立即停止上传并报告。

| 每轮自动更新的文件 | 内容 |
| --- | --- |
| `worklog/A/progress.md` | 标出当前编号、完成或等待状态、恢复步骤，分开记录正式交付与个人备份 |
| `worklog/A/run.log` | 追加步骤号、版本、命令、退出码、测试结果、改动路径、证据位置与下一步。重试另起一条 |
| `worklog/A/evidence/<步骤号>/` | 测试输出、差异表或截图。大文件只记相对位置、版本和摘要 |

追加进度和日志。写入失败时保留原文件并报告原因。

**下一步 → A00.2　检查 Python 环境**

- [x] **A00.2**　检查 Python 环境并验证依赖

核对 Python 3.12 和 Git。复用已有虚拟环境。优先按依赖锁安装，无锁时执行示例安装命令。

```powershell
git --version
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install coverage libcst scipy pandas matplotlib psutil
```

若无法激活，用 `.\.venv\Scripts\python.exe` 代替 python。存在 pyproject.toml 后执行 `python -m pip install -e .`。把实际版本与依赖检查结果写入日志。被研究的仓库保持只读，测试提交只写到临时仓库。

**下一步 → A00.3　分开设置正式交付与个人备份**

- [x] **A00.3**　准备功能分支和个人备份目录

**1. 创建功能分支**　从最新 `origin/main` 建分支。M2、M3 分别使用 `feat/a-m2`、`feat/a-m3` 或按 Issue 命名。已有分支核对后复用。保留未提交的修改，禁止强制切换。

```powershell
git fetch origin
# 仅首次建立 M1 分支时使用。当前 M2 已有分支，无需重建。
git switch --no-track -c feat/a-m1 origin/main
git branch --show-current
```

**2. 初始化独立备份目录**　在正式仓库根目录设置 PowerShell 变量。核对远端属于同一 RepoLens 项目，地址中不得包含明文凭据。

```powershell
$project = git rev-parse --show-toplevel
$url = git remote get-url origin
$backup = Join-Path (Split-Path -Parent $project) 'RepoLens-backup_A'
git ls-remote --exit-code --heads origin refs/heads/backup_A
```

- 备份目录已存在时，核对 `git -C $backup remote get-url origin`、`git -C $backup branch --show-current` 和工作区状态。只复用同仓库的 `backup_A`，不覆盖已有目录。
- 目录不存在且查询退出码为 0 时，执行 `git clone --branch backup_A $url $backup` 取回已有备份。
- 目录不存在且查询退出码为 2 时，先执行 `git clone --branch main $url $backup`。成功后执行 `git -C $backup switch --no-track -c backup_A`。首次推送在有实际备份内容后进行。
- 其他退出码代表查询失败，保留本地记录并报告。若暂时不能联网或无权写入旁边的目录，标记“备份待同步”，可继续已有本地任务。

**通过标准**　核对两处的目录、分支、远端和提交身份。备份目录暂不可用时保留本地记录，标记待同步。

**每卡交付操作**　仅在产生实际变更并已获授权时执行。用真实路径和卡号替换示例值。

| 顺序 | 操作 | 成功依据 |
| --- | --- | --- |
| 1 · 正式成果 | `git add -- <正式文件>` 后检查 `git diff --cached` 并按卡提交。检查 `git diff --name-status origin/main...HEAD` 和 `git log --oneline origin/main..HEAD -- worklog/` | 代码、配置和测试完整，PR 内容与历史不含个人记录 |
| 2 · 送入主线 | 从功能分支执行 `git push -u origin HEAD`，创建或更新到 `main` 的 PR。合并前用本次 SHA 交接 | 推送后记待合并。刷新 `origin/main`，核实合并和可运行性后记已入主线 |
| 3 · 个人备份 | 同步远端后将脱敏记录按相对路径复制到备份目录的 `worklog/A/`。本卡源码、测试、配置和未定稿副本可存入 `snapshot/<卡号>/` | 记录对应正式 SHA、文件清单和未提交状态 |
| 4 · 核实备份 | 单独提交并推送备份，无变更时跳过 | 远端 `refs/heads/backup_A` 与备份目录 `HEAD` 的 SHA 一致 |

**备份命令**　备份分支已存在于远端时，复制前在干净工作区执行 `git -C $backup pull --ff-only origin backup_A`。分叉或路径冲突时保留两份并报告，禁止强推。复制前排除凭据、隐私路径和第三方仓库副本。

```powershell
git -C $backup branch --show-current
git -C $backup status --short
git -C $backup add -f -- worklog/A/progress.md worklog/A/run.log
git -C $backup diff --cached --name-status
git -C $backup diff --cached
```

仅在 `backup_A` 内对已检查的具体文件使用 `-f`，用于越过项目对日志的忽略规则。其他证据和快照按同样方式逐文件加入。确认暂存区仅含已核对的 `worklog/A/`、`snapshot/` 和个人文档等指定备份文件，且内容可上传，再按实际卡号执行。

```powershell
git -C $backup commit -m "backup(A): 保存 A01 的进度和验证记录"
git -C $backup push -u origin HEAD:refs/heads/backup_A
git -C $backup rev-parse HEAD
git -C $backup ls-remote --heads origin refs/heads/backup_A
```

**分支限制**　禁止将 `backup_A` 合回开发分支或 `main`。禁止 `git add .` 和 `git push --all`。仅在备份中找到的正式文件需单独取回、补测并提交。主线不得依赖 `worklog/A/`。

**命令参数**　调用含 `$item` 的 PowerShell 样例前，从本次任务的项目配置、夹具或冻结样本构造 `$item`。`repo` 为本地仓库根目录，`sha` 为当前样本完整提交哈希，`path` 为 Git 相对路径。按命令所需字段校验，缺值时停在当前编号并记录缺项。只读示例按实际路径运行。

**数据流**

```text
B：ChangeSet + BlobInput（两版文件字节）
              ↓
A：解析定义 → 度量和指纹 → 整次提交内匹配 → RevisionDelta → B 写库
              ↓                                       ↓
A：月末补算 LibCST ← B 的活动区间       季度样本与 Spearman → C 制图
              └──────── A 的 CLI 汇总清单、验证与发布 ────────┘
```

**下一步 → 阶段一（M1） · A01.1　约定三个人共用的数据格式**

## 阶段一（M1）　用小仓库跑通流程

**任务顺序**　A01 约定三个人共用的数据格式 → A02 从源码找出函数，识别改名 → A03 把三个人的模块接起来

**阶段产物**　协议样例、真实微仓验收结果。

### 1.1　A01｜约定三个人共用的数据格式

**目标**　交付可导入的协议对象与 B0–C4 样例。

**输入**　使用准备阶段确认的仓库。先按内存对象约定造五版样例。

#### 步骤 1　准备输入和测试文件

- [x] **A01.1**　从最小的 Revision 和 FileChange 开始，用一条新增记录、一条删除记录写出预期字段，建好契约测试入口。

**目标文件**　`src/repolens/contracts/models.py`、`src/repolens/contracts/ports.py`、`tests/fixtures/contracts/`、`pyproject.toml`、`.github/workflows/ci.yml`，同步维护 `README.md` 和项目依赖锁。

- **入口**　`validate_change(change: ChangeSet) -> None` · `micro_contract() -> list[ChangeSet]`
- **测试文件**　`tests/unit/contracts/test_models.py`。

**对齐对象**　`src/repolens/contracts/` 的 `Revision`、`ChangeSet`、`BlobInput`、`ParsedBlob`、`RevisionDelta`、`Reader`。

**约束**　协议不可导入实现，变更字段先给兼容样例。

**下一步 → A01.2　先定义跨模块对象**

#### 步骤 2　先定义跨模块对象

- [x] **A01.2**　在 contracts 中固定输入输出、可空字段与稳定排序。协议层不导入 Git、SQLite 或绘图库。

- **交付最小协议**　A01 先发最小可导入的 contracts 和固定输入输出，每个字段写类型、可空条件、枚举、顺序和业务键。建议用 frozen dataclass 与 Protocol。contracts 不导入 Git、SQLite、LibCST 或绘图库。A 维护接口，B 实现 Git 和存储，C 写统计与导出，app 做装配。分析函数不能偷偷读工作区。

**三人共用的最小协议**　以下为数据形状，不是可执行的类型声明。问号表示可空。A 先把结构写进 src/repolens/contracts/。所有 Git 路径用正斜杠，哈希用完整值，时间使用 UTC。生产文件 source、测试 test、辅助 support、其他 other、排除 excluded。support 计入文件级测试变化，但无明确模块归属的共享辅助文件不直接命中 Lag-3。

```text
Revision    = (run_id, seq:int, sha, first_parent?, parent_count:int,
               committed_at, bucket_time, is_baseline:bool)
FileChange  = (change_no:int, kind:A|D|M|R|T, old_path?, new_path?,
               old_oid?, new_oid?, old_role?, new_role?, added:int?,
               deleted:int?, rename_score:int?, mode_only:bool)
ChangeSet   = (revision:Revision, files:FileChange[])
BlobInput   = (object_format, blob_oid, raw:bytes)
FunctionDef = (local_key, qualified_name, occurrence:int, start_line:int,
               end_line:int, signature, content_hash, struct_hash,
               cc:int, depth:int, sloc:int, params:int, test_candidate:bool)
ParsedBlob  = (blob_oid, parser_key, status, file_sloc:int?,
               definitions:FunctionDef[], diagnostics:Diagnostic[])
CstFeature  = (local_key, cst_aligned:bool, has_docstring:bool?,
               annotated_params:int?, has_return_annotation:bool?, fully_annotated:bool?)
FunctionEvent = (seq, event_no, lineage_id?, old_ref?, new_ref?, flags[],
                 match_method, candidate_count:int, structural_change:bool?)
RevisionDelta = (changes:ChangeSet, parsed_blobs[], close_intervals[],
                 open_intervals[], events:FunctionEvent[], smell_hits[],
                 change_facts, diagnostics[])
```

在提交前核对对象引用。函数版本引用至少含 path、blob_oid、parser_key、local_key。持久化时 B 把缓存键换成 analysis_id。序号 0 是基线，第一次变更从 1 开始。A 通过应用层注入 B 的只读 Reader，C 只返回结果，A 调 B 回填。不要让模块互相导入实现类。

**下一步 → A01.3　交付最小样例**

#### 步骤 3　交付最小样例

- [x] **A01.3**　固定 B0–C4 的期望值，把对象和样例放在同一版本中，A01 自动测试通过后交付。

- **准备五版样例**　写入以下预期，验证未知值为 None，已知否定为 False。样例和协议一起交付。

B 用临时 Git 构造下表，A、C 可以使用等价的内存记录。文件是 src/pkg/calc.py 与 tests/test_calc.py。B0 的 total(price, count) 返回 price * count，测试检查 total(2, 3) 等于 6。提交者时间可从 2022-12-31 UTC 起依次每天递增，基线在实验起点之前。标签不是任务编号。

| 标签 | 唯一改动 | 函数事件 | S/T | Lag-3 预期 |
| --- | --- | --- | --- | --- |
| B0 | 初始化 `total(price, count)` 返回乘积和一份测试 | 建立 F1，CC=1 | 不计 | 无起点 |
| C1 | 仅修改源码空白与注释 | F1 结构不变 | 1/0 | `hit`，第 1 步 C2，`heuristic` |
| C2 | 函数改名 `subtotal`，测试同步改调用 | F1 改名，逻辑未改 | 1/1 | `not_applicable` |
| C3 | 新增负数判断 | F1 结构修改一次，CC=2 | 1/0 | `censored`，仅剩一步 |
| C4 | 只补负数测试 | 生产函数不变 | 0/1 | `not_applicable` |

**验算**　F1 是同一个函数的代号。文件级同步率为 1/3，只有 C3 是已追踪函数的结构变化，同步率为 0/1。C1 后三步完整，在 C2 首次命中，距离 1，来源 heuristic。C3 虽然看见 C4，但后面只剩一步，按完整窗口法右删失。所以 Lag-3 为 1/1，另列 1 次删失。不能说 C2 的测试是为 C1 而写。

**下一步 → A01.4　固定读写和导出契约**

#### 步骤 4　固定读写和导出契约

- [x] **A01.4**　对齐函数引用、区间更新、四个只读方法和 25 列 CSV。为未知值及零分母写测试。

- **固定跨模块字段**　除了最小形状，还要约定 Diagnostic 至少含 stage、code、reason、可空 path/seq 和 affects_stats。给函数引用和区间开闭各写具体类型，旧新引用不可都凭行号推断。把对象模式、装饰器、文档摘要作为可选扩展保存。在协议里约定 change_facts 中的 S/T、source_churn、ast_complete、structural_change、test_def_changed、is_merge。未知布尔保留 None，SQL 代理键不能泄漏进跨层协议。

| 边界 | 生产者提供 | 消费者保证 |
| --- | --- | --- |
| B → A | `iter_changes(spec) -> Iterator[ChangeSet]`，`read_blob(oid) -> BlobInput` | 基线序号 0，主线从 1 连续递增。新增无旧侧、删除无新侧，重命名保留两侧。未知增删行数为空 |
| A 的分析模块 → 追踪模块 | `parse_blob(blob, rules) -> ParsedBlob`，`extract_cst(blob, defs) -> CstFeature[]` | 路径角色由调用方装配，原始定义只含与路径无关的词法信息。月末生产文件按 blob 去重补算 LibCST |
| A 的追踪模块 → B | `track(previous, changes, old_defs, new_defs) -> RevisionDelta` | 先收齐整次变更再匹配，函数引用由路径、对象哈希、解析键和局部键组成，B 在落库时换为数据库引用 |
| A → C | `rq2.rows(reader, spec) -> QuarterRow[]`，`rq2.summary(rows) -> CorrelationRow[]` | A 负责季度样本、相关系数和排除原因。C 只做格式转换、对照和制图 |

| 调用 | B 维护的表 | 必须满足 |
| --- | --- | --- |
| `open_run(spec) -> RunContext` | `repositories`、`analysis_runs` | 锁定仓库、研究窗口、基线、工具版本及配置摘要。不同配置生成新运行 |
| `get_blob(key)`、`save_cst(key, features, status)` | `blob_analysis`、`function_defs` | AST 键含对象格式、OID、解析键。CST 另记版本及对齐状态，避免重复解析 |
| `apply_revision(run_id, delta)` | `revisions`、`file_changes`、解析缓存、`file_intervals`、`function_intervals`、`function_events`、`smell_hits`、`change_summary`、`diagnostics` | 同一事务写变更并推进检查点。重复同序同哈希不重复计数，同序不同哈希拒绝写入 |
| `read_checkpoint(run_id)`、`active_at(run_id, seq)` | `analysis_runs`、两类区间及定义 | 区间左闭右开，结束序号为空表示仍有效。断点续跑从最近成功序号的下一条开始 |
| `save_month(run_id, rows)`、`save_lag(run_id, rows)` | `snapshots`、`change_summary` | 分别按月和序号幂等更新。全区间写完才回填 Lag-3，不能把断点当作右边界 |
| `register_artifacts(study_id, items)` | `artifacts` | 记录相对路径、类型及内容摘要。A 校验文件存在后再发布 |

- `changes(run_id)` 提供每次变更的序号、SHA、时间、是否合并、双侧路径与角色、模式标志、增删量、AST 完整性、生产函数结构修改和测试定义变化。未知布尔值保留空值。
- `source_paths_at(run_id, seq)` 提供起点全部生产路径。删除项可补查第一父版本。未改动文件也须出现，避免末段名称误判为唯一。
- `snapshot_inputs(run_id, seq)` 分开返回文件行及函数行。文件行提供角色、路径、有效行数与解析状态。函数行提供身份、路径、限定名、度量、规则命中与 CST 特征。文件总行数不得按函数行重复相加。
- `events(run_id, start_seq, end_seq)` 返回半开区间内事件，含新增、删除、移动、改名、歧义、中断与结构变化标志。A 据此计算 RQ2，C 据此导出明细。

- **写一条导出契约测试**　固定以下列序和 (run_id,seq) 唯一键。对空集合验证两项比例为 None。只有分母非零且无命中时比例才为 0。

```csv
run_id,seq,sha,month,is_merge,S,T,source_churn,ast_complete,structural_change,test_def_changed,sync_num,sync_den,lag3_status,lag3_num,lag3_den,lag3_distance,lag3_match_sha,lag3_mapping_source,matched_module,source_path,test_path,sync_rate,lag3_rate,reason
```

**下一步 → A01.5　补安装和自动检查**

#### 步骤 5　补安装和自动检查

- [x] **A01.5**　写依赖锁、README 和 CI，验证全新环境能安装并直接导入 contracts。

- **补齐安装、依赖锁与 CI**　在 pyproject.toml 设置 src 布局、Python 3.12 与实际运行依赖。把 A/B/C 用到的 libcst、scipy、pandas、matplotlib、coverage、psutil 区分运行和开发用途并锁定实测版本。README 写清安装和测试入口，CI 从干净环境按锁安装，导入 contracts 并执行本卡单测。

```powershell
python -m pip install -e .
python -c "import repolens.contracts"
```

**下一步 → A01.6　运行验收，自动保存结果**

#### 步骤 6　运行验收，自动保存结果

- [x] **A01.6**　执行本模块的测试，记录通过、失败和跳过数。零条测试、仅模拟数据或缺少真实依赖时，不能标成完整验收通过。

**自动比对**　在干净环境导入协议，自动比较空侧、未知增删量和零分母。测试输出应能区分 None、0 和 False。

```powershell
python -m unittest discover -s tests/unit/contracts -p test_models.py -v
```

| 用例 | 输入或操作 | 预期结果 |
| --- | --- | --- |
| T01 | 基线含两个文件，后续仅一个文件改变 | 月末快照仍包含另一个文件和其中所有函数 |
| T06 | 依次做排版、改名并改测试、加判断、仅补测试 | 身份 F1 延续，结构变化一次，文件级同步率 1/3，逻辑修改口径为 0/1，Lag-3 为 1/1 且右删失 1 次 |
| T12 | 用 CLI 导出指定月份的协同数据与静态图 | SQLite、CSV 重算与图中数值一致，未安装 Web 依赖时也可完成 |

**通过标准**　契约模块能独立导入，缺省字段、空值与样例测试通过。

**留档与交付**　协议版本、B0–C4 样例、Requests 上游完整 SHA 与 UTC 窗口，供 B、C 一次取用。

**本卡收尾**　功能 PR → `main`，脱敏记录 → `backup_A`。记录两项状态。

- `git commit -m "chore(core): 初始化工程与持续集成"`
- `git commit -m "test(contracts): 固定变更及导出样例"`

**下一步 → A02.1　从源码找出函数，识别改名**

---

### 1.2　A02｜从源码找出函数，识别改名

**目标**　用函数指纹把排版、改名和逻辑变化分开。

**输入**　A01 的对象已可导入，先以 BlobInput(raw=源码字节) 构造输入，无需等待 B01。

#### 步骤 1　准备输入和测试文件

- [x] **A02.1**　准备五组独立输入，分别改空格、文档、函数名、常量和内部函数体。另准备一个坏语法文件。

**目标文件**　`src/repolens/analysis/parser.py`、`src/repolens/analysis/fingerprint.py`、`src/repolens/tracking/match.py`、`tests/unit/analysis/`。

- **入口**　`parse_blob(blob,rules) -> ParsedBlob` · `fingerprint(fn,structural=False) -> str` · `track(previous,changes,old_defs,new_defs) -> RevisionDelta`
- **测试文件**　`tests/unit/analysis/test_parser.py`。

**对齐对象**　`src/repolens/contracts/` 的 `BlobInput`、`ParsedBlob`、`FunctionDef`、`RevisionDelta`。

**约束**　不执行源码，解析缓存不含文件路径，行号不当作函数身份。

**下一步 → A02.2　只解析历史字节**

#### 步骤 2　只解析历史字节

- [x] **A02.2**　识别编码、作用域、同名次序和错误状态。解析失败必须可区别于文件里确实没有函数。

- **构造输入并写出解析结果**　用源码字节串、对象格式和真实或测试 OID 造 BlobInput。不需要 Git 进程。局部引用由 path、blob_oid、parser_key、local_key 组成，路径由调用方装配。

```text
BlobInput   = (object_format, blob_oid, raw:bytes)
FunctionDef = (local_key, qualified_name, occurrence:int, start_line:int,
               end_line:int, signature, content_hash, struct_hash,
               cc:int, depth:int, sloc:int, params:int, test_candidate:bool)
ParsedBlob  = (blob_oid, parser_key, status, file_sloc:int?,
               definitions:FunctionDef[], diagnostics:Diagnostic[])
FunctionEvent = (seq, event_no, lineage_id?, old_ref?, new_ref?, flags[],
                 match_method, candidate_count:int, structural_change:bool?)
RevisionDelta = (changes:ChangeSet, parsed_blobs[], close_intervals[],
                 open_intervals[], events:FunctionEvent[], smell_hits[],
                 change_facts, diagnostics[])
```

- **解码**　先查 (object_format,blob_oid,parser_key)。限长 2,097,152 字节，使用 tokenize.detect_encoding 读 BOM 或编码声明，严格解码，ast.parse 只解析不执行。异常返回含 status 和 Diagnostic 的 ParsedBlob。解析失败、解析成功但无函数必须可区分。缓存键包含 Python 语法版本、解析规则、cc-v1 和指纹版本。改阈值只需要重算命中。
- **索引**　按源码顺序用词法栈访问 ClassDef、FunctionDef、AsyncFunctionDef。例 Client.send、outer.<locals>.inner。同作用域同名按出现次序从 1 编号，建议 local_key 逐层带序号以区分重复外层。记录 def/async def 起始行、end_lineno、装饰器、签名、所在类和限定名。Lambda 不建身份。test_ 前缀只表示候选，结合文件角色再计测试数，参数化按定义一次。

**下一步 → A02.3　先实现微仓用到的度量**

#### 步骤 3　先实现微仓用到的度量

- [x] **A02.3**　以复杂度 1 起步，一个 if 加 1。有效行、参数和内部函数按各自作用域统计。

- **先让微仓生成可核对的度量**　本卡先覆盖 return 和 if。CC 从 1 起每个 If 加一，顶层深度 0，进入 if 变 1。完整批量规则在 M2 生效，不能让试验实现与正式度量共用解析键。

- **有效行**　tokenize 得到标记跨度，排除空行、纯注释、缩进/换行控制符和模块、类、函数开头的字符串文档节点。每个仍有代码标记的物理行只算一次。函数从定义行到结束行，独立内层定义及其装饰器整块剔除，内层另计。文件按全文件去重，保留模块语句，不加总各函数。区分文档字符串与赋给变量的字符串。中文列偏移要统一字节与字符坐标。
- **参数**　按 posonlyargs、args、vararg、kwonlyargs、kwarg 各元素计一次，不算 / 或裸 * 分隔符。实例和类方法去约定的首个位置接收者 self/cls，staticmethod、模块函数、局部函数不跳过。示例 `def f(self,x,/,*args,y,**kw)` 作实例方法计 4，作静态方法计 5。注解统计复用同一参数枚举器。

**下一步 → A02.4　实现两个哈希并跑对照**

#### 步骤 4　实现两个哈希并跑对照

- [x] **A02.4**　一个哈希保留当前函数名，另一个忽略当前函数名。都保留常量和签名，忽略排版与首文档。

- **生成稳定的内容指纹和结构指纹**　固定序列化版本和预期样例。复制 AST 后再变换，保留原树用于度量。

- 深复制函数节点，去掉首条 Expr(Constant(str)) 文档语句，原文单独做 doc_hash，区分无文档与空串。保持参数名、种类、默认值、注解、装饰器顺序、同步/异步、常量类型和值、运算符、语句和子节点顺序。忽略注释、行列和格式。
- 嵌套定义保留其定义壳、名称、装饰器和签名，把 body 换成固定占位。内层实现变化只由内层追踪。内容指纹保留当前名称。结构指纹**只**把当前定义 name 换成固定占位，不改参数、调用处 Name 或字符串。限定路径、序号、行号不进入这两个哈希。
- 用同一 Python 版本的 ast.dump，注明字段、禁用位置属性、无缩进，版本前缀与正文用 NUL 隔开，UTF-8 后做 SHA-256 十六进制。不要用内置 hash、对象地址、未排序集合或 ast.unparse 文本。版本、解析开关和 Python 版本写进 parser_key。

```python
import ast, copy, hashlib

def fingerprint(fn, structural=False):
    class Shell(ast.NodeTransformer):
        def visit_FunctionDef(self, node):
            node.body = [ast.Pass()]
            return node
        visit_AsyncFunctionDef = visit_FunctionDef
    root = copy.deepcopy(fn)
    if ast.get_docstring(root, clean=False) is not None:
        root.body = root.body[1:]
    root.body = [Shell().visit(s) for s in root.body]
    if structural:
        root.name = "__SELF__"
    data = ast.dump(root, annotate_fields=True, include_attributes=False, indent=None)
    return hashlib.sha256(("fp-v1\0" + data).encode("utf-8")).hexdigest()

def one(text):
    return ast.parse(text).body[0]
a = one("def total(x): return x * 2")
b = one("def subtotal(x): return x*2  # same")
c = one("def subtotal(x): return x*3")
assert fingerprint(a) != fingerprint(b)
assert fingerprint(a, True) == fingerprint(b, True) != fingerprint(c, True)
```

**指纹自测再加两对**　文档改写只变 doc_hash。外层包着同签名内部函数，内部常量从 2 改成 3，外层两种指纹都应相同，内层结构指纹应改变。把下面这段接在上一段之后运行。

```python
d = one('def total(x):\n    "note"\n    return x*2')
assert fingerprint(a) == fingerprint(d)
outer = one("def f():\n    def g(x): return x*2\n    return g")
other = one("def f():\n    def g(x): return x*3\n    return g")
assert fingerprint(outer) == fingerprint(other)
assert fingerprint(outer.body[0], True) != fingerprint(other.body[0], True)
```

**下一步 → A02.5　验证 F1 在 B0–C4 的身份延续**

#### 步骤 5　验证 F1 在 B0–C4 的身份延续

- [x] **A02.5**　优先同名延续，再试结构相同且双向唯一的改名。重名歧义不强配，解析失败不推导删除。

- **用唯一同名和唯一结构相同两种情况实现最小追踪**　先按路径和唯一限定名延续，再对剩余消失与新增定义检查结构指纹双向唯一。排版和纯改名不算结构变化。冲突先报歧义，解析失败记缺口，不把空列表当作全删。

B 用临时 Git 构造下表，A、C 可以使用等价的内存记录。文件是 src/pkg/calc.py 与 tests/test_calc.py。B0 的 total(price, count) 返回 price * count，测试检查 total(2, 3) 等于 6。提交者时间可从 2022-12-31 UTC 起依次每天递增，基线在实验起点之前。标签不是任务编号。

| 标签 | 唯一改动 | 函数事件 | S/T | Lag-3 预期 |
| --- | --- | --- | --- | --- |
| B0 | 初始化 `total(price, count)` 返回乘积和一份测试 | 建立 F1，CC=1 | 不计 | 无起点 |
| C1 | 仅修改源码空白与注释 | F1 结构不变 | 1/0 | `hit`，第 1 步 C2，`heuristic` |
| C2 | 函数改名 `subtotal`，测试同步改调用 | F1 改名，逻辑未改 | 1/1 | `not_applicable` |
| C3 | 新增负数判断 | F1 结构修改一次，CC=2 | 1/0 | `censored`，仅剩一步 |
| C4 | 只补负数测试 | 生产函数不变 | 0/1 | `not_applicable` |

**验算**　F1 是同一个函数的代号。文件级同步率为 1/3，只有 C3 是已追踪函数的结构变化，同步率为 0/1。C1 后三步完整，在 C2 首次命中，距离 1，来源 heuristic。C3 虽然看见 C4，但后面只剩一步，按完整窗口法右删失。所以 Lag-3 为 1/1，另列 1 次删失。不能说 C2 的测试是为 C1 而写。

**下一步 → A02.6　运行验收，自动保存结果**

#### 步骤 6　运行验收，自动保存结果

- [x] **A02.6**　执行本模块的测试，记录通过、失败和跳过数。零条测试、仅模拟数据或缺少真实依赖时，不能标成完整验收通过。

**自动比对**　逐对断言哈希变化。只改名时结构不变，只改内层函数体时外层不变，坏语法记缺口。确认只有 C3 发生结构修改。

```powershell
python -m unittest discover -s tests/unit/analysis -p test_parser.py -v
```

| 用例 | 输入或操作 | 预期结果 |
| --- | --- | --- |
| T04 | 多种布尔表达式、推导式、异常分支、嵌套函数、异步方法 | 指标与固定样例的预期值一致，内部函数体不重复计量 |
| T06 | 依次做排版、改名并改测试、加判断、仅补测试 | 身份 F1 延续，结构变化一次，文件级同步率 1/3，逻辑修改口径为 0/1，Lag-3 为 1/1 且右删失 1 次 |
| T08 | 某一版本语法无法解析，下个版本恢复正常 | 记录中断，不能把整份文件解释为先删除再新增 |

**通过标准**　五组指纹对照、语法失败与身份延续均有测试结果。

**留档与交付**　解析器、两种哈希和 F1 演化对照。

**本卡收尾**　功能 PR → `main`，脱敏记录 → `backup_A`。记录两项状态。

- `git commit -m "feat(analysis): 提取定义与结构指纹"`
- `git commit -m "feat(tracking): 识别微型仓库改名和逻辑修改"`

**下一步 → A03.1　把三个人的模块接起来**

---

### 1.3　A03｜把三个人的模块接起来

**目标**　一条命令从真实临时 Git 仓库跑到 SQLite，复现四行统计。

**输入**　需要 A02 的解析器。B01、B02、C01 未合入时用有序列表和内存写入器先测流程，最终验收必须换成真 Git 与 SQLite。

#### 步骤 1　准备输入和测试文件

- [x] **A03.1**　建立独立临时工作目录，准备假采集器、内存写入器和 CLI 子进程测试。

**目标文件**　`src/repolens/__main__.py`、`src/repolens/cli.py`、`src/repolens/app/pipeline.py`、`tests/acceptance/test_micro_repo.py`。

- **入口**　`main(argv=None) -> int` · `run_pipeline(spec,miner,store,stats) -> str`
- **测试文件**　`tests/acceptance/test_micro_repo.py`。

**对齐对象**　`src/repolens/contracts/` 的 `ChangeSet`、`RevisionDelta`、`Reader`、`FunctionEvent`。

**约束**　验收数据必须来自实际运行的 CLI。

**下一步 → A03.2　集中接入真实实现**

> 需要 B01–B02 和 C01 的实际版本。若尚未收到，在日志标记“待输入”，从 A03.2 恢复。

#### 步骤 2　集中接入真实实现

> **输入检查**　只在替换模拟对象时读取 B 的 B01–B02 代码版本和 C 的 C01 版本。未齐时先用替身验证本步接口，报告缺少的版本并保留恢复点。取齐后运行临时 Git、SQLite 和 CLI，失败时才把具体失败样例交给对应模块负责人。

- [x] **A03.2**　接命令行入口，先用假对象验证顺序，再换成 B01、B02 和 C01 的真实实现。

- **写 CLI 入口并注入三方实现**　__main__.py 调用 cli.main。先接内存 miner、store、stats，随后替换为 B01 的真实临时 Git、B02 的新 SQLite 库与 C01 的窗口函数。真实夹具用 src/pkg/ 和 tests/ 两个根，禁止把演示函数当成项目源码导入。

```text
Revision    = (run_id, seq:int, sha, first_parent?, parent_count:int,
               committed_at, bucket_time, is_baseline:bool)
FileChange  = (change_no:int, kind:A|D|M|R|T, old_path?, new_path?,
               old_oid?, new_oid?, old_role?, new_role?, added:int?,
               deleted:int?, rename_score:int?, mode_only:bool)
ChangeSet   = (revision:Revision, files:FileChange[])
BlobInput   = (object_format, blob_oid, raw:bytes)
FunctionEvent = (seq, event_no, lineage_id?, old_ref?, new_ref?, flags[],
                 match_method, candidate_count:int, structural_change:bool?)
RevisionDelta = (changes:ChangeSet, parsed_blobs[], close_intervals[],
                 open_intervals[], events:FunctionEvent[], smell_hits[],
                 change_facts, diagnostics[])
```

**下一步 → A03.3　从基线处理到最后一步**

#### 步骤 3　从基线处理到最后一步

- [x] **A03.3**　初始化 B0 全树，按主线消费四次变更，完整区间结束后再回填 Lag-3。

- **从基线执行到最后一行**　把临时研究窗口固定为 UTC [2023-01-01, 2023-02-01)，包含 C1–C4，B0 在起点之前。先写 seq=0 全树，不记同步。主线按第一父顺序依次解析、匹配、计算 S/T、调用 apply_revision。每次变更一个事务。读 run_id 与 seq 对应的版本，满足 start_seq ≤ seq 且 (end_seq 为空或 seq < end_seq) 才有效，不能把结束点再算一次。同一仓库内，只有 S=1、T=0 才是 Lag-3 起点。其后文档、合并、仅测试都占一步，不满三步一律 censored。完整时依次求模块交集，首次可确认命中即 hit，同一步优先 explicit。无命中时，有影响判断的非辅助路径歧义才算 unmapped，否则 miss。非起点为 not_applicable。命中率为 hit/(hit+miss)，零分母留空。

B 用临时 Git 构造下表，A、C 可以使用等价的内存记录。文件是 src/pkg/calc.py 与 tests/test_calc.py。B0 的 total(price, count) 返回 price * count，测试检查 total(2, 3) 等于 6。提交者时间可从 2022-12-31 UTC 起依次每天递增，基线在实验起点之前。标签不是任务编号。

| 标签 | 唯一改动 | 函数事件 | S/T | Lag-3 预期 |
| --- | --- | --- | --- | --- |
| B0 | 初始化 `total(price, count)` 返回乘积和一份测试 | 建立 F1，CC=1 | 不计 | 无起点 |
| C1 | 仅修改源码空白与注释 | F1 结构不变 | 1/0 | `hit`，第 1 步 C2，`heuristic` |
| C2 | 函数改名 `subtotal`，测试同步改调用 | F1 改名，逻辑未改 | 1/1 | `not_applicable` |
| C3 | 新增负数判断 | F1 结构修改一次，CC=2 | 1/0 | `censored`，仅剩一步 |
| C4 | 只补负数测试 | 生产函数不变 | 0/1 | `not_applicable` |

**验算**　F1 是同一个函数的代号。文件级同步率为 1/3，只有 C3 是已追踪函数的结构变化，同步率为 0/1。C1 后三步完整，在 C2 首次命中，距离 1，来源 heuristic。C3 虽然看见 C4，但后面只剩一步，按完整窗口法右删失。所以 Lag-3 为 1/1，另列 1 次删失。不能说 C2 的测试是为 C1 而写。

**下一步 → A03.4　通过子进程跑 CLI 再查库**

#### 步骤 4　通过子进程跑 CLI 再查库

- [x] **A03.4**　保存退出码和日志，查数据库的原始行。避免将固定期望表直接交给导出函数冒充全链路。

- **在验收测试中捕获子进程退出码和原始输出**　建议在临时目录生成仓库、配置和数据库。下面是测试内部的调用形状，cfg 指向已生成的配置，先把 micro 注册到临时运行环境，正式参数以本次实现的入口为准。

```python
import subprocess, sys

def invoke_micro(cfg, workdir):
    result = subprocess.run(
        [sys.executable, "-m", "repolens", "run", "--config", str(cfg), "--repo", "micro"],
        cwd=workdir, capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert result.returncode == 0, result.stderr
    return result.stdout
```

- **直接查库，别只检查退出码**　按 run_id 排序，应有 5 个版本、4 个非基线摘要、同一个生产身份和一次结构变化。验证合并不重复，重复写入也不能多出事件。

```sql
SELECT seq,S,T,structural_change,lag3_status,lag3_distance
FROM change_summary WHERE run_id=:run_id ORDER BY seq;
```

**下一步 → A03.5　运行验收，自动保存结果**

#### 步骤 5　运行验收，自动保存结果

- [x] **A03.5**　执行本模块的测试，记录通过、失败和跳过数。零条测试、仅模拟数据或缺少真实依赖时，不能标成完整验收通过。

**自动比对**　新目录重跑并查库。应有五个版本、四行摘要、一个持续存在的 F1、一次结构修改。同步率 1/3，Lag-3 为 1/1，右删失一次。替身结果只能算模块测试。

```powershell
python -m unittest discover -s tests/acceptance -p test_micro_repo.py -v
```

| 用例 | 输入或操作 | 预期结果 |
| --- | --- | --- |
| T01 | 基线含两个文件，后续仅一个文件改变 | 月末快照仍包含另一个文件和其中所有函数 |
| T02 | 分支中有两次修改，随后合并到主线 | 合并相对第一父版本只统计一次，侧分支不再重复出现 |
| T06 | 依次做排版、改名并改测试、加判断、仅补测试 | 身份 F1 延续，结构变化一次，文件级同步率 1/3，逻辑修改口径为 0/1，Lag-3 为 1/1 且右删失 1 次 |
| T11 | 写入中途终止后恢复，与干净重跑比较 | 无重复事件、无区间重叠，业务表和导出明细一致 |
| T15 | 构造首次命中在第 1、3、4 步及跨月的窗口 | 第 1、3 步命中，第 4 步超窗。跨月命中归入起点月份 |
| T16 | 仅剩 0、1、2 步且有提前命中，另设完整但无映射的窗口 | 前三类统一右删失，后一类记无映射，均不进入 Lag-3 分母。无有效起点时返回空值 |

**联调**　本卡的微仓测试必须实际从子进程执行 CLI。

**通过标准**　使用真实临时仓库和空库复现四次变更，日志可定位到完整 SHA。

**留档与交付**　真实 CLI 的退出码、查询结果及三个模块的版本号。

**本卡收尾**　功能 PR → `main`，脱敏记录 → `backup_A`。记录两项状态。

- `git commit -m "feat(cli): 串联采集分析与存储"`
- `git commit -m "test(acceptance): 验证微型仓库全流程"`

**阶段完成条件**　协议样例、真实微仓验收结果已保存。核对功能 PR 和 `backup_A` 的同步状态。

**下一步 → 阶段二（M2） · A04.1　算准函数指标和注解覆盖率**

## 阶段二（M2）　在 Requests 上验证

**任务顺序**　A04 算准函数指标和注解覆盖率 → A05 追踪函数，分析下一季度的改动 → A06 在 Requests 跑完整流程

**阶段产物**　Requests 基准包与扩库状态。

### 2.1　A04｜算准函数指标和注解覆盖率

**目标**　让月表里的复杂度、代码异味、文档与注解有可复算的依据。

**输入**　基于 A02 的定义索引，用内存月末文件清单和假缓存先写独立测试，无需等 B04。

#### 步骤 1　准备输入和测试文件

- [x] **A04.1**　先造阈值恰好相等的函数、带装饰器的异步方法和同一内容在两个路径出现的月末清单。

**目标文件**　`src/repolens/analysis/metrics.py`、`src/repolens/analysis/smells.py`、`src/repolens/analysis/cst_features.py`、`tests/unit/analysis/`。

- **入口**　`measure(fn,tokens,scope) -> dict` · `smell_hits(metrics,thresholds) -> list` · `extract_cst(blob,defs) -> list[CstFeature]`
- **测试文件**　`tests/unit/analysis/test_metrics.py`、`tests/unit/analysis/test_cst_features.py`。

**对齐对象**　`src/repolens/contracts/` 的 `FunctionDef`、`ParsedBlob`、`CstFeature`。

**约束**　严格大于，未对齐留空，不逐提交跑 CST。

**下一步 → A04.2　统一统计范围**

#### 步骤 2　统一统计范围

- [x] **A04.2**　分别计算文件、函数有效行和有效参数数。排除内部独立定义的重复计量，保留文件级语句。

- **固定函数范围、SLOC 与参数枚举器**　用定义行而非装饰器行为对齐键。传给解析缓存的定义不含调用方路径角色。

```text
FunctionDef = (local_key, qualified_name, occurrence:int, start_line:int,
               end_line:int, signature, content_hash, struct_hash,
               cc:int, depth:int, sloc:int, params:int, test_candidate:bool)
ParsedBlob  = (blob_oid, parser_key, status, file_sloc:int?,
               definitions:FunctionDef[], diagnostics:Diagnostic[])
CstFeature  = (local_key, cst_aligned:bool, has_docstring:bool?,
               annotated_params:int?, has_return_annotation:bool?, fully_annotated:bool?)
```

- **解码**　先查 (object_format,blob_oid,parser_key)。限长 2,097,152 字节，使用 tokenize.detect_encoding 读 BOM 或编码声明，严格解码，ast.parse 只解析不执行。异常返回含 status 和 Diagnostic 的 ParsedBlob。解析失败、解析成功但无函数必须可区分。缓存键包含 Python 语法版本、解析规则、cc-v1 和指纹版本。改阈值只需要重算命中。
- **索引**　按源码顺序用词法栈访问 ClassDef、FunctionDef、AsyncFunctionDef。例 Client.send、outer.<locals>.inner。同作用域同名按出现次序从 1 编号，建议 local_key 逐层带序号以区分重复外层。记录 def/async def 起始行、end_lineno、装饰器、签名、所在类和限定名。Lambda 不建身份。test_ 前缀只表示候选，结合文件角色再计测试数，参数化按定义一次。
- **有效行**　tokenize 得到标记跨度，排除空行、纯注释、缩进/换行控制符和模块、类、函数开头的字符串文档节点。每个仍有代码标记的物理行只算一次。函数从定义行到结束行，独立内层定义及其装饰器整块剔除，内层另计。文件按全文件去重，保留模块语句，不加总各函数。区分文档字符串与赋给变量的字符串。中文列偏移要统一字节与字符坐标。
- **参数**　按 posonlyargs、args、vararg、kwonlyargs、kwarg 各元素计一次，不算 / 或裸 * 分隔符。实例和类方法去约定的首个位置接收者 self/cls，staticmethod、模块函数、局部函数不跳过。示例 `def f(self,x,/,*args,y,**kw)` 作实例方法计 4，作静态方法计 5。注解统计复用同一参数枚举器。

**下一步 → A04.3　按节点统计复杂度与嵌套**

#### 步骤 3　按节点统计复杂度与嵌套

- [x] **A04.3**　实现 cc-v1 逐节点规则，区分 elif 和 else 内的新 if。用短路和推导式的固定算例验证。

- **按节点的已知期望值写单测，再实现 cc-v1**　只从当前函数 body 起步，基础分 1。下表是完整计分口径，其他节点本身不增加，但继续访问其子表达式。碰到单独定义、类体和 Lambda 后停止下钻，内层函数另算。不要对整个函数直接 ast.walk 后再对内层重复统计。

| AST 节点或结构 | CC 增量 | 实现检查 |
| --- | --- | --- |
| If，含 elif | 每个 +1 | elif 在 AST 中也是 If |
| IfExp | +1 | 条件表达式也有分支 |
| For、AsyncFor、While | 各 +1 | 循环 else 不再增加 |
| BoolOp 的 And 或 Or | len(values)−1 | a and b and c 加 2，混合短路按各自节点计 |
| ExceptHandler | 每个 +1 | try 与 try* 的 except、except* 都算，Try 本身不加 |
| ListComp、SetComp、DictComp、GeneratorExp | 容器 +0 | 每个 comprehension 生成子句加 1，每个 ifs 元素再加 1，内部布尔仍另算 |
| Match 的每个 match_case | 非无条件兜底 +1，有 guard 再 +1 | 无守卫的裸 _ 或无条件捕获 +0，带守卫的 _ 计 2。守卫内部短路另加 |
| else、finally、with、async with、return、普通调用 | +0 | 例如 return 中的 IfExp 仍加 1 |
| 嵌套定义、Lambda | 外层 +0 | 不把内部控制流重复加给外层 |

- **实现深度计算**　初始 0。进入一层 if、循环、try、with、match 语句块（含相应异步及 TryStar）加一，分别访问各分支，返回时退栈，取最大值。if/elif/else 同层，try/except/else/finally 同层，match 的 case 之间同层。若 orelse 仅有 If，查该节点起始 token 是 elif 还是 else 后的独立 if，后者要再加一。建议按语句块测深度，短路、推导式和三元表达式只改变 CC。把这一实现细节锁在 T04。

```python
import ast

def cc_demo(fn):
    score = 1
    def walk(node):
        nonlocal score
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            return
        if isinstance(node, (ast.If, ast.IfExp, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler)):
            score += 1
        elif isinstance(node, ast.BoolOp):
            score += len(node.values) - 1
        elif isinstance(node, ast.comprehension):
            score += 1 + len(node.ifs)
        elif isinstance(node, ast.match_case):
            fallback = isinstance(node.pattern, ast.MatchAs) and node.pattern.pattern is None
            score += int(not (fallback and node.guard is None)) + int(node.guard is not None)
        for child in ast.iter_child_nodes(node):
            walk(child)
    for stmt in fn.body:
        walk(stmt)
    return score

src = """def score(xs, flag):
    if flag and xs:
        return [x for x in xs if x > 0]
    elif flag:
        return []
    return None
"""
assert cc_demo(ast.parse(src).body[0]) == 6
```
期望 CC=6，基础 1、if 1、and 1、生成 1、过滤 1、elif 1，语句块深度 1。示例覆盖常见裸兜底。生产实现还需对带别名等无条件模式做递归判定并加回归例。

**下一步 → A04.4　实现四条严格阈值**

#### 步骤 4　实现四条严格阈值

- [x] **A04.4**　逐一测试小于、等于和大于阈值。分别保留命中条目数与去重函数数。

- **按严格大于生成 S01–S04 记录**

| 规则 | 严格超过 | 等值与首次触发 |
| --- | --- | --- |
| S01 长函数 | sloc > 50 | 50 不命中，51 命中 |
| S02 参数过多 | params > 5 | 5 不命中，6 命中 |
| S03 嵌套过深 | depth > 4 | 4 不命中，5 命中 |
| S04 高复杂度 | cc > 10 | 10 不命中，11 命中 |

每条再补阈值减一的反例。一个实例可以中多条。命中记录绑定 (run_id,lineage_id,start_seq,rule_id)，给出 threshold 与 observed。C 既数条目也数去重函数，另按 CC>8、>10、>12 做对照。

**下一步 → A04.5　只在月末补算 LibCST**

#### 步骤 5　只在月末补算 LibCST

- [x] **A04.5**　按内容去重解析，按实例统计。限定名、出现次序和定义行必须唯一对齐。失败或未对齐留空。

- **只对月末生产文件补算 LibCST**　按主线先后而非日期排序，B 用提交者 UTC 秒的累计最大值分桶。每月取严格早于下月首日的最后版本。空月沿用，不能损失未改动函数。只取月末活动、角色 source、AST 成功的 blob，按内容和解析键去重。首季基线的 RQ2 只需 AST。

- get_blob 检查 cst_key，含 LibCST 版本与 docs-types-v1。未算才用 B 的原始字节解析。[LibCST 元数据说明](https://libcst.readthedocs.io/en/latest/metadata.html)中包装器默认会复制树，建议用 MetadataWrapper 和 PositionProvider，在 wrapper.visit 内访问同一棵树的节点。
- 与 AST 相同的作用域栈、同名计数遍历同步、异步和方法。按 (qualified_name, occurrence, start_line) 唯一对齐，使用定义行而非装饰器行。局部键回填。0 个或多个匹配都记录缺失，不近似吸附到相邻函数。
- 首语句字符串字面量去空白后非空才算有效文档。普通注释不算。按相同参数枚举统计显式注解，不读类型注释。返回注解单列，有 `-> None` 也算。fully_annotated = annotated_params == params 且 has_return_annotation，无参数只检查返回。
- save_cst 按键原子写特征与未运行、成功、部分对齐或失败状态。失败不覆盖 AST。未对齐或失败的特征留空，别写成无文档。换键只重算扩展项，冻结既有快照。
- C 按实例计。例三条有效 AST 函数，其中同一 blob 的两个实例都对齐且有文档、完整注解，第三条失败。对齐率 2/3，两种覆盖率均为 2/2，解析相同 blob 仅一次。任意分母为零时返回空。

- **保存度量对照**　取一个带装饰器的异步方法、一个局部函数和一个空文档无参函数。对齐成功时有字段值，缺失时为 None。用本地测试分别核对 AST/CST 键、实例分子、对齐分母和 AST 总数。

**下一步 → A04.6　运行验收，自动保存结果**

#### 步骤 6　运行验收，自动保存结果

- [x] **A04.6**　执行本模块的测试，记录通过、失败和跳过数。零条测试、仅模拟数据或缺少真实依赖时，不能标成完整验收通过。

**自动比对**　自动验证短路、推导式、嵌套和四条阈值。检查空文档、无参显式返回 None、同一内容两实例及对齐失败；失败时 AST 计数不能减少。

```powershell
python -m unittest discover -s tests/unit/analysis -p test_metrics.py -v
python -m unittest discover -s tests/unit/analysis -p test_cst_features.py -v
```

| 用例 | 输入或操作 | 预期结果 |
| --- | --- | --- |
| T04 | 多种布尔表达式、推导式、异常分支、嵌套函数、异步方法 | 指标与固定样例的预期值一致，内部函数体不重复计量 |
| T05 | 对四类规则分别构造低于、等于和高于阈值的样本 | 只有严格超过阈值时触发 |
| T17 | 空文档、无参数、仅部分参数标注、显式返回 None、LibCST 失败与同一 blob 多次出现 | 两项覆盖率及对齐数正确，失败不影响 AST 指标，相同内容不重复解析 |

**通过标准**　阈值边界、作用域和对齐失败均有固定用例。

**留档与交付**　固定规则的测试结果、解析版本与特征对齐表。

**本卡收尾**　功能 PR → `main`，脱敏记录 → `backup_A`。记录两项状态。

- `git commit -m "feat(analysis): 完成函数度量及四类异味"`
- `git commit -m "feat(analysis): 补算文档和签名注解特征"`

**下一步 → A05.1　追踪函数，分析下一季度的改动**

---

### 2.2　A05｜追踪函数，分析下一季度的改动

**目标**　判断哪些定义属于同一函数，再计算期初复杂度与未来改动次数的关系。

**输入**　A02 提供指纹，A04 给度量。内存事件和期初清单足够完成本卡。A06 统一接入实际 Reader。

#### 步骤 1　准备输入和测试文件

- [x] **A05.1**　建立跨文件移动、复制、同名、缺口和季度边界的事件夹具。为一个季度预写每个身份应计入的不同 seq。

**目标文件**　`src/repolens/tracking/match.py`、`src/repolens/tracking/events.py`、`src/repolens/statistics/rq2.py`、`tests/unit/tracking/`、`tests/unit/statistics/test_rq2.py`。

- **入口**　`track(previous,changes,old_defs,new_defs) -> RevisionDelta` · `rows(reader,spec) -> list[QuarterRow]` · `summary(rows) -> list[CorrelationRow]`
- **测试文件**　`tests/unit/tracking/test_match.py`、`tests/unit/statistics/test_rq2.py`。

**对齐对象**　`src/repolens/contracts/` 的 `RevisionDelta`、`FunctionEvent`、`QuarterRow`、`CorrelationRow`。

**约束**　有歧义时不强行匹配。保留零次修改样本，各季度分开统计。

**下一步 → A05.2　收齐整次变更的全部定义**

#### 步骤 2　收齐整次变更的全部定义

- [x] **A05.2**　建立新旧引用与双指纹索引，保留重命名与路径证据。

- **构造跨文件变更**　签名接收 previous、changes、old_defs、new_defs。FunctionEvent 的两侧引用由 path、blob_oid、parser_key、local_key 组成，Git 重命名只是路径对应证据。

```text
FunctionDef = (local_key, qualified_name, occurrence:int, start_line:int,
               end_line:int, signature, content_hash, struct_hash,
               cc:int, depth:int, sloc:int, params:int, test_candidate:bool)
FunctionEvent = (seq, event_no, lineage_id?, old_ref?, new_ref?, flags[],
                 match_method, candidate_count:int, structural_change:bool?)
RevisionDelta = (changes:ChangeSet, parsed_blobs[], close_intervals[],
                 open_intervals[], events:FunctionEvent[], smell_hits[],
                 change_facts, diagnostics[])
```

- **核对哈希语义**　对 AST 深复制，去首文档、位置与注释，嵌套函数只保留签名和定义壳。内容保留函数名，结构只换当前定义名。对 ast.dump 的无坐标 UTF-8 稳定序列加规则版本和 NUL 后求 SHA-256。默认值、注解、装饰器和常量不可丢。

**下一步 → A05.3　匹配身份并输出事件**

#### 步骤 3　匹配身份并输出事件

- [x] **A05.3**　隔离解析缺口，先同名再精确改名或移动。复制分配新身份，歧义保留候选。

- **先按整次变更收集，再按顺序匹配**　按 (run_id,seq) 收齐所有受影响路径的前后定义，带上旧身份和 Git 重命名边。先建立索引，再统一消费。每条边记录 old_ref/new_ref、match_method、candidate_count、独立 flags 和证据。依稳定路径和局部键分配 event_no，重跑次序不变。

- **先隔离缺口**　必要版本解析失败，保留文件事实，结束该处可信追踪并标 gap。恢复时重新建可信状态，不能推导出整文件先删后增。不要把缺口中的候选送给其他文件抢配。
- **同名延续**　同一路径或 Git 重命名路径上限定名两侧均唯一就延续。同名但实现完全替换也按此处理，在自动核验中标记局限。重复名不能凭出现序号强行跨版本对应。
- **跨文件或改名**　对剩余消失、新增定义按 struct_hash 分组，只有双向唯一且有区分度才连边。空实现、pass、占位、省略号和简单常量返回不得自动跨名匹配。原定义仍在、又出现同体副本时保留原身份，副本建立新身份。
- **歧义与新增删除**　多个候选、拆分或重复定义标 ambiguous 并保留候选，不靠最近行号猜。解析可信且没有候选或明确整文件增删，在完成跨文件匹配后才判新增/删除。必须验证同一版本入边与出边分别不超过 1。
- **写 delta**　分别判 path_changed、name_changed、doc_changed、structural_change。只认确认延续且结构哈希改变的结构修改。仅位置改变也要切区间，旧区间在当前 seq 关闭，新区间从当前 seq 生效，身份沿用。主实验不启用相似度猜配。B 单事务写入，失败重放不得重复计事件。

**下一步 → A05.4　按季度建立样本**

#### 步骤 4　按季度建立样本

- [x] **A05.4**　锁定期初仍在的函数，保留零次修改，按不同 seq 去重。单列删除、中断和新增。

- **用内存事件代替真实 Reader**　从 snapshot_inputs(run_id,seq) 取期初全体函数，用 events(run_id,start_seq,end_seq) 读取半开区间事件。构造同一 seq 多事件、零次修改、跨季删除、同体复制、语法失败恢复和同名替换。

- **构造季度样本**　**先定期初，再数未来**　按项目、自然季度切 UTC 左闭右开区间 [q0,q1)。首季用基线，随后用紧邻上季度末快照，期初质量不合格（例如解析率低于 95%）就排除此季并记原因，不往前借。把期初有效生产函数按 lineage_id 锁定，记录当时的 CC、sloc、模块与路径。用 B 的 events 半开接口读取本季，结束序号是首个不在本季的 seq，最后一季可为末序号加一。

- 初始化每个期初身份的修改序号集合为空。只对确认结构变化加入 seq，最后取集合大小。保留零次函数。改名、移动、文档、格式、新增与删除事件本身不计。季度中新建下季再进。
- 仅整季持续存在且可跟踪者纳入主样本。另列删除、歧义、中断和删除前修改次数，核对放弃匹配和存续偏差。不能只看期末同名函数是否存在。
- 建议 QuarterRow 含 run_id、quarter、lineage_id、start_cc、start_sloc、module、change_count、included、reason。每项目每季度先全组，再按期初 SLOC 1–10、11–30、31–60、61+ 独立复算。CorrelationRow 给 repo_id、quarter、stratum、n、rho、reason 及排除计数。
- 两列分别按平均秩处理并列值，求秩的 Pearson 相关。每层单独检查 n≥30、两列非常量、追踪足够且数据完整。不可估计给空和原因。不能用零代替缺失，也不把跨季重复的同一函数拼成独立大样本。

**下一步 → A05.5　计算分层 Spearman**

#### 步骤 5　计算分层 Spearman

- [x] **A05.5**　每个项目、季度和长度层独立计算，少于 30、常量列或追踪不足则记录原因。

- **用平均秩处理并列值，单层验证 n 与常量边界**

```python
from scipy.stats import spearmanr

def estimate(pairs, complete=True):
    n = len(pairs)
    if not complete or any(x is None or y is None for x,y in pairs):
        return n, None, "incomplete"
    if n < 30:
        return n, None, "n_lt_30"
    x,y = zip(*pairs)
    if len(set(x)) < 2 or len(set(y)) < 2:
        return n, None, "constant"
    return n, float(spearmanr(x,y, nan_policy="raise").statistic), None

pairs = [(i//3+1, i//3) for i in range(30)]
assert abs(estimate(pairs)[1]-1) < 1e-12
assert estimate(pairs[:29])[2] == "n_lt_30"
assert estimate([(1,i) for i in range(30)])[2] == "constant"
assert estimate(pairs, False)[2] == "incomplete"
```

例子是含并列秩的构造数据。n=30 是本项目报告系数的下限，不保证显著性。依据 [SciPy spearmanr 说明](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.spearmanr.html)，不要把小样本渐近 p 值当作可靠证据。主结果展示有效季度数、n、方向与系数分布。若另做探索性置换检验，先论证层内可交换性，固定种子和轮数 R，仅在同一层打乱修改次数，以绝对系数不小于观察值的次数 b 算 (b+1)/(R+1)，明确多层检验局限，不作因果判断。

**下一步 → A05.6　运行验收，自动保存结果**

#### 步骤 6　运行验收，自动保存结果

- [x] **A05.6**　执行本模块的测试，记录通过、失败和跳过数。零条测试、仅模拟数据或缺少真实依赖时，不能标成完整验收通过。

**自动比对**　断言每个版本最多一条前驱和后继，复制不共用身份，同次提交仅计一次。覆盖 n=29、30、常量列、零修改和删除前事件。

```powershell
python -m unittest discover -s tests/unit/tracking -p test_match.py -v
python -m unittest discover -s tests/unit/statistics -p test_rq2.py -v
```

| 用例 | 输入或操作 | 预期结果 |
| --- | --- | --- |
| T06 | 依次做排版、改名并改测试、加判断、仅补测试 | 身份 F1 延续，结构变化一次，文件级同步率 1/3，逻辑修改口径为 0/1，Lag-3 为 1/1 且右删失 1 次 |
| T07 | 两个同体函数同时改名，候选无法唯一对应 | 输出歧义记录，不建立任意关联 |
| T08 | 某一版本语法无法解析，下个版本恢复正常 | 记录中断，不能把整份文件解释为先删除再新增 |
| T09 | 无源码变更的月份、零修改函数和恒定复杂度样本 | 分母为零时返回空值，零修改函数保留，恒定列不报告相关系数 |
| T10 | 提交时间跨月、恰在结束边界或时间倒序 | 快照和分桶遵循第一父链累计最大时间的时间约定 |

**通过标准**　匹配关系满足一对一约束，每季度各层输出样本数及不可估计原因。

**留档与交付**　匹配事件、季度函数明细和分层统计样例。

**本卡收尾**　功能 PR → `main`，脱敏记录 → `backup_A`。记录两项状态。

- `git commit -m "feat(tracking): 输出跨文件身份事件及区间更新"`
- `git commit -m "feat(rq2): 生成季度样本与分层相关统计"`

**下一步 → A06.1　在 Requests 跑完整流程**

---

### 2.3　A06｜在 Requests 跑完整流程

**目标**　生成 Requests 基准包，核验 Flask 和 Click 的扩库条件。

**输入**　先用 A03 的 CLI 和假端口编排。A06.4 才需要真实的采集、存储、统计与导出代码。

#### 步骤 1　准备输入和测试文件

- [x] **A06.1**　建立临时输出目录，准备完整运行和短试跑两套隔离输入，用模拟对象检查入口能否定位缺少的依赖。

**目标文件**　`src/repolens/cli.py`、`src/repolens/app/pipeline.py`、`src/repolens/app/bundle.py`、`configs/study.toml`、`tests/acceptance/`，另存 `experiments/validation/requests.csv`。

- **入口**　`preflight(spec) -> dict` · `run(spec) -> str` · `export_study(study_id,out_dir) -> list`
- **测试文件**　`tests/acceptance/test_requests.py`。

**对齐对象**　`src/repolens/contracts/` 的 `RunContext`、`Reader`、`RevisionDelta`、`CstFeature`、`CorrelationRow`。

**约束**　试跑和完整实验分开，检查点不能当研究终点。

**下一步 → A06.2　接通命令行和依赖**

#### 步骤 2　接通命令行和依赖

- [x] **A06.2**　先写命令行入口、配置校验和错误处理。用假的 Git、Reader、统计与导出端口验证调用顺序。

- **本机先跑模拟流程**　覆盖 register、preflight、run、export。仅在实际依赖到位后输出正式结果。接口可运行后再交接。

**下一步 → A06.3　建立配置与运行链路**

#### 步骤 3　建立配置与运行链路

- [x] **A06.3**　预检真实路径和引用，冻结配置。按序写入、补月表、回填窗口、检查 25 列表头。

- **写入冻结配置**　以下是 `configs/study.toml` 的起点。根路径、HEAD 和演示规则须先预检再冻结。无例外时移除 module_map 行。有路径配置却文件缺失、语法或键冲突时必须报错。路径相对配置文件目录，不发布本机绝对路径。

```toml
[study]
id = "python-evolution-2023-2025"
start_utc = "2023-01-01T00:00:00Z"
end_utc = "2026-01-01T00:00:00Z"
history = "first_parent"
timezone = "UTC"
snapshot = "month_end"

[analysis]
metric_version = "cc-v1"
matching = "exact"
max_blob_bytes = 2097152
min_parse_ratio = 0.95
exclude_dirs = ["vendor", "vendored", "build", ".venv", "__pycache__"]

[analysis.libcst]
enabled = true
scope = "month_end_source"
feature_version = "docs-types-v1"
features = ["docstring", "signature_annotations"]

[cochange]
lag_k = 3
window_policy = "complete_only"
module_map = "module_map.toml"
mapping_strategy = "explicit_then_heuristic"
mapping_rule_version = "path-v1"
test_name_prefixes = ["test_"]
test_name_suffixes = ["_test"]
allow_unique_basename = true
shared_test_globs = ["**/conftest.py", "tests/helpers/**"]

[thresholds]
sloc = 50
params = 5
depth = 4
cc = 10

[[repositories]]
id = "requests"
ref = "HEAD"
source_roots = ["requests/", "src/requests/"]
test_roots = ["tests/"]

[[repositories]]
id = "flask"
ref = "HEAD"
source_roots = ["flask/", "src/flask/"]
test_roots = ["tests/"]

[[repositories]]
id = "click"
ref = "HEAD"
source_roots = ["click/", "src/click/"]
test_roots = ["tests/"]
```

- **register / preflight**　校验窗口、唯一项目 ID、阈值、根冲突和排除项。B 验完整父链、历史迁移、起点前最后基线和冻结 tip。C 验显式覆盖、共享路径、完整模块名与同名歧义。配置摘要包括规则和有效覆盖表内容，只有本地注册保存真实目录。
- **run**　先 open_run，恢复时核对仓库、对象、配置和版本。B0 全树初始化，后续只读变化 blob。解析和 track 放在写事务外，按序带 C 的分类交 apply_revision。检查点仅随成功事务前进。按月末补 CST 后调 C 聚合与 B 的 save_month。重启后补缺月。全历史齐了再调 C 窗口与 save_lag，按月分组在窗口判定后做。交出 A 的 RQ2 两类记录。
- **同步与滞后契约**　纯模式不计，含 source 为 S，含 test/support 为 T。同改数除以含源码数。仅 S=1,T=0 起算同库后三步，文档与合并也占位，不满三步即 censored。完整时每路径先显式、再跳过共享、再最长根与完整模块或唯一末段。首次确认交集为 hit，同步内显式优先，无交集且歧义影响判断才 unmapped，否则 miss。其他起点为 not_applicable。Lag-3 仅 hit/(hit+miss)。分母零为空。

```csv
run_id,seq,sha,month,is_merge,S,T,source_churn,ast_complete,structural_change,test_def_changed,sync_num,sync_den,lag3_status,lag3_num,lag3_den,lag3_distance,lag3_match_sha,lag3_mapping_source,matched_module,source_path,test_path,sync_rate,lag3_rate,reason
```

**下一步 → A06.4　一次集成并运行 Requests**

> 需要 B05.2 的代码和预检清单、C04.4 的导出版本。若尚未收到，在日志标记“待输入”，从 A06.4 恢复。

#### 步骤 4　一次集成并运行 Requests

> **输入检查**　一次取 B05.2 提供的采集、存储、计时脚本及 Requests 根路径记录，以及 C04.4 提供的映射、统计、导出与绘图实现。这里不等性能数据或 10 条核验记录。先用清单里的 SHA 验证两份输入针对同一版本，路径不一致时再找涉及的负责人。

- [x] **A06.4**　自动核对仓库路径、冻结 SHA、目录和生效配置。与共享输入不一致则停止，不启动真实批次。

按预检通过的配置运行。核对七表、图、配置、摘要和诊断。冻结 RepoLens 代码 SHA、上游 tip 与 baseline、时间范围、配置摘要、run_id、完整主线序列、只读数据库副本及实验包。数据库通过 SQLite 备份接口或正常关闭后复制，不能漏掉 WAL 中的写入。
**本步交付**　把这份 Requests 基准包的共享位置、版本与校验值写进团队可读的交接清单，供 B05.3、C04.5 自取。不要把数据库提交进 Git。

- **用冻结清单验证输入与产物**　**export**　读取完成的运行。C 生成 revisions、function_events、monthly_metrics、quarterly_functions、cochange、comparison、diagnostics 七个 CSV 和 figures/ 的 SVG、300 dpi PNG、源数据。UTF-8，缺失为空。检查上面列序与 (run_id,seq) 唯一，逐月用四个贡献列复算，两类来源之和等于 hit，仅源码数等于 hit+miss+censored+unmapped。全运行重复率不可平均。对照一张图定位具体 SHA 和函数。

- **检查发布是否可复现**　**可复现发布**　暂存目录写 config.resolved.toml、生效的 module_map.toml 或无覆盖声明。manifest.json 写 URL、tip、基线、窗口、配置摘要、算法/LibCST/环境版本、样本量、排除与时间调整数、相对路径和校验值。对正文产物做 SHA-256，避免清单自哈希。校验存在性、列头、行数和摘要，再发布并登记 artifacts。失败保留诊断，禁止把半成品标成功。公共规则变动要新建运行并先复测 Requests。

- **用 Requests 验证一次完整前台流程**　仅登记 Requests，替换为本机真实路径。对齐 B03 预检及 C02 例外，保存实际命令、运行 ID 和路径清单。

```powershell
python -m repolens register requests "repos/requests"
python -m repolens preflight --config configs/study.toml --repo requests
python -m repolens run --config configs/study.toml --repo requests
python -m repolens export --study python-evolution-2023-2025 --repo requests --out results/requests
```

**下一步 → A06.5　核验 Requests 首批函数与变更关联**

#### 步骤 5　核验 Requests 首批函数与变更关联

- [x] **A06.5**　按固定种子抽 5 个函数和部分变更上下文，提取原始代码与行号，在读取程序输出前生成独立对照记录。

**自动核验**　直接从 Git 原文逐行记录计数和匹配依据。禁止调用被测度量、追踪代码生成对照值。保留原始记录、程序结果和差异。

- **生成首批对照记录**　先选 Requests 月末 5 个代表函数与部分变更上下文。独立计算参数、有效行、最大深度和 CC，复核文档和签名注解。S01 有效行数 >50，S02 参数数 >5，S03 最大嵌套深度 >4，S04 圈复杂度 >10。等于阈值不命中。根据签名、函数体和调用点对齐新旧定义。记录关联边及依据，计入 A08 总量。

按稳定 ID 排序，记录种子、分层及数量。先保存独立核验记录，再读取程序结果。保留无法判定项和样本缺口，禁止以模拟数据补足。

```powershell
$repo = $item.repo
$sha = $item.sha
$path = $item.path
git -C $repo show "${sha}:$path"
$parent = git -C $repo rev-parse --verify "$sha^1"
git -C $repo -c core.quotePath=false diff -M50% --name-status $parent $sha
```

若提交删除或移动了文件，用第一父哈希和旧路径读取旧定义。根版本只能用于初始化。

**下一步 → A06.6　运行验收，自动保存结果**

#### 步骤 6　运行验收，自动保存结果

- [x] **A06.6**　执行本模块的测试，记录通过、失败和跳过数。零条测试、仅模拟数据或缺少真实依赖时，不能标成完整验收通过。

**自动比对**　核对同一提交与配置下的 100、500、完整区间冷热结果，检查 B 的两份快照、C 的 10 条样本、A 的首批标签和七表。抓取某月复算两率，列出未解决差异和实际成本。

```powershell
python -m unittest discover -s tests/acceptance -p test_requests.py -v
```

| 用例 | 输入或操作 | 预期结果 |
| --- | --- | --- |
| T01 | 基线含两个文件，后续仅一个文件改变 | 月末快照仍包含另一个文件和其中所有函数 |
| T03 | 文件名包含中文、空格、制表符，发生重命名 | 路径可还原，普通内容迁移不产生虚假逻辑修改 |
| T06 | 依次做排版、改名并改测试、加判断、仅补测试 | 身份 F1 延续，结构变化一次，文件级同步率 1/3，逻辑修改口径为 0/1，Lag-3 为 1/1 且右删失 1 次 |
| T10 | 提交时间跨月、恰在结束边界或时间倒序 | 快照和分桶遵循第一父链累计最大时间的时间约定 |
| T11 | 写入中途终止后恢复，与干净重跑比较 | 无重复事件、无区间重叠，业务表和导出明细一致 |
| T12 | 用 CLI 导出指定月份的协同数据与静态图 | SQLite、CSV 重算与图中数值一致，未安装 Web 依赖时也可完成 |
| T13 | 仓库含未提交编辑、浅历史或缺失对象 | 不读取工作区编辑，缺少必要历史时给出明确失败原因 |
| T14 | 路径迁移、空月份、测试辅助文件、纯文件模式变更 | 目录变动可解释，无变更月份延续快照，测试与模式口径符合约定 |
| T17 | 空文档、无参数、仅部分参数标注、显式返回 None、LibCST 失败与同一 blob 多次出现 | 两项覆盖率及对齐数正确，失败不影响 AST 指标，相同内容不重复解析 |
| T19 | 同一仓库仅覆盖一条测试路径，另有嵌套目录的 `test_*.py` 和 `*_test.py` | 显式覆盖排除同路径的自动候选，其他路径照常回退。命中行分别导出 `explicit` 或 `heuristic` |
| T20 | 完整窗口中分别出现通用辅助文件、同名歧义、明确的其他模块测试，均无其他命中 | 依次为 `miss`、`unmapped`、`miss`，来源列均为空 |
| T21 | 同一步骤存在两类命中，或第 1 步启发式命中、第 2 步显式命中 | 同一步骤优先显式，跨步骤优先最早命中。两种来源计数之和等于命中数 |

**联调**　使用真实的接口实现跑全套测试。统计 RepoLens 自身核心算法分支覆盖率，目标至少 80%，列明未覆盖分支和原因。

```powershell
python -m unittest discover -s tests/acceptance -p test_micro_repo.py -v
```

```powershell
python -m coverage run --branch --source=src/repolens -m unittest discover -s tests
python -m coverage report -m
```

**通过标准**　提供统一版本、实测成本、两份快照和样本对照的摘要。

**本卡收尾**　功能 PR → `main`，脱敏记录 → `backup_A`。记录两项状态。

- `git commit -m "feat(app): 集成可恢复分析与实验包"`
- `git commit -m "docs(checkpoint): 记录 Requests 完整窗口验收"`

**下一步 → A06.7　检查扩库条件**

> 需要 B 的性能与快照摘要、C 的协同核验结果。若尚未收到，在日志标记“待输入”，从 A06.7 恢复。

#### 步骤 7　检查扩库条件

- [ ] **A06.7**　核对下列证据，按批次生成摘要，列出缺项和差异。

- **核实能否扩展到三库**　核对 B05 同一结束点的 100、500 和完整主线冷热实验，两份全量扫描对照，C 的 10 次含源提交、七表和两率。性能日志至少包含机器、版本、样本数、试验次数、冷/热标志、阶段时间与总时长、峰值 RSS、唯一 blob 数、AST 和 CST 命中率、CST 实际解析数与数据库体积。 T12 从单月原始计数复算，检查静态图与摘要。

**自动判定**　A06 测试和首批对照通过、B05 冷热实验可复现且两份快照一致、C04 七表和 10 条核验记录齐备、输入版本及复算结果一致时输出 `pass`。缺失必需数据输出 `pending`，存在未解释差异或测试失败输出 `retest`。将状态、版本、依据和复测入口写进共享的 M2 摘要。仅 `pass` 允许正式扩库。

**留档与交付**　Requests 基准包、阶段核验摘要与扩库状态。通过后一次登记 Flask、Click 的完整引用及配置标识。

**阶段完成条件**　Requests 基准包与扩库状态已保存。A06.7 的 M2 摘要为 `pass` 时进入正式扩库。否则记录缺项与恢复条件，暂停正式扩库。核对功能 PR 和 `backup_A` 的同步状态。

**下一步 → 阶段三（M3） · A07.1　依次运行 Flask 和 Click**

## 阶段三（M3）　扩展到 Flask 和 Click

**任务顺序**　A07 依次运行 Flask 和 Click → A08 核对三库样本，完成工程验收

**阶段产物**　三库实验包和函数追踪评价。

> **开始条件**　A 已在 Requests 的阶段结果中确认可以扩库，并登记 Flask、Click 的完整 SHA。若缺少结论，只能准备模拟样例和脚本，不能开启正式实验。

### 3.1　A07｜依次运行 Flask 和 Click

**目标**　在相同口径下生成两库只读结果，供 B、C 一次取用。

**输入**　用三个假 manifest 先验证不一致配置会失败。到 A07.2 再读取独立预检结果。

#### 步骤 1　准备输入和测试文件

- [ ] **A07.1**　先用三份模拟 manifest 测试。改变其中一个窗口或阈值，让程序明确拒绝比较。

**目标文件**　`src/repolens/app/study.py`、`src/repolens/app/bundle.py`、`configs/study.toml`、`tests/acceptance/test_study.py`，另存 `experiments/validation/study-checks.md`。

- **入口**　`freeze_study(spec,preflights) -> dict` · `validate_bundle(bundle) -> list[str]`
- **测试文件**　`tests/acceptance/test_study.py`。

**对齐对象**　`src/repolens/contracts/` 的 `RunContext`、`Reader`、`QuarterRow`、`CorrelationRow`。

**约束**　保留逐库结果和独立 run_id。只在两库均成功后发布双库结果。

**下一步 → A07.2　读取并校验两库预检输入**

> 需要 B06.3 和 C05.2 的两库输入。若尚未收到，在日志标记“待输入”，从 A07.2 恢复。

#### 步骤 2　读取并校验两库预检输入

> **输入检查**　B06.3 提供两库根目录、时间与历史预检，C05.2 提供两库映射或明确的无覆盖说明、可运行的比较代码。缺输入时先写 A08 评分测试。

- [ ] **A07.2**　核对 B06、C05 的版本、目录和映射。检查公共窗口、算法及阈值是否与 Requests 相同，发现变更即报告并停止正式运行。

- **发出预检清单，收齐两条独立输入**　UTC [2023-01-01, 2026-01-01)，各库冻结 tip 和前置基线。以第一父链顺序为准，提交者时间取从旧到新的累计最大值分桶，每月取严格早于下月首日的最后版本。 读取 B06 提交的两库根路径、历史迁移、完整引用与基线。C05 提交实际显式例外、辅助项和冲突反例。Requests 必须有完整成本记录和验收证据。

- **按相同口径冻结三库**　requests/、flask/、click/ 及各自 src/ 前缀只是候选，测试候选为 tests/。核对实际目录和版本摘要。公共规则保持 cc-v1、精确匹配、月末 LibCST、K=3 完整窗口与解析率 95% 门槛。S01 有效行数 >50，S02 参数数 >5，S03 最大嵌套深度 >4，S04 圈复杂度 >10。等于阈值不命中。 若公共窗口或算法改变，先重跑 Requests。

**下一步 → A07.3　按顺序运行，集中发布两库结果**

#### 步骤 3　按顺序运行，集中发布两库结果

- [ ] **A07.3**　登记两个新仓库，先 Flask 后 Click，分别导出。保留每库的独立结果和日志，合并后进行对照。

- **登记并预检**　仅首次登记时使用示例路径，替换为本地完整仓库。

```powershell
python -m repolens register flask "repos/flask"
python -m repolens register click "repos/click"
python -m repolens preflight --config configs/study.toml
```

- **两库一次发布**　先验证可复用的 Requests 结果。两个新库完成后统一提供代码版本、每库 tip、baseline、run_id、配置摘要、完整主线、数据库只读副本和实验包。若只有一库成功，保留成功结果，补齐后一起登记。

```powershell
python -m repolens run --config configs/study.toml --repo flask
python -m repolens export --study python-evolution-2023-2025 --repo flask --out results/flask
python -m repolens run --config configs/study.toml --repo click
python -m repolens export --study python-evolution-2023-2025 --repo click --out results/click
python -m repolens export --study python-evolution-2023-2025 --out results
```

**下一步 → A07.4　检查可比性和发布文件**

#### 步骤 4　检查可比性和发布文件

- [ ] **A07.4**　核对有效月、季度样本量、两项分母与排除原因，检查文件的存在性和校验值。

- **核对数据可比性**　月末 RQ1 包含所有生产函数，低质量月份留标记。RQ2 按各项目季度分层，样本不足或常量标明原因。RQ3 同步率为同改数/含源数。同一仓库内，只有 S=1、T=0 才是 Lag-3 起点。其后文档、合并、仅测试都占一步，不满三步一律 censored。完整时依次求模块交集，首次可确认命中即 hit，同一步优先 explicit。无命中时，有影响判断的非辅助路径歧义才算 unmapped，否则 miss。非起点为 not_applicable。命中率为 hit/(hit+miss)，零分母留空。 RQ4 仅对照同口径指标和有效月份，不平均各月比率。

```csv
run_id,seq,sha,month,is_merge,S,T,source_churn,ast_complete,structural_change,test_def_changed,sync_num,sync_den,lag3_status,lag3_num,lag3_den,lag3_distance,lag3_match_sha,lag3_mapping_source,matched_module,source_path,test_path,sync_rate,lag3_rate,reason
```

- **用冻结清单验证输入与产物**　**export**　读取完成的运行。C 生成 revisions、function_events、monthly_metrics、quarterly_functions、cochange、comparison、diagnostics 七个 CSV 和 figures/ 的 SVG、300 dpi PNG、源数据。UTF-8，缺失为空。检查上面列序与 (run_id,seq) 唯一，逐月用四个贡献列复算，两类来源之和等于 hit，仅源码数等于 hit+miss+censored+unmapped。全运行重复率不可平均。对照一张图定位具体 SHA 和函数。

- **检查发布是否可复现**　**可复现发布**　暂存目录写 config.resolved.toml、生效的 module_map.toml 或无覆盖声明。manifest.json 写 URL、tip、基线、窗口、配置摘要、算法/LibCST/环境版本、样本量、排除与时间调整数、相对路径和校验值。对正文产物做 SHA-256，避免清单自哈希。校验存在性、列头、行数和摘要，再发布并登记 artifacts。失败保留诊断，禁止把半成品标成功。公共规则变动要新建运行并先复测 Requests。

- **A07 验收**　核对冻结配置、两库运行和可复现包。记录六份快照和 30 次提交核验的接收状态。A08 汇总剩余差异与复测结果。

**下一步 → A07.5　运行验收，自动保存结果**

#### 步骤 5　运行验收，自动保存结果

- [ ] **A07.5**　执行本模块的测试，记录通过、失败和跳过数。零条测试、仅模拟数据或缺少真实依赖时，不能标成完整验收通过。

**自动比对**　比对冻结哈希、算法版本、配置和有效月份。选一个图源点自动追到对应 SHA 和文件。公共规则不一致时停止汇总。

```powershell
python -m unittest discover -s tests/acceptance -p test_study.py -v
```

| 用例 | 输入或操作 | 预期结果 |
| --- | --- | --- |
| T01 | 基线含两个文件，后续仅一个文件改变 | 月末快照仍包含另一个文件和其中所有函数 |
| T10 | 提交时间跨月、恰在结束边界或时间倒序 | 快照和分桶遵循第一父链累计最大时间的时间约定 |
| T11 | 写入中途终止后恢复，与干净重跑比较 | 无重复事件、无区间重叠，业务表和导出明细一致 |
| T12 | 用 CLI 导出指定月份的协同数据与静态图 | SQLite、CSV 重算与图中数值一致，未安装 Web 依赖时也可完成 |
| T13 | 仓库含未提交编辑、浅历史或缺失对象 | 不读取工作区编辑，缺少必要历史时给出明确失败原因 |
| T14 | 路径迁移、空月份、测试辅助文件、纯文件模式变更 | 目录变动可解释，无变更月份延续快照，测试与模式口径符合约定 |
| T17 | 空文档、无参数、仅部分参数标注、显式返回 None、LibCST 失败与同一 blob 多次出现 | 两项覆盖率及对齐数正确，失败不影响 AST 指标，相同内容不重复解析 |
| T19 | 同一仓库仅覆盖一条测试路径，另有嵌套目录的 `test_*.py` 和 `*_test.py` | 显式覆盖排除同路径的自动候选，其他路径照常回退。命中行分别导出 `explicit` 或 `heuristic` |
| T20 | 完整窗口中分别出现通用辅助文件、同名歧义、明确的其他模块测试，均无其他命中 | 依次为 `miss`、`unmapped`、`miss`，来源列均为空 |
| T21 | 同一步骤存在两类命中，或第 1 步启发式命中、第 2 步显式命中 | 同一步骤优先显式，跨步骤优先最早命中。两种来源计数之和等于命中数 |

**联调**　在冻结版本跑回归测试。

```powershell
python -m unittest discover -s tests/acceptance -p test_micro_repo.py -v
```

**通过标准**　两份实验结果可独立读取，清单中版本与输入一致。

**留档与交付**　双库只读结果、配置差异与追溯链。A08 的评分可独立开展。

**本卡收尾**　功能 PR → `main`，脱敏记录 → `backup_A`。记录两项状态。

- `git commit -m "feat(app): 校验跨库实验口径与配置复用"`
- `git commit -m "docs(experiment): 归档三库冻结清单与诊断摘要"`

**下一步 → A08.1　核对三库样本，完成工程验收**

---

### 3.2　A08｜核对三库样本，完成工程验收

**目标**　以独立自动核验标签评估函数追踪，汇总三库验收结果。

**输入**　已有 A07 双库输出和 Requests 首批标签，先用固定样例的预期边集与预测边集测试评分函数。

#### 步骤 1　准备输入和测试文件

- [ ] **A08.1**　把已核的 Requests 样本按唯一 ID 导入。先用固定样例的预期边集测试评分程序，避免真实样本参与调参。

**目标文件**　`experiments/validation/sample.py`、`experiments/validation/score.py`、`src/repolens/statistics/rq2.py`，另存 `experiments/validation/labels.csv`。

- **入口**　`sample_ids(pool,seed,strata) -> list` · `score_links(gold,pred) -> dict`
- **测试文件**　`tests/unit/tracking/test_link_scores.py`、`tests/unit/statistics/test_rq2.py`。

**对齐对象**　`src/repolens/contracts/` 的 `FunctionDef`、`CstFeature`、`FunctionEvent`、`QuarterRow`。

**约束**　隔离调参集和核验集。先保存核验标签，再打开追踪输出。

**下一步 → A08.2　固定抽样范围**

#### 步骤 2　固定抽样范围

- [ ] **A08.2**　先去重 M2 样本。提取样本 ID、版本、文件和行号，排除预测标签。

- **盘点已做的 Requests 样本**　取 M2 存下的 5 份函数记录和已标注上下文，以样本 ID 去重。补 Flask 与 Click 各 5 个代表函数及剩余的匹配上下文，合计 15 个函数、跨项目 30 组上下文。

按稳定 ID 排序，记录种子、分层及数量。先保存独立核验记录，再读取程序结果。保留无法判定项和样本缺口，禁止以模拟数据补足。

```powershell
$repo = $item.repo
$sha = $item.sha
$path = $item.path
git -C $repo show "${sha}:$path"
$parent = git -C $repo rev-parse --verify "$sha^1"
git -C $repo -c core.quotePath=false diff -M50% --name-status $parent $sha
```

若提交删除或移动了文件，用第一父哈希和旧路径读取旧定义。根版本只能用于初始化。

**下一步 → A08.3　补齐剩下的函数样本**

#### 步骤 3　补齐剩下的函数样本

- [ ] **A08.3**　先清点已核的 Requests 样本，把 Flask 和 Click 各 5 个函数的原始片段排在一张表中。

**自动核验**　对新增 10 个函数独立计算度量和文档、注解特征。与 Requests 的 5 条记录按仓库、SHA 和函数标识合并去重。

- **15 个函数**　每库 5 个，从真实月末选简单、复杂、装饰、异步或嵌套等不同样本。用 `git show <sha>:<path>` 打开当时文件，记限定名、同名序号和行号。从原始源码独立提取有效行、决策点、嵌套层级和排除接收参数后的参数列表，独立算四个指标和异味，再检查首文档、参数与返回注解，最后比对 AST/CST 输出。

- **有效行**　tokenize 得到标记跨度，排除空行、纯注释、缩进/换行控制符和模块、类、函数开头的字符串文档节点。每个仍有代码标记的物理行只算一次。函数从定义行到结束行，独立内层定义及其装饰器整块剔除，内层另计。文件按全文件去重，保留模块语句，不加总各函数。区分文档字符串与赋给变量的字符串。中文列偏移要统一字节与字符坐标。
- **参数**　按 posonlyargs、args、vararg、kwonlyargs、kwarg 各元素计一次，不算 / 或裸 * 分隔符。实例和类方法去约定的首个位置接收者 self/cls，staticmethod、模块函数、局部函数不跳过。示例 `def f(self,x,/,*args,y,**kw)` 作实例方法计 4，作静态方法计 5。注解统计复用同一参数枚举器。

只从当前函数 body 起步，基础分 1。下表是完整计分口径，其他节点本身不增加，但继续访问其子表达式。碰到单独定义、类体和 Lambda 后停止下钻，内层函数另算。不要对整个函数直接 ast.walk 后再对内层重复统计。

| AST 节点或结构 | CC 增量 | 实现检查 |
| --- | --- | --- |
| If，含 elif | 每个 +1 | elif 在 AST 中也是 If |
| IfExp | +1 | 条件表达式也有分支 |
| For、AsyncFor、While | 各 +1 | 循环 else 不再增加 |
| BoolOp 的 And 或 Or | len(values)−1 | a and b and c 加 2，混合短路按各自节点计 |
| ExceptHandler | 每个 +1 | try 与 try* 的 except、except* 都算，Try 本身不加 |
| ListComp、SetComp、DictComp、GeneratorExp | 容器 +0 | 每个 comprehension 生成子句加 1，每个 ifs 元素再加 1，内部布尔仍另算 |
| Match 的每个 match_case | 非无条件兜底 +1，有 guard 再 +1 | 无守卫的裸 _ 或无条件捕获 +0，带守卫的 _ 计 2。守卫内部短路另加 |
| else、finally、with、async with、return、普通调用 | +0 | 例如 return 中的 IfExp 仍加 1 |
| 嵌套定义、Lambda | 外层 +0 | 不把内部控制流重复加给外层 |

**深度**　初始 0。进入一层 if、循环、try、with、match 语句块（含相应异步及 TryStar）加一，分别访问各分支，返回时退栈，取最大值。if/elif/else 同层，try/except/else/finally 同层，match 的 case 之间同层。若 orelse 仅有 If，查该节点起始 token 是 elif 还是 else 后的独立 if，后者要再加一。建议按语句块测深度，短路、推导式和三元表达式只改变 CC。把这一实现细节锁在 T04。

| 规则 | 严格超过 | 等值与首次触发 |
| --- | --- | --- |
| S01 长函数 | sloc > 50 | 50 不命中，51 命中 |
| S02 参数过多 | params > 5 | 5 不命中，6 命中 |
| S03 嵌套过深 | depth > 4 | 4 不命中，5 命中 |
| S04 高复杂度 | cc > 10 | 10 不命中，11 命中 |

- 首语句字符串字面量去空白后非空才算有效文档。普通注释不算。按相同参数枚举统计显式注解，不读类型注释。返回注解单列，有 `-> None` 也算。fully_annotated = annotated_params == params 且 has_return_annotation，无参数只检查返回。

**下一步 → A08.4　自动核验变更关联**

#### 步骤 4　自动核验变更关联

- [ ] **A08.4**　去重并展示剩余样本的第一父、子版本源码与候选定义，不显示模型或程序预测。样本跨库合计 30 组。

**自动核验**　按定义、参数、调用位置与变化上下文生成关联、无关联或无法判定标签，保存证据后比对预测。标记评分来源为自动对照，报告一致率、精确率、召回率、F1 及无法判定数量。

- **跨库 30 组变更上下文**　按修改、改名、移动、复制、未匹配和歧义分层。第一父与子树两边同时查看完整文件和调用位置，记所有可能关联，先独立标出应连的边与明确不连的边。缺证据组另标无法判定。不能照抄程序的 lineage_id。禁止依据核验集调整匹配阈值。
- **自动算分**　已判定组中，预测边集合与独立对照边集合完全相同才算整组正确。相对自动对照的组准确率=完全一致组数/已判定组数。按边集合交集、预测独有、对照独有分别求 TP、FP、FN，精确率 TP/(TP+FP)，召回率 TP/(TP+FN)，F1=2TP/(2TP+FP+FN)。放弃率建议提前固定为程序主动放弃的待配旧定义数/有候选的待配旧定义总数，另列无候选和对照无法判定。零分母留空。按完整 SHA 校验记录，再用集合交集和差集自动验证一个含错配的样例。测试样例的预期值为 {a,b}，预测为 {b,c}，TP、FP、FN 各为 1，F1 为 0.5，整组判错。

- **处理追踪和季度异常**　对同名延续、双向唯一的结构相同、同体复制、歧义与中断分别核对。若同一旧版本延续到两处，保留原始错误并加回归。

**下一步 → A08.5　复算季度并调查异常**

#### 步骤 5　复算季度并调查异常

- [ ] **A08.5**　按层复算相关系数，核对零修改、删除前修改和追踪中断，保留有效季度及原因。

- **构造季度样本**　**先定期初，再数未来**　按项目、自然季度切 UTC 左闭右开区间 [q0,q1)。首季用基线，随后用紧邻上季度末快照，期初质量不合格（例如解析率低于 95%）就排除此季并记原因，不往前借。把期初有效生产函数按 lineage_id 锁定，记录当时的 CC、sloc、模块与路径。用 B 的 events 半开接口读取本季，结束序号是首个不在本季的 seq，最后一季可为末序号加一。

- 初始化每个期初身份的修改序号集合为空。只对确认结构变化加入 seq，最后取集合大小。保留零次函数。改名、移动、文档、格式、新增与删除事件本身不计。季度中新建下季再进。
- 仅整季持续存在且可跟踪者纳入主样本。另列删除、歧义、中断和删除前修改次数，核对放弃匹配和存续偏差。不能只看期末同名函数是否存在。
- 建议 QuarterRow 含 run_id、quarter、lineage_id、start_cc、start_sloc、module、change_count、included、reason。每项目每季度先全组，再按期初 SLOC 1–10、11–30、31–60、61+ 独立复算。CorrelationRow 给 repo_id、quarter、stratum、n、rho、reason 及排除计数。
- 两列分别按平均秩处理并列值，求秩的 Pearson 相关。每层单独检查 n≥30、两列非常量、追踪足够且数据完整。不可估计给空和原因。不能用零代替缺失，也不把跨季重复的同一函数拼成独立大样本。

- **用平均秩处理并列值，单层验证 n 与常量边界**

```python
from scipy.stats import spearmanr

def estimate(pairs, complete=True):
    n = len(pairs)
    if not complete or any(x is None or y is None for x,y in pairs):
        return n, None, "incomplete"
    if n < 30:
        return n, None, "n_lt_30"
    x,y = zip(*pairs)
    if len(set(x)) < 2 or len(set(y)) < 2:
        return n, None, "constant"
    return n, float(spearmanr(x,y, nan_policy="raise").statistic), None

pairs = [(i//3+1, i//3) for i in range(30)]
assert abs(estimate(pairs)[1]-1) < 1e-12
assert estimate(pairs[:29])[2] == "n_lt_30"
assert estimate([(1,i) for i in range(30)])[2] == "constant"
assert estimate(pairs, False)[2] == "incomplete"
```

例子是含并列秩的构造数据。n=30 是本项目报告系数的下限，不保证显著性。依据 [SciPy spearmanr 说明](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.spearmanr.html)，不要把小样本渐近 p 值当作可靠证据。主结果展示有效季度数、n、方向与系数分布。若另做探索性置换检验，先论证层内可交换性，固定种子和轮数 R，仅在同一层打乱修改次数，以绝对系数不小于观察值的次数 b 算 (b+1)/(R+1)，明确多层检验局限，不作因果判断。

**下一步 → A08.6　运行验收，自动保存结果**

#### 步骤 6　运行验收，自动保存结果

- [ ] **A08.6**　执行本模块的测试，记录通过、失败和跳过数。零条测试、仅模拟数据或缺少真实依赖时，不能标成完整验收通过。

**自动比对**　按冻结版本汇总 15 个函数、30 组关联、6 份快照、30 次含源码提交。运行评分并列出有效季度、异常、所有缺项和复现入口，受影响结果标待核验。

```powershell
python -m unittest discover -s tests/unit/tracking -p test_link_scores.py -v
python -m unittest discover -s tests/unit/statistics -p test_rq2.py -v
```

| 用例 | 输入或操作 | 预期结果 |
| --- | --- | --- |
| T04 | 多种布尔表达式、推导式、异常分支、嵌套函数、异步方法 | 指标与固定样例的预期值一致，内部函数体不重复计量 |
| T05 | 对四类规则分别构造低于、等于和高于阈值的样本 | 只有严格超过阈值时触发 |
| T06 | 依次做排版、改名并改测试、加判断、仅补测试 | 身份 F1 延续，结构变化一次，文件级同步率 1/3，逻辑修改口径为 0/1，Lag-3 为 1/1 且右删失 1 次 |
| T07 | 两个同体函数同时改名，候选无法唯一对应 | 输出歧义记录，不建立任意关联 |
| T08 | 某一版本语法无法解析，下个版本恢复正常 | 记录中断，不能把整份文件解释为先删除再新增 |
| T09 | 无源码变更的月份、零修改函数和恒定复杂度样本 | 分母为零时返回空值，零修改函数保留，恒定列不报告相关系数 |
| T17 | 空文档、无参数、仅部分参数标注、显式返回 None、LibCST 失败与同一 blob 多次出现 | 两项覆盖率及对齐数正确，失败不影响 AST 指标，相同内容不重复解析 |

**联调**　在冻结版本跑完整回归，并附未覆盖分支清单。统计 RepoLens 自身核心算法分支覆盖率，目标至少 80%，列明未覆盖分支和原因。

```powershell
python -m unittest discover -s tests/acceptance -p test_micro_repo.py -v
```

```powershell
python -m coverage run --branch --source=src/repolens -m unittest discover -s tests
python -m coverage report -m
```

**通过标准**　汇总四套材料、缺失项和评分。

**本卡收尾**　功能 PR → `main`，脱敏记录 → `backup_A`。记录两项状态。

- `git commit -m "test(tracking): 补充复核发现的边界回归"`
- `git commit -m "docs(rq2): 汇总脱敏核验结果、错误分析与相关性限制"`

**下一步 → A08.7　执行最终工程验收**

> 需要 B06 的快照总表和 C05 的协同核验及图表。若尚未收到，在日志标记“待输入”，从 A08.7 恢复。

#### 步骤 7　执行最终工程验收

- [ ] **A08.7**　核对下列证据，按批次生成摘要，列出缺项和差异。

- **异常季度**　从季度样本逆查月末快照、第一父链、合并与目录迁移。检查追踪缺口、删除或恒定列是否改变样本。不能把未解释的峰值写成维护者动机。

- **核验 M3**　收齐 B06 的六份月末独立全扫、C05 的 30 次提交路径与窗口证据。核对 RQ1–RQ4 表图和各自分母，比较实验包摘要与实测版本，列出无法判定的样本和未解决差异。

**自动判定**　按批次核对 15 个函数、30 组关联、6 份快照、30 次提交、RQ1–RQ4 和干净环境复测结果。必需输入缺失记 `pending`，测试失败、数据冲突或复现失败记 `retest`，检查通过记 `pass`。单列自动对照的错配与无法判定样本，不将有效的算法误差当作采集失败。主线和备份状态分别记录。

**留档与交付**　可复现的三库实验包、脱敏的核验结果与自动评分、未决问题清单。原始对照记录单独留档。

**M3 交付核查**　执行 `git fetch origin`，用 `git ls-tree -r --name-only origin/main -- worklog/` 确认无个人记录。对照已合并的 PR 和实际文件清单，在只含远端 `main` 的干净副本安装依赖，执行微型验收和完整测试，核实三人模块及复现材料齐全。检查远端 `backup_A` 的最新备份和未同步文件。分别报告主线与备份状态、已验证的版本、复现命令和未解决项。待合并、待推送或验证失败时保留对应待办。
