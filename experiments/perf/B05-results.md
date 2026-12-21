# B05 修复验证

实验基于 d3f60fe，Requests 输入见 docs/checkpoints/requests-v2。保留原 runs.csv 作为系统缓存环境下的历史记录。新结果见 runs-paired.csv，机器信息在 runs-paired.json，复核摘要和去除 run_id 的七表摘要在 paired-check.json。

每档三对，逐对冷跑后热跑。新进程、新库、新 run_id，冷跑用空缓存，热跑从对应冷跑的本地 JSON 加载 AST 与 CST 分析结果。worker 只在基准进程内接入解析缓存，生产 CLI 不自动跨进程复用。缓存以对象格式、OID、解析器版本及 CST 版本区分。hits 包括本轮内重复使用，preheated 只计初次使用的预热键。试验不清理 OS 缓存。注册单列，墙钟覆盖预检至导出，包含缓存保存和读取。阶段计时有嵌套，不能相加。RSS 每 0.1 秒采样 Python 及子进程之和，可能重复计算共享页或漏掉短时峰值。数据库和 WAL 在导出结束后按字节读取。

|档位|实际变更|冷中位秒|热中位秒|
|---|---:|---:|---:|
|100|100|84.3145|56.3222|
|500|135|116.7580|64.5499|
|full|135|99.2777|73.4541|

500 与 full 使用同一段历史，耗时差受机器负载等因素影响。初次实验中途提交了核验脚本，最初 8 轮在固定提交下重新运行，最终 18 轮均核对 manifest 的 code_sha。每档六轮 CSV 去掉 run_id 后相同。500 和 full 同时匹配发布七表。

取冻结期首尾月末验证迁移前后两种目录布局。Git 全树独立读 blob，重新运行相同解析器和 CST，核对文件、函数位置、度量、规则和注解。2023-01 与 2025-12 分别 235、240 个函数，三份差异均为空。全扫不验证跨期身份。

## 复测命令

从仓库根目录在已安装开发依赖及当前版本的环境中运行。工作目录与输出文件需全新。下载 Release 中的 requests-v2.sqlite 到本地。上游完整克隆放在 repos/requests 并固定到 freeze.json 的 ref_sha。

~~~powershell
python experiments/perf/bench.py --config configs/study.toml --repo-path repos/requests --work-dir tmp/recheck --out tmp/recheck.csv
python experiments/perf/check_pairs.py --work-dir tmp/recheck --csv tmp/recheck.csv
python experiments/perf/verify.py --repo repos/requests --db requests-v2.sqlite --seq 5 --month 2023-01 --sha 15585909c3dd3014e4083961c8a404709450151c
python experiments/perf/verify.py --repo repos/requests --db requests-v2.sqlite --seq 135 --month 2025-12 --sha 70298332899f25826e35e42f8d83425124f755a5
~~~
