# A06.6 Requests 验收记录

本地验收通过，联合验收待输入。基准为 [Requests v2](../requests-v2/README.md)，采集代码 ce789de，发布标签 requests-v2-0b5f1b05，独立标签 74a30ad。A06.7 尚未开始。

## 可复核证据

- Python 3.12，Requests 专项 10/10，微仓 11/11，全量 243/243，失败、错误、跳过均为 0。全量包含专项，耗时 48.636 秒，启用分支覆盖率。
- 五个函数和六条关联边符合 [独立记录](independent.md)，见 [实际结果](result.txt)。样本只覆盖两个提交上下文。
- 2023-08 按 SQLite 的 S、T、lag3_status 重算，同步率 1/3，Lag-3 命中率 1/2。CSV 四列贡献、图源、摘要一致。隔离快照复导出 11.17 秒，使用共享 SQLite 并开启覆盖率复导出 15.79 秒，两次七表均逐字节相同。这两次仅测导出，不能用于评估完整采集的冷热性能。
- 全套测试单独运行的分支覆盖为 869/1104。追加真实副本复导出后为 898/1104（81.34%），其中 analysis 105/112，tracking 89/94，statistics 201/226，app 151/226。覆盖率追加记录含首次临时目录错误的尝试，修正目录后复导出通过。
- [未覆盖分支](missing.txt) 按源文件列出。核心样本未触发非常规方法接收者、属性装饰器、缺失增删量、歧义多候选和季度事件越界等路径。应用层未在覆盖率进程内执行完整注册与采集，且正常副本未触发全部损坏和回滚分支。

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

## 尚缺材料

截至本次核对，B 分支 abde48d、备份 0de296d 未提供同版 100、500、全区间冷热实测和两份全量扫描对照。窗口仅有 135 次变更，需注明实际样本量。C 分支 a1392ce、备份 11cc330 未提供本次 run_id 的 10 条独立核验。现有 micro 示例不计入。待补齐后复核版本、成本和差异，再判定 A06.6。
