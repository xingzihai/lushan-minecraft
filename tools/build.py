"""Build the Fabric intermediary mod with a local, legally obtained Minecraft client."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "mod"
ARTIFACT = "Lushan-Quarters-0.3.0-alpha.1+1.21.4.jar"


def run(*args, cwd):
    subprocess.run(list(map(str, args)), cwd=cwd, check=True)


def dependency(value):
    f = Path(value).expanduser().resolve()
    if not f.is_file():
        raise argparse.ArgumentTypeError(f"File not found: {f}")
    return f


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client", required=True, type=dependency,
                        help="1.21.4 client jar (intermediary namespace, or use --remapper and --mappings)")
    parser.add_argument("--api", required=True, type=dependency, help="Fabric API 0.119.4+1.21.4")
    parser.add_argument("--loader", required=True, type=dependency, help="Fabric Loader jar")
    parser.add_argument("--libraries", required=True, type=Path, help="Minecraft 1.21.4 runtime libraries directory")
    parser.add_argument("--remapper", type=dependency, help="tiny-remapper fat jar, needed for official names")
    parser.add_argument("--mappings", type=dependency, help="Fabric intermediary 1.21.4 mappings.tiny")
    args = parser.parse_args()
    if bool(args.remapper) != bool(args.mappings):
        parser.error("Supply both --remapper and --mappings")
    jars = sorted(args.libraries.resolve().rglob("*.jar"))
    if not jars:
        parser.error("No Minecraft libraries in --libraries")
    build = ROOT / "build"
    build.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=build) as tmp:
        work = Path(tmp)
        for name in ("classes", "out", "lib"):
            (work / name).mkdir()
        client = args.client
        if args.remapper:
            client = work / "client-intermediary.jar"
            run("java", "-Xmx1500M", "-jar", args.remapper, args.client,
                client, args.mappings, "official", "intermediary", cwd=work)
        with zipfile.ZipFile(client) as game:
            if "net/minecraft/class_310.class" not in game.namelist():
                parser.error("Client must have Fabric intermediary names. See docs/BUILD.md.")
        with zipfile.ZipFile(args.api) as api:
            for name in api.namelist():
                if name.startswith("META-INF/jars/") and name.endswith(".jar"):
                    (work / "lib" / Path(name).name).write_bytes(api.read(name))
        libs = [client, args.loader, *sorted((work / "lib").glob("*.jar")), *jars]
        cp = os.pathsep.join(map(str, libs))
        run("java", "-XX:TieredStopAtLevel=1", MOD / "Compiler.java", "-proc:none",
            "-encoding", "UTF-8", "-cp", cp, "-d", "classes", *sorted((MOD / "src").glob("*.java")), cwd=work)
        shutil.copytree(MOD / "assets", work / "assets")
        run(sys.executable, MOD / "assemble.py", MOD / "shapes.json", cwd=work)
        run(sys.executable, MOD / "toolassets.py", "out/Lushan-Quarters-0.1.0+1.21.4.jar", cwd=work)
        result = work / "out" / ARTIFACT
        with zipfile.ZipFile(result) as archive:
            if archive.testzip() or "org/lushan/quarters/Quarters.class" not in archive.namelist():
                raise RuntimeError("Output archive is incomplete")
        result.replace(build / ARTIFACT)
    print(hashlib.sha256((build / ARTIFACT).read_bytes()).hexdigest(), build / ARTIFACT)


if __name__ == "__main__":
    main()
