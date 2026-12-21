# A07 双库交接

[只读数据库下载](https://github.com/nywj07/RepoLens/releases/tag/a07-v2-52c2fab3-5f045446)提供 flask.sqlite 和 click.sqlite。先对照 [索引](index.json) 的 SHA-256，再复制至各自独立目录，按需命名 analysis.sqlite。仓库路径为 repos/flask 与 repos/click。每库含 36 个月末快照。SQLite 仅通过 Release 交付。

两库采集代码 7811227，沿用 Requests v2 的公共规则。按 [冻结记录](../A07-freeze.json) 使用完整克隆。各库目录的 manifest.json 列出运行 ID、环境、起止提交和产物摘要，first-parent.txt 含基线。先 Flask 再 Click，分别执行以下命令，将 NAME 替换为小写仓库名。在独立的干净副本中运行。

~~~powershell
python -m repolens register NAME repos/NAME
python -m repolens preflight --config configs/study-NAME.toml --repo NAME
python -m repolens run --config configs/study-NAME.toml --repo NAME
python -m repolens export --study python-evolution-2023-2025-v2 --repo NAME --out results/NAME
~~~

两库成功后用 experiments.validation.collect_m3 在尚未创建交付目录的采集版本环境汇总。重新复验已有包时保留原文件，并在独立输出位置比对。三库汇总见 comparison.csv。B 可据此进行 B06.4 全扫，C 可按各库 cochange.csv 核验。
