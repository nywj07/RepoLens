# RepoLens 三人团队分工与协作管理清单 · v2

项目基线为 [RepoLens 总体技术设计方案 v3](./RepoLens-项目总体技术设计方案-v3.md)。本清单用于分派 Issue、约定接口、组织联调和合并课程论文。下列目录、命令和样例属于待实现的团队约定，勾选框由实际验收人更新。

**第一次开工**　A 建立独立的 RepoLens 仓库并邀请两位组员。三人确认角色与 GitHub 账号后，分别领取 [A01](#a01)、[B01](#b01)、[C01](#c01)。三张卡可以同时开始，首次联调只使用 B0–C4 微型仓库。

[职责与边界](#1-三人总览与目录归属) · [阶段清单](#2-阶段清单与验收点) · [接口与样例](#3-并行开发接口) · [论文合并](#4-论文分章与合并) · [GitHub 规范](#5-github-协作与贡献核对) · [Issue 卡片](#6-github-issue-任务卡) · [交付复核](#7-交付复核)

## 1. 三人总览与目录归属

总览表的代码目录均相对 `src/repolens/`。A 为组长，B、C 为组员。三人在首次会议中分别填写 GitHub 账号。各模块负责人同时承担实现、测试、实验核验、对应章节和演示答疑。

| 角色 | 核心代码目录归属 | 核心交付物 | 论文撰写章节 |
| --- | --- | --- | --- |
| A（组长） | `contracts/`、`analysis/`、`tracking/`、`app/`、`cli.py`、`__main__.py`、`statistics/rq2.py` | 接口与配置、AST 和 LibCST、四类异味、函数身份追踪、RQ2、CLI 主流程、全链路验收与最终发布 | 摘要、第 1、3、4、8 章，§2.2、§5.3–5.5、§6.2、§7.1/7.3/7.6、统稿 |
| B | `mining/`、`storage/`，含数据库迁移与查询适配器 | 第一父链、Git 历史对象与文件差异、SQLite 事务及缓存、区间还原、故障恢复、性能实测 | §2.1、§5.1–5.2、§6.1/6.4、附录 A |
| C | `statistics/`（除 `rq2.py`）、`reporting/` | RQ1、RQ3、RQ4、混合模块映射、Lag-3、CSV 与 Matplotlib 静态图、三库对照 | §2.3、§5.6–5.7、§6.3、§7.2/7.4/7.5、附录 B |

### 1.1 谁可以改哪些文件

| 共享位置 | 主维护人 | 交接规则 |
| --- | --- | --- |
| `pyproject.toml`、依赖锁、`README.md`、`.github/workflows/`、`configs/study.toml` | A | 组员在自己的 PR 列出依赖和兼容要求，A 统一更新。B 核对仓库路径，C 核对统计配置 |
| `contracts/`、`tests/fixtures/contracts/` | A | 仅放数据类、枚举、协议与已知输入输出。B、C 可提交变更提议及最小失败样例 |
| `tests/fixtures/git/`、`tests/integration/storage/`、`experiments/perf/` | B | B 生成临时 Git 仓库和独立全量扫描对照，公开生成方法与提交标签 |
| `configs/module_map.toml`、`tests/fixtures/statistics/`、`experiments/cochange/` | C | C 维护路径例外、纯数据样例及统计核验表。显式例外须关联样本证据 |
| `app/bundle.py` 与 `reporting/` | A 与 C 分文件 | C 写数据表与图，返回产物清单。A 复制生效配置、生成 manifest 与摘要，调用 B 的登记接口 |
| `tests/unit/<模块>/`、`docs/paper/parts/` | 对应负责人 | 模块测试与正文分文件维护。A 负责 `tests/acceptance/`、论文入口、统一格式与最终合并 |

**依赖方向**　`app` 负责调用次序。各模块只依赖 `contracts` 中的数据结构和协议，不直接导入其他人的实现。B 统一维护建表、迁移及 SQL 写入，C 不读取 B 的私有表结构。A 的函数追踪只产生区间更新和事件，不直接持有数据库连接。C 通过应用层传入的 RQ2 结果制图，不调用或重写 RQ2 算法。

**边界变更**　新增可空字段先补默认值、样例和读写测试。改字段含义、主键、枚举或分母时先开 `contract` Issue，写明旧例、新例、受影响的表与 CSV。A 更新协议，B、C 各确认消费端。过渡期提供旧样例适配，不能让已通过的流程同时失效。

## 2. 阶段清单与验收点

日期为组内建议排期，按 2026 年 12 月安排。课程要求元旦前提交，内部目标为 12 月 30 日完成交付。各阶段用实际输出判断是否通过。

| 阶段 | A 并行任务 | B 并行任务 | C 并行任务 | 合并与退出条件 |
| --- | --- | --- | --- | --- |
| M1 · 12/12–12/15 | A01–A03 定协议、实现最小 AST/身份延续和 CLI | B01–B02 构造仓库并建立最小事务存储 | C01 实现四分类、同步率与完整窗口计算 | 从空库运行一条命令，重现 §3.1 的四条记录和两个比率。三人各解释一段输入输出 |
| M2 · 12/16–12/22 | A04–A06 完成静态特征、全变更匹配、RQ2 和运行编排 | B03–B05 补齐 Git 边界、区间恢复与 Requests 性能记录 | C02–C04 完成混合映射、月度统计、静态图与单库导出 | 仅 Requests。完成 100 次、500 次及完整研究窗口试跑，核对两份快照、冷/热缓存耗时和导出结果，A 在 A06 贴验收记录 |
| M3 · 12/23–12/26 | A07–A08 冻结配置、顺序跑三库、复核函数匹配和 RQ2 | B06 校验 Flask、Click 布局、快照、性能和恢复 | C05 复核协同提交，生成三库对照、阈值敏感性图 | Requests 通过后才运行 Flask、Click。完成 RQ1–RQ4、抽样表、异常表与复现实验包 |
| M4 · 12/27–12/30 | A09 统稿、独立复跑、汇总贡献、定稿与提交 | B07 交付采集、存储、性能章节，复查可复现性 | C06 交付统计与图表章节，核对图表和打印效果 | 先完成核心材料与课程提交准备。仅在有余量时领取 X01 可选拓展 |

### 2.1 不等待上游的开发办法

- [ ] **A** 用内存中的 `BlobInput` 和假存储跑 AST、追踪与 RQ2。先用确定的 B0–C4 和跨季度样例，真实 Git 适配器通过后只替换注入对象。
- [ ] **B** 直接从 §3.1 构造临时仓库。用手写的 `RevisionDelta` 检验事务、区间与恢复，预期值不能由待测追踪代码生成。
- [ ] **C** 用 §3.1 的路径清单和 §3.4 的内存记录运行统计。先写预期 CSV 与断言，独立生成图，再把内存读取器替换为 B 的只读适配器。
- [ ] **联调** A 先比对按序号排序的输入，再比对事件和统计。记录首个不一致的 `run_id + seq + path`、预期与实际值。按第一个出错边界指派修复人，修复 PR 附失败样例。
- [ ] **遇阻** 缺字段或样例时在关联 Issue 标记 `blocked` 并贴最小输入。当天先切换到样例或其他独立任务，下一次同步前由接口维护人给出兼容方案。

### 2.2 每个阶段的证据

每天在自己的进行中 Issue 更新“已验证 / 下一个动作 / 需要谁确认”，无需另写重复日报。M1–M3 由 A 在 `docs/checkpoints/Mx.md` 汇总实际运行命令、工具提交 SHA、目标仓库 SHA、配置摘要、输出位置、未决问题及结论。实验未执行时写“待运行”，不得把验收样例当成实测结果。

## 3. 并行开发接口

### 3.1 固定样例与首个联调目标

B 在临时目录创建 `src/pkg/calc.py` 与 `tests/test_calc.py`，固定 Git 作者、UTC 时间和提交顺序。B0 仅初始化。C 使用相同路径的内存清单，不需要启动 Git。A 维护以下期望值，三方共同评审。

| 标签 | 唯一改动 | 函数事件 | S/T | Lag-3 预期 |
| --- | --- | --- | --- | --- |
| B0 | 初始化 `total(price, count)` 返回乘积和一份测试 | 建立 F1，CC=1 | 不计 | 无起点 |
| C1 | 仅修改源码空白与注释 | F1 结构不变 | 1/0 | `hit`，第 1 步 C2，`heuristic` |
| C2 | 函数改名 `subtotal`，测试同步改调用 | F1 改名，逻辑未改 | 1/1 | `not_applicable` |
| C3 | 新增负数判断 | F1 结构修改一次，CC=2 | 1/0 | `censored`，仅剩一步 |
| C4 | 只补负数测试 | 生产函数不变 | 0/1 | `not_applicable` |

预期文件级同步率为 **1/3**，结构修改口径为 **0/1**，Lag-3 为 **1/1**，右删失 1 次。F1 是测试别名，断言不同版本的身份相等，不限定实际数据库主键。为避免测试依赖固定 SHA，B 输出标签到真实哈希的映射。M1 约定验收入口为 `python -m unittest discover -s tests/acceptance -p test_micro_repo.py`，由该测试创建夹具并实际调用 CLI。

### 3.2 采集、分析与追踪

A 将以下签名整理进 `contracts/`，建议采用不可变数据类和 `Protocol`。这是接口草案。问号代表可空，`[]` 代表有序序列。路径用 Git 正斜杠，时间为 UTC，哈希为完整值。跨模块传文件字节，不传工作区路径供分析器打开。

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

| 边界 | 生产者提供 | 消费者保证 |
| --- | --- | --- |
| B → A | `iter_changes(spec) -> Iterator[ChangeSet]`，`read_blob(oid) -> BlobInput` | 基线序号 0，主线从 1 连续递增。新增无旧侧、删除无新侧，重命名保留两侧。未知增删行数为空 |
| A 的分析模块 → 追踪模块 | `parse_blob(blob, rules) -> ParsedBlob`，`extract_cst(blob, defs) -> CstFeature[]` | 路径角色由调用方装配，原始定义只含与路径无关的词法信息。月末生产文件按 blob 去重补算 LibCST |
| A 的追踪模块 → B | `track(previous, changes, old_defs, new_defs) -> RevisionDelta` | 先收齐整次变更再匹配，函数引用由路径、对象哈希、解析键和局部键组成，B 在落库时换为数据库引用 |
| A → C | `rq2.rows(reader, spec) -> QuarterRow[]`，`rq2.summary(rows) -> CorrelationRow[]` | A 负责季度样本、相关系数和排除原因。C 只做格式转换、对照和制图 |

`old_role/new_role` 使用 `source/test/support/other/excluded`。辅助测试文件在文件级 T 中计入，Lag-3 的处理见 §3.4。解析失败保留诊断并中断对应追踪，不得把空定义列表解释成全部删除。CST 失败不覆盖 AST 结果。B0 基线按完整文件树初始化，禁止纳入 RQ3。

### 3.3 SQLite 落库与只读协议

B 实现下表接口，A 在 `app` 中调用。C 的统计函数只返回结果记录，由 A 统一调用存储接口写入。禁止各模块同时维护独立数据库副本。

| 调用 | B 维护的表 | 必须满足 |
| --- | --- | --- |
| `open_run(spec) -> RunContext` | `repositories`、`analysis_runs` | 锁定仓库、研究窗口、基线、工具版本及配置摘要。不同配置生成新运行 |
| `get_blob(key)`、`save_cst(key, features, status)` | `blob_analysis`、`function_defs` | AST 键含对象格式、OID、解析键。CST 另记版本及对齐状态，避免重复解析 |
| `apply_revision(run_id, delta)` | `revisions`、`file_changes`、解析缓存、`file_intervals`、`function_intervals`、`function_events`、`smell_hits`、`change_summary`、`diagnostics` | 同一事务写变更并推进检查点。重复同序同哈希不重复计数，同序不同哈希拒绝写入 |
| `read_checkpoint(run_id)`、`active_at(run_id, seq)` | `analysis_runs`、两类区间及定义 | 区间左闭右开，结束序号为空表示仍有效。断点续跑从最近成功序号的下一条开始 |
| `save_month(run_id, rows)`、`save_lag(run_id, rows)` | `snapshots`、`change_summary` | 分别按月和序号幂等更新。全区间写完才回填 Lag-3，不能把断点当作右边界 |
| `register_artifacts(study_id, items)` | `artifacts` | 记录相对路径、类型及内容摘要。A 校验文件存在后再发布 |

**只读协议。** B 提供以下方法和内存实现的等价测试，C 可先用列表实现同名方法。所有查询明确指定 `run_id`，返回记录按主线序号、路径和局部键稳定排序。

- `changes(run_id)` 提供每次变更的序号、SHA、时间、是否合并、双侧路径与角色、模式标志、增删量、AST 完整性、生产函数结构修改和测试定义变化。未知布尔值保留空值。
- `source_paths_at(run_id, seq)` 提供起点全部生产路径。删除项可补查第一父版本。未改动文件也须出现，避免末段名称误判为唯一。
- `snapshot_inputs(run_id, seq)` 分开返回文件行及函数行。文件行提供角色、路径、有效行数与解析状态。函数行提供身份、路径、限定名、度量、规则命中与 CST 特征。文件总行数不得按函数行重复相加。
- `events(run_id, start_seq, end_seq)` 返回半开区间内事件，含新增、删除、移动、改名、歧义、中断与结构变化标志。A 据此计算 RQ2，C 据此导出明细。

### 3.4 C 的统计规则与导出格式

**RQ3 执行顺序**

1. 文件级同步率只用 S、T。排除纯权限变化，保留合并整合，分子是同改，分母是所有含源码变更的提交。另按 v3 做结构修改、测试定义变化、规模和合并策略对照。
2. 只有 S=1 且 T=0 的记录是 Lag-3 起点。先检查后续主线三步是否齐全，窗口不足即 `censored`，提前出现测试也不破例。可跨月，不跨仓库或研究终点。按起点分组，不能预先过滤窗口中的文档或合并提交。
3. 每条路径先查 `module_map.toml`。未覆盖时跳过通用辅助文件，再剥离最长根目录、扩展名和测试文件名的 `test_` 或 `_test`。保留子目录，完整模块优先，扁平测试仅允许唯一末段。两种规则都无法判定且影响结论时才记为 `unmapped`。
4. 首次确定交集为 `hit`，同一步显式优先，跨步时间优先。任一侧使用覆盖时记 `explicit`，否则记 `heuristic`。完整可判定但无交集为 `miss`。非起点记 `not_applicable`。只有 `hit` 与 `miss` 进入分母。
5. C 用固定样例复算，B 检查回填行数，A 通过 CLI 检查状态守恒、两类来源之和等于命中数，以及没有分母时比例为空。

**CSV 约定。** 由 C 维护固定表头和写入器，A 在契约测试中校验。使用 UTF-8、逗号、标准双引号转义、首行列名和 UTC ISO 8601 时间。布尔值为 0/1，缺失值为空，原因另列。比例保存 0 到 1 之间的原值。按主键稳定排序，`run_id` 唯一关联仓库。对外部文本提供安全导出选项。下列为 `cochange.csv` 的约定表头。

```text
run_id,seq,sha,month,is_merge,S,T,source_churn,ast_complete,structural_change,test_def_changed,sync_num,sync_den,lag3_status,lag3_num,lag3_den,lag3_distance,lag3_match_sha,lag3_mapping_source,matched_module,source_path,test_path,sync_rate,lag3_rate,reason
```

`sync_rate` 与 `lag3_rate` 为运行级重复展示值。月度筛选后分别用 `sum(sync_num)/sum(sync_den)` 和 `sum(lag3_num)/sum(lag3_den)` 重算。非命中行的距离、匹配哈希、来源及命中路径为空。以下为独立测试数据投影，实际导出须用完整哈希。

```text
seq,S,T,sync_num,sync_den,lag3_status,lag3_num,lag3_den,lag3_distance,lag3_mapping_source
1,1,0,0,1,hit,1,1,1,heuristic
2,1,1,1,1,not_applicable,0,0,,
3,1,0,0,1,censored,0,0,,
4,0,1,0,0,not_applicable,0,0,,
```

| 其余文件 | 行粒度与最低字段 | 数据提供与复核 |
| --- | --- | --- |
| `revisions.csv` | run_id、seq、sha、first_parent、时间、合并标志、增删量与文件数 | B 提供，C 导出，B 对照 Git |
| `function_events.csv` | run_id、seq、event_no、lineage_id、旧新路径/限定名/行号/CC、变化标志、匹配依据 | A 提供，C 导出，A 抽查 |
| `monthly_metrics.csv` | run_id、month、seq、SLOC、函数数、CC 中位数/P90、异味数和密度、解析率、CST 对齐数与比例、文档和完整注解计数与覆盖率 | C 聚合，B 对照完整扫描 |
| `quarterly_functions.csv` | run_id、quarter、lineage_id、期初 CC/SLOC、模块、修改次数、是否纳入、排除原因 | A 提供，C 导出，季度系数与样本量另附图源表 |
| `comparison.csv` | study_id、repo_id、统计区间、有效月份、标准化指标、两种比率各自的分子分母、删失与缺失数 | C 比较，A 复算 |
| `diagnostics.csv` | run_id、seq、path、stage、code、reason、影响范围 | 各模块产生，B 存取，C 导出 |

C 的 `export_tables(bundle, out_dir)` 和 `render_figures(bundle, out_dir)` 返回包含相对路径、类别与行数或图号的记录。A 补齐 `manifest.json`、`config.resolved.toml`、生效的模块覆盖文件和校验摘要。无显式覆盖时在清单注明。图表包含 SVG、300 dpi PNG 和图源数据，图中标明单位、分母与缺失点。

## 4. 论文分章与合并

### 4.1 独立写作与证据归属

正文按论文八章组织，章节号与 v3 的技术设计章节号分开。每人直接提交自己负责的 Markdown 小节、数据引用和图表。多位作者共写一章时使用独立文件。A 只在入口文件中排序和统稿，保留原作者提交。

| 主笔 | 独立稿件及内容 | 必须附带的证据 |
| --- | --- | --- |
| A | 摘要、第 1 章绪论、第 3 章需求、第 4 章架构、第 8 章总结。§2.2 静态分析，§5.3–5.5 度量、身份匹配、CLI 集成，§6.2 算法与端到端验证，§7.1/7.3/7.6 实验设计、RQ2、局限 | 架构图、函数演化实例、季度样本与相关系数、匹配标注、复现清单、总体结论 |
| B | §2.1 Git 对象与版本模型，§5.1–5.2 采集、数据库与恢复，§6.1 测试环境和存储集成，§6.4 性能实验，附录 A 环境与重跑步骤 | 第一父链示意、表关系与事务边界、快照差异表、冷/热缓存原始记录 |
| C | §2.3 共同变更与统计方法，§5.6–5.7 模块映射、窗口及导出，§6.3 指标和导出验证，§7.2/7.4/7.5 RQ1、RQ3、RQ4，附录 B 指标字典 | 映射正反例、窗口判定表、三库趋势和对照图、分子分母、缺失与右删失说明 |

### 4.2 写作与排版检查

- [ ] **M1** A 提交 `docs/paper/STYLE.md`、示例小节、章节顺序与参考文献规则。建议使用 Markdown + Pandoc，每节一个文件，例如 `parts/05-03-static.md`。导出样式集中维护。
- [ ] **M2** 各自主笔在实现 PR 后写方法与测试草稿。二级标题写小节名，章标题只由入口生成。术语首次出现写中文全称及缩写，后文统一使用同一简称。
- [ ] **M3** 各自补入实测数据。图题置下、表题置上，编号按章统一生成，使用唯一引用键与相对路径。每张图表标明项目、窗口、单位、样本量及来源文件。正文至少解释一个观察、对应证据和适用边界。
- [ ] **12/27 前** 各作者按同一模板自行预览，检查图表宽度、分页、公式、代码换行与引文。只提交自己的小节及素材，避免三人同时编辑合并稿。
- [ ] **12/28–12/29** A 统一术语、目录、摘要、交叉引用和参考文献。B 在独立环境按附录复跑，C 逐图核对 CSV 并检查黑白打印效果。作者本人提交勘误，A 完成最终合并。

### 4.3 实验核验签收表

| 负责人 | 抽样范围 | 复核人与凭证 |
| --- | --- | --- |
| A | 各库 5 个函数，共 15 个。另跨项目分层选 30 组变更上下文，包含复制、改名、移动、歧义和未匹配候选 | B 校对版本定位，C 复算组级准确率和关联级精确率、召回率、F1。保存真实标签及错误案例 |
| B | 各库早期、后期各 1 个版本，共 6 个版本 | A 对照全量树扫描和区间查询，核查函数集合与度量。保留差异或零差异摘要 |
| C | 各库 10 次含源码变更提交，共 30 次 | A 按对应三步复核同步、来源与删失，B 对照原始路径。保留起点和后续 SHA |

记录抽样种子、实际样本 ID、排除原因和判定依据。Requests 在 M2 的抽查计入总数。构造用例与真实样本分开，发生分歧时保留原判、复核依据与最终结论。

## 5. GitHub 协作与贡献核对

### 5.1 从领取到合并

1. A 创建课程项目仓库，默认分支 `main`，邀请两位组员并确认写权限。每人使用自己的账号，在克隆的 RepoLens 仓库内核对 `git config --get user.name` 和 `git config --get user.email`。使用绑定本人 GitHub 的邮箱或 GitHub 提供的 no-reply 地址。
2. 建立 M1–M4 Milestone，Issue 状态按 `Todo → In progress → In review → Done` 流转。每张卡一名主责人，使用 `area:mining`、`area:analysis`、`area:stats`、`area:docs` 等标签。分派时将角色换成真实账号，把 A01 等计划编号映射到 GitHub 的真实 Issue 编号。
3. 每张卡从最新 `main` 切短期分支，格式为 `feat/<issue号>-<主题>`、`fix/...`、`test/...` 或 `docs/...`。同一功能的实现和验证可以在同一 PR 中完成。仅暂存本次相关文件，不提交被分析仓库、教学仓库、虚拟环境、数据库、令牌或大批生成文件。
4. 提交格式用 `类型(模块): 可验证的变更 (#实际编号)`。一个提交对应一个可解释的变化。算法、测试、实验、论文由实际作者提交。预期 Commit 里程碑描述完成内容，不设数量配额，不拆空提交。
5. 负责人开 PR 到 `main`，使用 `Closes #实际编号` 关联最终交付。阶段性 PR 只写 `Refs #实际编号`。合并前至少由一名非作者检查，公共接口变更由受影响的消费者确认。默认用 **Create a merge commit** 保留原始作者和独立提交。
6. 合并后由验收人回到默认分支核对产物、测试和作者。确有共同编写的提交按 [GitHub 共同作者规则](https://docs.github.com/en/pull-requests/committing-changes-to-your-project/creating-and-editing-commits/creating-a-commit-with-multiple-authors) 署名，评审和讨论直接保留在 PR 内。关闭关键词的生效条件见 [GitHub Issue 与 PR 关联说明](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue)。

**示例工作流**　以下假设 C02 对应真实 Issue #17，路径以实际变更为准。在新建的项目仓库内运行。

```powershell
git switch main
git pull --ff-only origin main
git switch -c feat/17-module-map
git status --short
git add src/repolens/statistics/mapping.py tests/unit/statistics/test_mapping.py
git diff --cached --stat
git commit -m "feat(stats): 支持显式覆盖与唯一路径回退 (#17)"
git push -u origin feat/17-module-map
```

**可复制的 PR 正文**

```markdown
Closes #<实际编号>

- [ ] 说明本次行为变化、所属模块及不在本次范围内的内容
- [ ] 写明测试命令、用例编号、预期与实际结果
- [ ] 附最小输入及可核对的输出，实验结果附运行标识与配置摘要
- [ ] 说明接口、数据库迁移、CSV 表头及论文是否需要同步调整
- [ ] 指定复核人，记录仍有的限制和失败后的恢复方式
```

### 5.2 贡献证据和阶段核账

由每位作者在自己的 `docs/evidence/<role>.md` 记录下列字段，A 只汇总链接。每个里程碑合并后核对一次，发现工作堆积时调整尚未领取的真实任务，并在 Issue 说明交接范围。

| 工作项 | 主责 | 实现 PR 与提交 SHA | 测试与复现证据 | 实验或论文章节 | 复核结论 |
| --- | --- | --- | --- | --- | --- |
| 计划编号 / 实际 Issue | 作者账号 | 合并后的永久链接 | 命令、案例、报告路径 | 图表编号、样本表或正文链接 | 复核人、日期、限制 |

以下命令从远端默认分支核对真实作者和已合入的内容。保留个人邮箱的核对结果在本机，公开报告使用账号与链接。

```powershell
git fetch origin
git shortlog -sne --no-merges origin/main
git log origin/main --no-merges --date=short --format="%h %ad %aN %s"
git log origin/main --no-merges --stat -- src/repolens/tracking tests/unit/tracking
git log origin/main --no-merges --oneline -- docs/paper/parts
```

[GitHub Contributors 统计说明](https://docs.github.com/en/repositories/viewing-activity-and-data-for-your-repository/viewing-a-projects-contributors) 指出贡献图不计合并提交和空提交。若作者未显示，先查提交是否进入默认分支、作者邮箱是否已关联账号。提交数、增删行数都无法单独衡量算法难度、实验核验、评审和统稿工作。最终以可运行功能、原始提交、PR、测试、图表与个人章节相互印证，不为调整图表重写他人历史。

## 6. GitHub Issue 任务卡

每个代码块对应一张卡。复制第一行作为标题，其余内容作为正文。在 GitHub 侧栏设置对应 Assignee 和 Milestone，正文中的角色名不会自动分派。卡片编号仅用于本清单互引。预期 Commit 是可检查的功能节点，作者按实际开发过程合并或细分。

**联调顺序**　A06 先交可运行的候选 PR，B05 再测量，最后由 A06 汇总签收。B06、C05 在 M3 开始时先提交路径与映射配置，A07 产出首轮结果后两张卡再补核验。涉及多次 PR 时只在最后一份 PR 使用关闭关键词。

### M1　微型仓库联调

#### A01

```markdown
[M1][A01] 工程骨架与接口样例

Assignee: A
Milestone: M1
Reviewer: B、C

首日发布字段草案，可直接开工。

- [ ] 创建包入口、contracts、微型样例、CI 和写作模板，明确依赖方向。
- [ ] 验收证据　B 和 C 均可独立加载样例，CI 能运行单元测试。附字段清单与启动命令。

预期 Commit 里程碑
- chore(core): 初始化工程与持续集成
- test(contracts): 固定变更及导出样例
```

#### B01

```markdown
[M1][B01] 构造微型 Git 仓库并读取主线

Assignee: B
Milestone: M1
Reviewer: A

依赖说明　按 §3.1 构造，无需等待 CLI。

- [ ] 生成带固定时间的 B0–C4，读取父链、双侧路径、角色与 blob 字节，导出标签映射。
- [ ] 验收证据　B0 不进入分母，四次变更路径和 SHA 可核对，目标工作区保持原状。

预期 Commit 里程碑
- test(mining): 构造可重放的微型仓库
- feat(mining): 输出基线及有序变更
```

#### C01

```markdown
[M1][C01] 实现同步率与完整三步窗口

Assignee: C
Milestone: M1
Reviewer: A

依赖说明　按 §3.1 内存记录独立开工。

- [ ] 实现 S/T 四分类、起点筛选、Lag-3 状态与分子分母。先使用确定性模块映射替身。
- [ ] 验收证据　复现 §3.4 四行投影和两项比率，T15、T16 通过。

预期 Commit 里程碑
- feat(stats): 计算同步和三步窗口
- test(stats): 覆盖跨月与末尾删失
```

#### A02

```markdown
[M1][A02] 实现 AST 函数索引和最小追踪

Assignee: A
Milestone: M1
Reviewer: C

依赖说明　使用源码字符串，合并前对齐 A01。

- [ ] 提取限定名、位置、内容及结构指纹。实现同名延续、唯一同体改名和逻辑修改区分。
- [ ] 验收证据　C1–C4 保持 F1，只有 C3 改变逻辑，CC 从 1 到 2。附每次变更的预期事件。

预期 Commit 里程碑
- feat(analysis): 提取定义与结构指纹
- feat(tracking): 识别微型仓库改名和逻辑修改
```

#### B02

```markdown
[M1][B02] 建立 SQLite 迁移和最小写入事务

Assignee: B
Milestone: M1
Reviewer: A

依赖说明　手写 RevisionDelta，合并前对齐 A01。

- [ ] 建立运行、版本、文件、函数、事件、协同表与约束，提供临时数据库和只读查询。
- [ ] 验收证据　同序重放不重复，异哈希冲突被拒绝。中途失败时事件和检查点同步回滚。

预期 Commit 里程碑
- feat(storage): 初始化表与唯一约束
- test(storage): 校验原子提交及重复写入
```

#### A03

```markdown
[M1][A03] 打通微型仓库 CLI 验收

Assignee: A
Milestone: M1
Reviewer: B、C

依赖说明　先用内存适配器，终验接 B01、B02、C01、A02。

- [ ] 实现配置、前台调用顺序及最小查询导出。用临时目录执行真实 CLI，保存 M1 验收记录。
- [ ] 验收证据　T06 通过，能从空库一条命令重建，输出同步率 1/3、Lag-3 为 1/1、右删失 1 次。

预期 Commit 里程碑
- feat(cli): 串联采集分析与存储
- test(acceptance): 验证微型仓库全流程
```

### M2　Requests 全流程

#### A04

```markdown
[M2][A04] 完善 AST 规则与 LibCST 月末特征

Assignee: A
Milestone: M2
Reviewer: C

依赖说明　A02，缓存接口可用替身。

- [ ] 实现 cc-v1、SLOC、参数、深度、S01–S04、测试候选和月末 LibCST 对齐，输出诊断与缓存键。
- [ ] 验收证据　T04、T05、T17 通过。提交边界手算表，验证 CST 缺失不污染 AST，重复 blob 不重复解析。

预期 Commit 里程碑
- feat(analysis): 完成函数度量及四类异味
- feat(analysis): 补算文档和签名注解特征
```

#### B03

```markdown
[M2][B03] 完善真实历史采集与异常路径

Assignee: B
Milestone: M2
Reviewer: A

依赖说明　B01，使用本地临时分支夹具。

- [ ] 实现冻结引用、第一父净差异、时间修正、NUL 路径、批量读取、双侧角色与缺失对象诊断。
- [ ] 验收证据　T02、T03、T10、T13、T14 通过。附一条合并、一条目录迁移与 Git 原始结果的对照。

预期 Commit 里程碑
- feat(mining): 批读主线对象和重命名路径
- test(mining): 覆盖合并时间异常和不完整历史
```

#### C02

```markdown
[M2][C02] 实现混合模块映射与来源归因

Assignee: C
Milestone: M2
Reviewer: A

依赖说明　C01，先用固定源码路径集合。

- [ ] 实现路径级显式覆盖、根路径剥离、唯一末段回退、共享辅助过滤、歧义标记和来源优先级。
- [ ] 验收证据　T19–T21 通过。显式数与启发式数之和等于命中数，其他行来源为空。

预期 Commit 里程碑
- feat(stats): 支持显式覆盖与唯一路径回退
- test(stats): 固定命中时序和映射来源
```

#### A05

```markdown
[M2][A05] 完成整次变更追踪与 RQ2

Assignee: A
Milestone: M2
Reviewer: C

依赖说明　A02，先用内存区间与手算季度样例。

- [ ] 先收齐双侧定义再匹配。处理复制、移动、同名歧义及解析中断，计算期初复杂度、后续修改次数、分层 Spearman 和退出原因。
- [ ] 验收证据　T07–T09 通过。保留零次修改，样本少于 30 或恒定列返回空值和原因。提交删除与追踪中断样例。

预期 Commit 里程碑
- feat(tracking): 输出跨文件身份事件及区间更新
- feat(rq2): 生成季度样本与分层相关统计
```

#### B04

```markdown
[M2][B04] 实现缓存、区间还原与恢复

Assignee: B
Milestone: M2
Reviewer: A

依赖说明　B02，按 §3.3 使用合成区间。

- [ ] 补齐 v3 全部表、索引、Blob 缓存、月末查询、Lag-3 回填、产物登记与重启恢复。向 C 交付只读适配器。
- [ ] 验收证据　T01、T11 通过。整月未变函数仍在，跨月序号查询无重叠，恢复后业务行与干净重跑一致。

预期 Commit 里程碑
- feat(storage): 实现区间快照和统计读取器
- test(storage): 对照中断恢复与干净重跑
```

#### C03

```markdown
[M2][C03] 完成 RQ1 与 RQ3 统计表

Assignee: C
Milestone: M2
Reviewer: A

依赖说明　C01、C02，先用内存快照，联调接 B04。

- [ ] 聚合月末规模、CC 分位数、异味密度、解析和对齐比例。按变更规模、合并策略、测试定义口径输出协同对照。
- [ ] 验收证据　低解析月份带标记，空分母不显示为零。用两个分母不同的月份验证总体值按计数重算。

预期 Commit 里程碑
- feat(stats): 汇总月末质量与特征覆盖
- feat(stats): 加入同步率对照与样本排除表
```

#### C04

```markdown
[M2][C04] 实现实验表和静态图导出

Assignee: C
Milestone: M2
Reviewer: A

依赖说明　按 §3.4 造数，终验接 C03 与 A05 的结果。

- [ ] 实现七份 CSV、图源数据、SVG、300 dpi PNG、稳定排序和缺失值说明。返回相对路径及产物类型。
- [ ] 验收证据　与 A 联验 T12。CSV 重算值与图中标注一致，无需浏览器，黑白打印可区分系列。

预期 Commit 里程碑
- feat(reporting): 实现统一表头与稳定导出
- test(reporting): 核对无界面制图和计数守恒
```

#### B05

```markdown
[M2][B05] 测量 Requests 运行成本并核对快照

Assignee: B
Milestone: M2
Reviewer: A

依赖说明　先开发计时与全扫描工具，实测用 A06 候选版本。

- [ ] 固定相同结束版本，测 100、500 和完整区间。记录实际样本数、冷/热缓存、各阶段耗时、峰值内存、缓存命中和库体积。
- [ ] 验收证据　提供机器信息、命令、重复次数、两份快照对照和差异解释。历史不足时按实际数量记录。

预期 Commit 里程碑
- perf(mining): 记录分阶段资源开销
- test(storage): 比对 Requests 两份快照与全量扫描
```

#### A06

```markdown
[M2][A06] 集成 Requests 前台流程并签收 M2

Assignee: A
Milestone: M2
Reviewer: B、C

依赖说明　先发布可供 B05 使用的候选版本，验收前收齐 A04–A05、B03–B05、C02–C04 的证据。

- [ ] 完成 register、preflight、run、export，接入月末补算和全区间回填，写 manifest、配置及摘要。先合入运行入口，性能证据另行签收。
- [ ] 验收证据　真实运行 v3 §8.3 的单库命令，T12 通过，检查耗时、快照、抽样和两项比率。明确是否允许扩至三库。

预期 Commit 里程碑
- feat(app): 集成可恢复分析与实验包
- docs(checkpoint): 记录 Requests 完整窗口验收
```

### M3　三库实证

#### A07

```markdown
[M3][A07] 冻结三库实验并完成跨项目运行

Assignee: A
Milestone: M3
Reviewer: B、C

依赖说明　A06 已签收，拿到 B06 路径预检和 C05 映射草案。

- [ ] 固定 2023–2025 UTC 完整自然年窗口、对象哈希、解析版本和映射摘要，依次处理 Flask 与 Click，生成三库发布候选包。
- [ ] 验收证据　三库配置差异可解释，公开材料无绝对路径或邮箱。公共规则变化时先重跑 Requests，保存新旧清单。

预期 Commit 里程碑
- feat(app): 校验跨库实验口径与配置复用
- docs(experiment): 归档三库冻结清单与诊断
```

#### B06

```markdown
[M3][B06] 完成另外两库采集核验和复现

Assignee: B
Milestone: M3
Reviewer: A

依赖说明　A06 后先交路径预检，正式运行后补证据。

- [ ] 检查 Flask 和 Click 的目录迁移、历史连续性、异常对象和运行开销。每库抽早晚各一份快照。
- [ ] 验收证据　累计 6 份快照定位到 SHA 与全扫描结果，性能表列出实际样本数。异常差异须有修复或排除说明。

预期 Commit 里程碑
- test(mining): 核实三库目录与主线边界
- docs(perf): 汇总三库快照对照和运行成本
```

#### C05

```markdown
[M3][C05] 生成 RQ4 对照并复核协同样本

Assignee: C
Milestone: M3
Reviewer: A

依赖说明　先用模拟三库表，A06 后交路径例外，实测接 A07。

- [ ] 实现可比性检查、三库对照、CC 阈值 8/10/12 敏感性图，核对每库 10 次含源码提交。
- [ ] 验收证据　共 30 次提交可追溯。展示两项指标分子分母、删失与无映射数，附显式和启发式判定案例。

预期 Commit 里程碑
- feat(stats): 生成跨项目对照与敏感性图
- docs(rq3): 归档提交抽查和映射证据
```

#### A08

```markdown
[M3][A08] 核验函数追踪与 RQ2 结论

Assignee: A
Milestone: M3
Reviewer: C

依赖说明　M2 先核对 Requests，A07 后补齐三库。

- [ ] 复核 15 个代表函数及 30 组变更上下文，区分组级与关联级结果，检查季度分层、存续偏差和异常季度。
- [ ] 验收证据　提供样本标识、判定理由、TP/FP/FN、F1 与有效季度数。无新错误时提交核验记录即可。

预期 Commit 里程碑
- test(tracking): 补充复核发现的边界回归
- docs(rq2): 记录人工标签、错误分析与相关性限制
```

### M4　论文与发布

#### B07

```markdown
[M4][B07] 提交采集、存储、性能章节并复跑

Assignee: B
Milestone: M4
Reviewer: A

依赖说明　方法稿在 M2 起草，最终使用 B06 记录。

- [ ] 按 §4 写独立稿、表关系与性能表，在独立环境执行 README 的安装、微型验收和实验包检查。
- [ ] 验收证据　正文格式已预检，命令实测记录和限制齐全，交叉核查 A 的样本版本。

预期 Commit 里程碑
- docs(paper): 完成采集存储与性能章节
- docs(repro): 补齐复现步骤与环境限制
```

#### C06

```markdown
[M4][C06] 提交统计、实验图表与结果章节

Assignee: C
Milestone: M4
Reviewer: A

依赖说明　方法稿在 M2 起草，最终使用 C05 结果。

- [ ] 按 §4 完成方法、图表、实证和指标字典，复核图源表、图号、样本量及印刷效果。
- [ ] 验收证据　每幅图可追溯至配置和数据表，黑白可读。复核 A 的匹配评价，列出不能支持的推断。

预期 Commit 里程碑
- docs(paper): 完成协同统计与跨库对照章节
- docs(figures): 核验图源、分母与打印效果
```

#### A09

```markdown
[M4][A09] 论文统稿、发布验收与课程交付

Assignee: A
Milestone: M4
Reviewer: B、C

依赖说明　各章独立起草，最终合并 B07、C06 和 A08。

- [ ] 完成总体章节，合并论文与参考文献，核对分支覆盖、复现、个人贡献链接和仓库访问，准备纸质与电子版。
- [ ] 验收证据　第 7 节逐项签收。保留最终提交 SHA、实验包摘要和实际递交记录，未提交前保持该项待办。

预期 Commit 里程碑
- docs(paper): 合并总体设计与实证结论
- chore(release): 固定最终版本与交付清单
```

#### X01

```markdown
[M4][X01] 可选拓展 Web 查询与调度

Assignee: A
Milestone: M4
Reviewer: B

依赖说明　仅在 M4 核心材料就绪后领取。

- [ ] A 接入应用服务与 REST API，B 验证原子领取，C 复用图源表接入展示。开工前拆出按真实作者指派的关联子卡。
- [ ] 验收证据　按 v3 §8.3–9.1 执行 T18。未完成则从核心发布中排除，保留 CLI 与静态实验包。

预期 Commit 里程碑
- feat(web): 复用冻结统计结果与任务状态
- test(web): 检查页面和离线导出一致性
```

## 7. 交付复核

### 7.1 用例责任索引

每项由主责人提供自动化断言和失败定位信息。接口两端共同复核，以 v3 §10.1 的原始预期为准。

| 主责 | 用例 | 复核方式 |
| --- | --- | --- |
| A | T04、T05、T06、T07、T08、T09、T12、T17 | B 核对历史输入，C 核对统计结果。T09 由 C 补无分母样例，T12 由 C 提交导出断言 |
| B | T01、T02、T03、T10、T11、T13、T14 | A 核对第一父历史与区间完整性，C 检查测试辅助文件的角色 |
| C | T15、T16、T19、T20、T21 | B 核对回填记录，A 复算窗口和来源 |
| A（可选） | T18 | 仅在 X01 启用后检查，不影响 CLI 核心验收 |

### 7.2 最终签收

- [ ] **A** 从干净环境执行微型验收和完整测试，记录 RepoLens 自身核心算法分支覆盖情况。按 v3 目标核查是否达到 80%，未达到时列出未覆盖分支和处理意见。
- [ ] **B** 确认三库均有完整基线和冻结哈希，恢复与干净重跑的业务行一致。保存耗时、内存、缓存及 6 份快照的对照证据。
- [ ] **C** 对每个运行检查四类变更守恒、Lag-3 状态守恒、两类来源计数与命中总数相符。复算图表分子分母，核对 30 次提交的人工记录。
- [ ] **三人** 检查各自实际贡献是否合入默认分支，个人章节、测试与 PR 能从证据索引打开。复查不含密钥、私人邮箱、机器路径、数据库或第三方仓库副本。
- [ ] **A** 核对课程报告、代码版本与实验清单的对应关系。电子版和纸质版逐页比对，确认图表、目录、参考文献、成员信息及仓库地址无误。
- [ ] **A** 元旦前按课程要求将大作业发送至助教邮箱并提交纸质版。记录实际发送时间和纸质递交情况，随后关闭交付任务。
