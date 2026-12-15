## 变更
- 提取 Python 函数定义、微型度量、内容指纹和结构指纹。
- 优先匹配唯一限定名，再根据双向唯一的结构指纹识别改名。重名歧义不强配，解析失败记录缺口。
- 保持公共协议不变。普通提交由调用方传入 classification=(S, T)。

## 验证
Python 3.12 环境下 pip check 通过。运行 `python -m unittest discover -s tests -v`，73 项全部通过，其中分析 34 项、追踪 10 项。B0–C4 的生产函数身份延续，仅 C3 发生结构变化。

详见 [A02 验收说明](https://github.com/nywj07/RepoLens/blob/3477dad8479902496fff97cafa304278638c17e2/docs/A02.md)。S/T 来自固定样例，Git 与 SQLite 全流程及统计模块联调留到 A03。若缓存仅还原公共 FunctionDef，缺少 rename_eligible 时会保守放弃结构改名匹配。
