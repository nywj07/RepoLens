# B01 阶段性代码快照

来源提交：`fbb7d0894a9ca8221fc35de49085fd2c3f5a988b`
提交信息：test(mining): 构造可重放的微型仓库
提取时间：2026-12-14（经 `git show fbb7d08:<path>` 逐文件导出，非强制切换工作区）

包含文件：
- src/repolens/contracts/__init__.py  （B 侧数据契约：Revision/FileChange/ChangeSet/BlobInput）
- src/repolens/mining/history.py       （读取第一父链、文件差异、blob 字节）
- tests/fixtures/git/build.py         （构造 B0–C4 五版微仓）
- tests/unit/mining/test_history.py    （B01 单元测试）

测试命令（复测 2026-12-14，3 项全过）：
```
PYTHONPATH=src;tests python -m unittest discover -s tests/unit/mining -p test_history.py -v
```

五版微型仓库实际 SHA（本次复测）：
```
B0 67cd4865452a2626ebf8a909eb35629f5b6f1bf5
C1 d86e79a0700397296839cd62a92d33c689b536d1
C2 c7df29305794fa71e0a59797cc1aa79429ab3741
C3 ec02af1785fc3d034f59d9fd98d58c81226c6de6
C4 3613e6a186528486cf37c692890132330af80bb4
```
