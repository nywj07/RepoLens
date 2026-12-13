# B01 单元测试证据

命令（2026-12-14 复测，退出码 0）：
```
PYTHONPATH=src;tests python -m unittest discover -s tests/unit/mining -p test_history.py -v
```
结果：3 项全过（OK）
- test_baseline_has_both_files
- test_classify_roles
- test_five_commits_in_order
