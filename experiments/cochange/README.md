# experiments/cochange

`requests.csv` 是 **C04 的合成样例**（`run_id=micro`，四行），只用于验证
25 列导出器和本地复算，不代表 Requests 的实测结果。真实 Requests v2 七表与
图源由 A06.4 发布在 `docs/checkpoints/requests-v2/`（标签 `requests-v2-0b5f1b05`）。

`audit.csv` 是 **C04.5 的 Requests 首批 10 条独立核验记录**：
- 基准：A06.4 冻结的 Requests v2 基准包（基线 `ec553c2…`，tip `7029833…`，135 次变更）
- 脚本：`requests_audit.py`，只读 Git 对象，不调用被测分类/映射/统计代码
- 种子：20261217；分层：sync 3、source_only_merge 3、source_only_nonmerge 2、migration 1、tail 1
- 结果：独立重算同步 13/46、Lag-3 2/33，与 `cochange.csv` 一致；10 条抽样逐字段全部 `verified=match`

复现命令（需要完整 psf/requests 克隆放在 `repos/requests`，基准包目录含
`first-parent.txt`、`freeze.json`、`config.resolved.toml`、`cochange.csv`）：

```powershell
python experiments/cochange/requests_audit.py --repo repos/requests `
  --baseline <基准包目录> --out experiments/cochange/audit.csv --seed 20261217 --n 10
```

C05 还需补 Flask、Click 各 10 条，总计 30 条；在拿到 A07 双库结果前不补造。
