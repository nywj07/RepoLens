# B05 实验入口与 A06.6 进度（12 月 21 日）

[冻结输入](requests-v2/README.md)与 [SQLite 副本](https://github.com/nywj07/RepoLens/releases/download/requests-v2-0b5f1b05/requests-v2.sqlite) 保持原样。使用本说明所在版本的 RepoLens 代码，记录实际 git rev-parse HEAD。旧标签只用于取基准，缺少试跑导出。B 的全扫增强见 feat/b-m2 的 5dca643。

在 RepoLens 根目录、已安装本版本的 Python 环境中运行。Requests 需要本地完整 Git 克隆，HEAD 固定为 76dfda3dbbe33933fa68700320ad889a3b97aa6a。数据库不能替代 Git 对象。每轮使用新目录，先注册再计时。以下为 100 档单轮入口示例。

~~~powershell
$cfg = (Resolve-Path configs/study.toml).Path
$repo = (Resolve-Path repos/requests).Path
$id = 'cold-100-1'
$size = @('--limit','100')
$dir = New-Item -ItemType Directory -Path "tmp/$id" -ErrorAction Stop
Push-Location $dir.FullName
try {
    python -m repolens register requests $repo
    if ($LASTEXITCODE) { throw 'register failed' }
    foreach ($verb in 'preflight','run') {
        python -m repolens $verb --config $cfg --repo requests @size --experiment-id $id
        if ($LASTEXITCODE) { throw "$verb failed" }
    }
    python -m repolens export --study python-evolution-2023-2025-v2 --repo requests @size --out results
    if ($LASTEXITCODE) { throw 'export failed' }
} finally { Pop-Location }
~~~

500 档改为 @('--limit','500')，完整档改为 @()。每次同时更换 $id，例如 warm-500-2。实验编号区分 run_id，不改变配置摘要，也不会自动预热。预检和运行须使用相同编号，导出从对应目录读取冻结记录。数据库位于 .repolens/python-evolution-2023-2025-v2/requests/{trial-100,trial-500,full}/analysis.sqlite。

B05.3 由 B 控制预热、计时、资源采样和重复实验。热跑只带入合法缓存，不能续跑已完成库。当前应用的 AST 解析缓存为进程内缓存，不能把复制 SQLite 行当成 AST 实际命中。B05.4 已完成两次独立 Git 全树扫描及差异清单。

## A 侧验证

- 三档终点均为 70298332899f25826e35e42f8d83425124f755a5，序列均与冻结主线尾段相符，七表、图和清单已导出并验摘要。
- 100 档自 2023-08 开始，100 次变更、29 个月末。首月计数只覆盖切片，首个不完整季度不入组。500 档实际 135 次变更、36 个月末，去掉 run_id 后七表一致。完整档 135 次变更，七表与基准逐字节一致。
- C04.5 已核实 10 条真实样本与基准一致。B05.3、B05.4 实测已通过 [A06.6 联合验收](requests-audit/acceptance.md)。此处记录功能验证，不能用于报告冷热加速比。

## 领取检查

同步 main 后直接查看 docs/checkpoints/requests-v2。results/requests 是本地输出，空目录不影响运行。先对照 README 的 SHA-256 核实下载的 SQLite。不要直接写入原库。可在 RepoLens 根目录运行以下命令复核，第二条只在临时副本中重新登记本机产物并逐字节比较七表。

~~~powershell
python docs/checkpoints/requests-audit/check.py requests-v2.sqlite
python docs/checkpoints/requests-audit/reexport.py requests-v2.sqlite
~~~

确认当前环境的 python -c "import repolens; print(repolens.__file__)" 指向本次同步的 src。完整 Git 历史中的所有分支提交数不等于冻结窗口内的 135 次第一父变更。B05 驱动 bench.py 由 B 编写，缺少该文件不影响上述直接命令。
