# A07.1 三库可比性检查

在项目根目录运行 `python -m unittest discover -s tests/acceptance -p test_study.py -v`。测试以 configs/study.toml 为公共设置，构造三份模拟 manifest 和对应的生效配置，不访问上游仓库。

`freeze_study(spec, preflights)` 接收已加载的公共配置和包含 manifest、config 的记录序列。成功时返回独立副本。任何差异都会引发 ValueError。对已生成的副本调用 `validate_bundle(bundle)` 可一次列出差异，空列表表示可比性检查通过。

| 模拟输入 | 预期 |
| --- | --- |
| 三个仓库各自的路径、配置摘要与运行 ID | 通过，修改原始输入不影响副本 |
| Flask 结束时间提前一秒 | 拒绝，指出 flask 与 end_utc |
| Click 改复杂度阈值、匹配算法或 Lag 窗口并重算摘要 | 拒绝，指出 click 和相应配置段 |
| 缺库、重复仓库 | 拒绝 |
| 修改运行 ID、试跑限制、摘要、解析器版本 | 复查同时报告四项差异 |

本步骤没有接入真实预检、调用采集或发布结果。下一步 A07.2 需要 B06.3 与 C05.2 的交付。

2026-12-21 模拟专项 5/5，全量 270/270，失败、错误、跳过均为 0。
