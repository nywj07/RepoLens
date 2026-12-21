# A07 双库交接

[下载两份 SQLite 副本](https://github.com/nywj07/RepoLens/releases/tag/a07-v2-52c2fab3-5f045446)。GitHub 的两个附件摘要已逐个核实。领取后对照[索引](index.json)中的 SHA-256 核验。在独立目录中可按需命名 analysis.sqlite。两份副本均含 36 个月末快照，14 张表已逐表双向比对，仅 repositories.local_path 改为相对路径。未领取原副本时，可按下方命令在本机生成对应数据库。

两库采集代码 7811227，沿用 Requests v2 的公共规则。按 [冻结记录](../A07-freeze.json) 使用完整克隆。各库目录的 manifest.json 列出运行 ID、环境、起止提交和产物摘要，first-parent.txt 含基线。先 Flask 再 Click，分别执行以下命令，将 NAME 替换为小写仓库名。在独立的干净副本中运行。

~~~powershell
python -m repolens register NAME repos/NAME
python -m repolens preflight --config configs/study-NAME.toml --repo NAME
python -m repolens run --config configs/study-NAME.toml --repo NAME
python -m repolens export --study python-evolution-2023-2025-v2 --repo NAME --out results/NAME
~~~

本地运行库位于 `.repolens/python-evolution-2023-2025-v2/NAME/full/analysis.sqlite`。可通过 SQLite Backup 复制为独立只读副本。重跑时以运行 ID、第一父链和七表内容为复核依据，文件时间和物理页布局可能变化。重新复验已有包时保留原文件，并在独立输出位置比对。三库汇总见 comparison.csv。B 可据此进行 B06.4 全扫，C 可按各库 cochange.csv 核验。

## A07.4 可比性复核

运行 `python -m experiments.validation.audit_m3`。见 [核验明细](audit.json)。三个项目均有 36 个有效月，12 季度样本量和排除项已逐季复算。Requests、Flask、Click 的同步率依次为 13/46、32/81、54/72，Lag-3 为 2/33、1/48、1/18。Flask 一个起点右删失。无 unmapped 起点。季度追踪按原始原因排除，歧义样本量分别为 0、144、412，解读季度关联时需考虑选择偏差。

三库首月 CC 中位数分别为 2、1、2，trace 记录对应月末的实际定义位置。这三个实例排除在后续独立样本之外。B 的新增四份全扫与 C 的新增二十条抽查另行验收。
