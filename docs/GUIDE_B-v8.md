# RepoLens｜B 操作手册 v8

**项目仓库**　[nywj07/RepoLens](https://github.com/nywj07/RepoLens)　默认分支 `main`。

**工作目录**　首次规划后，若本机尚无项目副本，在选定的父目录执行 `git clone --branch main https://github.com/nywj07/RepoLens.git`。进入 `RepoLens` 根目录执行 B00.1。已有副本时直接进入项目并核对 `origin`。

**任务范围**　`mining/`、`storage/`、仓库预检、性能测量与快照对照。

**可以参考的发给 Agent的提示词**

> 读取 RepoLens-项目总体技术设计方案-v3.md、TEAM_WORKLOAD-v2.md、ROADMAP_B-v2.md 和 GUIDE_B-v4.md 了解项目情况以及我所承担的任务，梳理好执行顺序及思路。

>执行任务时注意以下几点（本次对话仅作要求说明，不要直接开始执行任务）：每张卡保留独立的代码变更、测试命令和结果。缺真实输入先做本地样例与脚本，遇到阶段等待点时写清已完成内容、缺少哪份产物和从哪个步骤恢复。本人自检项由我填写，可把同一段的核对材料一次列给我。不要逐卡请求队友确认，不代填实验和人工结论，不擅自推送或发消息。过程中如果有不确定的地方及时询问我，不要擅自做决定。
>要求保留执行日志，以便及时了解每轮任务进行后的任务更新情况和回溯。

>从首个未完成步骤开始完成当前可做的任务，每完成一个步骤就停止本轮对话，把状态和完成情况返回给我，出现问题之后及时返回问题情况让我来进行决定。过程中如果有不确定的地方及时询问我，不要擅自做决定。及时更新日志和任务清单。。

**每轮返回**　当前编号及状态 → 结果与证据路径 → 下一步编号及操作。受阻时列出缺项、来源和恢复条件。卡末另列主线和备份状态。仅在本步通过时勾选并进入下一编号，缺输入或需复测时保留当前编号。

| 阶段 | 任务顺序 | 结束时应得到 |
| --- | --- | --- |
| 准备 | B00 | 开发环境、进度清单和独立备份目录 |
| 一 · M1 | B01 → B02 | 五版 Git 夹具和 SQLite 写入器 |
| 二 · M2 | B03 → B04 → B05 | Requests 性能日志和两份快照 |
| 三 · M3 | B06 | 共六份快照对照和复跑结果 |
| 四 · M4 | B07 | 采集、存储与性能章节，独立复跑与复审（待 A 的 paper/STYLE） |

## 开始前　准备环境

### B00　确认项目目录和运行环境

- [ ] **B00.1**　确认正式项目，隔离个人记录

在 RepoLens 项目根目录核对仓库、分支、远端和账号，保留已有改动。若没有项目地址或写入权限，向 A 获取。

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
| Git 采集、数据库迁移、快照查询、性能脚本及测试 | 正式开发目录 | 功能分支发起 PR，合入 `main` |
| 验收必需的配置、脱敏样例、运行命令、结果摘要和大文件获取说明 | 正式开发目录 | 随对应功能一起合入 `main` |
| 进度、日志、草稿、个人手册副本、排错截图、原始对照表、临时脚本和未定稿文件 | `worklog/B/` | 筛选并脱敏后单独备份到 `baceup_B` |
| 令牌、私钥、含隐私的原件、虚拟环境、缓存、数据库和第三方仓库副本 | 本地隔离目录 | 两边都不上传。确需共享的大型实验包按约定渠道交付，记录版本与校验值 |

检查项目根 `.gitignore` 是否已有 `/worklog/`。共享规则由 A01 统一维护。共享规则生效前，在正式仓库的本地排除文件（`git rev-parse --git-path info/exclude`）中按需追加 `/worklog/`，保留已有内容。先执行 `git check-ignore -v -- worklog/B/progress.md`，确认命中后再写入。

若 `worklog/` 已被跟踪，先备份，再对确认需移出的文件执行 `git rm --cached -- <具体路径>`，单独提交修正。未合并的历史中含临时文件时，暂停 PR，从干净基线重新整理正式变更。发现凭据立即停止上传并报告。

| 每轮自动更新的文件 | 内容 |
| --- | --- |
| `worklog/B/progress.md` | 标出当前编号、完成或等待状态、恢复步骤，分开记录正式交付与个人备份 |
| `worklog/B/run.log` | 追加步骤号、版本、命令、退出码、测试结果、改动路径、证据位置与下一步。重试另起一条 |
| `worklog/B/evidence/<步骤号>/` | 测试输出、差异表或截图。大文件只记相对位置、版本和摘要 |

追加进度和日志。写入失败时保留原文件并报告原因。

**下一步 → B00.2　检查 Python 环境**

- [ ] **B00.2**　检查 Python 环境并验证依赖

核对 Python 3.12 和 Git。复用已有虚拟环境。优先按依赖锁安装，无锁时执行示例安装命令。

```powershell
git --version
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install coverage psutil
```

若无法激活，用 `.\.venv\Scripts\python.exe` 代替 python。存在 pyproject.toml 后执行 `python -m pip install -e .`。把实际版本与依赖检查结果写入日志。被研究的仓库保持只读，测试提交只写到临时仓库。

**下一步 → B00.3　分开设置正式交付与个人备份**

- [ ] **B00.3**　准备功能分支和个人备份目录

**1. 创建功能分支**　从最新 `origin/main` 建分支。M2、M3 分别使用 `feat/b-m2`、`feat/b-m3` 或按 Issue 命名。已有分支核对后复用。保留未提交的修改，禁止强制切换。

```powershell
git fetch origin
git switch --no-track -c feat/b-m1 origin/main
git branch --show-current
```

**2. 初始化独立备份目录**　在正式仓库根目录设置 PowerShell 变量。核对远端属于同一 RepoLens 项目，地址中不得包含明文凭据。

```powershell
$project = git rev-parse --show-toplevel
$url = git remote get-url origin
$backup = Join-Path (Split-Path -Parent $project) 'RepoLens-baceup_B'
git ls-remote --exit-code --heads origin refs/heads/baceup_B
```

- 备份目录已存在时，核对 `git -C $backup remote get-url origin`、`git -C $backup branch --show-current` 和工作区状态。只复用同仓库的 `baceup_B`，不覆盖已有目录。
- 目录不存在且查询退出码为 0 时，执行 `git clone --branch baceup_B $url $backup` 取回已有备份。
- 目录不存在且查询退出码为 2 时，先执行 `git clone --branch main $url $backup`。成功后执行 `git -C $backup switch --no-track -c baceup_B`。首次推送在有实际备份内容后进行。
- 其他退出码代表查询失败，保留本地记录并报告。若暂时不能联网或无权写入旁边的目录，标记“备份待同步”，可继续已有本地任务。

**通过标准**　核对两处的目录、分支、远端和提交身份。备份目录暂不可用时保留本地记录，标记待同步。

**每卡交付操作**　仅在产生实际变更并已获授权时执行。用真实路径和卡号替换示例值。

| 顺序 | 操作 | 成功依据 |
| --- | --- | --- |
| 1 · 正式成果 | `git add -- <正式文件>` 后检查 `git diff --cached` 并按卡提交。检查 `git diff --name-status origin/main...HEAD` 和 `git log --oneline origin/main..HEAD -- worklog/` | 代码、配置和测试完整，PR 内容与历史不含个人记录 |
| 2 · 送入主线 | 从功能分支执行 `git push -u origin HEAD`，创建或更新到 `main` 的 PR。合并前用本次 SHA 交接 | 推送后记待合并。刷新 `origin/main`，核实合并和可运行性后记已入主线 |
| 3 · 个人备份 | 同步远端后将脱敏记录按相对路径复制到备份目录的 `worklog/B/`。本卡源码、测试、配置和未定稿副本可存入 `snapshot/<卡号>/` | 记录对应正式 SHA、文件清单和未提交状态 |
| 4 · 核实备份 | 单独提交并推送备份，无变更时跳过 | 远端 `refs/heads/baceup_B` 与备份目录 `HEAD` 的 SHA 一致 |

**备份命令**　备份分支已存在于远端时，复制前在干净工作区执行 `git -C $backup pull --ff-only origin baceup_B`。分叉或路径冲突时保留两份并报告，禁止强推。复制前排除凭据、隐私路径和第三方仓库副本。

```powershell
git -C $backup branch --show-current
git -C $backup status --short
git -C $backup add -f -- worklog/B/progress.md worklog/B/run.log
git -C $backup diff --cached --name-status
git -C $backup diff --cached
```

仅在 `baceup_B` 内对已检查的具体文件使用 `-f`，用于越过项目对日志的忽略规则。其他证据和快照按同样方式逐文件加入。确认暂存区全部位于 `worklog/B/` 且内容可上传，再按实际卡号执行。

```powershell
git -C $backup commit -m "backup(B): 保存 B01 的进度和验证记录"
git -C $backup push -u origin HEAD:refs/heads/baceup_B
git -C $backup rev-parse HEAD
git -C $backup ls-remote --heads origin refs/heads/baceup_B
```

**分支限制**　禁止将 `baceup_B` 合回开发分支或 `main`。禁止 `git add .` 和 `git push --all`。仅在备份中找到的正式文件需单独取回、补测并提交。主线不得依赖 `worklog/B/`。

**命令参数**　调用含 `$item` 的 PowerShell 样例前，从本次任务的项目配置、夹具或冻结样本构造 `$item`。`repo` 为本地仓库根目录，`sha` 为当前样本完整提交哈希，`path` 为 Git 相对路径。按命令所需字段校验，缺值时停在当前编号并记录缺项。只读示例按实际路径运行。

**数据流**

```text
本地 Git 仓库 + 冻结版本 + UTC 时间范围
  ↓ B：第一父链 / 文件树 / 双侧路径 / blob 字节
ChangeSet + BlobInput ──→ A 解析与追踪 ──→ RevisionDelta
  ↓ B：一次变更一个事务，区间、缓存、检查点进入 SQLite
只读 Reader ──→ A 补算与季度分析 / C 同步率与图表
  ↑ B 接收 A 调用的回填接口，保存月表、窗口结果与产物索引
```

**下一步 → 阶段一（M1） · B01.1　造一个能反复运行的小仓库**

## 阶段一（M1）　用小仓库跑通流程

> **进度（B，更新至 2026-12-19）**　本阶段已 **完成并合入 main**。当前分支 `feat/b-m2`，已跟进组长 `register_artifacts`、`finish_run`、快照/回读修复。全部测试 `244 passed`（`.venv312`，`python -m unittest discover -s tests`）。

**任务顺序**　B01 造一个能反复运行的小仓库 → B02 把历史写进可恢复的数据库

**阶段产物**　五版 Git 夹具和 SQLite 写入器。

### 1.1　B01｜造一个能反复运行的小仓库

**目标**　得到五个真实版本，用它们检查 Git 读取是否正确。

**输入**　拿到写权限后先用临时目录和普通字典建夹具，A01 发出类型后换成 ChangeSet。

#### 步骤 1　准备输入和测试文件

- [ ] **B01.1**　建立临时目录夹具，固定作者、提交者和 UTC 时间。先写测试，限定夹具只向临时仓库写入。

**目标文件**　`tests/fixtures/git/build.py`、`src/repolens/mining/history.py`。

- **入口**　`build_micro_repo(tmp) -> dict[str,str]` · `iter_changes(spec) -> Iterator[ChangeSet]` · `read_blob(oid) -> BlobInput`
- **测试文件**　`tests/unit/mining/test_history.py`。

**对齐对象**　`src/repolens/contracts/` 的 `Revision`、`FileChange`、`ChangeSet`、`BlobInput`。

**约束**　从提交对象读取历史，使用实际生成的 SHA，不依赖未提交的编辑。

**下一步 → B01.2　创建五版临时仓库**

#### 步骤 2　创建五版临时仓库

- [ ] **B01.2**　在临时目录按顺序写入 B0 基线、C1 改排版、C2 改函数名并改测试、C3 加判断、C4 补测试。保存每个标签对应的完整 SHA。

- **创建可重复的临时仓库**　用 TemporaryDirectory 建空目录，在该目录执行 git init -b main。每次写文件、按路径 git add、git commit 并用 git rev-parse HEAD 记录真实哈希。用子进程 env 固定作者、提交者和两个 UTC 日期，在临时库关闭自动换行转换。不要动实验仓库或全局 Git 配置。

B 用临时 Git 构造下表，A、C 可以使用等价的内存记录。文件是 src/pkg/calc.py 与 tests/test_calc.py。B0 的 total(price, count) 返回 price * count，测试检查 total(2, 3) 等于 6。提交者时间可从 2022-12-31 UTC 起依次每天递增，基线在实验起点之前。标签不是任务编号。

| 标签 | 唯一改动 | 函数事件 | S/T | Lag-3 预期 |
| --- | --- | --- | --- | --- |
| B0 | 初始化 `total(price, count)` 返回乘积和一份测试 | 建立 F1，CC=1 | 不计 | 无起点 |
| C1 | 仅修改源码空白与注释 | F1 结构不变 | 1/0 | `hit`，第 1 步 C2，`heuristic` |
| C2 | 函数改名 `subtotal`，测试同步改调用 | F1 改名，逻辑未改 | 1/1 | `not_applicable` |
| C3 | 新增负数判断 | F1 结构修改一次，CC=2 | 1/0 | `censored`，仅剩一步 |
| C4 | 只补负数测试 | 生产函数不变 | 0/1 | `not_applicable` |

**验算**　F1 是同一个函数的代号。文件级同步率为 1/3，只有 C3 是已追踪函数的结构变化，同步率为 0/1。C1 后三步完整，在 C2 首次命中，距离 1，来源 heuristic。C3 虽然看见 C4，但后面只剩一步，按完整窗口法右删失。所以 Lag-3 为 1/1，另列 1 次删失。不能说 C2 的测试是为 C1 而写。

**下一步 → B01.3　把 Git 输出转换成对象**

#### 步骤 3　把 Git 输出转换成对象

- [ ] **B01.3**　用第一父链确定先后顺序。生成一个基线和四次变更。每个文件保留新旧两侧，新增无旧侧，删除无新侧。

- **把每一步转成协议对象**　新增缺旧侧、删除缺新侧，重命名保留双侧。下面的 ? 表示可空。

```text
Revision    = (run_id, seq:int, sha, first_parent?, parent_count:int,
               committed_at, bucket_time, is_baseline:bool)
FileChange  = (change_no:int, kind:A|D|M|R|T, old_path?, new_path?,
               old_oid?, new_oid?, old_role?, new_role?, added:int?,
               deleted:int?, rename_score:int?, mode_only:bool)
ChangeSet   = (revision:Revision, files:FileChange[])
BlobInput   = (object_format, blob_oid, raw:bytes)
```

- **读取临时仓库的主线和差异**　把 $repo 示例替换为临时库目录。基线树用 B0，后续每次以实际第一父 P 与子提交 C 配对。M1 实现微仓需要的读取路径，同时保留以下输入边界。

```powershell
$repo = $item.repo
git -C $repo rev-parse --is-inside-work-tree
git -C $repo rev-parse --is-shallow-repository
git -C $repo rev-parse --show-object-format
$tip = git -C $repo rev-parse --verify --end-of-options 'HEAD^{commit}'
git -C $repo log --first-parent --reverse --format='%H%x00%P%x00%ct' $tip
$C = $tip
$P = git -C $repo rev-parse --verify "$C^1"
git -C $repo ls-tree -r -z $P
git -C $repo diff-tree -r --no-commit-id --raw --no-abbrev -M50% -z --no-ext-diff --no-textconv $P $C
git -C $repo diff --numstat -z -M50% --no-ext-diff --no-textconv $P $C
# 以下命令由 Python 通过 stdin 发送完整 OID，不在终端直接启动
# git -C $repo cat-file --batch
```

- Python 用 `subprocess.run(["git", *args], cwd=repo, capture_output=True, check=True, timeout=limit)`。只允许注册目录、验证后的哈希，保留 stderr，出错报告阶段与对象。读取工作树编辑会污染历史，不做 checkout。浅历史不能覆盖基线、父链断裂、缺必要对象就终止正式运行。根可初始化，不计一次变更。
- log 这条命令的每行仅有哈希、父列表和秒数，可以按行再按 NUL 拆三段。根父列表为空。验证相邻记录的第一父等于上一条 SHA。若本地 Git 简化了父列表，用 `git cat-file -p <sha>` 头部的全部 parent 行核对。合并只做一次第一父到子树的净差，parent_count>1 留给 C 分层。

**下一步 → B01.4　处理真实的文件名和重命名**

#### 步骤 4　处理真实的文件名和重命名

- [ ] **B01.4**　按 NUL 字节分隔路径，按长度读取文件内容。另建合并和特殊路径用例，保持五版仓库不变。

按 [Git 差异格式](https://git-scm.com/docs/diff-format) 处理。下文 NUL 是一个 0 字节，TAB 是一个制表符。不要对路径调用 strip、splitlines 或 Windows 的 normpath。先切字节再解码。UTF-8 失败要保留可逆的原始字节表示并诊断，例如在 evidence 中留 hex，禁止静默替换后合并两条路径。

- **ls-tree**　每条到 NUL 为止，首次 TAB 前是 mode、type、OID，之后原样作路径。只接受普通 blob 模式 100644/100755。跳过 120000 符号链接和 160000 子模块。基线遍历所有路径，注入完整文件集，别生成同步分母。
- **raw**　读 `:oldmode newmode oldoid newoid R087 NUL old NUL new NUL`。R 分数转整数 87，读两路径。A/D/M/T 读一个路径，A 旧侧和 D 新侧置空，全零对象也转空。T 是类型改变，不是测试标志，普通文件与链接切换按普通侧退出或进入处理。M 两侧路径和 OID 相同且只有权限变化才置 mode_only。纯重命名即使 0 行也保留。禁用复制检测，如遇未支持状态停下留原记录。
- **numstat**　每条开头段只按 TAB 切两次。普通形如 `3 TAB 2 TAB path NUL`，重命名形如 `0 TAB 0 TAB NUL old NUL new NUL`。第三段空意味着再读两次 NUL。二进制的短横线存 NULL。用原始路径对匹配 raw，普通单路径在关联前用 (path,path)，重命名用双路径，不按数组下标拼接。核对两路记录基数，不一致标诊断，未知行数不能补 0。Windows 无法创建带 TAB 的普通文件名，T03 可用原始 bytes 流或临时 Git 树对象验证。
- **blob**　参照 [git cat-file 批处理](https://git-scm.com/docs/git-cat-file/2.50.0)。复用一个 `Popen(["git","cat-file","--batch"], cwd=repo, stdin=PIPE, stdout=PIPE, stderr=logfile)`。逐个写入已验证的 ASCII OID 加换行并 flush。响应头用 readline，若为 missing 或 EOF 则中止该次读取并诊断。否则校验返回 OID、blob、十进制长度。循环读取精确长度再消费一个 LF，内容本身可以有 NUL 或换行。超过 2,097,152 字节时分块排空正文及 LF 后报过大，或关进程重开。截断和尾标错误不能沿用错位流。finally 关闭管道、等待并检查退出码。不得让未消费的 stderr 堵塞子进程。

- **给双侧路径分类**　双侧分别分类，先排除 vendor、vendored、build、.venv、__pycache__ 等受控目录，再判测试根或确认过的测试命名下的 Python 文件（conftest.py 等共享项为 support），再判生产根 .py，其余 other。按路径段比较并保留大小写，移动跨角色要保留双方。传给 A 的是原始 bytes，编码声明交 A 解析。源文件解析失败仍有文件级变化、诊断和追踪缺口。

- **另建两个不会干扰四步样例的测试**　分支上两次提交后以 --no-ff 合并，第一父链只增加一条整合记录。再用带中文、空格的文件做重命名，在 Windows 用原始字节补 TAB 文件名。

**下一步 → B01.5　运行验收，自动保存结果**

#### 步骤 5　运行验收，自动保存结果

- [ ] **B01.5**　执行本模块的测试，记录通过、失败和跳过数。零条测试、仅模拟数据或缺少真实依赖时，不能标成完整验收通过。

**自动比对**　由脚本读出五个实际 SHA 和第一父列表，按标签顺序比较。单独验证包含两次侧分支修改的合并只记一次。

```powershell
python -m unittest discover -s tests/unit/mining -p test_history.py -v
```

| 用例 | 输入或操作 | 预期结果 |
| --- | --- | --- |
| T02 | 分支中有两次修改，随后合并到主线 | 合并相对第一父版本只统计一次，侧分支不再重复出现 |
| T03 | 文件名包含中文、空格、制表符，发生重命名 | 路径可还原，普通内容迁移不产生虚假逻辑修改 |
| T06 | 依次做排版、改名并改测试、加判断、仅补测试 | 身份 F1 延续，结构变化一次，文件级同步率 1/3，逻辑修改口径为 0/1，Lag-3 为 1/1 且右删失 1 次 |

**通过标准**　五个标签对应真实提交，合并测试不重复计数。

**留档与交付**　五版哈希表、临时仓库脚本和特殊路径测试。

**本卡收尾**　功能 PR → `main`，脱敏记录 → `baceup_B`。记录两项状态。

- `git commit -m "test(mining): 构造可重放的微型仓库"`
- `git commit -m "feat(mining): 输出基线及有序变更"`

**下一步 → B02.1　把历史写进可恢复的数据库**

---

### 1.2　B02｜把历史写进可恢复的数据库

**目标**　保证中途失败不留下半条记录，重新运行也不会重复计算。

**输入**　用 B01 的基线和模拟的 RevisionDelta。在内存库验证。若 A01 尚未发布，用下方字段在测试目录造等价对象，正式交付前换为真实协议。

#### 步骤 1　准备输入和测试文件

- [ ] **B02.1**　准备空内存库和磁盘临时库。在测试中构造 B0 和 C1 两份增量，预先固定未改文件应保留的断言。

**目标文件**　`src/repolens/storage/migrations/001_initial.sql`、`src/repolens/storage/writer.py`、`tests/integration/storage/test_apply.py`。

- **入口**　`open_run(spec) -> RunContext` · `apply_revision(run_id, delta) -> None` · `read_checkpoint(run_id) -> int`
- **测试文件**　`tests/integration/storage/test_apply.py`。

**对齐对象**　`src/repolens/contracts/` 的 `RunContext`、`RevisionDelta`、`FunctionEvent`。

**约束**　同一序号对应不同 SHA 时拒绝写入，基线无统计行。

**下一步 → B02.2　造两次最小写入**

#### 步骤 2　造两次最小写入

- [ ] **B02.2**　先造 B0 的两个文件和 C1 的一次修改。用内存中的假解析结果，验证未改文件仍然存在。

- **先构造一次写入的最小输入**　每次变更一个事务。读 run_id 与 seq 对应的版本，满足 start_seq ≤ seq 且 (end_seq 为空或 seq < end_seq) 才有效，不能把结束点再算一次。 B0 提供两条文件，C1 只改变其中一条。用假定义和事件预置 F1，两侧引用为 path、blob_oid、parser_key、local_key，持久化时解析为 analysis_id。

```text
Revision    = (run_id, seq:int, sha, first_parent?, parent_count:int,
               committed_at, bucket_time, is_baseline:bool)
FileChange  = (change_no:int, kind:A|D|M|R|T, old_path?, new_path?,
               old_oid?, new_oid?, old_role?, new_role?, added:int?,
               deleted:int?, rename_score:int?, mode_only:bool)
ChangeSet   = (revision:Revision, files:FileChange[])
FunctionEvent = (seq, event_no, lineage_id?, old_ref?, new_ref?, flags[],
                 match_method, candidate_count:int, structural_change:bool?)
RevisionDelta = (changes:ChangeSet, parsed_blobs[], close_intervals[],
                 open_intervals[], events:FunctionEvent[], smell_hits[],
                 change_facts, diagnostics[])
```

**下一步 → B02.3　建立空库和约束**

#### 步骤 3　建立空库和约束

- [ ] **B02.3**　把 14 张表放入同一个初始迁移。用全新的测试库运行，核对表数量、外键和重复主键回滚。不要在旧库反复执行初始化。

- **在空库建表**　把完整迁移放入列出的 SQL 文件。M1 先使用运行、版本、变更、区间和检查点，预留后续缓存、月表和统计回填。

建议放在 `src/repolens/storage/migrations/001_initial.sql`。一次建全 14 张表，M1 先读写基础表。如果已有精简库就另写递增迁移，用 user_version 和表结构核对，勿在旧库重跑初始化。每个连接单独开启外键和忙等待，WAL 初始化在事务外。时间整数为 UTC 秒，布尔量写 0/1，未知为 NULL，月份为 YYYY-MM。分析键、规则和配置规范化后保存。存储层附加字段如 mode、装饰器、文档摘要优先在存储层内部保存。仅当现有契约确实不能表达必要数据时，将失败样例与兼容建议一次报给 A。

**初始迁移文件 · 以下 14 张表作为一个整体执行**

```sql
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
```

- **立即验证空库和主键回滚**　在仓库根目录用 Python 运行这段，或将逻辑写入 test_apply.py 的 unittest 方法。

```python
import sqlite3
from pathlib import Path
ddl = Path("src/repolens/storage/migrations/001_initial.sql").read_text(encoding="utf-8")
db = sqlite3.connect(":memory:", isolation_level=None)
db.executescript(ddl)
assert db.execute("SELECT count(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchone()[0] == 14
db.execute("BEGIN IMMEDIATE")
try:
    for _ in range(2):
        db.execute("INSERT INTO repositories VALUES(?,?,?,?)", ("r","demo","local","sha1"))
except sqlite3.IntegrityError:
    assert db.execute("SELECT count(*) FROM repositories").fetchone()[0] == 1
    db.rollback()
else:
    raise AssertionError("主键约束未生效")
assert db.execute("SELECT count(*) FROM repositories").fetchone()[0] == 0
assert not db.execute("PRAGMA foreign_key_check").fetchall()
db.close()
```

**下一步 → B02.4　一次提交只写一个事务**

#### 步骤 4　一次提交只写一个事务

- [ ] **B02.4**　先查序号和哈希，再写文件、函数与事件，最后更新检查点。同序同哈希应无副作用，同序不同哈希必须报错。

- **实现顺序写入和重复执行保护**　只在事务外做 Git 读取与 AST 计算。下表标出写入顺序涉及的接口，M1 先交付 open_run、apply_revision、read_checkpoint 和最小的 active_at。

| 调用 | B 维护的表 | 必须满足 |
| --- | --- | --- |
| `open_run(spec) -> RunContext` | `repositories`、`analysis_runs` | 锁定仓库、研究窗口、基线、工具版本及配置摘要。不同配置生成新运行 |
| `get_blob(key)`、`save_cst(key, features, status)` | `blob_analysis`、`function_defs` | AST 键含对象格式、OID、解析键。CST 另记版本及对齐状态，避免重复解析 |
| `apply_revision(run_id, delta)` | `revisions`、`file_changes`、解析缓存、`file_intervals`、`function_intervals`、`function_events`、`smell_hits`、`change_summary`、`diagnostics` | 同一事务写变更并推进检查点。重复同序同哈希不重复计数，同序不同哈希拒绝写入 |
| `read_checkpoint(run_id)`、`active_at(run_id, seq)` | `analysis_runs`、两类区间及定义 | 区间左闭右开，结束序号为空表示仍有效。断点续跑从最近成功序号的下一条开始 |
| `save_month(run_id, rows)`、`save_lag(run_id, rows)` | `snapshots`、`change_summary` | 分别按月和序号幂等更新。全区间写完才回填 Lag-3，不能把断点当作右边界 |
| `register_artifacts(study_id, items)` | `artifacts` | 记录相对路径、类型及内容摘要。A 校验文件存在后再发布 |

- open_run 固定对象格式、tip、baseline、配置与工具摘要。缓存键 (object_format, blob_oid, parser_key)，解析键含 Python/度量/指纹版本。更改异味阈值可复用原度量，但按新运行重算命中。CST 键另含库与特征版本，状态 pending、ok、partial、failed。换键时原子清旧特征再回填，不用新缓存重建旧发布结果。
- A 在事务外备齐解析与匹配。单写者用 `isolation_level=None` 显式 BEGIN IMMEDIATE，先查同序号。若同哈希已完成则结束事务返回，异哈希拒绝，跳号也拒绝。新记录必须 seq=checkpoint+1，首个为 0，后续校验第一父。
- 插 revisions，再写文件差异、解析缓存与定义。用唯一键查询真实 analysis_id，禁止 REPLACE 删除被引用记录。关闭旧文件和函数区间 end_seq=当前序号，校验影响行数后插新区间、事件、异味、诊断。按路径+OID+解析键+局部键解析引用。基线无 change_summary。变化行通过 A 调 C 的分类函数取得，两侧 AST 失败不能合成删除。
- 最后 `UPDATE analysis_runs SET checkpoint_seq=:s WHERE run_id=:r AND checkpoint_seq=:prev`，要求恰改一行再 COMMIT。任何异常在事务仍活动时 ROLLBACK，再在独立短事务记错误。T11 人为在关区间后、推进检查点后但提交前分别抛错。重开检查检查点仍为上一序号，旧定义仍活动，新事件为零。

**下一步 → B02.5　还原指定版本**

#### 步骤 5　还原指定版本

- [ ] **B02.5**　运行文件、函数两条查询。C2 应只有改名后的 F1，复杂度仍为 1。用模拟变更和临时库完成本卡自测。

- **验证没改的文件仍在，且 C2 只返回一版 F1**　每次变更一个事务。读 run_id 与 seq 对应的版本，满足 start_seq ≤ seq 且 (end_seq 为空或 seq < end_seq) 才有效，不能把结束点再算一次。

**读回两个集合**　下列两条 SQL 使用命名参数 `{"run_id": "r", "seq": 2}`。先确认该序号已提交。文件行用于文件规模与解析率，函数行用于身份度量。不能通过内连接丢失失败文件或把文件行数乘以函数数。

```sql
SELECT f.path, f.role, f.blob_oid, a.status, a.file_sloc
FROM file_intervals f LEFT JOIN blob_analysis a ON f.analysis_id=a.analysis_id
WHERE f.run_id=:run_id AND f.start_seq<=:seq
  AND (f.end_seq IS NULL OR :seq<f.end_seq)
ORDER BY f.path;
```

```sql
SELECT i.lineage_id, i.path, d.qualified_name, d.cc, d.sloc
FROM function_intervals AS i
JOIN function_defs AS d
  ON d.analysis_id = i.analysis_id AND d.local_key = i.local_key
WHERE i.run_id = :run_id AND i.role = 'source'
  AND i.start_seq <= :seq
  AND (i.end_seq IS NULL OR :seq < i.end_seq)
ORDER BY i.path, d.qualified_name, i.lineage_id;
```

- **本地造数验证**　用固定 delta 覆盖重复写入与重开。构造四行摘要，核对基线无摘要、C2 的 F1 已改名且 CC=1。完整 Git → CLI → 统计只由 A 在 A03 集成。

B 用临时 Git 构造下表，A、C 可以使用等价的内存记录。文件是 src/pkg/calc.py 与 tests/test_calc.py。B0 的 total(price, count) 返回 price * count，测试检查 total(2, 3) 等于 6。提交者时间可从 2022-12-31 UTC 起依次每天递增，基线在实验起点之前。标签不是任务编号。

| 标签 | 唯一改动 | 函数事件 | S/T | Lag-3 预期 |
| --- | --- | --- | --- | --- |
| B0 | 初始化 `total(price, count)` 返回乘积和一份测试 | 建立 F1，CC=1 | 不计 | 无起点 |
| C1 | 仅修改源码空白与注释 | F1 结构不变 | 1/0 | `hit`，第 1 步 C2，`heuristic` |
| C2 | 函数改名 `subtotal`，测试同步改调用 | F1 改名，逻辑未改 | 1/1 | `not_applicable` |
| C3 | 新增负数判断 | F1 结构修改一次，CC=2 | 1/0 | `censored`，仅剩一步 |
| C4 | 只补负数测试 | 生产函数不变 | 0/1 | `not_applicable` |

**验算**　F1 是同一个函数的代号。文件级同步率为 1/3，只有 C3 是已追踪函数的结构变化，同步率为 0/1。C1 后三步完整，在 C2 首次命中，距离 1，来源 heuristic。C3 虽然看见 C4，但后面只剩一步，按完整窗口法右删失。所以 Lag-3 为 1/1，另列 1 次删失。不能说 C2 的测试是为 C1 而写。

**下一步 → B02.6　运行验收，自动保存结果**

#### 步骤 6　运行验收，自动保存结果

- [ ] **B02.6**　执行本模块的测试，记录通过、失败和跳过数。零条测试、仅模拟数据或缺少真实依赖时，不能标成完整验收通过。

**自动比对**　自动触发写入失败，比较故障前、回滚后、重试后的检查点和事件数。前两次相同，最后一次只增加本次应有的记录。同序异哈希必须失败。

```powershell
python -m unittest discover -s tests/integration/storage -p test_apply.py -v
```

| 用例 | 输入或操作 | 预期结果 |
| --- | --- | --- |
| T01 | 基线含两个文件，后续仅一个文件改变 | 月末快照仍包含另一个文件和其中所有函数 |
| T06 | 依次做排版、改名并改测试、加判断、仅补测试 | 身份 F1 延续，结构变化一次，文件级同步率 1/3，逻辑修改口径为 0/1，Lag-3 为 1/1 且右删失 1 次 |
| T11 | 写入中途终止后恢复，与干净重跑比较 | 无重复事件、无区间重叠，业务表和导出明细一致 |

**仅排错时使用**　仅在集成版已存在且需要复现故障时使用。B02 的完成条件不含 A03 联调。

```powershell
python -m unittest discover -s tests/acceptance -p test_micro_repo.py -v
```

**通过标准**　空库迁移、重复写入、回滚后重试均通过。

**留档与交付**　B01–B02 的代码版本、五版样例、数据库迁移和回滚证据，一次提供给 A03。

**本卡收尾**　功能 PR → `main`，脱敏记录 → `baceup_B`。记录两项状态。

- `git commit -m "feat(storage): 初始化表与唯一约束"`
- `git commit -m "test(storage): 校验原子提交及重复写入"`

**阶段完成条件**　五版 Git 夹具和 SQLite 写入器已保存。核对功能 PR 和 `baceup_B` 的同步状态。

> ✅ B01 已完成（PR fa07061 合入 main）：`tests/fixtures/git/build.py`（B0–C4 五版）、`mining/history.py`（iter_changes/read_blob）、`tests/unit/mining/test_history.py`。
> ✅ B02 已完成（PR fa07061 合入 main）：`storage/migrations/001_initial.sql`（14 表）、`storage/writer.py`（open_run/apply_revision/read_checkpoint/active_at），Lag-3 回填三项修正（reason 幂等、run_id 校验、命中距离校验）见 `tests/integration/storage/test_save_lag.py`。

**下一步 → 阶段二（M2） · B03.1　从 Requests 读取真实历史**

## 阶段二（M2）　在 Requests 上验证

**任务顺序**　B03 从 Requests 读取真实历史 → B04 从任意版本恢复当时的文件和函数 → B05 测量耗时，独立还原 Requests 两个版本

**阶段产物**　Requests 性能日志和两份快照。

> **进度（B，更新至 2026-12-21）**　当前分支 `feat/b-m2`，已并入 origin/main 的 A06 完整集成（含 87fe318 兼容修复与 --experiment-id 隔离）。**B05.3 / B05.4 已实测完成**：三档冷/热全链路 18 轮，业务输出与 A 发布的基准 requests-v2.sqlite 逐行一致；两份快照独立全扫对照全部 pass。**B05.5 验收（2026-12-21）** acceptance 23 + micro 11 + 全量 255 通过，coverage --branch 分支 **84%**（≥80% 达标，证据 `worklog/B/evidence/B05/coverage-report.txt`）。仅剩向 A06 汇总 M2 摘要并请签收；A 签收前不启动另外两库正式分析。

### 2.1　B03｜从 Requests 读取真实历史

**目标**　定位研究起点、主线和源码目录，避免把目录迁移误判成代码消失。

**输入**　基于 B01 的命令封装，先用 raw、numstat 和 batch 字节流模拟中文路径、倒序时间和截断，真实预检只做 Requests。

#### 步骤 1　准备输入和测试文件

- [ ] **B03.1**　把字节流样例与真实仓库路径分开。先用合成数据覆盖父链断裂、路径含制表符、倒序时间和批量读取截断。

**目标文件**　`src/repolens/mining/preflight.py`、`src/repolens/mining/diff.py`、`src/repolens/mining/batch.py`、`tests/unit/mining/`。

- **入口**　`preflight(spec) -> dict` · `parse_diff(raw, numstat) -> list[FileChange]` · `read_blob(oid) -> BlobInput`
- **测试文件**　`tests/unit/mining/test_preflight.py`、`tests/unit/mining/test_diff.py`、`tests/unit/mining/test_batch.py`。

**对齐对象**　`src/repolens/contracts/` 的 `Revision`、`ChangeSet`、`FileChange`、`BlobInput`、`Diagnostic`。

**约束**　按字节分隔路径，不读取工作区里未提交的修改。

**下一步 → B03.2　固定版本和时间范围**

#### 步骤 2　固定版本和时间范围

- [ ] **B03.2**　对本机 Requests 完整仓库只读预检。记录 tip、起点之前最后一个版本和所有父哈希。用累计最大值处理倒序时间，不能先按日期排序。

- **冻结 Requests 输入并检查真实历史**　在本地完整仓库里取对象。研究窗口为 UTC [2023-01-01, 2026-01-01)，期望 36 月、12 季度。先做 Requests。下面用 PowerShell 展示参数，改成本机目录。末段演示末端一对有父提交的版本，实际应遍历选中的 P、C。批处理命令要从 Python 启动，不能让 PowerShell 文本管道改写字节。

```powershell
$repo = 'D:\repos\requests'
git -C $repo rev-parse --is-inside-work-tree
git -C $repo rev-parse --is-shallow-repository
git -C $repo rev-parse --show-object-format
$tip = git -C $repo rev-parse --verify --end-of-options 'HEAD^{commit}'
git -C $repo log --first-parent --reverse --format='%H%x00%P%x00%ct' $tip
$C = $tip
$P = git -C $repo rev-parse --verify "$C^1"
git -C $repo ls-tree -r -z $P
git -C $repo diff-tree -r --no-commit-id --raw --no-abbrev -M50% -z --no-ext-diff --no-textconv $P $C
git -C $repo diff --numstat -z -M50% --no-ext-diff --no-textconv $P $C
# 以下命令由 Python 通过 stdin 发送完整 OID，不在终端直接启动
# git -C $repo cat-file --batch
```

- Python 用 `subprocess.run(["git", *args], cwd=repo, capture_output=True, check=True, timeout=limit)`。只允许注册目录、验证后的哈希，保留 stderr，出错报告阶段与对象。读取工作树编辑会污染历史，不做 checkout。浅历史不能覆盖基线、父链断裂、缺必要对象就终止正式运行。根可初始化，不计一次变更。
- log 这条命令的每行仅有哈希、父列表和秒数，可以按行再按 NUL 拆三段。根父列表为空。验证相邻记录的第一父等于上一条 SHA。若本地 Git 简化了父列表，用 `git cat-file -p <sha>` 头部的全部 parent 行核对。合并只做一次第一父到子树的净差，parent_count>1 留给 C 分层。
- **倒序时间修正**　先得到完整的旧→新链再切片。以提交者 %ct 秒为原值，累计最大值作分桶时间。不得按时间重排序或先用 --since 截断。例子中原始时间 [90,110,105,120,130]，校正后 [90,110,110,120,130]，调整 1 次。窗口 [100,130) 的基线取 90，三个有效序号为 1、2、3。月界若为 120，快照取序号 2，恰等于边界的 120 归下月。

```python
def bucket(times, start, end):
    assert start < end
    ordered, corrections = [], 0
    for raw in times:
        t = max(raw, ordered[-1]) if ordered else raw
        corrections += int(t != raw)
        ordered.append(t)
    base = max((j for j,t in enumerate(ordered) if t < start), default=None)
    if base is None:
        raise ValueError("缺少窗口前基线，先核查历史")
    indexes = [j for j,t in enumerate(ordered) if start <= t < end]
    return base, indexes, ordered, corrections

assert bucket([90,110,105,120,130],100,130) == (0,[1,2,3],[90,110,110,120,130],1)
```
返回的是原链下标。用基线重编号为 0，其余按顺序编号。每个自然月用下月首日 UTC 作为上界，找严格小于它的最后一个序号，时间并列取最后一条。空月沿用上一状态，变化数 0。记录调整次数、受影响 SHA 和统计范围。预检区分历史本来很短和对象缺失，不能伪造完整基线。

**下一步 → B03.3　分别解析三类字节流**

#### 步骤 3　分别解析三类字节流

- [ ] **B03.3**　给文件树、差异记录与批量对象各写一个解析器。用超限后接正常对象、中文路径、制表符和双路径重命名做回归。

- **实现三种字节流读取器**　只在哈希、父链和时间记录上使用按行解析。路径和对象内容分别用如下方法。

按 [Git 差异格式](https://git-scm.com/docs/diff-format) 处理。下文 NUL 是一个 0 字节，TAB 是一个制表符。不要对路径调用 strip、splitlines 或 Windows 的 normpath。先切字节再解码。UTF-8 失败要保留可逆的原始字节表示并诊断，例如在 evidence 中留 hex，禁止静默替换后合并两条路径。

- **ls-tree**　每条到 NUL 为止，首次 TAB 前是 mode、type、OID，之后原样作路径。只接受普通 blob 模式 100644/100755。跳过 120000 符号链接和 160000 子模块。基线遍历所有路径，注入完整文件集，别生成同步分母。
- **raw**　读 `:oldmode newmode oldoid newoid R087 NUL old NUL new NUL`。R 分数转整数 87，读两路径。A/D/M/T 读一个路径，A 旧侧和 D 新侧置空，全零对象也转空。T 是类型改变，不是测试标志，普通文件与链接切换按普通侧退出或进入处理。M 两侧路径和 OID 相同且只有权限变化才置 mode_only。纯重命名即使 0 行也保留。禁用复制检测，如遇未支持状态停下留原记录。
- **numstat**　每条开头段只按 TAB 切两次。普通形如 `3 TAB 2 TAB path NUL`，重命名形如 `0 TAB 0 TAB NUL old NUL new NUL`。第三段空意味着再读两次 NUL。二进制的短横线存 NULL。用原始路径对匹配 raw，普通单路径在关联前用 (path,path)，重命名用双路径，不按数组下标拼接。核对两路记录基数，不一致标诊断，未知行数不能补 0。Windows 无法创建带 TAB 的普通文件名，T03 可用原始 bytes 流或临时 Git 树对象验证。
- **blob**　参照 [git cat-file 批处理](https://git-scm.com/docs/git-cat-file/2.50.0)。复用一个 `Popen(["git","cat-file","--batch"], cwd=repo, stdin=PIPE, stdout=PIPE, stderr=logfile)`。逐个写入已验证的 ASCII OID 加换行并 flush。响应头用 readline，若为 missing 或 EOF 则中止该次读取并诊断。否则校验返回 OID、blob、十进制长度。循环读取精确长度再消费一个 LF，内容本身可以有 NUL 或换行。超过 2,097,152 字节时分块排空正文及 LF 后报过大，或关进程重开。截断和尾标错误不能沿用错位流。finally 关闭管道、等待并检查退出码。不得让未消费的 stderr 堵塞子进程。

**下一步 → B03.4　生成待核对的目录清单**

#### 步骤 4　生成待核对的目录清单

- [ ] **B03.4**　对变更两侧分别标注角色。列出 requests/、src/requests/、tests/ 在起点、中点、终点和迁移两侧的文件数、SHA、异常。

- **保留旧新角色及解析失败信息**　双侧分别分类，先排除 vendor、vendored、build、.venv、__pycache__ 等受控目录，再判测试根或确认过的测试命名下的 Python 文件（conftest.py 等共享项为 support），再判生产根 .py，其余 other。按路径段比较并保留大小写，移动跨角色要保留双方。传给 A 的是原始 bytes，编码声明交 A 解析。源文件解析失败仍有文件级变化、诊断和追踪缺口。

```text
Revision    = (run_id, seq:int, sha, first_parent?, parent_count:int,
               committed_at, bucket_time, is_baseline:bool)
FileChange  = (change_no:int, kind:A|D|M|R|T, old_path?, new_path?,
               old_oid?, new_oid?, old_role?, new_role?, added:int?,
               deleted:int?, rename_score:int?, mode_only:bool)
ChangeSet   = (revision:Revision, files:FileChange[])
BlobInput   = (object_format, blob_oid, raw:bytes)
```

- **将路径证据并入本阶段记录**　查 requests/、src/requests/ 与 tests/ 在起点、中点、终点及迁移前后的文件数。补浅历史与未提交编辑用例，记录诊断和真实 SHA，纳入预检日志。

**下一步 → B03.5　运行验收，自动保存结果**

#### 步骤 5　运行验收，自动保存结果

- [ ] **B03.5**　执行本模块的测试，记录通过、失败和跳过数。零条测试、仅模拟数据或缺少真实依赖时，不能标成完整验收通过。

**自动比对**　对起中末及迁移两侧树自动统计每个根的 Python 文件数。对突然清零的时期输出第一父差异、规则和候选路径；无解释时暂停正式运行。

```powershell
python -m unittest discover -s tests/unit/mining -p test_preflight.py -v
python -m unittest discover -s tests/unit/mining -p test_diff.py -v
python -m unittest discover -s tests/unit/mining -p test_batch.py -v
```

| 用例 | 输入或操作 | 预期结果 |
| --- | --- | --- |
| T02 | 分支中有两次修改，随后合并到主线 | 合并相对第一父版本只统计一次，侧分支不再重复出现 |
| T03 | 文件名包含中文、空格、制表符，发生重命名 | 路径可还原，普通内容迁移不产生虚假逻辑修改 |
| T10 | 提交时间跨月、恰在结束边界或时间倒序 | 快照和分桶遵循第一父链累计最大时间的时间约定 |
| T13 | 仓库含未提交编辑、浅历史或缺失对象 | 不读取工作区编辑，缺少必要历史时给出明确失败原因 |
| T14 | 路径迁移、空月份、测试辅助文件、纯文件模式变更 | 目录变动可解释，无变更月份延续快照，测试与模式口径符合约定 |

**通过标准**　列出每次目录迁移和受影响版本，缺对象与规则错误分开记录。

**留档与交付**　预检版本、根目录时间范围、异常路径与差异文件。

**本卡收尾**　功能 PR → `main`，脱敏记录 → `baceup_B`。记录两项状态。

- `git commit -m "feat(mining): 批读主线对象和重命名路径"`
- `git commit -m "test(mining): 覆盖合并时间异常和不完整历史"`

**下一步 → B04.1　从任意版本恢复当时的文件和函数**

---

### 2.2　B04｜从任意版本恢复当时的文件和函数

**目标**　让分析和报表读到完整历史状态，并保证崩溃后可以续跑。

**输入**　使用 B02 空库迁移和内存 Reader，手造三段 F1 区间，先不用 A 的整次匹配器或 C 的正式月表。

#### 步骤 1　准备输入和测试文件

- [ ] **B04.1**　建立三段连续的 F1 区间和相应文件记录，用内存 Reader 给出序号 0、1、2、3 的期望结果。

**目标文件**　`src/repolens/storage/cache.py`、`src/repolens/storage/reader.py`、`src/repolens/storage/recovery.py`、`tests/integration/storage/`。

- **入口**　`get_blob(key) -> ParsedBlob | None` · `save_cst(key, features, status)` · `active_at(run_id, seq)` · `snapshot_inputs(run_id, seq)`
- **测试文件**　`tests/integration/storage/test_recovery.py`、`tests/integration/storage/test_reader.py`。

**对齐对象**　`src/repolens/contracts/` 的 `RevisionDelta`、`CstFeature`、`FunctionEvent`、`Reader`。

**约束**　未闭区间不可重叠，断点非窗口终点。

**下一步 → B04.2　检查版本和缓存**

#### 步骤 2　检查版本和缓存

- [ ] **B04.2**　用 B02 的迁移建临时磁盘库。核查 14 表、版本和外键，将 AST 与 LibCST 的缓存键分开。

- **核对迁移状态**　对已迁移的临时库运行以下查询，应为 14 个业务表、版本 1，外键检查无行，完整性为 ok。缺表时先核对版本和迁移历史，不能丢弃已有数据。

```sql
PRAGMA user_version;
SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;
PRAGMA foreign_key_check;
PRAGMA integrity_check;
```

- **补齐写入、缓存和恢复**　AST 键按对象格式、OID 与解析版本隔离，CST 独立换键。每个连接开启外键，使用 WAL、短事务和有界 busy_timeout。

```text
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

| 调用 | B 维护的表 | 必须满足 |
| --- | --- | --- |
| `open_run(spec) -> RunContext` | `repositories`、`analysis_runs` | 锁定仓库、研究窗口、基线、工具版本及配置摘要。不同配置生成新运行 |
| `get_blob(key)`、`save_cst(key, features, status)` | `blob_analysis`、`function_defs` | AST 键含对象格式、OID、解析键。CST 另记版本及对齐状态，避免重复解析 |
| `apply_revision(run_id, delta)` | `revisions`、`file_changes`、解析缓存、`file_intervals`、`function_intervals`、`function_events`、`smell_hits`、`change_summary`、`diagnostics` | 同一事务写变更并推进检查点。重复同序同哈希不重复计数，同序不同哈希拒绝写入 |
| `read_checkpoint(run_id)`、`active_at(run_id, seq)` | `analysis_runs`、两类区间及定义 | 区间左闭右开，结束序号为空表示仍有效。断点续跑从最近成功序号的下一条开始 |
| `save_month(run_id, rows)`、`save_lag(run_id, rows)` | `snapshots`、`change_summary` | 分别按月和序号幂等更新。全区间写完才回填 Lag-3，不能把断点当作右边界 |
| `register_artifacts(study_id, items)` | `artifacts` | 记录相对路径、类型及内容摘要。A 校验文件存在后再发布 |

- open_run 固定对象格式、tip、baseline、配置与工具摘要。缓存键 (object_format, blob_oid, parser_key)，解析键含 Python/度量/指纹版本。更改异味阈值可复用原度量，但按新运行重算命中。CST 键另含库与特征版本，状态 pending、ok、partial、failed。换键时原子清旧特征再回填，不用新缓存重建旧发布结果。
- A 在事务外备齐解析与匹配。单写者用 `isolation_level=None` 显式 BEGIN IMMEDIATE，先查同序号。若同哈希已完成则结束事务返回，异哈希拒绝，跳号也拒绝。新记录必须 seq=checkpoint+1，首个为 0，后续校验第一父。
- 插 revisions，再写文件差异、解析缓存与定义。用唯一键查询真实 analysis_id，禁止 REPLACE 删除被引用记录。关闭旧文件和函数区间 end_seq=当前序号，校验影响行数后插新区间、事件、异味、诊断。按路径+OID+解析键+局部键解析引用。基线无 change_summary。变化行通过 A 调 C 的分类函数取得，两侧 AST 失败不能合成删除。
- 最后 `UPDATE analysis_runs SET checkpoint_seq=:s WHERE run_id=:r AND checkpoint_seq=:prev`，要求恰改一行再 COMMIT。任何异常在事务仍活动时 ROLLBACK，再在独立短事务记错误。T11 人为在关区间后、推进检查点后但提交前分别抛错。重开检查检查点仍为上一序号，旧定义仍活动，新事件为零。
- 恢复先验冻结参数和对象。重载 active_at(checkpoint)，从下一条重放，补齐已过月界但缺失的快照。全区间就绪再以 (run_id,seq) 幂等回填完整 Lag-3，待算 NULL 与 not_applicable 区分。重算先清非命中行证据。月表按 (run_id,month) 幂等写。核对行数和状态守恒后再登记文件摘要。检查 `PRAGMA foreign_key_check` 无行、`PRAGMA integrity_check` 为 ok，剔除运行元数据后比对干净重跑。

**下一步 → B04.3　还原每一段历史**

#### 步骤 3　还原每一段历史

- [ ] **B04.3**　给 F1 建 [0,2)、[2,3)、[3,∞) 三段。查 0、1、2、3，每次恰好一条。文件和函数分开取，重叠检查应为空。

- **实现两个独立的版本还原查询**　每次变更一个事务。读 run_id 与 seq 对应的版本，满足 start_seq ≤ seq 且 (end_seq 为空或 seq < end_seq) 才有效，不能把结束点再算一次。

**读回两个集合**　下列两条 SQL 使用命名参数 `{"run_id": "r", "seq": 2}`。先确认该序号已提交。文件行用于文件规模与解析率，函数行用于身份度量。不能通过内连接丢失失败文件或把文件行数乘以函数数。

```sql
SELECT f.path, f.role, f.blob_oid, a.status, a.file_sloc
FROM file_intervals f LEFT JOIN blob_analysis a ON f.analysis_id=a.analysis_id
WHERE f.run_id=:run_id AND f.start_seq<=:seq
  AND (f.end_seq IS NULL OR :seq<f.end_seq)
ORDER BY f.path;
```

```sql
SELECT i.lineage_id, i.path, d.qualified_name, d.cc, d.sloc
FROM function_intervals AS i
JOIN function_defs AS d
  ON d.analysis_id = i.analysis_id AND d.local_key = i.local_key
WHERE i.run_id = :run_id AND i.role = 'source'
  AND i.start_seq <= :seq
  AND (i.end_seq IS NULL OR :seq < i.end_seq)
ORDER BY i.path, d.qualified_name, i.lineage_id;
```

第二条只投影生产函数的最小检查字段。实现完整 snapshot_inputs 时增加角色、局部键、行号、参数、深度、CST 字段，按需去掉 source 限制。smell_hits 用 (run_id,lineage_id,start_seq) 先分组再拼接。不要用 DISTINCT 掩盖重叠区间。例 F1 为 [0,2) total/1、[2,3) subtotal/1、[3,∞) subtotal/2，逐查 0、1、2、3 都恰一行。纯行号移动在实际库中也要切区间。

```sql
SELECT a.run_id,a.lineage_id,a.start_seq,b.start_seq
FROM function_intervals a JOIN function_intervals b
ON a.run_id=b.run_id AND a.lineage_id=b.lineage_id
AND a.start_seq<b.start_seq
WHERE a.end_seq IS NULL OR b.start_seq<a.end_seq;
```
上式应为零行。改成 file_intervals 和 path 再查文件重叠。部分唯一索引只能拦两个未闭合区间，无法代替这一步。

**下一步 → B04.4　提供读取和回填接口**

#### 步骤 4　提供读取和回填接口

- [ ] **B04.4**　实现 changes、source_paths_at、snapshot_inputs、events。回填月表和完整窗口，尚未跑完不能判定右删失。

- **本地检查四个读接口**　内存和 SQLite 版本按序号、路径、局部键稳定排序并按 run_id 隔离。

- `changes(run_id)` 提供每次变更的序号、SHA、时间、是否合并、双侧路径与角色、模式标志、增删量、AST 完整性、生产函数结构修改和测试定义变化。未知布尔值保留空值。
- `source_paths_at(run_id, seq)` 提供起点全部生产路径。删除项可补查第一父版本。未改动文件也须出现，避免末段名称误判为唯一。
- `snapshot_inputs(run_id, seq)` 分开返回文件行及函数行。文件行提供角色、路径、有效行数与解析状态。函数行提供身份、路径、限定名、度量、规则命中与 CST 特征。文件总行数不得按函数行重复相加。
- `events(run_id, start_seq, end_seq)` 返回半开区间内事件，含新增、删除、移动、改名、歧义、中断与结构变化标志。A 据此计算 RQ2，C 据此导出明细。

- **验证全区间回填后再允许发布**　同一仓库内，只有 S=1、T=0 才是 Lag-3 起点。其后文档、合并、仅测试都占一步，不满三步一律 censored。完整时依次求模块交集，首次可确认命中即 hit，同一步优先 explicit。无命中时，有影响判断的非辅助路径歧义才算 unmapped，否则 miss。非起点为 not_applicable。命中率为 hit/(hit+miss)，零分母留空。 先清空非命中证据。检查 hit 数等于 explicit 与 heuristic 行数之和，月表按 (run_id,month) 幂等更新。

**下一步 → B04.5　重放两次故障**

#### 步骤 5　重放两次故障

- [ ] **B04.5**　只在临时库，分别在关闭旧区间后、检查点更新但未提交时注入故障。重启重放，与干净重跑逐行比对。

- **中断两次并重启**　用文件临时库分别在区间关闭之后、检查点推进但尚未提交时抛异常。重连应看到旧区间和旧检查点。重放后比较事件数量、文件和函数区间、月表与 CSV，剔除运行 ID、耗时等非业务字段。

**下一步 → B04.6　运行验收，自动保存结果**

#### 步骤 6　运行验收，自动保存结果

- [ ] **B04.6**　执行本模块的测试，记录通过、失败和跳过数。零条测试、仅模拟数据或缺少真实依赖时，不能标成完整验收通过。

**自动比对**　脚本分别在关闭区间和推进检查点后、事务提交前触发异常。重开数据库并续跑，剔除运行元数据后，业务行与干净重跑一致，重叠区间为零。

```powershell
python -m unittest discover -s tests/integration/storage -p test_recovery.py -v
python -m unittest discover -s tests/integration/storage -p test_reader.py -v
```

| 用例 | 输入或操作 | 预期结果 |
| --- | --- | --- |
| T01 | 基线含两个文件，后续仅一个文件改变 | 月末快照仍包含另一个文件和其中所有函数 |
| T08 | 某一版本语法无法解析，下个版本恢复正常 | 记录中断，不能把整份文件解释为先删除再新增 |
| T11 | 写入中途终止后恢复，与干净重跑比较 | 无重复事件、无区间重叠，业务表和导出明细一致 |
| T17 | 空文档、无参数、仅部分参数标注、显式返回 None、LibCST 失败与同一 blob 多次出现 | 两项覆盖率及对齐数正确，失败不影响 AST 指标，相同内容不重复解析 |

**通过标准**　重放与干净运行的业务差异为零，无区间重叠。

**留档与交付**　只读接口、缓存与回填测试、两次故障恢复对照。

**本卡收尾**　功能 PR → `main`，脱敏记录 → `baceup_B`。记录两项状态。

- `git commit -m "feat(storage): 实现区间快照和统计读取器"`
- `git commit -m "test(storage): 对照中断恢复与干净重跑"`

**下一步 → B05.1　测量耗时，独立还原 Requests 两个版本**

---

### 2.3　B05｜测量耗时，独立还原 Requests 两个版本

**目标**　确认全流程跑得完，历史数据库能还原真实月末状态。

**输入**　先用 B01 的临时仓库和假计时样本开发驱动，至 B05.3 才需要 A06 的真实运行版本。

#### 步骤 1　准备输入和测试文件

- [x] **B05.1**　先用 B01 的小仓库编写计时器、缓存隔离和全树重扫脚本。记录本机版本、内存采样间隔和输出位置。

**目标文件**　`experiments/perf/bench.py`、`experiments/perf/rescan.py`，另存 `experiments/perf/runs.csv`。

- **入口**　`measure(spec, n, cache, repeat) -> dict` · `rescan(spec, sha) -> dict`
- **测试文件**　`tests/integration/storage/test_bench.py`。

**对齐对象**　`src/repolens/contracts/` 的 `RunContext`、`Reader`、`CstFeature`。

**约束**　不能将已完成的任务当热跑。

**下一步 → B05.2　准备跑法和计时器**

#### 步骤 2　准备跑法和计时器

- [x] **B05.2**　用小仓库试测计时器和独立全扫脚本。准备同一结束点的尾部 100、500、完整三档，先跑本地 `test_bench.py`（已跑通），真实命令在收到基准包后执行。

- **用微仓试测，再锁定 Requests 的结束点**　UTC [2023-01-01, 2026-01-01)，各库冻结 tip 和前置基线。以第一父链顺序为准，提交者时间取从旧到新的累计最大值分桶，每月取严格早于下月首日的最后版本。 微仓定时只为检查计量工具。真实运行取 A06 已接入 B03、B04 和 C 输出的候选提交。

**同一结束点**　Requests 预检后锁定研究终点前最后一条，取尾部 100、500 和完整区间。截断试跑也要读取紧邻首条的父版本作基线，时间并列按序号截取。记录实际 N、首尾 SHA、基线、是否部分月，短历史按实测写，不把试跑计入正式统计。由实验驱动传入切片计划，仅使用已实现的 CLI 参数。

**本步交付**　把 B03–B04 的可用代码、Requests 预检路径和 B05 的计时与全扫脚本作为一份版本提供给 A06。这里先交脚本，不等实测完成。

**下一步 → B05.3　执行三档冷、热缓存实验**

> 需要 A06.4 的 Requests 基准包。若尚未收到，在日志标记“待输入”，从 B05.3 恢复。

#### 步骤 3　执行三档冷、热缓存实验

> **输入检查**　需要 A06.4 的 Requests 基准包，核对代码 SHA、tip、baseline、配置和完整主线。未收到时可用模拟输入完善测试。拿到后在独立目录重跑各档，不修改基准包。

- [x] **B05.3**　自动采集系统与软件版本，逐档启动冷跑与热跑并保存计时、内存、缓存、样本量及失败日志。**（已完成，2026-12-20，见 runs.csv）**

- **在独立实验目录验证 CLI 入口**　收到基准包后，用以下命令验证一次真实入口。把路径改成本机完整仓库。测量时由 bench.py 为每轮创建独立库和输出目录，将相同的选定切片交给应用层。

```powershell
python -m repolens register requests "D:\repos\requests"
python -m repolens preflight --config configs/study.toml --repo requests
python -m repolens run --config configs/study.toml --repo requests
python -m repolens export --study python-evolution-2023-2025 --repo requests --out results/requests
```

- **为每档各跑冷、热两组并留原始数据**　建议 bench.py 支持下面的本地入口，参数由 B 实现，不能当成 RepoLens 已有选项。

```powershell
python experiments/perf/bench.py --config configs/study.toml --repo requests --sizes 100 500 full --repeat 3
```

| 控制项 | 做法与记录 |
| --- | --- |
| 冷缓存 | 新临时库、无 AST/CST 记录、新 Python 进程，从预检到 export 计时。这里的冷指应用解析缓存，不宣称清空 OS 或 Git 缓存 |
| 热缓存 | 同机同对象同规则另开 run_id，从基线重算。可从冷库只复制 blob_analysis、function_defs（含相同键的扩展特征）到新库。不能直接 resume 一个完成的任务 |
| 测量 | 每档建议至少 3 对，保存每轮及中位数。perf_counter 分别包围预检、Git、AST、跟踪、CST、写库、汇总、绘图和导出。单列端到端墙钟，嵌套耗时不重加 |
| 资源 | 记录机器、系统、Git/Python/依赖版本、采样间隔。用 psutil 定时采 Python 与 Git 子进程 RSS 合计的峰值，注明共享内存会重复。记录主库、WAL 大小和测量时点 |
| 缓存 | 分 AST/CST 统计请求数、命中数、唯一键、实际解析次数、失败数。命中率=命中/查找，查找为零留空。区分本轮内复用与预热，CST 仅月末有效生产内容 |
| 一致性 | 对两轮按自然键排序，映射代理 ID 后去掉 run_id、耗时、创建时间，逐行比较事件、月表、两种比率的计数和 CSV。先解决差异，再谈加速 |

建议每行保存 `repo,tip,baseline,n,cache,repeat,stage,seconds,peak_rss_bytes,db_bytes,wal_bytes,unique_blobs,ast_hits,ast_lookups,cst_hits,cst_lookups,cst_parses,config_hash`。附实际命令、机器信息和重复次数。若超预算，按热点先查反复启动 Git、每行单独提交、重复解析或缺索引，调整一个因素再复测。

**下一步 → B05.4　自动全扫 Requests 两个版本**

#### 步骤 4　自动全扫 Requests 两个版本

- [x] **B05.4**　选取早晚两个不同月末（2023-01、2025-12），记录选择依据，读取 Git 全树重新分析。不得用区间查询挑文件。生成三份差异清单。**（已完成，三份清单均空 → pass，证据见 worklog/B/evidence/B05/）**

**自动判定**　逐份比对冻结 SHA、配置、全扫完成状态及三份差异清单。输入缺失或扫描不完整记 `pending`。仅当 `only_tree`、`only_db`、同键差异全部为空时记 `pass`。有差异时按月界、区间端点、路径迁移、解析失败、缓存键依次定位并隔离复跑。保留初次和复跑结果，未消除差异记 `retest`。

- **挑两个不同的月末核对**　一早一晚，保留所选月份、实际 seq、SHA、时间和选择依据。每个版本全扫时严格分文件和函数比较。

- **在本地完整仓库看冻结版本的文件树**　将 `$repo` 设为本地仓库路径，自动代入已冻结的早、晚月末完整哈希。完整扫描工具用二进制输出和 NUL 分隔。

```powershell
$repo = $item.repo
$sha = $item.sha
git -C $repo rev-parse --verify --end-of-options "$sha^{commit}"
git -C $repo -c core.quotePath=false ls-tree -r --name-only $sha
git -C $repo show -s --format='%H %P %ct' $sha
```

- **逐份独立扫描**　对选定的每个真实月末执行一次。先独立用 Git 全树读取，不用 active_at 选文件、不用旧缓存。对全量文件重新运行相同版本的 A 解析和 CST。按 path+限定名+同名序号逐项比文件、函数、位置、CC、SLOC、规则集合及特征分子分母。全扫描不能独立验证跨期身份。保存 only_tree、only_db 和同键字段差异，先查月界与区间端点，再查重命名、解析失败和缓存键。

为每个样本自动保存仓库、月份、run_id、seq、完整 SHA、选择依据、两边计数、差异文件和复验状态。

**下一步 → B05.5　运行验收，自动保存结果**

#### 步骤 5　运行验收，自动保存结果

- [x] **B05.5**　执行本模块的测试，记录通过、失败和跳过数。**（已完成，2026-12-21）** acceptance 23 通过、micro 11 通过、全量 255 通过；coverage --branch 分支覆盖率 **84% ≥ 80%** 达标（TOTAL 140/1112 分支）。证据 `worklog/B/evidence/B05/coverage-report.txt`。

**自动比对**　自动核对各轮的结束点、基线、样本数、缓存来源与输出差异。逐项比对两个版本的全扫结果，生成仅树中、仅库中及同键不同值清单。

- **核对本轮实验记录**　查看冷热两轮的业务差异和独立全扫结果，确认输出完整。若超预算，按热点一次改一个变量再复测，保留所有轮次记录。

```powershell
python -m unittest discover -s tests/integration/storage -p test_bench.py -v
```

| 用例 | 输入或操作 | 预期结果 |
| --- | --- | --- |
| T01 | 基线含两个文件，后续仅一个文件改变 | 月末快照仍包含另一个文件和其中所有函数 |
| T06 | 依次做排版、改名并改测试、加判断、仅补测试 | 身份 F1 延续，结构变化一次，文件级同步率 1/3，逻辑修改口径为 0/1，Lag-3 为 1/1 且右删失 1 次 |
| T11 | 写入中途终止后恢复，与干净重跑比较 | 无重复事件、无区间重叠，业务表和导出明细一致 |
| T12 | 用 CLI 导出指定月份的协同数据与静态图 | SQLite、CSV 重算与图中数值一致，未安装 Web 依赖时也可完成 |
| T17 | 空文档、无参数、仅部分参数标注、显式返回 None、LibCST 失败与同一 blob 多次出现 | 两项覆盖率及对齐数正确，失败不影响 AST 指标，相同内容不重复解析 |

**本机回归**　在收到的基准版本上重跑微仓，验证性能优化没有改变输出。

```powershell
python -m unittest discover -s tests/acceptance -p test_micro_repo.py -v
```

**通过标准**　完成三个规模的真实测量，两个快照都有全扫结果，异常有明确状态。

**留档与交付**　各轮日志和原始差异单独备份。向 A06 一次交付脱敏环境信息、两份快照对照结论、成本摘要与复验命令。

**本卡收尾**　功能 PR → `main`，脱敏记录 → `baceup_B`。记录两项状态。

- `git commit -m "perf(mining): 记录分阶段资源开销"`
- `git commit -m "test(storage): 比对 Requests 两份快照与全量扫描"`

**阶段完成条件**　Requests 性能日志和两份快照已保存。A06.7 的 M2 摘要为 `pass` 时进入正式扩库。否则记录缺项与恢复条件，暂停正式扩库。核对功能 PR 和 `baceup_B` 的同步状态。

> **M2 进度核账（B，2026-12-21）**
> - ✅ B03 采集（Requests 预检/全扫/计时脚本 + 异常路径）—— 已完成。见 `experiments/perf/`（preflight_requests.py、full_scan.py）、`mining/history.py`、`tests/unit/mining/test_preflight_requests.py`。
> - ✅ B04 只读 Reader、区间还原、月末快照、恢复 + 产物登记 —— 已完成。见 `storage/reader.py`、`storage/study.py`、`tests/integration/storage/test_persistence.py`、test_study.py、test_save_lag.py。
> - ✅ B05.1 / B05.2 脚本与 `test_bench.py`（三档计时字段、全扫一致性核对）—— 已完成（commit 1290e26）。
> - ✅ **B05.3 三档冷/热实测（已完成，2026-12-20）**—— `experiments/perf/bench.py`（commit 8f7824b）驱动 18 轮（100/500/完整 × 冷/热 × 3 次），`--experiment-id` 隔离 run_id。冷中位墙钟 24.28/34.11/33.56s，热 25.58/33.39/34.40s（OS 页缓存口径，非 AST 命中，见脚本注释）。三档六组业务表行数与 A 的请求基准逐行一致（排除 run_id）。结果见 `experiments/perf/runs.csv`。
> - ✅ **B05.4 两份快照独立全扫对照（已完成，2026-12-20）**—— 选 2023-01（requests/ 根）与 2025-12（src/requests/ 根），`verify.py` + `full_scan --roots` 独立展开全树，source_files/parsed/sloc/functions/cc_median/cc_p90 与 snapshots 逐项一致，only_tree/only_db/same_key_diff 均空 → `pass`。证据见 `worklog/B/evidence/B05/`。
> - ✅ **B05.5 验收（已完成，2026-12-21）**—— acceptance 23、micro 11、全量 255 通过；coverage --branch 分支 84%（≥80% 达标）。证据 `worklog/B/evidence/B05/coverage-report.txt`。
> - ⏳ 仅剩：向 A06 提交 M2 摘要（runs.csv + 双快照对照 + 覆盖）并请签收；确认后进入 M3（B06）。

**下一步 → 阶段三（M3） · B06.1　核对另外两个仓库的四份快照**

## 阶段三（M3）　扩展到 Flask 和 Click

**任务顺序**　B06 核对另外两个仓库的四份快照

**阶段产物**　共六份快照对照和复跑结果。

> **进度（B，更新至 2026-12-22）**　M2 已由 A 签收（A06.6/A06.7 合入 main），A07/A08 三库结果已合入 main，B07 数据已合入 main（`b1bc3a6`）。**B06 已完成**：独立重跑 Flask/Click（run_id 与 A 一致，36 月 0 差异）；六份快照独立全扫对照全 pass；A08 30 组样本定位已核；306 测试通过。证据：`docs/checkpoints/B06.3-preflight.md`、`B06-snapshots.md`、`B07-data.md`（均已入 main）。论文正文分章（M4/B07）待 A 发布 `docs/paper/` 与 STYLE.md 后撰写。

> **开始条件**　A 已在 Requests 的阶段结果中确认可以扩库，并登记 Flask、Click 的完整 SHA。若缺少结论，只能准备模拟样例和脚本，不能开启正式实验。

### 3.1　B06｜核对另外两个仓库的四份快照

**目标**　合并 Requests 的两版，共得到六个真实版本的全量对照。

**输入**　M2 实测通过。先在临时仓库模拟一次源码目录迁移，真实树可在 A07 出包前先查。

#### 步骤 1　准备输入和测试文件

- [x] **B06.1**　读取 M2 通过记录和两库目标 SHA。用本地模拟目录迁移验证预检脚本。
  **【完成，2026-12-22】** 独立预检脚本见 `experiments/perf/verify.py`，结果 `docs/checkpoints/B06.3-preflight.md`。

**目标文件**　`src/repolens/mining/preflight.py`、`experiments/perf/verify.py`，另存 `experiments/perf/snapshots.csv`。

- **入口**　`audit_roots(spec, shas) -> list[dict]` · `compare_snapshot(reader, run_id, seq, scan) -> list[dict]`
- **测试文件**　`tests/integration/storage/test_verify.py`。

**对齐对象**　`src/repolens/contracts/` 的 `RunContext`、`Revision`、`Reader`。

**约束**　公共规则变更须回跑 Requests。

**下一步 → B06.2　先做两库树清单**

#### 步骤 2　先做两库树清单

- [x] **B06.2**　M2 已通过后分别读取 Flask、Click 的起中末及迁移两侧。列明源码根、测试根、完整 SHA 和缺失记录。
  **【完成，2026-12-22】** 预检起中末及迁移两侧，见 B06.3-preflight.md；源码根恒 `src/flask/`、`src/click/`，迁移均在窗口前。

- **先预检，不等实验包**　UTC [2023-01-01, 2026-01-01)，各库冻结 tip 和前置基线。以第一父链顺序为准，提交者时间取从旧到新的累计最大值分桶，每月取严格早于下月首日的最后版本。 逐个核对 flask/、src/flask/、click/、src/click/ 和 tests/，重点看迁移前后。

```powershell
$repo = $item.repo
git -C $repo rev-parse --is-shallow-repository
$tip = git -C $repo rev-parse --verify --end-of-options 'HEAD^{commit}'
git -C $repo log --first-parent --reverse --format='%H%x00%P%x00%ct' $tip
$sha = $item.sha
git -C $repo -c core.quotePath=false ls-tree -r --name-only $sha
```

**下一步 → B06.3　准备两库的根目录清单**

#### 步骤 3　准备两库的根目录清单

- [x] **B06.3**　比对迁移前后目录和冻结版本，把两库根路径、SHA 及时间范围一次整理给 A07。计数异常或存在多个候选根时，对照迁移补丁、包入口、构建配置和文件清单。保留证据支持的路径与生效范围。仍有冲突则标记无法判定，暂停受影响仓库的正式运行。
  **【完成，2026-12-22】** 路径清单/SHA/时间范围已交 A07，见 `docs/checkpoints/B06.3-preflight.md` 与 A07-freeze.json。

- **预检材料**　保留起点、中点、终点及迁移前后的树、旧新根数量和排除原因。核对 tip、baseline 与分桶时间。源码数突然归零先排查。

**下一步 → B06.4　一次核完两库的四个版本**

> 需要 A07 的双库结果。若尚未收到，在日志标记“待输入”，从 B06.4 恢复。

#### 步骤 4　一次核完两库的四个版本

> **输入检查**　取 A07 的 Flask、Click 双库结果及完整主线，同时核对两库的 run_id 和冻结 SHA。未出包时先检查扫描脚本。收到后一次做完 B06。

- [x] **B06.4**　为每个新仓库挑早晚各一个月末，分别独立全扫并比较。只有排错时才在隔离目录重跑整套命令。
  **【完成，2026-12-22】** 四份（Flask/Click × 2023-01/2025-12）独立全扫对照全 pass，见 B06-snapshots.md 与 evidence/B06/*.json。

**自动判定**　逐份比对冻结 SHA、配置、全扫完成状态及三份差异清单。输入缺失或扫描不完整记 `pending`。仅当 `only_tree`、`only_db`、同键差异全部为空时记 `pass`。有差异时按月界、区间端点、路径迁移、解析失败、缓存键依次定位并隔离复跑。保留初次和复跑结果，未消除差异记 `retest`。

- **统一复现**　正常核验直接使用只读结果。若需排错，才在个人隔离环境用下列全配置命令复现。每个新仓库选早晚两个不同月末。

```powershell
python -m repolens register flask "D:\repos\flask"
python -m repolens register click "D:\repos\click"
python -m repolens preflight --config configs/study.toml
python -m repolens run --config configs/study.toml
python -m repolens export --study python-evolution-2023-2025 --out results
```

- **在本地完整仓库看冻结版本的文件树**　将 `$repo` 设为本地仓库路径，自动代入已冻结的早、晚月末完整哈希。完整扫描工具用二进制输出和 NUL 分隔。

```powershell
$repo = $item.repo
$sha = $item.sha
git -C $repo rev-parse --verify --end-of-options "$sha^{commit}"
git -C $repo -c core.quotePath=false ls-tree -r --name-only $sha
git -C $repo show -s --format='%H %P %ct' $sha
```

- **逐份独立扫描**　对选定的每个真实月末执行一次。先独立用 Git 全树读取，不用 active_at 选文件、不用旧缓存。对全量文件重新运行相同版本的 A 解析和 CST。按 path+限定名+同名序号逐项比文件、函数、位置、CC、SLOC、规则集合及特征分子分母。全扫描不能独立验证跨期身份。保存 only_tree、only_db 和同键字段差异，先查月界与区间端点，再查重命名、解析失败和缓存键。

为每个样本自动保存仓库、月份、run_id、seq、完整 SHA、选择依据、两边计数、差异文件和复验状态。

**下一步 → B06.5　合并六份差异记录**

#### 步骤 5　合并六份差异记录

- [x] **B06.5**　复算区间端点和资源成本。按仓库、月份、SHA 合并 Requests 两份、Flask 两份、Click 两份，保留可追溯路径。
  **【完成，2026-12-22】** 六份快照总表见 B06-snapshots.md（B06.5）；三库性能/库体积表见 B07-data.md。

- **复算还原边界并排查差异**　每次变更一个事务。读 run_id 与 seq 对应的版本，满足 start_seq ≤ seq 且 (end_seq 为空或 seq < end_seq) 才有效，不能把结束点再算一次。 核对文件数、函数集合、行号、度量与 CST 计数。

```sql
SELECT f.path, f.role, f.blob_oid, a.status, a.file_sloc
FROM file_intervals f LEFT JOIN blob_analysis a ON f.analysis_id=a.analysis_id
WHERE f.run_id=:run_id AND f.start_seq<=:seq
  AND (f.end_seq IS NULL OR :seq<f.end_seq)
ORDER BY f.path;
```

```sql
SELECT i.lineage_id, i.path, d.qualified_name, d.cc, d.sloc
FROM function_intervals AS i
JOIN function_defs AS d
  ON d.analysis_id = i.analysis_id AND d.local_key = i.local_key
WHERE i.run_id = :run_id AND i.role = 'source'
  AND i.start_seq <= :seq
  AND (i.end_seq IS NULL OR :seq < i.end_seq)
ORDER BY i.path, d.qualified_name, i.lineage_id;
```

- **核对成本和可复现性**　性能日志至少包含机器、版本、样本数、试验次数、冷/热标志、阶段时间与总时长、峰值 RSS、唯一 blob 数、AST 和 CST 命中率、CST 实际解析数与数据库体积。 冷跑使用空库，热跑仅复用解析缓存，新 run_id 从基线重算。逐项比对排除运行元数据后的业务记录。把 Requests 两份与新四份快照汇成六份清单，保留每版的主线序号和对象哈希。

**下一步 → B06.6　运行验收，自动保存结果**

#### 步骤 6　运行验收，自动保存结果

- [x] **B06.6**　执行本模块的测试，记录通过、失败和跳过数。零条测试、仅模拟数据或缺少真实依赖时，不能标成完整验收通过。
  **【完成，2026-12-22】** 单库 306 测试通过（含微仓 11）；coverage --branch 分支 ≥80% 已在前阶段达标。

**自动比对**　按仓库、月末、SHA 去重，断言每库两个不同版本，合计六份。对每版核对全量文件、函数、指标和特征；单列未解差异。

```powershell
python -m unittest discover -s tests/integration/storage -p test_verify.py -v
```

| 用例 | 输入或操作 | 预期结果 |
| --- | --- | --- |
| T01 | 基线含两个文件，后续仅一个文件改变 | 月末快照仍包含另一个文件和其中所有函数 |
| T10 | 提交时间跨月、恰在结束边界或时间倒序 | 快照和分桶遵循第一父链累计最大时间的时间约定 |
| T13 | 仓库含未提交编辑、浅历史或缺失对象 | 不读取工作区编辑，缺少必要历史时给出明确失败原因 |
| T14 | 路径迁移、空月份、测试辅助文件、纯文件模式变更 | 目录变动可解释，无变更月份延续快照，测试与模式口径符合约定 |
| T17 | 空文档、无参数、仅部分参数标注、显式返回 None、LibCST 失败与同一 blob 多次出现 | 两项覆盖率及对齐数正确，失败不影响 AST 指标，相同内容不重复解析 |

**联调**　在冻结版本跑完整回归。统计 RepoLens 自身核心算法分支覆盖率，目标至少 80%，列明未覆盖分支和原因。

```powershell
python -m unittest discover -s tests/acceptance -p test_micro_repo.py -v
```

```powershell
python -m coverage run --branch --source=src/repolens -m unittest discover -s tests
python -m coverage report -m
```

**通过标准**　六份快照都能定位到冻结版本，三类差异清单均为空。

**留档与交付**　六份快照总表、成本与复跑差异，交 A08 汇总。

**本卡收尾**　功能 PR → `main`，脱敏记录 → `baceup_B`。记录两项状态。

- `git commit -m "test(mining): 核实三库目录与主线边界"`
- `git commit -m "docs(perf): 汇总三库快照对照和运行成本"`

**M3 交付核查**　执行 `git fetch origin`，用 `git ls-tree -r --name-only origin/main -- worklog/` 确认无个人记录。对照已合并的 PR 和实际文件清单，在只含远端 `main` 的干净副本运行本模块测试，核实正式代码、测试和必要配置齐全。检查远端 `baceup_B` 的最新备份和未同步文件。分别报告主线与备份状态、已验证的版本、复现命令和未解决项。待合并、待推送或验证失败时保留对应待办。

**下一步 → 阶段四（M4） · B07.1　写采集、存储与性能章节并复跑**

## 阶段四（M4）　论文、复现与交付

**任务顺序**　B07　提交采集、存储、性能章节并复跑。

**阶段产物**　§2.1、§5.1–5.2、§6.1、§6.4、附录 A（LaTeX 分章）+ 独立复跑结果。

> **进度（B，更新至 2026-12-22）**　B07 数据素材已齐并入 main（`docs/checkpoints/B07-data.md`，`b1bc3a6`）。论文分章采用组长发布的 LaTeX 模板（`RepoLens-LaTeX-v1(1).zip`，写作指南 `RepoLens-课程报告写作指南-v2(1).md`），B 负责 `B/`：2.1、5.1–5.2、6.1、6.4、附录 A。**待组长发布 `docs/paper/` 与 STYLE.md 后撰写正文；可分章先行草稿。** 独立复跑（B·31 合并树）已通过：微仓 11 + 全套 306 pass。

### 4.1　B07｜写采集、存储与性能章节并复跑

**目标**　把 M1–M3 的真实证据写成论文 §2.1、§5.1–5.2、§6.1、§6.4、附录 A 并在独立环境复跑。

**输入**　B06 三库证据、`docs/checkpoints/B07-data.md`、组长写作指南与 LaTeX 模板。

#### 步骤 1　准备模板与写作环境

- [ ] **B07.1**　解压 `RepoLens-LaTeX-v1(1).zip` 到独立目录，确认 `B.tex` 入口与 `B/` 结构（02-01/05-01/05-02/06-01/06-04/appendix/refs.bib/figures）。用 XeLaTeX 编译 `B.tex` 验证 `\Draft` 占位可跑通。

**目标文件**　LaTeX 工程 `B/` 目录；数据源 `docs/checkpoints/B07-data.md`、`B06-snapshots.md`、`experiments/perf/runs-paired.csv`。

- **入口**　`latexmk -xelatex -interaction=nonstopmode -halt-on-error B.tex`

#### 步骤 2　起草正文分章

- [ ] **B07.2**　按写作指南第 3 节写本人小节，数据取自第 4 节冻结材料与 B07-data.md：
  - §2.1　Git 历史与版本模型：画含合并提交的简图，标明第一父、基线与被计入变更；解释为何只沿第一父回溯、如何处理目录迁移（Requests `requests/→src/requests/`）和提交时间倒序（累计最大值分桶）。
  - §5.1　仓库采集：`--first-parent`、父子树净差、重命名阈值、NUL 分隔、批量取 blob；说明含空格路径如何安全解析。
  - §5.2　持久化与恢复：以一次改名画出旧区间关闭/新区间开启；查询条件 `start_seq <= q AND (end_seq IS NULL OR q < end_seq)`；检查点与变更同事务提交。
  - §6.1　环境与存储验证：记录 Python/Git/依赖/OS/硬件；一次写入失败展示回滚与断点恢复；列三库首尾两月末六份快照，报告 only_tree/only_db/same_key_diff 三类计数。
  - §6.4　性能实验：终点一致、三档输入、每档三对冷暖运行、计时范围与峰值内存；用中位数，保留逐次波动；说明基准进程预热 AST/CST、未清理 OS 缓存。
  - 附录 A　复现：环境、依赖、上游地址、冻结引用、命令顺序、预期文件与校验方法；个人路径改可替换参数。

#### 步骤 3　独立复跑与校对

- [ ] **B07.3**　在独立目录安装固定依赖，运行微仓验收与全套回归；对比 manifest/SHA/配置摘要/导出清单，记录不可复现项。已在本机完成（B·31：微仓 11 + 306 pass）。

**本机回归**　用项目根与 LaTeX 模板根分别核对证据路径、数字与运行 ID。

#### 步骤 4　运行验收，自动保存结果

- [ ] **B07.4**　编译 `B.tex` 检查缺图、缺引文、残留 `\Draft`、表格越界与未知标签。核对本人小节数字能从 `B07-data.md`/冻结 CSV 追溯。

#### 步骤 5　本卡收尾

- [ ] **B07.5**　从最新 main 建分支，检查 `git diff --cached` 提交本人分章与复跑日志；推送并开 PR（用 Refs，实际递交后由 A 关单）。脱敏记录 → `baceup_B`。

**待办 / 恢复步骤**
- 等待组长发布 `docs/paper/` 目录与 STYLE.md 后，将 `B/` 草稿移到正式论文工程；数据与图已就绪（`docs/checkpoints/B07-data.md`、`B06-snapshots.md`、`experiments/perf/`）。
- B·33 复核 A09 合并稿，B·34 阶段 PR 收尾。
