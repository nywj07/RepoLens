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
