# experiments/cochange

`requests.csv` 当前是 **C04 的合成样例**（`run_id=micro`，四行），只用于验证
25 列导出器和本地复算，不代表 Requests 的实测结果。

C04.5 取得 A06.4 的 Requests 基准包后，用真实的 `run_id`、完整 SHA、10 条
冻结核验记录替换本文件；在此之前不要把它当作正式实验数据引用。

`audit.csv` 同样来自 micro 合成样例（3 条含源码行），`independent_*` 和
`verified` 列为空，只用于验证抽样脚本和表头。真实 30 条提交核验待 A07 的
双库结果和冻结 Git 树；空核验列不得报告为通过。
