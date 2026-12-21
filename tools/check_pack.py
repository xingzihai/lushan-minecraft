"""Check the pinned HMCL release. Optionally repack using a locally built mod."""
import argparse
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "pack"
DIGEST, NAME = (PACK / "SHA256SUMS").read_text().split()
MEMBERS = json.loads((PACK / "content-sha256.json").read_text())
MOD = next(k for k in MEMBERS if k.startswith("overrides/mods/") and k.endswith(".jar"))
WORLD = "overrides/saves/Lushan-Rail/"


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


def verify(path):
    with path.open("rb") as f:
        check(hashlib.file_digest(f, "sha256").hexdigest() == DIGEST, "Unexpected pack SHA-256")
    with ZipFile(path) as package:
        names = package.namelist()
        check(len(names) == len(set(names)) and set(names) == set(MEMBERS), "Unexpected entries")
        for name, expected in MEMBERS.items():
            with package.open(name) as f:
                check(hashlib.file_digest(f, "sha256").hexdigest() == expected, name)
        check(package.read("modrinth.index.json") == (PACK / "modrinth.index.json").read_bytes(), "Manifest")
        check(package.read("overrides/Lushan/CREDITS.txt") == (ROOT / "docs/GEO-CREDITS.txt").read_bytes(), "Credits")
        check(sum(k.startswith(WORLD + "region/") and k.endswith(".mca") for k in names) == 69, "Regions")
        check(sum(k.startswith(WORLD + "mtr/") for k in names) == 98, "MTR")
        check(sum(k.startswith(WORLD + "datapacks/lushan/data/lushan/function/train_") for k in names) == 15,
              "Station stops")
        with ZipFile(io.BytesIO(package.read(MOD))) as jar:
            check(jar.testzip() is None, "Mod CRC")
            check(json.loads(jar.read("fabric.mod.json"))["id"] == "lushan_quarters", "Mod ID")
    print(f"{len(MEMBERS)} files verified, including 69 regions, 98 MTR records and 15 stops.")


def repack(source, jar, dest):
    """Use the original world, passenger guide and terrain as immutable release inputs."""
    check(hashlib.sha256(jar.read_bytes()).hexdigest() == MEMBERS[MOD], "Different mod build")
    replace = {
        "modrinth.index.json": (PACK / "modrinth.index.json").read_bytes(),
        MOD: jar.read_bytes(),
        "overrides/Lushan/CREDITS.txt": (ROOT / "docs/GEO-CREDITS.txt").read_bytes(),
        "overrides/Lushan/README.txt": (ROOT / "docs/INSTALL.txt").read_text(
            encoding="utf-8").replace("\n", "\r\n").encode("utf-8-sig"),
    }
    with ZipFile(source) as original, ZipFile(dest, "w", allowZip64=False) as output:
        for key in MEMBERS:
            level = 0 if key == "icon.png" else 1 if key.endswith(".lq") else 7 if (
                key == MOD or key.startswith(WORLD)) else 6
            info = ZipInfo(key, (2026, 12, 21, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = ZIP_DEFLATED if level else ZIP_STORED
            info._compresslevel = level
            with output.open(info, "w") as out:
                if key in replace:
                    out.write(replace[key])
                else:
                    with original.open(key) as entry:
                        while chunk := entry.read(1048576):
                            out.write(chunk)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", type=Path)
    p.add_argument("--jar", type=Path, help="Require the local mod build to match the bundled one")
    p.add_argument("--repack", type=Path, help="Write a new .mrpack using the matching local mod")
    p.add_argument("--repack-in-memory", action="store_true", help="Verify a rebuild without writing to disk")
    a = p.parse_args()
    if (a.repack or a.repack_in_memory) and not a.jar:
        p.error("Repacking requires --jar")
    verify(a.file)
    if a.jar:
        check(hashlib.sha256(a.jar.read_bytes()).hexdigest() == MEMBERS[MOD], "Different mod build")
        print("Local mod matches the released JAR.")
    if a.repack_in_memory:
        with io.BytesIO() as buf:
            repack(a.file, a.jar, buf)
            check(hashlib.sha256(buf.getbuffer()).hexdigest() == DIGEST, "Repacked bytes differ")
            print("Bit-identical reconstruction in memory.")
    if a.repack:
        with a.repack.open("xb") as out:
            repack(a.file, a.jar, out)
        verify(a.repack)
