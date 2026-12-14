# RepoLens

RepoLens 用 Git 历史分析 Python 项目中的函数演化、代码复杂度和测试变更。实验先在 Requests 上验证，再扩展至 Flask 和 Click。

当前可安装公共数据协议，并运行内存样例与契约测试。真实仓库分析和实验导出仍在开发中。

## 安装开发环境

在 Windows x64 上使用 Git 和 CPython 3.12。首次获取项目可运行以下命令。已有仓库时直接进入项目根目录。

```powershell
git clone --branch main https://github.com/nywj07/RepoLens.git
Set-Location RepoLens
```

第一次安装时创建虚拟环境。已有 Python 3.12 的 `.venv` 可跳过第一行。

```powershell
py -3.12 -m venv .venv
$python = (Resolve-Path .venv/Scripts/python.exe).Path
& $python -m pip install --only-binary=:all: -r requirements.lock
& $python -m pip install --no-index --no-build-isolation -c requirements.lock -e ".[dev]"
& $python -m pip check
& $python -I -c "import repolens.contracts as c; print(c.__file__)"
```

`requirements.lock` 固定 Windows 开发环境的运行库、间接依赖、构建工具及开发工具。第一条安装命令需要访问软件包源，第二条使用已安装的构建工具在本地进行可编辑安装。导入结果应指向当前仓库的 `src/repolens/contracts/__init__.py`。无需手动设置 `PYTHONPATH`。

运行依赖包括 LibCST、SciPy、Pandas 和 Matplotlib。开发依赖包括用于分支覆盖率的 coverage 和用于性能采样的 psutil。仅需运行依赖时，可在独立环境中执行 `python -m pip install -c requirements.lock -e .`。

## 运行契约测试

在仓库根目录执行以下 PowerShell 命令。

```powershell
$python = (Resolve-Path .venv/Scripts/python.exe).Path
& $python -m unittest discover -s tests/unit/contracts -p "test_*.py" -v
```

确认输出中发现了测试且结果为 `OK`。测试使用内存中的提交与文件字节，无需下载研究仓库。GitHub Actions 在 Windows 上检查安装、协议导入和契约测试。开发时从最新的 `origin/main` 建立功能分支，通过 PR 合入 `main`。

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
