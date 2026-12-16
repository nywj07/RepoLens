"""构造可重放的 B0–C4 五版微型 Git 仓库。

统一入口 build_micro_repo(tmp)：在指定的临时目录生成包含五个提交的
Git 仓库并返回 {标签: 完整 SHA}，方便 A03 验收核对顺序与父链。
"""

import os
import subprocess
import tempfile
from pathlib import Path

# 通过 GIT_AUTHOR_* / GIT_COMMITTER_* 固定身份，避免依赖本机全局配置。
_TEST_ENV = {
    "GIT_AUTHOR_NAME": "Test User",
    "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Test User",
    "GIT_COMMITTER_EMAIL": "test@example.com",
}

# 每个标签一次提交：(提交信息, 提交时间 UTC)
_COMMITS = [
    ("B0", "B0: init", "2022-12-31T12:00:00Z"),
    ("C1", "C1: whitespace", "2023-01-01T12:00:00Z"),
    ("C2", "C2: rename", "2023-01-02T12:00:00Z"),
    ("C3", "C3: add check", "2023-01-03T12:00:00Z"),
    ("C4", "C4: add test", "2023-01-04T12:00:00Z"),
]


def _calc_source(tag: str) -> str:
    """src/pkg/calc.py 在指定标签下的内容。"""
    if tag == "B0":
        return "def total(price, count):\n    return price * count\n"
    if tag == "C1":
        return "def total(price, count):\n    # 这是一个乘法\n    return price * count\n"
    if tag == "C2":
        return "def subtotal(price, count):\n    return price * count\n"
    # C3, C4 生产函数相同：新增负数判断
    return ("def subtotal(price, count):\n"
            "    if price < 0 or count < 0:\n"
            "        raise ValueError('Negative')\n"
            "    return price * count\n")


def _test_source(tag: str) -> str:
    """tests/test_calc.py 在指定标签下的内容。"""
    if tag == "B0":
        return ("def test_total():\n"
                "    from src.pkg.calc import total\n"
                "    assert total(2, 3) == 6\n")
    if tag == "C1":
        return ("def test_total():\n"
                "    from src.pkg.calc import total\n"
                "    assert total(2, 3) == 6\n")
    if tag == "C2":
        return ("def test_subtotal():\n"
                "    from src.pkg.calc import subtotal\n"
                "    assert subtotal(2, 3) == 6\n")
    # C3: 生产函数变了，测试保持不变
    return ("def test_subtotal():\n"
            "    from src.pkg.calc import subtotal\n"
            "    assert subtotal(2, 3) == 6\n")


def _test_source_c4() -> str:
    """C4 只补负数测试，生产函数不变。"""
    return ("def test_subtotal():\n"
            "    from src.pkg.calc import subtotal\n"
            "    assert subtotal(2, 3) == 6\n"
            "\n"
            "def test_negative():\n"
            "    import pytest\n"
            "    from src.pkg.calc import subtotal\n"
            "    with pytest.raises(ValueError):\n"
            "        subtotal(-1, 3)\n")


def build_micro_repo(tmp: str) -> dict[str, str]:
    """在缓存目录生成五版 Git 仓库，返回 {标签: 完整 SHA}。"""
    repo_path = Path(tmp)
    repo_path.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env.update(_TEST_ENV)

    def run_git(*args, date=None):
        cmd_env = env.copy()
        if date:
            cmd_env["GIT_AUTHOR_DATE"] = date
            cmd_env["GIT_COMMITTER_DATE"] = date
        subprocess.run(
            ["git", *args], cwd=repo_path, env=cmd_env,
            check=True, capture_output=True,
        )

    def rev_parse_head() -> str:
        out = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=repo_path, env=env,
        )
        return out.decode().strip()

    run_git("init", "-b", "main")
    # 关闭自动换行转换，保证 Windows 上内容可重复。
    run_git("config", "core.autocrlf", "false")

    (repo_path / "src" / "pkg").mkdir(parents=True, exist_ok=True)
    (repo_path / "tests").mkdir(parents=True, exist_ok=True)

    calc_py = repo_path / "src" / "pkg" / "calc.py"
    test_py = repo_path / "tests" / "test_calc.py"

    hashes: dict[str, str] = {}
    for tag, message, date in _COMMITS:
        if tag != "C0":
            calc_py.write_text(_calc_source(tag), encoding="utf-8")
        if tag == "C4":
            test_py.write_text(_test_source_c4(), encoding="utf-8")
        elif tag != "C0":
            test_py.write_text(_test_source(tag), encoding="utf-8")
        run_git("add", ".")
        run_git("commit", "-m", message, date=date)
        hashes[tag] = rev_parse_head()

    return hashes


def first_parent_chain(repo_path: str) -> list[str]:
    """按第一父链（旧→新）返回每个提交的完整 SHA。"""
    repo = Path(repo_path)
    out = subprocess.check_output(
        ["git", "-C", str(repo), "log", "--first-parent", "--reverse",
         "--format=%H"],
    )
    return out.decode().split()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print("正在生成微型仓库...")
        result = build_micro_repo(tmp)
        for _, v in result.items():
            print(v)
