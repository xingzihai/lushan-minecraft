# 庐山 · 寸景与云中铁道

**Minecraft Java 1.21.4 · Fabric · 单人试验版**

从牯岭街茶庄下到地下站，坐 R0 到花荫巷，再换乘 W1 越过树冠，沿听泉北、如琴湖南岸一路到花径东。喜欢自己造景的话，可以拿起寸景的编辑工具，给一段石阶补边，或者把茶庄门前的木构件转个方向。

[下载 HMCL 整合包](https://github.com/xingzihai/lushan-minecraft/releases/tag/v0.3.0-alpha.1-rail.1) · [安装与备份](docs/INSTALL.txt) · [站点与步行入口](docs/RAIL.md) · [源码构建](docs/BUILD.md) · [实测与限制](docs/TESTING.md)

| 三叠泉独立样区 | R0 试乘 |
| --- | --- |
| ![三叠泉实机画面](docs/sandiequan.png) | ![列车经过地下站台](docs/train.png) |

## 上山

1. 在 Releases 的 Assets 中下载 **`Lushan-Cunjing-Rail-1.21.4.mrpack`**，约 298 MiB。保留原扩展名，直接拖入新版 HMCL。GitHub 自动生成的 Source code 压缩包供开发使用。
2. 新建独立实例，使用 64 位 Java 21。安装时需要联网下载游戏、Fabric 与 MTR。内存充足时建议分配 6 GiB，视距从 5 区块开始。
3. 进入「单人游戏」并选择「庐山 · 寸景　云中铁道」。出现实验性世界提示时先备份。提示缺少注册表或数据包加载失败时请退出核对依赖，避免用安全模式保存。
4. 按 T 输入 `/function lushan:trains`，选择「牯岭街 · 去花荫巷」。在台缘内等候，车停稳开门后步行上车。行驶中请勿传送。

| 游戏指令 | 用途 |
| --- | --- |
| `/function lushan:tour` | 打开 36 个游览落点 |
| `/function lushan:trains` | 选择 15 个候车与到站位置 |
| `/function lushan:guide` | 补领游览手记 |
| `/function lushan_quarters:tools` | 补领微格编辑工具 |

**存档需要配套数据。** 请退出游戏后备份整个实例，尤其是 `saves/Lushan-Rail`、`config/lushan/terrain.lq` 和 `mods`。乘车详图在实例内的 `Lushan/Rail-Guide.html`。试玩进度与原 4∶1 主档独立。

## 三条游戏线路

| 线路 | 站序 | 计划间隔 |
| --- | --- | --- |
| R0 牯岭环线 | 牯岭街 → 花荫巷 → 牯岭街 | 4 分钟 |
| C2 通勤线 | 索道上站 ↔ 花荫巷 ↔ 牯岭街 | 9 分钟 |
| W1 花径听泉线 | 花荫巷 ↔ 听泉北 ↔ 如琴湖南岸 ↔ 花径东 | 14 至 15 分钟 |

![W1 纵断面，轨面从花荫巷的 1112 米降到花径东的 1045 米](docs/w1-profile.svg)

线路按游戏内地形设计。W1 用 59 组桥墩抬高轨面，以减少沿线树木改动。查看[站台坐标](docs/stations.csv)和[桥墩表](docs/W1-piers.csv)。

## 地图与编辑

原工程沿三个方向都按每米四格造景。寸景把每个立方米的 64 个原方块位置映射为边长 **25 厘米** 的微格，人物和列车保持正常尺寸。单一材料可以整格存储，混合材料从分区文件读取。保留原有预建区域，未测绘位置没有自动补景。微格分辨率只描述游戏内细节，地形的定位和高程精度受原始数据所限。

- [`mod/`](mod/) 提供寸景 0.3 的编辑、显示、碰撞和存储代码。
- [`legacy/scale4/`](legacy/scale4/) 保存早期山体、植被、建筑、步道和溪谷的生成代码。离线地理输入及冻结造景数据另见 [构建说明](docs/BUILD.md)。
- [`pipeline/`](pipeline/) 收录图集转换、存档写入、铁路施工、MTR 排班和站台检查工具。
- [`pack/`](pack/) 包含整合包清单、[整包 SHA-256](pack/SHA256SUMS) 和逐文件摘要。

**当前限制**　W1 已有实际试乘记录，仍存在乘客登记与到站抖动问题。固定座位、多人同步和长时间运行尚未验证。密集地形可能明显掉帧。请先阅读[测试记录](docs/TESTING.md)和[后续计划](docs/ROADMAP.md)。

## 参与和授权

反馈问题时请附游戏与模组版本、坐标、线路方向、复现步骤，以及删去个人信息后的相关日志片段。修改地形时请提供同机位前后对照，并说明对现有建筑、步道与存档的影响。

原创代码采用 [MIT](LICENSE)，原创地图和素材采用 [CC BY 4.0](LICENSE-ASSETS.md)。第三方内容保留原许可，详见[地理数据署名](docs/GEO-CREDITS.txt)和[第三方说明](LICENSE-ASSETS.md#第三方内容)。

本项目为非官方玩家创作，与 Mojang 或 Microsoft 无关联。

*An unofficial Mount Lu recreation for Minecraft Java, with editable quarter blocks and three custom MTR routes.*
