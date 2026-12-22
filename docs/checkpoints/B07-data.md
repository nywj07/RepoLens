# B07 交付素材 · 三库快照、性能与环境（供论文 §2.1/§5.1–5.2/§6.1/§6.4、附录 A）

2026-12-22　B（mining/storage）。本文是论文章节与复现附录的原始数据与说明，配合
[B06-snapshots.md](./B06-snapshots.md)、[B06.3-preflight.md](./B06.3-preflight.md) 使用。
所有数值来自本机独立重跑，构造样例不代替真实结果；未运行的项不填零。

## 1. 实验环境（机器与工具版本）

| 项 | 值 |
| --- | --- |
| 操作系统 | Windows 11 Home China（64 位，多处理器） |
| Python | 3.12.10（`.venv312`，editable `repolens` 0.1.0.dev0） |
| Git | 2.49.0.windows.1（`--no-replace-objects`，只读） |
| 解析 | `py3.12:ast-index-v3:exec:type_comments=0:cc-v1:fp-v1:max=2097152` |
| LibCST | 1.9.0，特征规则 `docs-types-v1` |
| 统计依赖 | matplotlib≥3.11.2、pandas≥3.1.2、scipy≥1.18.1（dev: coverage, psutil） |
| 存储 | SQLite，WAL、外键 ON、busy_timeout=5000、单写事务 |

## 2. 三库完整窗口实测（冷库重跑，2026-12-22）

研究窗口 UTC `[2023-01-01, 2026-01-01)`，第一父链、月末快照。

| 仓库 | 窗口变更 | 源文件(期末) | 函数定义 | 函数事件 | 有效函数区间 | 数据库体积 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Requests | 135 | 18 | 6415 | 6656 | 6650 | 8.6 MB |
| Flask | 204 | 24 | 12096 | 12582 | 12188 | 15.7 MB |
| Click | 214 | 17 | 16289 | 17729 | 16333 | 20.7 MB |

完整窗口 `register→preflight→run→export` 端到端墙钟（本机重跑，去 index 后业务逐字节一致）：
Requests 首档 ≥ 30s（B05.3 三档见 runs.csv），Flask `run` ≈ 5m42s，Click `run` ≈ 6m37s。

### 2.1 三库快照差异表（六份，独立全扫对照）

B06.4/B06.5 对每库早、晚各一份月末做独立 Git 全树重扫，与 `snapshots` 及 `snapshot_inputs`
逐项比较；`only_tree / only_db / same_key_diff` 三类差异清单均空 → `pass`。

| 仓库 | 月末 | seq | 完整 SHA | 源文件 | 已解析 | SLOC | 函数 | 全扫对照 |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | --- |
| Requests | 2023-01 | 5 | `15585909…450151c` | 18 | 18 | 2910 | 235 | pass |
| Requests | 2025-12 | 135 | `70298332…24f755a5` | 18 | 18 | 2980 | 240 | pass |
| Flask | 2023-01 | 7 | `ef85270d…91eef2f9` | 22 | 22 | 4400 | 391 | pass |
| Flask | 2025-12 | 204 | `2579ce9f…0ccd46af8` | 24 | 24 | 4219 | 387 | pass |
| Click | 2023-01 | 7 | `7586834c…75d4353bfb` | 16 | 16 | 5667 | 511 | pass |
| Click | 2025-12 | 214 | `1f0e6a2e…92c192596` | 17 | 17 | 6189 | 527 | pass |

目录布局：Requests 窗口内经历 `requests/ → src/requests/` 迁移（`d63e94f`，2023-08-13）；
Flask、Click 迁移分别在窗口前（`ca278a8` 2019、`079f91a` 2020），窗口内均用 `src/<repo>/`。
三库单一路径无法解析的文件为零，解析率 100%。

### 2.2 冷/热缓存开销（Requests 单库，B05.3，runs.csv / runs-paired.csv）

三档（100 / 500 / 完整）× 冷 / 热 × 3 次，共 18 轮，`--experiment-id` 隔离 run_id。

| 档位 | 冷 run 中位墙钟 | 热 run 中位墙钟 | 业务输出 |
| --- | ---: | ---: | --- |
| 100 次变更 | 24.28 s | 25.58 s | 与 A 基准逐行一致 |
| 500 次变更（实际 135） | 34.11 s | 33.39 s | 与 A 基准逐行一致 |
| 完整窗口 | 33.56 s | 34.40 s | 与 A 基准逐字节一致 |

说明：此处“冷/热”为 **OS 页缓存口径**（同机同对象重复进程），不是 AST 命中口径；
RepeatRuns 的 AST 命中率见 pairs 表（100 档 ast_hit_rate≈0.51，cst_hit_rate≈0.92，
cst 仅月末 src 内容按 blob 去重）。峰值 RSS 约 170–178 MB（psutil 采样），
db 体积见 §2。冷热差异在页面缓存口径下 < 5%，不能用于宣称 AST 命中加速。

## 3. 缓存、故障恢复与一致性（§5.2 / §6.1）

- **Blob 缓存**：AST 键 `(object_format, blob_oid, parser_key)`；CST 键另含 libcst 版本与
  `docs-types-v1`，状态 `pending/ok/partial/failed`。换键原子清旧特征再回填，不污染已发布结果。
- **单写事务**：每变更一事务（BEGIN IMMEDIATE），`seq=checkpoint+1` 顺序写入；同序同哈希幂等、
  同序异哈希拒写；先查询再写所有业务表，最后条件更新 `checkpoint_seq`。
- **恢复**：重启读冻结配置/对象，`active_at(checkpoint)` 重放，补齐跨过月界的缺失快照；
  全区间写完才回填 Lag-3。T11 在“关区间后”“推进检查点后但提交前”人为断点，重启后
  旧区间/旧检查点仍在，事件增量正确；与干净重跑剔除 run_id/耗时后业务行一致，无区间重叠。
- **一致性核验**：快照独立全扫（§2.1）、`PRAGMA foreign_key_check=0`、`integrity_check=ok`、
  七表 CSV 可由贡献列复算。

## 4. 复现步骤（附录 A 摘要）

```powershell
# 安装（fixed deps）后，三库各跑一次完整窗口
python -m repolens register requests repos/requests & rem ... flask / click
python -m repolens run --config configs/study.toml --repo requests
python -m repolens run --config configs/study-flask.toml --repo flask
python -m repolens run --config configs/study-click.toml --repo click
# 独立全扫对照（每库早晚各一）见 guides / B06-snapshots.md
python -m unittest discover -s tests           # 回归
```

被研究仓库只读；不切换分支、不执行目标源码；本机路径不入公开包。

## 待办

- [ ] 论文正文章节由 B 在 `docs/paper/parts/` 撰写（待 A 发布 STYLE.md 与章节入口），
      上述表格即 §2.1/§5.1–5.2/§6.1/§6.4 与附录 A 的数据来源。
- [ ] 独立环境复跑（B·31）与 REAME 校验。
