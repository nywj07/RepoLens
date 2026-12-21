"""Replay a published SQLite copy in isolation. The source stays read-only."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from experiments.validation.audit_m3 import require, checksum, trace


def replay(name, source):
    root = Path("docs/checkpoints/A07")
    folder = root/name
    meta = json.loads((folder/"manifest.json").read_bytes())
    index = json.loads((root/"index.json").read_bytes())[name]
    require(checksum(source) == index["sqlite_sha256"], name+" source checksum")
    with TemporaryDirectory() as tmp:
        local = Path(tmp)/".repolens"/meta["study_id"]/name/"full"
        local.mkdir(parents=True)
        for file in ("effective.json", "freeze.json", "first-parent.txt", "config.resolved.toml"):
            shutil.copyfile(folder/file, local/file)
        (local/"code-sha.txt").write_text(meta["code_sha"], encoding="ascii")
        shutil.copyfile(source, local/"analysis.sqlite")
        subprocess.run([sys.executable, "-m", "repolens", "export", "--study", meta["study_id"],
                        "--repo", name, "--out", "package"], cwd=tmp, check=True)
        files = list(folder.glob("*.csv"))
        require(len(files) == 7, "table count")
        for file in files:
            require(checksum(file) == checksum(Path(tmp)/"package"/file.name), file.name)
        audit = json.loads((root/"audit.json").read_bytes())
        require(trace(folder, source) == audit[name]["trace"], "figure provenance")
    require(checksum(source) == index["sqlite_sha256"], "source modified")
    print(name, "7 identical CSVs, trace OK")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    for name in ("flask", "click"):
        replay(name, args.directory/(name+".sqlite"))
