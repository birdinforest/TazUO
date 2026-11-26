# `0x1718` 巫师帽 · 画格动画帧

版本 `2.0.1-painted-board-edge-motion.1`。本轮采用[“画格动画帧”标准](../../../docs/hd-animation-frame-production.md#制作方式名称与开工确认)：先按每个原姿势绘制高清画格，再从对应画格切取 RGB，修整并套原帧透明轮廓，输出 4× 与 2× 动画帧。已覆盖 `anim.mul` 中全部 35 个动作组、五个方向槽，共 1,050 帧。物品 GraphID、目录和 PNG 前缀保持 `0x1718`；客户端运行时查询 ID 是 `0x0199`。

## 输入与绘制

- [`source/`](source/) 保存从 UO-Memento 客户端导出的 1,050 张原帧及尺寸、锚点清单；[`source-provenance.json`](source-provenance.json)记录客户端文件校验值。
- [`masters/0x1718-hat.png`](masters/0x1718-hat.png) 是银灰软毡、皮带和扣件的风格母本。66 张 4×4 原姿势板在 [`boards/source/`](boards/source/)；66 张 ImageGen 实际绘出的对应板在 [`boards/painted/`](boards/painted/)，最后一板为十格。格坐标、帧号及输入 SHA 见 [`board-plan.json`](board-plan.json)；实际提示词、生成文件与画板 SHA 见 [`generation-log.json`](generation-log.json)。
- [烘焙脚本](../../../tools/human-animation/bake-hat-painted-boards.py)只从**当前姿势画格**取可见颜色。原帧提供轮廓、透明孔洞、尺寸、锚点、有限的结构明暗和棕色皮带材质区域。生成画格没有覆盖到原轮廓的零星像素，由同格同材质画色补足；蓝色背景伪影被排除。每张画板使用一个受限明度系数衔接相邻画板，逐帧记录在清单中。预遮罩图见 `0x1718/stages/pre-mask-4x/`。
- [`0x1718/manifest.json`](0x1718/manifest.json) 保存逐帧画板来源、直接绘画覆盖率、同格补齐比例、明度系数、4×/2× 文件和锚点。4× 是母稿，2× 从 4× 的同帧颜色延展、低通滤波、面积采样得到；透明度仍以源帧轮廓为准。第 001 板的侧向步行画格经过[局部重绘](boards/candidates/0x1718-paint-001-temporal-retouch.png)，原板存于[旧版归档](versions/v2.0.0-strong-source-shading/0x1718-paint-001-original-board.png)。

## 对照与校验

[原版／程序化旧版／画格新版静态对照](review/original-procedural-painted.png)、[客户端 2× 密度样帧](review/2x-runtime-sample.png)、[全动作交互评审](0x1718/review.html)，动态样片：[侧向步行](0x1718/previews/walk-side.gif)、[转向](0x1718/previews/turn-side.gif)、[帽檐翻折](0x1718/previews/bend-side.gif)、[站立](0x1718/previews/stand-side.gif)。交互评审另包含 Hue 2944 的离线着色对照。

### 边缘与侧向抖动修复

[修复前后静态对照](review/edge-before-after.png)与[同相位动态对照](review/walk-before-after.gif)使用归档的 `2.0.0` 和当前 `2.0.1` 逐帧合成。检查同序列无损 PNG 后确认条纹已经存在于成片帧中，GIF 调色板量化只增加少量色差，不是主因。旧烘焙把源图极暗描边的亮度乘到板绘颜色，最低仅保留 8% 明度；逐帧变化的旧描边因此成为黑边和闪跳的主要来源。第 001 板的侧向毡布细纹也有逐格漂移，局部重绘降低了这部分变化。

现将源亮度限制为内部的弱结构信号，在轮廓附近渐隐；同帧板绘颜色延展到透明边以便 2× 缩小时滤波，并在 4× 到 2× 之间使用 `σ=0.8` 的低通。修复没有改动原帧 alpha、裁框、锚点或 GraphID。[全包审计](review/edge-motion-audit.json)显示 4× 边缘暗像素占比从 17.45% 降至 0.85%，侧向步行相邻帧高频变化从 33.70 降至 23.14（约降 31%）。这是离线度量；其他独立画格可能仍有细纹跳动，需在后续评审时逐动作检查。

### 侧向步行 2× 缩小测试

`2.0.1` 的 2× 边缘还有明显锯齿。原因是颜色经过滤波，alpha 却被单独缩小为原版 0/255 硬轮廓；侧向步行 10 帧的 2× PNG 中没有一个半透明边缘像素。[测试脚本](../../../tools/human-animation/test-hat-side-resize.py)直接以既有 4× RGBA 成片为输入，让 Pillow 在预乘 alpha 空间用 Bicubic 和 Lanczos 对颜色与透明度一起缩小，不重新填补或重绘像素。

[第 00 帧深浅背景边缘对照](review/side-resize-test/frame-00-edge-comparison.png)、[10 帧无损 APNG 动态对照](review/side-resize-test/walk-side-comparison.apng)、[GIF 兼容预览](review/side-resize-test/walk-side-comparison.gif)及[逐帧来源与指标](review/side-resize-test/test-manifest.json)均已保存。Bicubic 在 10 帧中产生 1,928 个半透明边缘像素，内部细节响应由当前 19.20 提高到 27.16，相邻帧高频变化为 20.27（当前为 19.27）；Lanczos 分别为 2,974、30.28 和 21.87。Bicubic 在该尺寸上的边缘振铃较少，时序变化更接近当前版，因此作为优先试验方案。数字仅用于同一序列内比较，最终视觉效果见静态和动态样片。

此次**只制作离线侧向步行测试**：`review/side-resize-test/bicubic/` 与 `lanczos/` 各有十张以 GraphID 命名的 2× 帧。当前 1,050 帧生产包与客户端运行包仍为 `2.0.1`，尚未用试验帧覆盖；后续确定方案后再批量替换并做实机检查。

离线审计通过：66 张画板对应全部 1,050 个目标姿势；平均直接画格覆盖率 90.3%，最低 67.9%；未检测到蓝色生成伪影进入 4× 可见区域。全部 4× alpha 与原帧放大结果相同，2× 逐张由 4× 派生，裁框和锚点一致。整板明度校准后，相邻画板边界帧的平均 RGB 差异第 95 百分位约由 50 降至 28；大幅转向帧仍会随原动作发生明暗变化。抽样检查了侧向、转向、翻折和低覆盖帧。修复版已导入 GraphID 运行包，运行包及 Debug 构建副本均通过 3,860 帧校验，客户端 Debug 构建成功。按用户要求，没有进入游戏审查；实机 Hue 与装备遮挡仍待后续实机验证。

```sh
python3 tools/human-animation/plan-hat-painted-boards.py \
  art/human-animation/equipment-0x1718-painted-v2
# 按 board-plan.json 的源姿势板与母本绘制并保存全部 66 张 painted board
python3 tools/human-animation/bake-hat-painted-boards.py \
  art/human-animation/equipment-0x1718-painted-v2
python3 tools/human-animation/validate-hat-painted-boards.py \
  art/human-animation/equipment-0x1718-painted-v2
python3 tools/human-animation/audit-hat-edge-motion.py \
  art/human-animation/equipment-0x1718-painted-v2
python3 tools/human-animation/test-hat-side-resize.py \
  art/human-animation/equipment-0x1718-painted-v2
python3 tools/human-animation/install-graphid-hd-pack.py \
  art/human-animation/equipment-0x1718-painted-v2 \
  art/human-animation/graphid-hd-runtime 0x1718
python3 tools/human-animation/validate-graphid-hd-pack.py \
  art/human-animation/graphid-hd-runtime
dotnet build src/ClassicUO.Client/ClassicUO.Client.csproj -c Debug --no-restore
```

本次安装只替换运行包的 `0x1718` 条目；原龙、长袍、武士刀条目保持原样。
