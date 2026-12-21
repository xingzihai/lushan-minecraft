"""Offline smoke tests. Requires Python 3.11+ and a JDK 21; no game files."""
import csv
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zlib

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True)


def require(cond, reason):
    if not cond:
        raise AssertionError(reason)


def test_grid(work):
    run("java", "mod/Compiler.java", "-d", work, "mod/src/GridOps.java",
        "mod/src/ColdReader.java", "tests/QuarterTest.java")
    digest = bytes.fromhex("8369ddb58b07c9efb31f1b5cf4223192c912bbba7d752273315390c90d234388")
    chunk = zlib.compress(struct.pack(">I64s", (1000 << 8) | 255, bytes(range(64))))
    data = (b"LUSHQ001" + struct.pack(">I", 1) + digest +
            struct.pack(">iiQII", -1, -1, 68, len(chunk), 1) + chunk)
    full, short = work / "one.lq", work / "short.lq"
    full.write_bytes(data)
    short.write_bytes(data[:-1])
    run("java", "-cp", work, "org.lushan.quarters.QuarterTest", full, short)


def test_rail(work):
    run(sys.executable, "pipeline/mtr/prepare.py", "--dest", work)
    for name in ("tracks.csv", "nodes.csv", "R0-nodes.csv", "C2-nodes.csv", "W1-nodes.csv"):
        require((work / name).read_bytes() == (ROOT / "pipeline/mtr" / name).read_bytes(), name)
    with (ROOT / "docs/stations.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    require(len(rows) == 15 and len({r["站名"] for r in rows}) == 6, "stations")
    require({r["线路"] for r in rows} == {"R0", "C2", "W1"}, "routes")


def test_manifest():
    pack = ROOT / "pack"
    manifest = json.loads((pack / "modrinth.index.json").read_text(encoding="utf-8"))
    require(manifest["dependencies"] == {"minecraft": "1.21.4", "fabric-loader": "0.20.1"}, "game")
    require(len(manifest["files"]) == 2, "dependencies")
    for entry in manifest["files"]:
        require(entry["downloads"][0].startswith("https://cdn.modrinth.com/data/"), "origin")
        require(len(bytes.fromhex(entry["hashes"]["sha512"])) == 64, "hash")
    content = json.loads((pack / "content-sha256.json").read_text())
    require(sum(k.startswith("overrides/") for k in content) == 250, "overrides")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        test_grid(Path(d))
        test_rail(Path(d))
        test_manifest()
    print("Offline smoke tests passed.")
