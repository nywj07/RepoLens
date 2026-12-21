# A07 双库交接

SQLite 副本 flask.sqlite 和 click.sqlite 保存在本地，未随 Git 分支上传。领取后对照[索引](index.json)中的 SHA-256 核验。在独立目录中可按需命名 analysis.sqlite。两份副本均含 36 个月末快照，14 张表已逐表双向比对，仅 repositories.local_path 改为相对路径。未领取原副本时，可按下方命令在本机生成对应数据库。

两库采集代码 7811227，沿用 Requests v2 的公共规则。按 [冻结记录](../A07-freeze.json) 使用完整克隆。各库目录的 manifest.json 列出运行 ID、环境、起止提交和产物摘要，first-parent.txt 含基线。先 Flask 再 Click，分别执行以下命令，将 NAME 替换为小写仓库名。在独立的干净副本中运行。

~~~powershell
python -m repolens register NAME repos/NAME
python -m repolens preflight --config configs/study-NAME.toml --repo NAME
python -m repolens run --config configs/study-NAME.toml --repo NAME
python -m repolens export --study python-evolution-2023-2025-v2 --repo NAME --out results/NAME
~~~

本地运行库位于 `.repolens/python-evolution-2023-2025-v2/NAME/full/analysis.sqlite`。可通过 SQLite Backup 复制为独立只读副本。重跑时以运行 ID、第一父链和七表内容为复核依据，文件时间和物理页布局可能变化。重新复验已有包时保留原文件，并在独立输出位置比对。三库汇总见 comparison.csv。B 可据此进行 B06.4 全扫，C 可按各库 cochange.csv 核验。
