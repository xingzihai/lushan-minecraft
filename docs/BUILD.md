# 从源码构建和核对

命令从仓库根目录执行，示例使用 Linux、Bash、Python 3.12、JDK 21。Java 源码使用 Fabric intermediary 命名。运行脚本请保留 Python 的断言检查。不要把个人游戏目录、依赖 JAR 或已有进度加入 Git。

## 不依赖游戏的快速测试

```sh
python3 tests/smoke.py
```

只需要 Python 3.11 以上和 JDK 21。测试覆盖 64 个微格的索引、方向、旋转、选面、批量改色、负坐标查询、截断文件拒绝、铁路节点再生成、站名及清单。

## 寸景模组

1. 准备合法安装的 Minecraft Java 1.21.4 客户端和其运行库。在独立目录中收集该版本的库，避免多个版本的类互相覆盖。
2. 从 [Fabric Maven](https://maven.fabricmc.net/net/fabricmc/) 准备 Fabric Loader 0.20.1、1.21.4 的 intermediary 映射和可独立执行的 Tiny Remapper fat JAR。映射可从 `intermediary-1.21.4-v2.jar` 解出 `mappings/mappings.tiny`。另备 [Fabric API 0.119.4+1.21.4](https://modrinth.com/mod/fabric-api/version/p96k10UR)。这些文件只在本机使用。
3. 把路径按下面的示例放在 `local/`。构建器通过 JDK 自带编译器编译源码，读取 Fabric API 的嵌套库，最后生成模型、材质引用和工具图标。

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install Pillow==13.0.0
python3 tools/build.py \
  --client local/client.jar \
  --remapper local/tiny-remapper-fat.jar --mappings local/mappings.tiny \
  --api local/fabric-api-0.119.4+1.21.4.jar \
  --loader local/fabric-loader-0.20.1.jar \
  --libraries local/libraries
```

如果已有 intermediary 命名客户端，直接用它作为 `--client` 并同时省去 `--remapper` 和 `--mappings`。本次复核走的是这条路径。验证过的环境为 Linux、OpenJDK 21.0.13、Python 3.12.14、Pillow 13.0.0。编译器、图像库或压缩库版本变化可能改变文件字节。

| 产物 | SHA-256 |
| --- | --- |
| `build/Lushan-Quarters-0.3.0-alpha.1+1.21.4.jar` | `a057c78d3ca93833b2a6a58201d26433c2085fab217fa8d3da4f9a2134dffca1` |

## 核对和重装配 HMCL 整合包

把此版本的原始整合包放到 `local/`。只核对包时可省去第二条命令。脚本会检查整个文件、252 个成员的 SHA-256、地理署名、清单及铁路数据。离线检查不会下载两个外部模组或启动游戏。

```sh
PACK=local/Lushan-Cunjing-Rail-1.21.4.mrpack
python3 tools/check_pack.py "$PACK"
python3 tools/check_pack.py "$PACK" \
  --jar build/Lushan-Quarters-0.3.0-alpha.1+1.21.4.jar --repack-in-memory
```

第二条命令使用本地编译的寸景和仓库中的清单、安装说明与署名，复用原包中固定的世界、指南、微格数据等输入，重装配后比较整个包的哈希。将 `--repack-in-memory` 换为 `--repack build/check.mrpack` 可写出新文件。此功能用于复核发布基线，只接受与发布版一致的输入。

## 独立重建 4∶1 旧图及微格库

`legacy/scale4/` 保存造景代码。约 90 MiB 的离线工程包 `Lushan-Xigu-source.zip` 单独提供，内含地理输入、冻结的分层操作表、预采样山体及 4∶1 源码。地理数据使用条件见[署名说明](GEO-CREDITS.txt)。完整重建需要数 GB 磁盘、足够的内存、Noto CJK 字体、G++、OpenMP、libdeflate 和 libzstd 开发文件。

```sh
echo '7ec3769afb06673a078d774121631ef34b81df3fce219606450b14aab59d07ea  local/Lushan-Xigu-source.zip' | sha256sum -c -
unzip -q local/Lushan-Xigu-source.zip -d local/
python3 -m pip install -r legacy/requirements.txt
python3 -m pip install msgpack zstandard
SRC="$PWD/local/Lushan-Xigu-source"
cp -R legacy/scale4/. "$SRC/scale4/"
bash "$SRC/scale4/build-world.sh"
export ATLAS="$PWD/local/Lushan-Quarter-Atlas.sqlite"
bash pipeline/atlas/build.sh "$SRC/scale4" "$ATLAS"
python3 pipeline/atlas/verify.py "$ATLAS"
python3 pipeline/atlas/reader.py "$ATLAS" 161 1100 -4613
```

请使用全新的解压目录。若要重新计算分层造景操作，可在运行 `build-world.sh` 时设 `REGENERATE=1`。默认使用冻结输入，便于复核同一地形版本。库中的微格序号为 `x + 4z + 16y`，对负数坐标向下取整。投影和高程细节以原始地理数据为限。

## 存档与铁路分阶段验证

以下命令沿用上面的 `ATLAS`。先试写茶庄附近三个区块。从模板生成的小样只用于检验写入和回读。不要直接在游戏中打开模板目录。

```sh
bash pipeline/world/build.sh
bash pipeline/world/build_verify.sh
for task in write verify; do
  python3 "pipeline/world/$task.py" --atlas "$ATLAS" --instance build/sample \
    --chunk 10 -288 --chunk 9 -288 --chunk 10 -289
done
```

在未使用的目录重建土建表，随后用 [MTR 4.1.0-beta.2](https://modrinth.com/mod/minecraft-transit-railway/version/XCtvQnaw) 自带的模拟器生成线路与班表。班表使用游戏内模拟时间，生成的内部标识和时间戳可能随运行变化。

```sh
mkdir -p build/check
cp -R pipeline/rail pipeline/cold pipeline/mtr build/check/
(cd build/check/rail && bash replay.sh && python3 profile.py)
for report in protected.json links.json W1-piers.csv; do
  cmp "build/check/rail/$report" "docs/$report"
done
export MTR_JAR="$PWD/local/MTR-fabric-4.1.0-beta.2+1.21.4.jar"
bash pipeline/mtr/run.sh all "$PWD/build/stage"
python3 pipeline/mtr/verify.py build/stage --jar "$MTR_JAR" --civil build/check/rail
```

`pipeline/world/write.py --all` 可生成全图。铁路版需要依次传入四个 `--overlay`，对应 `build/check/rail/` 中的 `R0-mtr.csv.gz`、`C2-mtr.csv.gz`、`W1-mtr.csv.gz` 和 `pipeline/mtr/nodes.csv`。保留相同参数运行 `verify.py`。向副本添加线路数据库、导览、站台菜单、兼容配方及听泉北修订，涉及 `mtr/`、`tour/`、`platforms/`、`recipes/` 和 `edge/` 各阶段。只有新生成的副本需要施工，发布版已包含修订。

可对发布版的听泉北台缘单独重放接近车门的坐标样本。

```sh
unzip -p "$PACK" overrides/saves/Lushan-Rail/region/r.-1.-9.mca > build/hearing-spring.mca
python3 pipeline/edge/audit.py --region build/hearing-spring.mca
```

本次开源整理复核了模组、整包重装配、三块样区、土建与 MTR 离线调度。没有从地理原始文件开始重新生成整张图。完整工程仍需各阶段输入和人工验收，发布版的一致性以[验证记录](TESTING.md)为准。
