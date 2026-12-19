# Requests 基准包 v2

供 B05.3、C04.5 使用。七表、图源及冻结配置在本目录，逐文件摘要见 [manifest.json](manifest.json)。另从 [GitHub Release](https://github.com/nywj07/RepoLens/releases/tag/requests-v2-0b5f1b05) 下载 requests-v2.sqlite。只读打开副本。读取 Git 对象时将 psf/requests 完整克隆放在仓库根目录下的 repos/requests。无需执行上游代码。

- SQLite SHA-256 为 c74c26a830f3e0ad47be4603962ef9b1e3ae239359ddba2142c701718dc44dc0。SQLite Backup 后将 local_path 改为 repos/requests，其他字段逐表相同。
- manifest.json SHA-256 为 f503f681c9d4cb0512ddfc278af37e404a59ae8b5a79378b3a13263d0f9eb7ae。
- 采集代码 ce789de90fcb759593736c4a4b5bcaccca206c0d，导出器见本包所在标签。运行 ID 为 0b5f1b0569d70d5edb4dc611bf4d0ab862f81c810e1abf61bc8cea2859bff159。
- 2023–2025 UTC 第一父链，基线另计，窗口内 135 次变更，36 个月末。同步 13/46，Lag-3 为 2/33。月率按四列贡献重算，分母为零时留空。
- complexity 图 2023-01 的 CC 中位数为 2。该月末 15585909c3dd3014e4083961c8a404709450151c 的 requests/_internal_utils.py 第 23 行 to_native_string 是一个 CC 为 2 的实例。独立盲核样本排除此例。
- 复跑前将上游 HEAD 固定到 freeze.json 的 ref_sha，使用本目录 config.resolved.toml，核对 first-parent.txt 和 config_digest。导出命令为 python -m repolens export --study python-evolution-2023-2025-v2 --repo requests --out results/requests，目标目录须尚未存在。
