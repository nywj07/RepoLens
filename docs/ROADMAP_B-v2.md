# RepoLens · 组员 B 个人行动路线清单 · v2

先提供可重放的临时 Git 历史和只读样例，再完成真实仓库采集、数据库与性能验证。你是唯一的 SQL 写入接口维护人。

| 我的工作 | 内容 |
| --- | --- |
| 主维护范围 | mining/、storage/、迁移与只读适配器，另维护 tests/fixtures/git/、tests/integration/storage/、experiments/perf/ |
| 交付结果 | 双侧路径和 blob、数据库与恢复记录、三库性能表、6 份快照对照和采集存储分章 |
| 合作接口 | 向 A 提供采集、写入与恢复，向 C 提供只读协议。以 A 发出的契约为准，不依赖 C 的统计实现 |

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

**本阶段主卡**　B01 构造微型 Git 仓库并读取主线（A 评审），B02 建立 SQLite 迁移和最小写入事务（A 评审）。

**我需评审**　A01、A03。各 PR 可检出后即评审，先确认接口再等终验。

- [x] **B·01　B01 / B02**　收到 A 的写权限后核对 Git 作者、领取本人卡片，逐卡从最新 main 建独立分支。把真实 Issue 编号记入个人证据页。  
  **【完成】** 分支 `feat/b-m2`，已对齐组长。  
  **【交接通知】** 在 Issue 列出交付顺序与分支，通知 A、C 哪些输入可先用样例替代。

- [x] **B·02　B01**　确认项目仓库写权限，准备 tests/fixtures/git/ 的临时仓库生成器。固定作者、UTC 时间、文件初值与变更顺序。  
  **【完成】** `tests/fixtures/git/build.py` + `tests/unit/mining/test_history.py`。  
  **【交接通知】** 把夹具入口、目标路径和预期标签给 A、C，供 A03 写验收、C01 做内存对照。

- [x] **B·03　B01**　生成 B0–C4，输出标签到完整 SHA 的映射。比较旧侧、新侧文件路径和 blob，断言新增无旧侧、删除无新侧。  
  **【完成】** 五版 SHA 映射已实现并测试。  
  **【交接通知】** 交 A 微型仓库生成函数和四份差异，交 C S/T 预期。出现路径不一致先修夹具。

- [x] **B·04　B01**　实现 iter_changes(spec) 和 read_blob(oid)，B0 初始化为序号 0，后续顺序连续。复核 A01 的协议和写作模板。  
  **【完成】** `mining/history.py` 的 iter_changes/read_blob。  
  **【交接通知】** 回复 A01 的可消费性，向 A 提交 B01 PR 和读取前后工作区一致的证据。

- [x] **B·05　B02**　设计最小迁移、外键和唯一键，初始化运行、提交、文件变更、定义与事件、区间和协同表。  
  **【完成】** `storage/migrations/001_initial.sql`（14 表）。  
  **【交接通知】** 发字段到表的映射及最小查询示例给 A、C。SQL 只留在 storage/。

- [x] **B·06　B02**　实现 open_run、apply_revision 与检查点。将路径、对象、解析键及局部键换为持久引用，验证同序同哈希幂等、不同哈希拒写。  
  **【完成】** `storage/writer.py`，幂等/拒写已测试。  
  **【交接通知】** 交 A 一个最小读写适配器和回滚测试，交 C 四行只读数据，邀请 A 审 B02。

- [x] **B·07　B02**　在 A03 的候选提交上运行微型验收，逐次对照四条主线、F1 区间和 Lag-3 回填值，独立评审 A03。  
  **【完成】** test_micro_repo.py 全流程通过；Lag-3 三项回填修正见 test_save_lag.py。  
  **【交接通知】** 把首个差异或通过日志发 A 写入 M1，向 C 确认辅助角色和 S/T 数据一致。

- [x] **B·08　B01 / B02**　逐卡用 git diff --cached 检查暂存范围，按文末建议提交、推送并开 PR。逐条回复评审，复测后核对 CI 和 main 合并记录，更新 `docs/evidence/B.md`。向 A 提交证据链接与限制，确认本人提交已入默认分支。  
  **【完成】** M1 代码随 PR fa07061 合入 main；证据备份至 `baceup_B`（worklog/B）。  
  **【交接通知】** 把阶段结论交 A，抄送 C 相关接口或数据调整。若仍有差异，保留 Issue 并附最小复现。

## M2　Requests 单库验证

**本阶段主卡**　B03 完善真实历史采集与异常路径（A 评审），B04 实现缓存、区间还原与恢复（A 评审），B05 测量 Requests 运行成本并核对快照（A 评审）。

**我需评审**　A06。各 PR 可检出后即评审，先确认接口再等终验。

- [x] **B·09　B03 / B04 / B05**　领取本阶段 Issue，更新 Milestone、依赖和评审人。每张卡开工时从最新 main 建分支，先请求接口评审。  
  **【完成】** 分支 `feat/b-m2`（已推送 origin）；真实实测待 A06 基准包。  
  **【交接通知】** 在 Issue 列出交付顺序与分支，通知 A、C 哪些输入可先用样例替代。

- [x] **B·10　B03**　校验仓库和引用，冻结完整哈希与第一父链。按亲缘顺序读原始提交者 UTC 时间，取累计最大值分桶，选择起点前最后一个版本为基线。  
  **【完成】** `mining/history.py`（第一父链、分桶、基线）。  
  **【交接通知】** 发 A 基线、主线序号和修正时间样例，发 C 合并与跨月标志。

- [x] **B·11　B03**　实现 ls-tree、diff-tree、numstat 的 NUL 分隔解析和 cat-file 批读。处理根提交、重命名、双侧分类、权限变化、辅助文件与缺失行数。  
  **【完成】** 测试见 `tests/unit/mining/test_preflight_requests.py`。  
  **【交接通知】** 完成 T03、T14，将角色变化和历史路径样例给 C02。给 A 旧新 oid 与原始字节。

- [x] **B·12　B03**　检查浅历史、缺失父对象、未提交编辑和大文件错误，预检 Requests 起中末与目录迁移。禁止切分支或执行目标代码。  
  **【完成】** `experiments/perf/preflight_requests.py`（浅克隆判定、源码/测试目录判断，见 commit 2a085f4）。  
  **【交接通知】** 给 A 预检摘要与 B03 PR，向 C 发 Requests 实际源码根、测试根与不确定路径。

- [x] **B·13　B04**　补齐 v3 §7.2 的表、迁移、外键与索引。实现 get_blob、save_cst、缓存状态与诊断，区分解析失败、未运行和对齐失败。  
  **【完成】** `storage/reader.py`、`storage/study.py`。  
  **【交接通知】** 交 A04 缓存调用示例，交 C03 文件和函数分离的快照行。

- [x] **B·14　B04**　实现 active_at 和只读接口 changes、source_paths_at、snapshot_inputs、events。按左闭右开区间还原全部有效函数与未变文件。  
  **【完成】** 只读 Reader 与统计读取（commit 3590b5b）；`tests/integration/storage/test_persistence.py`、test_study.py。  
  **【交接通知】** T01 通过后先发适配器 SHA 给 A05、C02–C04，不等完整恢复流程。标明删除时如何查询第一父版本。

- [x] **B·15　B04**　完成 save_month、save_lag、register_artifacts、检查点读取与恢复。全历史完成后才允许窗口回填，重跑核对业务表无重复。  
  **【完成】** finalize 与 register_artifacts 原子批次（组长 abde48d，本地产物测试覆盖）；Lag-3 回填见 test_save_lag.py；持久化写入（commit 4852ec3）。  
  **【交接通知】** T11 通过，给 A 提交 B04 PR 和恢复对照表，给 C 确认回填后状态数与导出一致。

- [x] **B·16　B05**　先写 experiments/perf/ 的计时与全量扫描对照工具，记录机器、重复次数、总耗时、阶段耗时、峰值内存、唯一 blob、CST 次数、命中率与库体积。  
  **【完成】** `experiments/perf/timing.py`、`full_scan.py`、`bench.py` 入口；commit f2ca5de。  
  **【交接通知】** 将命令及测量字段交 A，明确需要 A06 可运行 SHA，不需要 A06 验收通过。

- [x] **B·17　B05**　用 A06 的真实候选，在同一结束点依次跑 Requests 的 100 次、500 次和完整区间，冷、热使用独立运行标识，比较业务输出。  
  **【完成，2026-12-20】** `experiments/perf/bench.py` —— 100/500/完整 × 冷/热 × 3 次共 18 轮，`--experiment-id` 隔离 run_id；三档六组业务表行数与 A 的 requests-v2.sqlite 逐行一致（除 run_id）。结果见 runs.csv。  
  **【交接通知】** 提前将每轮时间与异常发 A，给 C 对应 run_id 和输出目录。资源超预算时与 A 定位瓶颈后复测。

- [x] **B·18　B05**　选 Requests 早、晚各一个月末版本，直接枚举完整 Git 树并独立扫描，对比区间还原的文件、函数、度量和 CST 特征。  
  **【完成，2026-12-20】** 选 2023-01（requests/ 根）与 2025-12（src/requests/ 根），`experiments/perf/verify.py` + full_scan `--roots` 独立全扫；source_files/parsed/sloc/functions/cc_median/cc_p90 与 snapshots 逐项一致，three 差异清单全空 → pass。  
  **【交接通知】** 把 2 份差异报告、冷/热原始数据和命令作为 B05 PR 交 A。与 C 核对月表，协助定位其 10 次抽查的路径。

- [ ] **B·19　B05**　起草 §2.1、§5.1–5.2、§6.1、§6.4 和附录 A。画第一父链与事务图，列出缓存、故障恢复和性能测量方法。  
  **【待做】** M4/B07 论文分章，M2 可先草稿。  
  **【交接通知】** 将分章 PR 发 A，核对与 §4 架构命名一致，给 C 提供实验环境说明。

- [ ] **B·20　B05**　评审 A06 实际运行、配置摘要和基线，复核 A 的 Requests 函数样本版本。  
  **【进行中 · 待 A06 签收】** 基准已核验（requests-v2.sqlite sha 匹配、check.py differences []）。B05.3/B05.4/B05.5 实测与覆盖证据已齐（见 GUIDE_B M2 核账），待 A 汇总 M2 摘要后留评审结论并请签收。  
  **【交接通知】** 在 A06 留评审结论，确认 A 把性能（runs.csv）和快照证据写进 M2，附覆盖 84% 证据。未签收前不启动另外两库正式分析。

- [x] **B·21　B03 / B04 / B05**　逐卡用 git diff --cached 检查暂存范围，按文末建议提交、推送并开 PR。逐条回复评审，复测后核对 CI 和 main 合并记录，更新 `docs/evidence/B.md`。向 A 提交证据链接与限制，确认本人提交已入默认分支。  
  **【基本完成；B05.5 coverage 达标项已核，M2 PR 待合入 main】** B05 脚本已提交 `feat/b-m2`（bench/verify/runs.csv，commit 8f7824b）。B05.5 微仓/真实回归：acceptance 23 + micro 11 + 全量 255 通过；coverage --branch 分支 **84%**（≥80% 达标，证据 `worklog/B/evidence/B05/coverage-report.txt`）。剩余：待 A06 汇总后形成 M2 PR 合入 main；docs/evidence/B.md 尚未建立，随 B06/M4 补齐。

## M3　三库实证与交叉核验

**本阶段主卡**　B06 完成另外两库采集核验和复现（A 评审）。

**我需评审**　A07。各 PR 可检出后即评审，先确认接口再等终验。

- [x] **B·22　B06**　领取本阶段 Issue，更新 Milestone、依赖和评审人。每张卡开工时从最新 main 建分支，先请求接口评审。  
  **【完成，2026-12-22】** M2 已由 A 签收（A06.6/A06.7 入 main）。分支 `feat/b-m2` 已融合 A07/A08 三库结果。  
  **【交接通知】** 交付顺序与分支见 B06 证据页。

- [x] **B·23　B06**　先对 Flask、Click 做只读预检，标记历史断点、起中末源码根、目录移动、测试辅助路径及同名候选。  
  **【完成，2026-12-22】** 独立预检 → `docs/checkpoints/B06.3-preflight.md`。迁移均在窗口前（flask `ca278a8` 2019、click `079f91a` 2020），窗口内源码根恒为 `src/flask/`、`src/click/`。  
  **【交接通知】** 路径清单/SHA/时间范围已交 A07（见 B06.3-preflight.md 与 A07-freeze.json）。

- [x] **B·24　B06**　在 A07 的配置 PR 核对引用、窗口和时间边界，确认 Requests 能否复用，分别记录 Flask 和 Click 实际运行成本。  
  **【完成，2026-12-22】** 用 `configs/study-flask.toml`/`study-click.toml` 独立重跑，run_id 与 A07（`52c2fab3…`、`5f045446…`）一致，36 个月末快照与发布 `monthly_metrics.csv` 0 差异。Flask `run`≈5m42s、Click `run`≈6m37s（本机）。

- [x] **B·25　B06**　Flask、Click 各抽早晚两个版本做独立扫描，合并 Requests 共 6 份。复核断点重跑、数据行一致性和诊断表。  
  **【完成，2026-12-22】** 六份快照独立全扫对照全 pass，总表见 `docs/checkpoints/B06-snapshots.md`；Requests 2 + Flask 2 + Click 2。单库 306 测试通过。  
  **【交接通知】** 六份带 SHA 结论与三库性能/库体积表见 B06-snapshots.md + B07-data.md。

- [x] **B·26　B06**　核对 A08 提供的函数样本定位与 C05 提供的 30 次提交原始路径，覆盖删除与目录迁移。  
  **【完成，2026-12-22】** A08 的 30 组 reference 上下文（每库 10）逐条核对 SHA/父提交/路径均在冻结树中；唯一"缺失"为 Requests `requests/ → src/requests/` 迁移提交 `d63e94f`，旧路径在父侧、新路径在子侧，属归一化，非真实缺口。A08 关联 TP=27/FP=0/FN=3/F1 0.9474 复核一致。  
  **【交接通知】** 无争议路径退回；B06 终验 PR 材料就绪。

- [x] **B·27　B07**　补齐论文快照差异表、实际机器配置、各轮时长、缓存成本与恢复限制，整理可重复操作步骤。  
  **【完成，2026-12-22】** → `docs/checkpoints/B07-data.md`（三库快照差异表、机器/版本、时长、冷热缓存口径、恢复与一致性、附录 A 复现步骤），已随 `b1bc3a6` 合入 main。正文分章待 A 的 paper/STYLE。

- [x] **B·28　B06**　逐卡用 git diff --cached 检查暂存范围，按文末建议提交、推送并开 PR。逐条回复评审，复测后核对 CI 和 main 合并记录，更新 `docs/evidence/B.md`。向 A 提交证据链接与限制，确认本人提交已入默认分支。  
  **【完成，2026-12-22】** 六份快照对照与性能汇总均得出并已合入 main：`b3910a1`（B06-snapshots）、`30a400c`/`b1bc3a6`（B07-data）。B06 三库证据已交 A08 汇总并随 A08.7 入 main（`eb01500`）。`docs/evidence/B.md` 仍待 B07/M4 阶段随论文一并补齐。  
  **【交接通知】** 把阶段结论交 A，抄送 C 相关接口或数据调整。若仍有差异，保留 Issue 并附最小复现。

## M4　论文、复现与交付

**本阶段主卡**　B07 提交采集、存储、性能章节并复跑（A 评审）。

**我需评审**　A09。各 PR 可检出后即评审，先确认接口再等终验。

- [ ] **B·29　B07**　领取本阶段 Issue，更新 Milestone、依赖和评审人。每张卡开工时从最新 main 建分支，先请求接口评审。  
  **【前置条件】** 正式阶段以 M3 核心验收与冻结结果为准，写草稿和测试不受影响。  
  **【Mock 并行】** 先在临时目录准备 Git/SQLite 夹具与实验记录表。  
  **【交接通知】** 在 Issue 列出交付顺序与分支，通知 A、C 哪些输入可先用样例替代。

- [ ] **B·30　B07**　在组长 LaTeX 模板的 `B/` 目录自行编译并写完 §2.1、§5.1–5.2、§6.1、§6.4、附录 A，检查表格、分页、引用键和命令路径。  
  **【前置条件】** A 的写作模板/STYLE 与 B06 三库证据已就绪（模板 `RepoLens-LaTeX-v1(1).zip`、证据 `docs/checkpoints/B07-data.md` 均已入 main）。  
  **【Mock 并行】** 只编译本人的 `B/` 分章与图，先用通用本地路径替换私人目录。  
  **【交接通知】** 发章节 PR 和编译预览给 A09，告知 C 性能与数据缺失的最终口径。

- [x] **B·31　B07**　在独立目录按 README 安装固定依赖，运行微型验收与已提供的实验包校验。对比 manifest、SHA、配置摘要和导出清单，记录不可复现项。  
  **【完成（合并树复跑），2026-12-22】** 微仓 acceptance 11/11、全套 `python -m unittest discover -s tests` **306 passed**（失败/错误/跳过 0）。三库完整窗口经 B06 独立重跑与 A07 发布 0 差异（run_id 一致），并随 A08.7（`eb01500`）与 B07-data（`b1bc3a6`）入 main。  
  **【Mock 并行】** 待 A09 发布最终候选 SHA/README 后按指定候选复跑。

- [ ] **B·32　X01**　仅在核心交付就绪并获 A 启用通知后，验证后台任务原子领取、取消、恢复和进程重启，独立评审 X01。  
  **【前置条件】** A 发布调度接口和测试入口。未启用标记跳过。  
  **【Mock 并行】** 用两个竞争消费者与假任务验证同一任务只能被领取一次。  
  **【交接通知】** 向 A、C 提供 T18 的状态流与重复执行检查，失败时维持 CLI 发布。

- [ ] **B·33　B07**　复核 A09 合并稿的环境、表关系、数据量和版本引用，确认本人真实提交已在默认分支、证据链接可打开。  
  **【前置条件】** A 发合并预览与发布候选。  
  **【Mock 并行】** 提前在本机核对个人 PR、签名邮箱和试验记录，未到稿的项保持待办。  
  **【交接通知】** 在 A09 回复复跑与论文审阅结论，交 A 个人证据索引，核对最终姓名、仓库地址和印刷版。实际递交由 A 单独确认。

- [ ] **B·34　B07**　逐卡用 git diff --cached 检查暂存范围，按文末建议提交、推送并开 PR。逐条回复评审，复测后核对 CI 和 main 合并记录，更新 `docs/evidence/B.md`。向 A 提交证据链接与限制，确认本人提交已入默认分支。  
  **【前置条件】** 本人分章、复跑日志与勘误均已交付。  
  **【Mock 并行】** 可提前整理已合入的提交链接、待复核项和复现命令，阶段 PR 用 Refs，未完成时不关闭整张卡。  
  **【交接通知】** 把阶段结论交 A，抄送 C 相关接口或数据调整。若仍有差异，保留 Issue 并附最小复现。

## 随手查 · 独立开工与联调

**本人用例**　T01、T02、T03、T10、T11、T13、T14。T18 若启用，检查原子领取、取消与恢复。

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

**实测顺序。** 研究期为 2023-01-01 至 2026-01-01 UTC，含起点不含终点。路径换成本机副本。M2 先用 Requests。实测按固定结束点逐轮记录 100、500 次及完整区间，样本不足记实际数量。与 A 约定隔离的输出和数据库。

```powershell
python -m repolens register requests "D:\repos\requests"
python -m repolens preflight --config configs/study.toml --repo requests
python -m repolens run --config configs/study.toml --repo requests
python -m repolens export --study python-evolution-2023-2025 --repo requests --out results/requests
```

只有 A06 签收后，才按 Flask → Click 扩展。复用已有运行前检查冻结引用与配置，公共规则变化时先重新验证 Requests。

```powershell
python -m repolens register flask "D:\repos\flask"
python -m repolens register click "D:\repos\click"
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
| 合并后 | 检查默认分支，追加 `docs/evidence/B.md`，记录 Issue、PR、SHA、运行证据、章节与复核结论。未决问题留在 Issue 并给出下一步 |

| 任务 | 评审人 | 预期 Commit 里程碑 |
| --- | --- | --- |
| B01 | A | `test(mining): 构造可重放的微型仓库` → `feat(mining): 输出基线及有序变更` |
| B02 | A | `feat(storage): 初始化表与唯一约束` → `test(storage): 校验原子提交及重复写入` |
| B03 | A | `feat(mining): 批读主线对象和重命名路径` → `test(mining): 覆盖合并时间异常和不完整历史` |
| B04 | A | `feat(storage): 实现区间快照和统计读取器` → `test(storage): 对照中断恢复与干净重跑` |
| B05 | A | `perf(mining): 记录分阶段资源开销` → `test(storage): 比对 Requests 两份快照与全量扫描` |
| B06 | A | `test(mining): 核实三库目录与主线边界` → `docs(perf): 汇总三库快照对照和运行成本` |
| B07 | A | `docs(paper): 完成采集存储与性能章节` → `docs(repro): 补齐复现步骤与环境限制` |

以下例子假定当前卡的真实编号为 12。先替换分支、编号及路径，分段使用。首次提交后在 GitHub 创建 PR，后续修复继续推到同一分支。

```powershell
git config --get user.name
git config --get user.email
git switch main
git pull --ff-only origin main
git switch -c feat/12-mining

# 完成本次改动和测试后
git status --short
git add -p -- src/repolens/mining tests/unit/mining
# 新建文件需另用 git add -- 加实际文件路径
git diff --cached --stat
git commit -m "feat(mining): 输出基线及有序变更 (#12)"
git push -u origin feat/12-mining

# PR 合并后
git fetch origin
git log origin/main --no-merges --oneline -- src/repolens/mining docs/paper/parts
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
