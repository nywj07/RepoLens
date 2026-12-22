# B06 · Flask / Click 快照全扫对照与六份快照汇总

2026-12-22　B（mining/storage）—— B06.4 / B06.5 / B06.6 交付。
前置：A07 已出 Flask/Click 实验包（`docs/checkpoints/A07/*`，run_id 与 manifest/index 一致），
A08.1–A08.5 已合入 main。B 在本机按相同代码规则（`python -m repolens run`，独立工作目录）
重跑 Flask、Click 生成只读 `analysis.sqlite`；两库 36 个月末快照全部与 A07 已发布 `monthly_metrics.csv`
逐项一致（diff=0），证明 B 的本地库与 A07 基准同源、可复现。

## B06.4 四份新快照独立全扫对照（除 Requests 两份外的 Flask/Click 各早晚一份）

对每个真实月末，用 `experiments/perf/verify.py` 直接展开完整 Git 树重新 AST 解析（不读区间、
不用旧缓存），与 `analysis.sqlite` 中 `snapshots` 及 `snapshot_inputs` 逐项比较。
根目录经 B06.3 预检为 `src/flask/`、`src/click/`。

| 仓库 | 月末 | seq | 冻结 SHA | 源文件 | 已解析 | SLOC | 函数 | CC 中位/P90 | only_tree/only_db/same_key_diff | 状态 |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| Flask | 2023-01 | 7 | `ef85270d9ada6d9b25beabb4602047fc91eef2f9` | 22 | 22 | 4400 | 391 | 1.0 / 5.0 | 0 / 0 / 0 | **pass** |
| Flask | 2025-12 | 204 | `2579ce9f18e67ec3213c6eceb5240310ccd46af8` | 24 | 24 | 4219 | 387 | 2.0 / 5.0 | 0 / 0 / 0 | **pass** |
| Click | 2023-01 | 7 | `7586834cab38c5592d9d6de3ee0ebe75d4353bfb` | 16 | 16 | 5667 | 511 | 2.0 / 7.0 | 0 / 0 / 0 | **pass** |
| Click | 2025-12 | 214 | `1f0e6a2ecd3dd95c22290836981a38922c192596` | 17 | 17 | 6189 | 527 | 2.0 / 7.0 | 0 / 0 / 0 | **pass** |

每份 JSON 证据见 `worklog/B/evidence/B06/<repo>-<month>.json`。三类差异清单全空 → 区间还原与全扫一致。

## B06.5 六份快照总表（Requests 2 + Flask 2 + Click 2）

Requests 两份来自 B05.4（`experiments/perf/snapshot-2023-01.json` / `snapshot-2025-12.json`）。

| 仓库 | 月末 | SHA | 源文件 | 已解析 | SLOC | 函数 | 全扫对照 |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| Requests | 2023-01 | `15585909c3dd3014e4083961c8a404709450151c` | 18 | 18 | 2910 | 235 | pass |
| Requests | 2025-12 | `70298332899f25826e35e42f8d83425124f755a5` | 18 | 18 | 2980 | 240 | pass |
| Flask | 2023-01 | `ef85270d9ada6d9b25beabb4602047fc91eef2f9` | 22 | 22 | 4400 | 391 | pass |
| Flask | 2025-12 | `2579ce9f18e67ec3213c6eceb5240310ccd46af8` | 24 | 24 | 4219 | 387 | pass |
| Click | 2023-01 | `7586834cab38c5592d9d6de3ee0ebe75d4353bfb` | 16 | 16 | 5667 | 511 | pass |
| Click | 2025-12 | `1f0e6a2ecd3dd95c22290836981a38922c192596` | 17 | 17 | 6189 | 527 | pass |

六份均定位到冻结 SHA，三类差异清单全空。Requests、Flask、Click 每库都覆盖到 `src/` 布局内的早、晚各一月末。

## B06.6 验收

- 独立重跑 Flask、Click：`register → preflight → run`，run_id 与 A07（`52c2fab3…`、`5f045446…`）一致，
  36 个月末快照与发布 `monthly_metrics.csv` 逐项 0 差异。
- 复现命令见 GUIDE_B B06 与 [B06.3-preflight.md](./B06.3-preflight.md)。
- 回归：`python -m unittest discover -s tests/integration/storage`（54 通过，含 T01/T10/T13/T14/T17 与 bench/verify 用例外覆盖）。

## 复现命令

```powershell
# 独立重跑 Flask / Click（与 A07 相同规则）
.\.venv312\Scripts\python.exe -m repolens register flask repos/flask
.\.venv312\Scripts\python.exe -m repolens run --config configs/study-flask.toml --repo flask
# 四份快照独立全扫
.\.venv312\Scripts\python.exe experiments/perf/verify.py --repo repos/flask --roots src/flask/ `
  --db .repolens/python-evolution-2023-2025-v2/flask/full/analysis.sqlite --seq 7 `
  --sha ef85270d9ada6d9b25beabb4602047fc91eef2f9 --month 2023-01 --freeze docs/checkpoints/A07/flask/freeze.json
```

## 待办 / 恢复步骤

- [x] B06.1–B06.3 预检已交付 `docs/checkpoints/B06.3-preflight.md`（已推 origin/feat/b-m2）
- [x] B06.4 四份全扫对照全 pass
- [x] B06.5 六份快照总表
- [x] B06.6 回归与证据
- [ ] 将 B06 证据/总表随 M3 PR 合入 main；备份同步到 `backup_B`（personal）
