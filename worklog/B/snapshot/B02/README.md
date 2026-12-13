# B02 阶段性代码快照

来源提交：`1303bdaeb18fc80fa7811a039fbddeee0d9b7337`
提交信息：feat(storage): 初始化表与唯一约束
提取时间：2026-12-14（经 `git show 1303bda:<path>` 逐文件导出，非强制切换工作区）

包含文件：
- src/repolens/storage/migrations/001_initial.sql  （14 张表，user_version=1）
- src/repolens/storage/writer.py                   （open_run/apply_revision/read_checkpoint）
- tests/integration/storage/test_apply.py           （B02 集成测试）

测试命令（复测 2026-12-14，6 项全过）：
```
PYTHONPATH=src;tests python -m unittest discover -s tests/integration/storage -p test_apply.py -v
```

验证要点：
- 空库迁移建出 14 张业务表。
- 主键重复写入回滚，外键检查无行。
- 同序号同哈希幂等，同序号不同哈希拒绝，跳号拒绝。
- 写入失败时检查点回滚到上一序号。
