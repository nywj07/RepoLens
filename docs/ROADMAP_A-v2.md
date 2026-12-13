# RepoLens · 组长 A 个人行动路线清单 · v2

先发协议和微型样例，再接入真实采集、存储和统计。你负责切分候选版与最终签收，避免下游等不到可运行版本。

| 我的工作 | 内容 |
| --- | --- |
| 主维护范围 | contracts/、analysis/、tracking/、app/、cli.py、__main__.py、statistics/rq2.py、CI、依赖锁与共享配置 |
| 交付结果 | 函数事件、季度样本与相关性、实验清单、15 个函数和 30 组上下文核验、验收报告与论文总稿 |
| 合作接口 | B 交 Git 与存储实现，C 交统计与导出。由 app 负责调用顺序及依赖注入 |

**勾选规则**　按 M1 → M4 推进。每项先读前置条件。缺上游时可以按 Mock 栏开工或跳到下一项独立工作，保留未验收的空框。真实联调、实验和提交必须有实际证据才能勾选。X01 仅在核心交付就绪后选做，未启用时标注“跳过”。

**每张卡都要做**　开工建分支，产出可消费接口即提交并发草稿 PR，终验后合入 `main`。有进展、遇到阻塞或交接时，在 Issue 更新“已验证 / 下一步 / 等谁确认”。下文的阶段末检查只核账，不要求把代码留到阶段末才推送。

**使用约定**　按前置条件和验收结果推进，当前阶段通过后即可进入下一阶段。代码相对 RepoLens 仓库的 src/repolens/，测试、配置和文档相对仓库根。任务号对应 [团队清单 v2](./TEAM_WORKLOAD-v2.md)，指标和用例对应 [技术方案 v3](./RepoLens-项目总体技术设计方案-v3.md)。文末附可直接使用的样例、命令与交接模板。

### 交接速查

`A·16` 是个人清单中的步骤号，`A06` 是团队任务卡号。按产物交接，不必等整张卡关闭。上一阶段先做的抽查或论文草稿归入原任务卡，下一阶段直接续做。

| 关键交接 | 先交什么 | 收到后做什么 | 最后谁签收 |
| --- | --- | --- | --- |
| M1 微型验收 | A·02 先发协议。B·03–06 给出临时 Git 和 SQLite，C·04 交四行统计 | A·06–08 接真实 CLI，B·07、C·06 分别复核路径与计数 | A·09 登记 M1 |
| M2 单库计时 | A·16 先发候选，B·16 先备计时工具，C·15–16 先交表图接口 | A·17–18 发可实测 SHA。B·17–18 测量和对照，C·17–19 抽查、复算 | A·21–22 先收证据再签 M2 |
| M3 三库扩展 | B·23 先交路径，C·22 先交映射，A·24 冻结配置 | A·25 逐库发包，B·24–26 和 C·23–25 逐库复核。A·26 发标注给 B、C | A·28–29 收齐复核再签 M3 |
| M4 论文交付 | A·31 先发入口和候选，B·30、C·29 先交分章 | B·31 独立复跑，C·30 复算图表。A·33 汇总，B·33、C·32 审核预览 | A·35–36 核定版本并实际交付 |

涉及双向交接时先发当前可验证产物，再等对方回传。例如 B·24 在运行前确认配置、运行后补性能记录。可选 X01 的工作可以跳过，不能阻挡终审。

## M1　微型仓库联调

**本阶段主卡**　A01 工程骨架与接口样例（B、C 评审），A02 实现 AST 函数索引和最小追踪（C 评审），A03 打通微型仓库 CLI 验收（B、C 评审）。

**我需评审**　B01、C01、B02。各 PR 可检出后即评审，先确认接口再等终验。

- [ ] **A·01　A01**　建立独立的 RepoLens 仓库，设置 main、M1–M4、CI 与议题标签，邀请 B、C 有写权限加入。分别登记三人的 GitHub 账号与卡号映射。核对本人 Git 作者，领取 A01–A03，约定各卡独立分支和评审人。
  **【前置条件】** 本人有建库权限，先确认 B、C 的账号。
  **【Mock 并行】** 先在本地空目录准备包骨架、忽略规则和 Issue 正文。
  **【交接通知】** 立即给 B、C 克隆地址和默认分支，确认能推各自分支。请他们直接开始 B01、C01。

- [ ] **A·02　A01**　在 contracts/ 先发最小数据协议，写明 ChangeSet、BlobInput、ParsedBlob、RevisionDelta、函数事件、只读接口与统计行的键、空值和排序。
  **【前置条件】** 只需分工稿 §3 的字段，先发草案再等双方反馈。
  **【Mock 并行】** 把微型历史写成不可变对象，配一个字典缓存和返回固定列表的 Reader。
  **【交接通知】** 发接口草案 SHA 给 B 对接采集和落库、C 对接只读统计。标出可空字段，不等整个 A01 合并。

- [ ] **A·03　A01**　补齐 pyproject.toml、锁文件、__main__.py、configs/fixture.toml、tests/fixtures/contracts/ 与最小 CI。写 docs/paper/STYLE.md、小节示例、引文键与章节入口。
  **【前置条件】** B、C 提供依赖需求后再锁定，初稿无需等待。
  **【Mock 并行】** CI 先跑固定协议样例，导出一页带图表的示例稿。
  **【交接通知】** 请 B、C 分别独立加载样例并回报，收齐对公共接口的确认后合并 A01。

- [ ] **A·04　A02**　实现 parse_blob，索引同步、异步、嵌套函数与方法，记录局部键、限定名、同名序号、行号和签名。
  **【前置条件】** A01 的 BlobInput 与 ParsedBlob 草案。
  **【Mock 并行】** 直接编码 total(price, count) 及类、嵌套定义字符串，不打开工作区文件。
  **【交接通知】** 向 B 发两份定义记录，确认 function_defs 的键能区分内容复用与不同路径。

- [ ] **A·05　A02**　实现内容和结构双指纹，忽略位置、注释和文档字符串，结构指纹额外忽略函数自身名字。先做直接延续和唯一同体改名。
  **【前置条件】** 上一步的定义索引。
  **【Mock 并行】** 同体改名、只改空格、新增 if 三对源文件字节。
  **【交接通知】** 将 F1 延续、CC 从 1 到 2、仅 C3 结构改变的断言交 C 评审 A02，给 B02 一份 RevisionDelta。

- [ ] **A·06　A03**　实现最小前台流水线。用基线初始化，顺序消费双侧定义，写事务，全部变更就绪后再回填 Lag-3。
  **【前置条件】** A02 输出与 A01 协议。无需等待 B、C 的实现。
  **【Mock 并行】** 用内存存储保存按 seq 排列的 delta，注入四行预期协同记录。
  **【交接通知】** 交出 CLI 测试入口和夹具参数，通知 B 核对路径、C 核对行顺序。

- [ ] **A·07　A03**　评审 B01、B02、C01 的独立 PR，分别核对父链、同序幂等和删失规则。提出问题时给出第一个失败的序号与字段。
  **【前置条件】** 相应 PR 可检出就评，不要求 A03 先通过。
  **【Mock 并行】** B01 用临时 Git，B02 用手写增量，C01 用固定 S/T 行。
  **【交接通知】** 分别回复 B、C 可合并或待修项，让三个上游 PR 独立落地。

- [ ] **A·08　A03**　实现 tests/acceptance/test_micro_repo.py，真实调用 CLI。空库跑 T06，核对文末的微型样例、完整 SHA 与工作区未改变。
  **【前置条件】** 最终需要 B01 标签映射、B02 数据库、C01 统计函数和 A02 追踪。
  **【Mock 并行】** 先跑内存版定位错误，正式签收必须使用真实临时仓库和 SQLite。
  **【交接通知】** B、C 联验 A03，提交 docs/checkpoints/M1.md 和首个复现命令，发出 M1 通过通知。

- [ ] **A·09　A01 / A02 / A03**　逐卡用 git diff --cached 检查暂存范围，按文末建议提交、推送并开 PR。逐条回复评审，复测后核对 CI 和 main 合并记录，更新 `docs/evidence/A.md`。在阶段记录中写入实际版本、配置摘要、命令、产物和未决项。
  **【前置条件】** T06 真实命令、B 与 C 的独立复核。
  **【Mock 并行】** 可提前整理已合入的提交链接、待复核项和复现命令，阶段 PR 用 Refs，未完成时不关闭整张卡。
  **【交接通知】** 向 B、C 发布本阶段结论和下一阶段可用的 SHA，未通过时注明失败字段、修复人和复测条件。

## M2　Requests 单库验证

**本阶段主卡**　A04 完善 AST 规则与 LibCST 月末特征（C 评审），A05 完成整次变更追踪与 RQ2（C 评审），A06 集成 Requests 前台流程并签收 M2（B、C 评审）。

**我需评审**　B03、C02、B04、C03、C04、B05。各 PR 可检出后即评审，先确认接口再等终验。

- [ ] **A·10　A04 / A05 / A06**　领取本阶段 Issue，更新 Milestone、依赖和评审人。每张卡开工时从最新 main 建分支，先请求接口评审。
  **【前置条件】** 正式阶段以 M1 微型仓库验收为准，写草稿和测试不受影响。
  **【Mock 并行】** 先准备接口变更、故障样例和章节草稿。
  **【交接通知】** 在 Issue 列出交付顺序与分支，通知 B、C 哪些输入可先用样例替代。

- [ ] **A·11　A04**　补齐 cc-v1、有效行、参数、最大深度与测试候选。对 S01–S04 逐项检查小于、等于、超过 50 行、5 个参数、4 层、CC 10 的边界。
  **【前置条件】** A02 定义和 v3 §5.2，无外部等待。
  **【Mock 并行】** 手算短路、推导、match、异常、elif、静态方法和内嵌函数的测试值。
  **【交接通知】** T04、T05 通过后发 B 度量字段与解析键，给 C 提供规则命中数和去重函数数。

- [ ] **A·12　A04**　仅对月末生产 blob 去重调用 LibCST，按限定名、出现序号和定义行唯一对齐。保留对齐、文档、注解及失败状态。
  **【前置条件】** A04 的原始定义，正式缓存接 B04。
  **【Mock 并行】** 字典缓存两次输入同一 blob，模拟解析失败、空文档和无参数函数显式返回 None。
  **【交接通知】** 运行 T17。向 C 交可复算的覆盖率分母，向 B 确认 CST 缓存键，邀请 C 审 A04。

- [ ] **A·13　A05**　实现整次变更一对一匹配。先收齐双侧定义，再处理同路径、文件改名、唯一指纹、复制与移动。标注歧义、断点和退出。
  **【前置条件】** A02 和前后版本定义接口。
  **【Mock 并行】** 构造跨文件同体移动、保留原件的复制、两个相同候选及解析中断。
  **【交接通知】** T07、T08 通过。将事件、区间关闭与新增样本发 B04，歧义不作为确定修改。

- [ ] **A·14　A05**　实现 statistics/rq2.py 的 rows 与 summary。按期初状态取样，保留零修改，单列季度新增、删除和中断。同一函数同次结构修改仅计一次。
  **【前置条件】** 先按 events、active_at 协议写，最终接 B04。
  **【Mock 并行】** 手造两个季度，含期初失效、零次、只改名、删除和季度新建对象。
  **【交接通知】** 先发 QuarterRow、CorrelationRow 的样例与排除原因给 C04，不等真实三库数据。

- [ ] **A·15　A05**　做按项目、季度和长度分层的 Spearman 统计。按 1–10、11–30、31–60、61 行以上分组，少于 30 或任一列恒定时返回空值及原因。
  **【前置条件】** 上步样本表与分层字段。
  **【Mock 并行】** 29 条、30 条、恒定列、含并列秩的人工样本。
  **【交接通知】** 完成 T09 中的相关性边界，收 C 的空分母测试，请 C 评审 A05 并确认 RQ2 可制图。

- [ ] **A·16　A06**　尽早发布 register、preflight、run、export 的可运行候选 PR 与计时入口。支持 run_id、完整配置摘要、可复用缓存和独立输出目录。
  **【前置条件】** M1 流程已通，先确认 B、C 适配器签名。
  **【Mock 并行】** 用桩数据跑 CLI 并给 B 一个端到端计时点。候选提交用 Refs 保持 A06 开放。
  **【交接通知】** 把候选 SHA、命令、输出位置发 B05 写计时脚本和 C04 做导出联调，不等性能报告。

- [ ] **A·17　A06**　分批评审 B03、B04 与 C02、C03、C04。接入 Git 预检、断点恢复、CST 补算、完整窗口回填与七表制图，检查文件摘要及登记接口。
  **【前置条件】** 每个 PR 到达即审。真实候选需 A04、A05 和上述实现。
  **【Mock 并行】** 用固定只读数据检查 CLI 导出，预先验证空分母、同名模块与配置冲突。
  **【交接通知】** 合入可测入口并发布同一真实候选 SHA。B 可跑 B05，C 可核验 T12 和 Requests 样本。

- [ ] **A·18　A06**　仅登记 Requests，按文末单库命令核对预检、运行与导出。落实 T12、manifest.json、config.resolved.toml、覆盖表和产物校验值。
  **【前置条件】** B 提供完整历史与路径，C 先发实际例外和制图入口，使用上一步真实候选。
  **【Mock 并行】** 提前用微型包核对七个表头、路径脱敏和无浏览器导出。
  **【交接通知】** 向 B、C 同步 run_id、基线和结束哈希，启动两份快照、十次提交及本人的手工抽查。

- [ ] **A·19　A08**　先做 Requests 的 5 个函数复算及部分变更上下文标注，登记种子、提交、函数与判定依据，计入 M3 总样本。
  **【前置条件】** A06 首份真实单库包。
  **【Mock 并行】** 用复制、迁移和异步样例演练盲标，构造数据单独存放。
  **【交接通知】** 交 B 核对历史定位，交 C 核对 TP/FP/FN 记法。不提前关闭 A08。

- [ ] **A·20　A06**　按产出起草 §2.2、§5.3–5.5、§6.2，说明 AST 与 CST 分工、指纹、追踪和 CLI，画第 4 章架构图。
  **【前置条件】** 协议冻结即可写方法，实测数字需真实验收。
  **【Mock 并行】** 用 B0–C4 做明确标注的教学例，缺失结果标待运行。
  **【交接通知】** 把章节键、术语和图例发 B、C，提醒两人并行提交方法稿。

- [ ] **A·21　A06**　复核 B05 的同结束点 100、500 次与完整区间冷/热记录、两份快照，核对 C 的同步率、Lag-3 和导出。对差异先复现、修复再重测。
  **【前置条件】** B05 的实测证据，C04 单库导出和 C05 的 Requests 抽查，A04–A05 均已验证。
  **【Mock 并行】** 若数据未齐，先审 B05 的计时口径、C 的来源计数与异常表，不能用模拟值签收。
  **【交接通知】** 在 docs/checkpoints/M2.md 明确通过或退回。B、C 评审 A06 后通知 B06、C05 可开始真实扩库。

- [ ] **A·22　A04 / A05 / A06**　逐卡用 git diff --cached 检查暂存范围，按文末建议提交、推送并开 PR。逐条回复评审，复测后核对 CI 和 main 合并记录，更新 `docs/evidence/A.md`。在阶段记录中写入实际版本、配置摘要、命令、产物和未决项。
  **【前置条件】** A06 候选、B05 性能与 C04 输出均已检查。
  **【Mock 并行】** 可提前整理已合入的提交链接、待复核项和复现命令，阶段 PR 用 Refs，未完成时不关闭整张卡。
  **【交接通知】** 向 B、C 发布本阶段结论和下一阶段可用的 SHA，未通过时注明失败字段、修复人和复测条件。

## M3　三库实证与交叉核验

**本阶段主卡**　A07 冻结三库实验并完成跨项目运行（B、C 评审），A08 核验函数追踪与 RQ2 结论（C 评审）。

**我需评审**　B06、C05。各 PR 可检出后即评审，先确认接口再等终验。

- [ ] **A·23　A07 / A08**　领取本阶段 Issue，更新 Milestone、依赖和评审人。每张卡开工时从最新 main 建分支，先请求接口评审。
  **【前置条件】** 正式阶段以 A06 的 M2 签收记录为准，写草稿和测试不受影响。
  **【Mock 并行】** 先准备接口变更、故障样例和章节草稿。
  **【交接通知】** 在 Issue 列出交付顺序与分支，通知 B、C 哪些输入可先用样例替代。

- [ ] **A·24　A07**　先公布预检清单和三库可比性检查输入。接收 B06 的路径与时间预检、C05 的映射草案，冻结研究窗口、解析规则、阈值、三库 SHA。
  **【前置条件】** M2 实测签收。只等 B、C 的预检版本，不等他们的三库终稿。
  **【Mock 并行】** 用三个虚拟摘要测试配置漂移。可提前搭好拒绝不一致运行的检查器。
  **【交接通知】** 发冻结配置和研究 ID 给 B、C。若公共规则变动，先重新运行 Requests。

- [ ] **A·25　A07**　按文末全配置命令依次运行 Flask、Click。完成每个仓库就发布只读结果，比较阶段校验时间、算法、路径和排除数。
  **【前置条件】** 冻结配置及 B 的真实仓库，C 的统计接口已在 M2 通过。
  **【Mock 并行】** 用模拟仓库表预检缺月、空值和不同规则，先准备制图输入。
  **【交接通知】** 给 B06 快照序号与 SHA，给 C05 两库协同表、RQ2 行及图源。首轮产出即交付，不等两人的终验。

- [ ] **A·26　A08**　按每库 5 个补齐 15 个代表函数与跨库共 30 组变更上下文，核对 CC、SLOC、CST、关联与错误类型。计算组级整组准确率和关联级精确率、召回率、F1、放弃率。
  **【前置条件】** A07 的各库结果陆续交付，复用 M2 已标注部分。
  **【Mock 并行】** 按变更类型预排样本池，另用构造例调试评价程序，不能调参后复用同一评价样本。
  **【交接通知】** 交 B 确认真实版本，C 独立复算。附样本组成、分母为零及无法判定说明，请 C 审 A08。

- [ ] **A·27　A08**　解释 RQ2 分层结果与存续偏差，复查删除前修改和异常季度，写 §7.1、7.3、7.6。
  **【前置条件】** 季度表、B 的快照核验和 C 的图源。
  **【Mock 并行】** 先用空白分层表设计结果结构，不预设相关方向。
  **【交接通知】** 把图号、有效季度数及限制发 C 对照 RQ4，提交个人标注与论文 PR。

- [ ] **A·28　A07**　复查 B06 总计六份全量快照与 C05 三十次提交的原始路径、后续三步、命中来源和删失规则。核对 RQ1–RQ4 表图与配置一致。
  **【前置条件】** B06、C05 真实复核记录和 A08 的核验表，逐项到达即可审。
  **【Mock 并行】** 按微型样例复算计数守恒，先查完已到仓库。
  **【交接通知】** 将意见返回 B、C，修复后提交 docs/checkpoints/M3.md、三库候选包及证据索引，请两人评审 A07。

- [ ] **A·29　A07 / A08**　逐卡用 git diff --cached 检查暂存范围，按文末建议提交、推送并开 PR。逐条回复评审，复测后核对 CI 和 main 合并记录，更新 `docs/evidence/A.md`。在阶段记录中写入实际版本、配置摘要、命令、产物和未决项。
  **【前置条件】** A07 三库包、A08 评价和双方复核。
  **【Mock 并行】** 可提前整理已合入的提交链接、待复核项和复现命令，阶段 PR 用 Refs，未完成时不关闭整张卡。
  **【交接通知】** 向 B、C 发布本阶段结论和下一阶段可用的 SHA，未通过时注明失败字段、修复人和复测条件。

## M4　论文、复现与交付

**本阶段主卡**　A09 论文统稿、发布验收与课程交付（B、C 评审）。

**我需评审**　B07、C06。各 PR 可检出后即评审，先确认接口再等终验。

- [ ] **A·30　A09**　领取本阶段 Issue，更新 Milestone、依赖和评审人。每张卡开工时从最新 main 建分支，先请求接口评审。
  **【前置条件】** 正式阶段以 M3 核心验收与冻结结果为准，写草稿和测试不受影响。
  **【Mock 并行】** 先准备接口变更、故障样例和章节草稿。
  **【交接通知】** 在 Issue 列出交付顺序与分支，通知 B、C 哪些输入可先用样例替代。

- [ ] **A·31　A09**　写摘要、第 1、3、4、8 章，收齐自己的 §2.2、§5.3–5.5、§6.2、§7.1/7.3/7.6。先发可编译的合并稿和 README 候选。
  **【前置条件】** M3 真实结果。首稿无需等待 B07、C06 的最终复核。
  **【Mock 并行】** 用临时章节占位检查顺序、图号与目录，正式稿删除全部占位。
  **【交接通知】** 把候选 SHA、安装命令、排版入口发 B 复跑、C 校图，先发初稿再等他们反馈。

- [ ] **A·32　A09**　干净环境执行微型验收、完整测试和分支覆盖。核对核心模块目标 80%，记录未覆盖分支、限制与处置。
  **【前置条件】** M3 代码、依赖锁和测试已入默认分支。
  **【Mock 并行】** 先核对 T01–T17、T19–T21 的测试定位与漏项，T18 仅选做。
  **【交接通知】** 将首个失败命令和环境发对应负责人，复测通过后给 B、C 最终测试摘要。

- [ ] **A·33　A09**　审 B07、C06 分章与复现记录，统一章标题、术语、交叉引用、参考文献、页码和摘要，逐项核对图表与原始统计。
  **【前置条件】** B 的独立复跑、C 的图表核验、两人章节 PR 与 A08 记录。
  **【Mock 并行】** 先编译自有章节及已到稿件，缺少材料单列。
  **【交接通知】** 让 B、C 在各自文件提交勘误。再发合并稿请两人复核，签收后冻结 core 发布候选。

- [ ] **A·34　X01**　仅当核心材料齐全且有余量时，开独立子卡，提供 Flask、REST API 和后台执行入口，复用已验收的分析服务。
  **【前置条件】** A09 核心候选已冻结，B、C 确认有时间。未启用则标记跳过。
  **【Mock 并行】** 先用假任务状态和静态 JSON，禁止让扩展成为课程发布前提。
  **【交接通知】** 发 API 契约给 B、C。真实联调通过 T18 才纳入扩展，邀请 B 复核 X01，否则保持 CLI 版本。

- [ ] **A·35　A09**　本人提交统稿与发布清单，推送 A09 候选 PR，确认 CI 与两人评审通过后合并。核对三人证据页、默认分支和访问权限，扫描产物中的个人路径、邮箱、密钥与仓库副本，固定最终 SHA 和实验包摘要。更新 docs/evidence/A.md，核对 A09 发布 PR、CI 和合并链接。此时 PR 用 Refs，递交完成前不关闭 A09。
  **【前置条件】** B07、C06 交稿，B、C 评审已回复。可选功能不影响核心签收。
  **【Mock 并行】** 先用检查清单逐项过已冻结的核心包。
  **【交接通知】** 把最终只读版本发两人核对姓名、仓库地址、图表和电子版与纸质版一致性。

- [ ] **A·36　A09**　按课程要求于元旦前将大作业发至助教邮箱并提交纸质版。保存实际发送时间和纸质递交记录。
  **【前置条件】** 核实助教地址、提交材料、打印地点与组员终审意见。
  **【Mock 并行】** 可先准备邮件草稿和打印预览，未实际提交不得勾选。
  **【交接通知】** 向 B、C 确认两种递交状态，登记最终证据后再关闭交付 Issue。

## 随手查 · 独立开工与联调

**本人用例**　T04、T05、T06、T07、T08、T09、T12、T17。T09 与 T12 收 C 的对照断言，T18 仅选做。

**微型输入。** B 在临时目录创建 src/pkg/calc.py 与 tests/test_calc.py。基线 B0 定义 total(price, count) 返回两者乘积。C1 只改源码空格与注释，C2 改名为 subtotal 并改测试调用，C3 加一个负数判断，C4 只补负数测试。B0 不计分母。B0、C1–C4 是提交标签，与成员和任务编号无关。

```text
seq,S,T,sync_num,sync_den,lag3_status,lag3_num,lag3_den,lag3_distance,lag3_mapping_source
1,1,0,0,1,hit,1,1,1,heuristic
2,1,1,1,1,not_applicable,0,0,,
3,1,0,0,1,censored,0,0,,
4,0,1,0,0,not_applicable,0,0,,
```

**验收答案。** 同一函数 F1 仅在 C3 发生结构修改，CC 由 1 变 2。同步率 1/3，结构修改口径 0/1，Lag-3 为 1/1，右删失 1 次。C1 首次命中 C2，C3 虽有 C4 也因不足三步而删失。实测使用完整 SHA。空分母返回空值和原因。

**最小接口。** 调用由 A 的 app 编排。B 负责 Git 与 SQL，C 负责统计及导出。数据按 run_id 隔离，seq 从基线 0 递增，时间用 UTC，区间左闭右开，缺失不用零代替。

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

| 交接方 | 可直接按此实现的调用 | 替身 |
| --- | --- | --- |
| B → A | iter_changes(spec)、read_blob(oid)，文件角色为 source/test/support/other/excluded。新增缺旧侧，删除缺新侧 | 变更列表与 oid 到 bytes 的字典 |
| A → B | parse_blob、extract_cst、track 产生定义、特征和整次 RevisionDelta。B 提供 open_run、apply_revision、get_blob、save_cst、read_checkpoint、active_at | 手写增量与内存 SQLite |
| B → A、C | changes(run_id)、source_paths_at(run_id, seq)、snapshot_inputs(run_id, seq)、events(run_id, start_seq, end_seq)。C 返回统计行，A 调 B 的 save_month、save_lag 和 register_artifacts | 四行主线数据、完整源码清单、文件和函数两张快照表 |
| A ↔ C | A 提供 rq2.rows 和 rq2.summary。C 的 export_tables 与 render_figures 返回相对路径、类型及行数或图号。A 写配置与清单 | QuarterRow 含季度、身份、期初 CC/SLOC、修改次数、纳入标志和原因。CorrelationRow 含季度、分层、样本数、系数及原因 |

**统一导出。** revisions.csv、function_events.csv、monthly_metrics.csv、quarterly_functions.csv、cochange.csv、comparison.csv、diagnostics.csv。下方是 cochange.csv 正式表头，前述四行是便于手算的字段投影。

```text
run_id,seq,sha,month,is_merge,S,T,source_churn,ast_complete,structural_change,test_def_changed,sync_num,sync_den,lag3_status,lag3_num,lag3_den,lag3_distance,lag3_match_sha,lag3_mapping_source,matched_module,source_path,test_path,sync_rate,lag3_rate,reason
```

只对命中行写首次距离、哈希、匹配路径和 explicit/heuristic 来源。按月以起点选行，分别用 sync_num、lag3_num 的列和除以对应分母列和。不能平均重复展示的总体比率。

**验收命令。** 在独立的 RepoLens 项目根目录、安装项目及测试依赖后执行。以下是开发约定，需等相应入口落地。核对实际发现的测试数，避免零用例误判通过。M1 使用第一条，完整测试在 CI 或验收环境执行。

```powershell
python -m unittest discover -s tests/acceptance -p test_micro_repo.py
python -m unittest discover -s tests
python -m coverage run --branch --source=src/repolens -m unittest discover -s tests
python -m coverage report -m
```

**实测顺序。** 研究期为 2023-01-01 至 2026-01-01 UTC，含起点不含终点。路径换成本机副本。M2 先用 Requests。你发布同一候选给 B 测量，确保不与 B 并发写同一库。

```powershell
python -m repolens register requests "repos/requests"
python -m repolens preflight --config configs/study.toml --repo requests
python -m repolens run --config configs/study.toml --repo requests
python -m repolens export --study python-evolution-2023-2025 --repo requests --out results/requests
```

只有 A06 签收后，才按 Flask → Click 扩展。复用已有运行前检查冻结引用与配置，公共规则变化时先重新验证 Requests。

```powershell
python -m repolens register flask "repos/flask"
python -m repolens register click "repos/click"
python -m repolens preflight --config configs/study.toml
python -m repolens run --config configs/study.toml
python -m repolens export --study python-evolution-2023-2025 --out results
```

## 随手查 · 每张卡的 GitHub 流程

每张卡首次开工与提交前执行下列操作。任务号是计划编号，GitHub 里使用实际 Issue 数字。代码、测试和分章由本人在本人分支提交。不要等整个阶段结束才交首个可用接口。

| 时点 | 操作与完成标准 |
| --- | --- |
| 领取 | 在 Issue 填 Assignee、Milestone、依赖及评审人。确认 Git 邮箱关联本人账号，从最新 main 建 feat、test、fix 或 docs 分支 |
| 先交接口 | 发布可消费的字段、样例和候选 SHA。草稿 PR 写 Refs #实际编号，保留未完成项，评论中点名下游 |
| 提交 | 运行相关用例，只暂存本次文件，检查差异。不要提交仓库副本、环境、数据库、密钥或个人绝对路径。下面是提交主题建议，可按真实工作调整 |
| 终验 | 用 Closes #实际编号 的最终 PR 合入 main。A09 涉及线下交付，发布 PR 用 Refs，实际递交后手动关单。附命令、实际输出、接口变化、限制。至少一名非作者复核，公共契约要双方消费端确认。默认保留原作者提交 |
| 合并后 | 检查默认分支，追加 `docs/evidence/A.md`，记录 Issue、PR、SHA、运行证据、章节与复核结论。未决问题留在 Issue 并给出下一步 |

| 任务 | 评审人 | 预期 Commit 里程碑 |
| --- | --- | --- |
| A01 | B、C | `chore(core): 初始化工程与持续集成` → `test(contracts): 固定变更及导出样例` |
| A02 | C | `feat(analysis): 提取定义与结构指纹` → `feat(tracking): 识别微型仓库改名和逻辑修改` |
| A03 | B、C | `feat(cli): 串联采集分析与存储` → `test(acceptance): 验证微型仓库全流程` |
| A04 | C | `feat(analysis): 完成函数度量及四类异味` → `feat(analysis): 补算文档和签名注解特征` |
| A05 | C | `feat(tracking): 输出跨文件身份事件及区间更新` → `feat(rq2): 生成季度样本与分层相关统计` |
| A06 | B、C | `feat(app): 集成可恢复分析与实验包` → `docs(checkpoint): 记录 Requests 完整窗口验收` |
| A07 | B、C | `feat(app): 校验跨库实验口径与配置复用` → `docs(experiment): 归档三库冻结清单与诊断` |
| A08 | C | `test(tracking): 补充复核发现的边界回归` → `docs(rq2): 记录人工标签、错误分析与相关性限制` |
| A09 | B、C | `docs(paper): 合并总体设计与实证结论` → `chore(release): 固定最终版本与交付清单` |
| X01（选做） | B | `feat(web): 复用冻结统计结果与任务状态` → `test(web): 检查页面和离线导出一致性` |

以下例子假定当前卡的真实编号为 11。先替换分支、编号及路径，分段使用。首次提交后在 GitHub 创建 PR，后续修复继续推到同一分支。

```powershell
git config --get user.name
git config --get user.email
git switch main
git pull --ff-only origin main
git switch -c feat/11-analysis

# 完成本次改动和测试后
git status --short
git add -p -- src/repolens/analysis tests/unit/analysis
# 新建文件需另用 git add -- 加实际文件路径
git diff --cached --stat
git commit -m "feat(analysis): 提取定义与结构指纹 (#11)"
git push -u origin feat/11-analysis

# PR 合并后
git fetch origin
git log origin/main --no-merges --oneline -- src/repolens/analysis docs/paper/parts
```

**复核时点。** 各 PR 到达就评审，不必等到路线中的最终签收项。接口变更先附最小失败输入和期望结果，说明涉及的表、字段与迁移。卡住时标记 blocked，并继续不依赖该结果的步骤。

**可复制的交接留言**

```text
@接收人  [卡号]  可先联调 / 已终验 / 待修复
版本与入口：PR、工具 SHA、接口或相对路径
已验证：测试命令、样本、预期与实际值
真实实验：run_id、目标 SHA、配置摘要、图表或明细位置
待确认：首个不一致的 seq / path / 字段、需要谁处理、下一步
请回复：可消费 / 需要修订，附复现记录
```

**论文交接。** 在 docs/paper/parts/ 分小节写 Markdown，遵循 A 的 STYLE.md，章标题交入口生成。图题置下、表题置上，使用唯一引用键和相对路径，实测结果注明样本数、单位、时间范围、图源与局限。构造样例不得代替真实结果。未运行项目保留待验标记，交稿前逐项消除或说明。
