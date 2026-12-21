# A06.6 Requests 联合验收

2026-12-21 通过。复验代码 207d503，含 main 41fc842 与发布兼容修复 87fe318。[Requests v2](../requests-v2/README.md) 的采集版本为 ce789de，发布标签为 requests-v2-0b5f1b05。复验使用发布的 SQLite，SHA-256 与交接清单一致。

## 验收结果

- Python 3.12 下 Requests 专项 12/12、微仓 11/11、全量 260/260，均为零失败、零错误、零跳过。全量含两组专项，用时 66.724 秒。
- [独立标签](independent.md)冻结于 74a30ad，五个函数、两个提交上下文和六条关联边均与 SQLite 相符。[抽样结果](result.txt)只代表本批。
- 2023-08 从 SQLite 复算同步率 1/3、Lag-3 命中率 1/2，CSV 贡献、图源和摘要一致。临时副本复导出用时 41.992 秒，七表逐字节一致。
- 全套测试加真实复导出覆盖 902/1114 个分支（80.97%）。[未覆盖分支](missing.txt)包括非常规方法接收者、歧义追踪、损坏输入与回滚路径。复导出复用了已采集的历史，未覆盖完整注册和采集的所有分支。
- [B05](../../../experiments/perf/B05-results.md) 交付 dcc139c。复查本地保留的 18 份 manifest 均为 d3f60fe，同配置、同终点，每档三对。100、500、完整档实际变更 100、135、135 次，冷/热中位秒分别为 84.3145/56.3222、116.7580/64.5499、99.2777/73.4541。各档去掉 run_id 后七表一致，后两档匹配基准。热跑复用解析结果，未清空操作系统缓存。2023-01、2025-12 独立全扫 235、240 个函数，差异均为空。
- [C04.5](../../../experiments/cochange/README.md) 以种子 20261217 从 Git 重放，10/10 与交付逐字段一致。完整窗口同步率 13/46，Lag-3 为 2/33。无未解释差异。

## 复测

从项目根目录运行，先下载 Release 中的 requests-v2.sqlite 并根据交接清单校验。将下方 SQLite 参数替换为下载位置。

~~~powershell
python -m unittest discover -s tests/acceptance -p test_requests.py -v
python -m unittest discover -s tests/acceptance -p test_micro_repo.py -v
python docs/checkpoints/requests-audit/check.py requests-v2.sqlite
python -m coverage run --branch --source=src/repolens -m unittest discover -s tests
python -m coverage run --append --branch --source=src/repolens docs/checkpoints/requests-audit/reexport.py requests-v2.sqlite
python -m coverage report -m
~~~

B 的复测入口见上方 B05 链接，在同一实验目录运行 check_pairs.py 并核对每份 manifest 的 code_sha。C 的复测使用上方 C04.5 命令，将输出定向到临时目录后与 audit.csv 逐字段比较。
