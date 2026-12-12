# RepoLens

RepoLens 用 Git 历史分析 Python 项目中的函数演化、代码复杂度和测试变更。实验先在 Requests 上验证，再扩展至 Flask 和 Click。

当前仓库提供目录框架。Python 包、测试入口和实验配置将在开发阶段补齐。

## 开始开发

```powershell
git clone --branch main https://github.com/nywj07/RepoLens.git
Set-Location RepoLens
git status --short --branch
```

已有本地仓库时直接进入项目根目录，核对 `git remote get-url origin`。从最新的 `origin/main` 建立功能分支，通过 PR 合入 `main`。

## 目录约定

| 路径 | 内容 | 维护 |
| --- | --- | --- |
| `src/repolens/contracts/`、`app/`、`analysis/`、`tracking/` | 数据契约、流程控制、源码分析和函数追踪 | A |
| `src/repolens/mining/`、`storage/` | Git 采集、SQLite 读写与恢复，迁移脚本放在 `storage/migrations/` | B |
| `src/repolens/statistics/`、`reporting/` | 指标计算、报表和绘图 | C 维护，`statistics/rq2.py` 由 A 负责 |
| `src/repolens/web/` | 可选 Web 功能预留目录 | M4 |
| `configs/` | 实验参数、微型仓库配置与模块映射 | A 维护通用配置，C 维护模块映射 |
| `tests/` | `fixtures/` 放样例，`unit/`、`integration/`、`acceptance/` 分别放单元、集成和验收测试 | 各模块负责人 |
| `experiments/` | 可复现的脚本、脱敏样例和核验摘要 | A 使用 `validation/`，B 使用 `perf/`，C 使用 `cochange/` |
| `notebooks/` | 统计复算与结果分析 | 按任务维护 |
| `.github/workflows/` | 自动化测试 | A |
| `docs/` | 技术设计与协作清单 | 共同维护 |

空目录用 `.gitkeep` 占位，加入正式文件后可移除。Python 包与测试目录保留 `__init__.py`。

## 本地文件

- 个人进度、日志和草稿放在 `worklog/A/`、`worklog/B/` 或 `worklog/C/`。脱敏后可同步到对应的 `baceup_A`、`baceup_B`、`baceup_C` 分支。备份分支不合入主线。
- 本地实验输出放在 `results/`，被分析的仓库放在项目外或 `repos/`。禁止提交凭据、数据库和第三方仓库副本。
- 正式代码、配置、测试和复现说明随功能提交。主线运行不得依赖个人记录。

## 项目资料

- [项目总体技术设计方案](docs/RepoLens-项目总体技术设计方案-v3.md)
- [团队分工与协作清单](docs/TEAM_WORKLOAD-v2.md)
