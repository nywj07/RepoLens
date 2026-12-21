# experiments/cochange

`requests.csv` 是 C04 的合成样例（`run_id=micro`，四行），只用于验证 25 列导出器，
不代表 Requests 的实测结果。真实基准包由 A06.4 发布在 `docs/checkpoints/requests-v2/`，
Flask/Click 由 A07.3 发布在 `docs/checkpoints/A07/{flask,click}/`。

`audit.csv` 保留为 **M2 冻结的 C04.5 Requests 10 条核验记录**（M2 验收按此文件校验，不要覆盖）。
`audit-m3.csv` 是 **C05.3 的 30 条独立核验记录**（Requests、Flask、Click 各 10 条）：

| 仓库 | 基准目录 | 变更数 | 独立/程序一致 | 同步率 | Lag-3 |
| --- | --- | ---: | --- | --- | --- |
| requests | `docs/checkpoints/requests-v2` | 135 | 10/10 match | 13/46 | 2/33 |
| flask | `docs/checkpoints/A07/flask` | 204 | 10/10 match | 32/81 | 1/48 |
| click | `docs/checkpoints/A07/click` | 214 | 10/10 match | 54/72 | 1/18 |

- 脚本：`requests_audit.py` 只读 Git 对象与基准包，不调用被测分类/映射/统计代码
- 种子 20261217；Requests 分层 migration/tail/sync 3/source_only_merge 3/source_only_nonmerge 2，
  Flask/Click 分层 tail 1/sync 3/source_only_merge 3/source_only_nonmerge 3
- 每库独立重算的同步率与 Lag-3 均与基准包合计一致，30 条抽样逐字段全部 `verified=match`

复现命令（需要完整克隆 `repos/requests`、`repos/flask`、`repos/click`）：

```powershell
python experiments/cochange/requests_audit.py --repo repos/requests `
  --baseline docs/checkpoints/requests-v2 --out experiments/cochange/audit-m3.csv `
  --seed 20261217 --n 10 --merge
python experiments/cochange/requests_audit.py --repo repos/flask `
  --baseline docs/checkpoints/A07/flask --out experiments/cochange/audit-m3.csv `
  --seed 20261217 --n 10 --merge
python experiments/cochange/requests_audit.py --repo repos/click `
  --baseline docs/checkpoints/A07/click --out experiments/cochange/audit-m3.csv `
  --seed 20261217 --n 10 --merge
```

（再次生成 M2 的 `audit.csv` 时用 Requests 单库命令，`--out experiments/cochange/audit.csv --n 10`，不加 `--merge`。）

`m3_compare.py` 读取三个已发布基准包，生成 C05.4/C05.5 产物：

- `m3_comparison.csv`：三库同期对照（36 个有效月、公共 36 月），与
  `docs/checkpoints/A07/comparison.csv` 逐字段一致
- `m3_sensitivity.csv`：CC>8、CC>10、CC>12 三档阈值敏感性（有效月合计）
- `m3_anomalies.csv`：各库变化最大的月份与前月对比（SLOC/函数/CC、解析率、合并数、
  diagnostics、最大变更提交与占比）
- `figures/rq4_{sync_rate,lag3_rate,cc_gt_8_rate,cc_gt_10_rate,cc_gt_12_rate}.{svg,png,csv}`：
  三库月度趋势图源、SVG 与 300 dpi PNG（源表均为 3 库 × 36 月 = 108 行）

```powershell
python experiments/cochange/m3_compare.py
```

C05.6 验收与异常月原因见 `docs/checkpoints/C05-m3.md`。
