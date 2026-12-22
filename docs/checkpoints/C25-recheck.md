# C·25 · A08 三十组函数上下文评价独立复算

2026-12-22　C 侧对 A08.4 关联核验的独立复算，供 A08 签收汇总。

## 输入与范围

- 独立标签：`experiments/validation/reference-links.json`（30 组，LF 规范化 SHA-256
  `f9841c9a28575afe5b187519e7c810050cca543050e4e5659decdb9cb8cd74e6`，与冻结值一致）
- 预测明细：`experiments/validation/link-audit.json` 的 `details`（34 个决策的 anchor、targets、
  methods、candidate_count）与 `summary`/`abstain` 等报告值
- 抽样清单：`experiments/validation/selection.json`（30 组）
- 复算脚本：`experiments/cochange/a08_recheck.py`，独立实现计分与放弃率逻辑，**不导入**
  `experiments/validation/score.py`、`link_audit.py`；输出 `experiments/cochange/a08-recheck.json`

说明：本复核重算指标与误差清单，不重新查询 SQLite 或改变任何标签/预测。预测边由冻结的
逐决策 `targets` 还原，anchor 与 `reference-links.json` 逐项核对（路径、行号、
`candidate_count` 一致）。

## 复算结果（与 A08 报告逐项一致）

| 指标 | 独立复算 | A08 报告 | 一致 |
| --- | --- | --- | --- |
| 组数 / 可判定 / 不可判定 | 30 / 30 / 0 | 30 / 30 / 0 | 是 |
| 组级完全一致 | 27，0.9 | 27，0.9 | 是 |
| TP / FP / FN | 27 / 0 / 3 | 27 / 0 / 3 | 是 |
| 精确率 | 1.0 | 1.0 | 是 |
| 召回率 | 0.9 | 0.9 | 是 |
| F1 | 0.9473684210526315 | 0.9473684210526315 | 是 |
| 放弃数 / 可放弃 | 2 / 32（0.0625） | 2 / 32（0.0625） | 是 |
| 无候选决策 | 2 | 2 | 是 |

误差清单也一致（3 组 FN，无 FP）：

1. `flask:1d8b53f…:src/flask/blueprints.py:273` → 漏 `src/flask/sansio/blueprints.py:273`
2. `click:edcd2dc…:src/click/core.py:1000` → 漏 `src/click/core.py:1232`
3. `click:c9f7d9d…:src/click/decorators.py:550` → 漏 `src/click/decorators.py:536`

`a08-recheck.json` 中 `checks` 七项（summary、abstain、eligible、no_candidates、
abstention_rate、errors、group_count）全部为 true，`all_match=true`。

## 结论与限制

- 独立复算复现了 A08.4 的组级完全一致率 0.9、关联级精确率 1.0、召回率 0.9、F1 0.9474
  和放弃率 0.0625，未发现报告与冻结数据不一致。
- 预测边来自 A 冻结的 `link-audit.json`（未在本机持有三份 SQLite 原库，不重跑数据库查询）；
  如需从 SQLite 重新推导预测，可按 `docs/checkpoints/A07/README.md` 的 Release 副本流程另跑。
- 本复核不调整被测算法，也不把该批标注当作全库准确率估计。
