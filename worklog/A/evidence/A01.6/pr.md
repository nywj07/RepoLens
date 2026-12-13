## A01 公共协议、安装和微型样例

- 提供 Python 3.12 可编辑安装、Windows 依赖锁和契约 CI。
- 固定函数、区间、变更摘要及只读接口，提供 B0–C4 样例和 25 列协同导出约定。
- [交接说明](docs/A01.md) 含 Requests 固定引用与 UTC 窗口。

## 本地验收

在安装后的独立环境中执行以下命令，模型测试 13 项、全套契约测试 29 项均通过。项目开发环境复跑 29 项通过。

```powershell
python -I -c "import repolens.contracts"
python -m unittest discover -s tests/unit/contracts -p test_models.py -v
python -m unittest discover -s tests/unit/contracts -p "test_*.py" -v
```

已核对缺失侧、未知增删量、整数零、布尔假和零分母。真实 Git、SQLite、CLI 和图表联调留待后续阶段。
