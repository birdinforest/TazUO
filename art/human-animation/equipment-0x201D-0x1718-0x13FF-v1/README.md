# 0x201D、0x1718、0x13FF 装备动画高清包

版本：`1.0.0-equipment-board.1`，**程序化试验包，未达到[画格动画帧标准](../../../docs/hd-animation-frame-production.md#制作方式名称与开工确认)的视觉质量要求**。本包保存原帧、材质母本、程序生成的画板、4× 母稿、2× 导入帧和原版对照。2026-11-26 曾将三个物品安装到独立 [GraphID 运行包](../graphid-hd-runtime/)；`0x1718` 现已由[实际绘制画格的新版](../equipment-0x1718-painted-v2/)替换，长袍与武士刀仍使用本试验版。按当时任务要求仅做离线检查与构建。后续反馈指出素材明显缺乏龙画格的细节。

| 物品 | 物品 GraphID | 客户端动画 ID / `runtimeGraphic` | 原帧 / 4× / 2× |
| --- | --- | --- | --- |
| 吸血鬼长袍 | `0x201D` | `0x01A4` | 1,050 / 1,050 / 1,050 |
| 巫师帽 | `0x1718` | `0x0199` | 1,050 / 1,050 / 1,050 |
| 武士刀 | `0x13FF` | `0x0273` | 1,050 / 1,050 / 1,050 |

原帧来自 UO-Memento 客户端 `anim.mul`，物品到动画 ID 的关系来自 `tiledata.mul`；原始文件 SHA-256 和装备转换表检查记录在 [`source-provenance.json`](source-provenance.json)。原帧和逐帧裁框、中心锚点见 [`source/`](source/) 与 [`source-manifest.json`](source/source-manifest.json)。原版有六张透明的武士刀占位帧，高清包照样保留透明帧。

## 制作方式

三张透明 ImageGen 材质母本在 [`masters/`](masters/)。它们分别指导银灰织物、软毡与皮带、刀身钢与棕色柄材。每个原姿势各占一格，画格在 [`boards/source/`](boards/source/) 和 [`boards/painted/`](boards/painted/)；位置及源图校验值在 [`board-plan.json`](board-plan.json)。[生成脚本](../../../tools/human-animation/paint-equipment-graphid-boards.py)对每格独立进行程序化绘制：使用新调色板与织纹、折光、刃口笔触；原帧只限定姿势、材质区域、结构明暗、裁框、alpha 和锚点。它没有把原始或旧版高清 RGB 贴入成片。画格颜色先绘在原透明边外一圈，再套回原 alpha；4× 缩至 2×。完整参数及输入 SHA 在 [`run-manifest.json`](run-manifest.json)。

**流程偏差：**只有三张材质母本由 ImageGen 绘制。其余 3,150 个姿势的 RGB 在脚本的 `paint_cell()` 中以固定调色板、原帧亮度和周期纹理计算，然后才拼入 `boards/painted/`。画板不是先由生成工具按原姿势绘出，再切格、修整和烘焙；所以不能将 3,150 张称为符合第 35 轮标准的新画格。尺寸、锚点、透明度和 RGB 溯源检查能通过，但这些检查没有衡量绘画细节或材质连续性。正确重做应先为代表动作逐帧绘制实际画格，视觉通过后扩展全范围，失败帧单独重绘，再从对应画格制作 4×、2× 帧。

## 对照与验收

[三件物品的原版与高清样帧](review/three-item-original-vs-hd.png)、[五组动作并排图](review/all-equipment-original-vs-hd.png)，以及侧向动作 GIF：[长袍](review/0x201D-g00-d2-original-vs-hd.gif)、[帽子](review/0x1718-g00-d2-original-vs-hd.gif)、[武士刀](review/0x13FF-g00-d2-original-vs-hd.gif)。对照使用原动画中心锚点，每一侧使用同一像素密度。

离线校验覆盖 3,150 帧和 151 张画板，核对 GraphID 文件名、原裁框与锚点、4× 原 alpha、可见 RGB 的对应画格来源，以及 2× 从 4× 派生。运行包校验覆盖现有五个 GraphID 的 3,860 帧、7,720 张 PNG；Debug 客户端构建成功，构建副本逐文件校验成功。实机 Hue、分层遮挡和视觉接受度未验收。

```sh
python3 tools/human-animation/paint-equipment-graphid-boards.py \
  art/human-animation/equipment-0x201D-0x1718-0x13FF-v1
python3 tools/human-animation/validate-equipment-graphid-boards.py \
  art/human-animation/equipment-0x201D-0x1718-0x13FF-v1
python3 tools/human-animation/make-equipment-graphid-review.py \
  art/human-animation/equipment-0x201D-0x1718-0x13FF-v1
python3 tools/human-animation/install-graphid-hd-pack.py \
  art/human-animation/equipment-0x201D-0x1718-0x13FF-v1 \
  art/human-animation/graphid-hd-runtime 0x201D 0x1718 0x13FF
python3 tools/human-animation/validate-graphid-hd-pack.py \
  art/human-animation/graphid-hd-runtime
dotnet build src/ClassicUO.Client/ClassicUO.Client.csproj -c Debug --no-restore
```

导入帧的目录和文件名均保留原物品 GraphID，例如 `0x201D/frames-2x/group-00/direction-2/0x201D-g00-d2-f00.png`。运行时通过清单的 `runtimeGraphic` 查询实际装备动画 ID；以后新增物品按相同规则生成新目录和清单，无需把 GraphID 写死在加载器里。
