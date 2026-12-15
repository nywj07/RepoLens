# A03 备份说明

- A03.1 对应 e8e4266f1d6e51940aaf89145245bc9031b4edf8，隔离复测 78 项通过。
- A03.2 对应 d2b9f3c6071a70881280b1da47cd818395a140bf，隔离复测 80 项通过。包含 A02 最终 CI 配置。两次提交均已推送到 feat/a-m1，尚未合入 main。
- A03.3-pending 仅保存相对 A03.2 变化的三份工作区文件，恢复时在 A03.2 副本上按相对路径覆盖。待复测，未正式提交。
- 联调使用独立分支的依赖，详见 worklog/A/evidence/A03.2 与 A03.3。脚本只作过程记录，重放前请先核对环境和输入。
- 2026-12-15T20:36:46.8329722+08:00 A03.1、A03.2 [PR #5](https://github.com/nywj07/RepoLens/pull/5) 已合入 main 71af17b，保留 e8e4266、d2b9f3c。隔离复测合并前后均 151/151。[PR CI](https://github.com/nywj07/RepoLens/actions/runs/49540786651)、[主线 CI](https://github.com/nywj07/RepoLens/actions/runs/49541095963) 通过。A03.3 等 B 修正。
