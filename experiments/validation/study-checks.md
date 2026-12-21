# A07.1 三库可比性检查

在项目根目录运行 `python -m unittest discover -s tests/acceptance -p test_study.py -v`。测试以 configs/study.toml 为公共设置，构造三份模拟 manifest 和对应的生效配置，不访问上游仓库。

`freeze_study(spec, preflights)` 接收已加载的公共配置和包含 manifest、config 的记录序列。成功时返回独立副本。任何差异都会引发 ValueError。对已生成的副本调用 `validate_bundle(bundle)` 可一次列出差异，空列表表示可比性检查通过。

| 模拟输入 | 预期 |
| --- | --- |
| 三个仓库各自的路径、配置摘要与运行 ID | 通过，修改原始输入不影响副本 |
| Flask 结束时间提前一秒 | 拒绝，指出 flask 与 end_utc |
| Click 改复杂度阈值、匹配算法或 Lag 窗口并重算摘要 | 拒绝，指出 click 和相应配置段 |
| 缺库、重复仓库 | 拒绝 |
| 修改运行 ID、试跑限制、摘要、解析器版本 | 复查同时报告四项差异 |

本步骤没有接入真实预检、调用采集或发布结果。下一步 A07.2 需要 B06.3 与 C05.2 的交付。

2026-12-21 模拟专项 5/5，全量 270/270，失败、错误、跳过均为 0。

## A07.2 部分核验 · pending

在项目根执行 `python -m experiments.validation.m3_inputs`。本准备命令输出候选配置并返回 2，表示仍须人工对照独立交付。配置或版本不一致会报错。命令不会注册、采集或发布。

已核对 Requests 冻结配置、公共摘要、AST 与 LibCST 版本。两库使用 UTC [2023-01-01, 2026-01-01)，cc-v1、精确匹配、月末 LibCST、最低解析率 95%、完整 Lag-3 窗口，阈值为 50、5、4、10。C 的 e180d80、a596e5c 提供两库空覆盖表与测试。空表仍保留启发式规则。以下 SHA-256 仅标识候选配置。

- flask `cfa7869d9a695902d108fe2aa3aa3d4c726c04095acc72ef04a290647ac13b15`
- click `3ef81103a994d8d9310132bc37ef51207d59ec889034129e28acd4c52d89b90d`

恢复时逐库对照 [固定引用](../../docs/checkpoints/M3-refs.json) 和 B06.3 独立预检，记录第一父链前置基线、窗口末次提交、结束边界覆盖、累计最大提交时间、历史完整性、源码及测试目录迁移。候选目录为 flask/ 或 src/flask/、click/ 或 src/click/，测试目录为 tests/。再与 C05.2 的显式例外、共享辅助文件和歧义样例核对。差异未解决前保留 pending，禁止用候选摘要作为实测依据。

2026-12-21 按文件名在 tests 下运行 unittest discover，test_m3_inputs.py 5 项、test_study.py 6 项、test_mapping.py 17 项、test_comparison.py 8 项全部通过。

### A07.2 独立交付的接收检查

运行 `python -m experiments.validation.m3_inputs --evidence tmp/handoff.json`。这是 A 侧的中间格式，B 可沿用自己的交付文件。按实际证据转换，缺失字段留缺，不得用模拟值补全。

JSON 顶层以 flask、click 为键。每库记录包含 status（无冲突时 pass）、ref（登记的完整 SHA）、source_roots 与 test_roots 数组、start_utc 与 end_utc（UTC 秒）、baseline_sha、tip、history。可附 candidate_digest 校验按已确认根目录生成的配置。history 按第一父链由旧到新排列，至少包含前置基线至 ref，每项提供 sha、parent（第一父 SHA）、time（提交者 UTC 秒）。记录格式见 tests/acceptance/test_m3_handoff.py。

按累计最大时间复算左闭右开窗口。区间外首尾覆盖、链连续性、哈希、配置或根目录冲突时返回 1 并列出差异。缺少交付字段时返回 2 并列出缺项。两库一致时输出三库候选快照及摘要，仍返回 2。接收检查只验证所给记录的内部一致性，真实 Git 来源、迁移生效范围和 C 的例外及冲突证据仍须复核。

### A07.2 迁移区间与 C05.2 对照

2026-12-21 已核对 [C05.2 交付](https://github.com/nywj07/RepoLens/blob/23ac01b3aef733e9802a163d3c1d4a7cdba1009c/docs/checkpoints/C05.2-mapping.md)。配置和统计代码与 A 分支一致。登记引用相符。C 报告 Flask 204 次、Click 214 次窗口变更，窗口内分别使用 src/flask/、src/click/，测试根为 tests/。两库均无显式覆盖，conftest.py 跳过，未发现歧义。无唯一模块对应的测试保持 other。此前注释中的 12 月 31 日抽样树不是窗口 tip。完整对照值见 [A 侧登记](../../docs/checkpoints/A07-mapping-reference.json)。

在 A 侧把独立交付整理到 tmp/handoff.json。每库 root_intervals 数组以基线为 0，按升序列出包含首尾的 first、last 序号，附 first_sha、last_sha、root 和 test_root。区间连续覆盖到 tip，不允许重叠。可附 change_count 和 chain_digest。保留原始来源，不能从 C 的表反填 B 的缺项。

~~~powershell
python -m experiments.validation.m3_inputs --evidence tmp/handoff.json --snapshot tmp/candidate.json
python -m unittest discover -s tests/acceptance -p "test_m3*.py" -v
~~~

命令向标准输出写 JSON，issues 为冲突，missing 为缺项。核对 C 的 ref、基线、变更数、tip、首个越过结束边界的提交及各区间生效根。区间缺失时仅预览，冲突时不生成快照。材料齐全时首次创建候选文件，后续重新计算并核对原文件，差异时保留原件。退出 2 仍须核对独立证据来源才能正式签收。模拟测试只使用合成链内部记录，无真实扩库结果。

本轮专项 16/16，全量 286/286，零失败、错误、跳过。B06.3 待输入。

### A07.2 正式签收

2026-12-21 通过。B 的 [独立预检](https://github.com/nywj07/RepoLens/blob/17cb463c80179f8d3d76701f695a059c9409519f/docs/checkpoints/B06.3-preflight.md)与 C05.2 一致。完整克隆 pallets/flask、pallets/click 到 repos 下，获取 B 提交后运行 `python -m experiments.validation.replay_m3`。两次重建 [三库冻结记录](../../docs/checkpoints/A07-freeze.json) 摘要相同，专项 16/16。Flask 第一父链 2283 个提交，窗口 204 次变更，校正一次。Click 1394 个提交，窗口 214 次变更，无时间校正。每库四棵树的源码、测试与总数均相符。B 的区间结论与 C 一致，迁移均在窗口之前。已核对 B、C 来源及 M2 pass。逐库配置使用 configs/study-flask.toml 与 configs/study-click.toml，保留已发布 Requests 的配置和运行标识。

### A07.5 真实包验收

A07.2–A07.4 已合入 main 2fecc59。使用 [Release](https://github.com/nywj07/RepoLens/releases/tag/a07-v2-52c2fab3-5f045446) 中的两个 SQLite 文件，置于 tmp/A07-release。依次运行下列命令。两份独立副本的七张表均与交付文件逐字节相同，原始摘要不变。三库公共设置一致，首月图源已追溯至 Git 源码。专项 6/6、真实微仓 11/11、全量 287/287，失败、错误及跳过均为 0。B06.4 后续四份全扫和 C05 的二十次新增核验未计入。

~~~powershell
python -m unittest discover -s tests/acceptance -p test_study.py -v
python -m unittest discover -s tests/acceptance -p test_micro_repo.py -v
python -m experiments.validation.reexport_m3 tmp/A07-release
python -m unittest discover -s tests -v
~~~

### A08.2 抽样冻结

固定 Python 3.12，运行 `python -m experiments.validation.draw`，与 selection.json 逐项比较。种子 20261221，两次结果一致。Requests 复用 M2 五个函数与两组上下文。Flask 和 Click 各取 2025-12 月末五个函数，分层为长、短、中等、装饰、含内层定义。两库该月无 async 候选。每库十个不同子版本，共三十组，按 Git 定义变化分层，不使用追踪输出。第一次试抽时移动和歧义候选共用提交，去重导致歧义层空缺，正式抽样优先稀缺层。修改 18、未匹配 4、改名 2、移动 2、复制 2、歧义 2。各层为抽样线索，不代表判定结果。每组仅评估选中的旧定义及其可能去向。按层选取的样本不估计全库准确率。

### A08.3 函数核验

先运行 `python -m experiments.validation.metrics_check`。源码、参数、有效行、决策点、嵌套、首文档与签名标注从 Git 独立提取，labels.csv 按 LF 的摘要为 334a64c25abdc1ca8d7c92a88a28dc1807498d96494f6abaff2d76090df9492d。原始片段仅在个人证据目录保存。将 Requests 发布库放到 worklog/A/evidence/A06.4/requests-v2.sqlite，另两库放到 tmp/A07-release 后运行 `python -m experiments.validation.compare_metrics`。

15 条中的 14 条完全一致，四项异味判断 15/15 一致。Flask.__init_subclass__ 在 2579ce9 的 app.py 第 253 行为隐式类方法。Python 3.12 的类字典验证其绑定为 classmethod。冻结实现只在显式 classmethod 时排除 cls，因而参数多计 1，完整标注少计 1。逐月从 Git 重查两库之外的 Requests 以及 Flask、Click，受影响的只有 Flask，MethodView 占 36 个函数月、Flask 类占 2 个。见 metric-audit.json。完整注解率分子相应低估，各月分母保持不变。保留原批次，修正口径需单独版本及三库复测。本次独立核验不用于调整被测算法。

### A08.4 关联核验

先运行 `python -m experiments.validation.reference_links`。完整文件和补丁路径留在 worklog/A/evidence/A08.4，去源码记录为 reference-links.json。检查第一父 SHA、完整文件定义、位置、签名、去文档语句结构和同名调用点。优先保留原位置，否则采用唯一同体同签名的新位置或具有调用线索的唯一同名迁移。其余候选不连边，证据冲突不评分。自动规则与被测匹配有共通特征，调用点按末段检索，不代表人工真值。

冻结后运行 `python -m experiments.validation.link_audit`，从父子版本有效区间比较预测边，含未变化的存续实例。30 组中 27 组全对，无法判定 0，TP 27、FP 0、FN 3，精确率 1、召回率 0.9、F1 0.9474。按独立候选池中有候选且程序明确 ambiguous 并未连边统计放弃率 2/32，无候选 2。34 个旧定义均无一对多延续，两处复制的原定义均存续。

漏配保留在 link-audit.json。Flask 1d8b53f 拆分 Blueprint，register 迁至 sansio。Click edcd2dc 调整基类，BaseCommand.main 转为 Command.main。c9f7d9d 将 HelpOption.show_help 移入装饰器。三者分别被判删除、歧义、删除。提交主题与源定义变化吻合，未调整算法。

### A08.5 季度复算

运行 `python -m experiments.validation.quarter_audit` 从三份只读库复算。每季按 UTC 窗口重建期初身份，校验期初解析率、模块、有效行、复杂度、排除原因及修改序号去重计数。按平均秩求 Pearson 相关并对照发布值，绝对误差容限 1e-12。180 组均吻合，72 组不足 30 条，33 组有常量列。全部 36 个项目季度中可估计 30 个，其中 28 正、1 负、1 零。各项目全组有效季度数和系数中位数如下。

| 项目 | 有效季度 | 中位数 | 纳入函数季度 | 零修改 | 删除前修改 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Requests | 8 | 0.0961 | 2853 | 2830 | 0 |
| Flask | 12 | 0.1107 | 4198 | 3838 | 0 |
| Click | 10 | 0.1599 | 5726 | 5241 | 3 |

按季度分别估计。同一身份跨季重复，零修改占比高，删除与歧义排除会影响存续样本。结果仅描述关联，不推断因果或显著性。排除详情及各层方向见 quarter-audit.json。
