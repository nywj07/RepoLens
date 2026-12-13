# B02 集成测试证据

命令（2026-12-14 复测，退出码 0）：
```
PYTHONPATH=src;tests python -m unittest discover -s tests/integration/storage -p test_apply.py -v
```
结果：6 项全过（OK）
- test_baseline_and_increment_write
- test_failure_rolls_back_checkpoint
- test_migration_has_14_tables
- test_same_seq_diff_sha_rejected
- test_same_seq_same_sha_is_idempotent
- test_skip_sequence_rejected
