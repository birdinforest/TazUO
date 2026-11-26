# 0x003D 与 0x0249 侧向步行、飞行高清动画 · v1 离线评审

本包仅制作方向槽 2 的首轮动作循环。`0x003D` 未骑乘龙包括组 0 步行和组 19 飞行；`0x0249` 骑乘龙包括组 0 飞行移动。每段 10 帧，共 30 个按原 GraphID 命名的源 PNG、30 个 2× PNG 和 30 个 4× PNG。此包尚未导入客户端，动画节奏和骑手叠层仍需实机验收。

## 原版与高清动态对照

| GraphID 与动作 | 底色同步动图 | Hue 2944 同步动图 | 代表静帧 | 逐帧清单 |
| --- | --- | --- | --- | --- |
| `0x003D` 步行 · 组 0 | [查看](0x003D/walk/0x003D-walk-original-vs-hd-2x.gif) | [查看](0x003D/walk/0x003D-walk-original-vs-hd-2x-hue-2944.gif) | [第 04 帧](0x003D/walk/0x003D-walk-compare-frame-04.png) | [清单](0x003D/walk/0x003D-walk-manifest.json) |
| `0x003D` 飞行 · 组 19 | [查看](0x003D/flight/0x003D-flight-original-vs-hd-2x.gif) | [查看](0x003D/flight/0x003D-flight-original-vs-hd-2x-hue-2944.gif) | [第 04 帧](0x003D/flight/0x003D-flight-compare-frame-04.png) | [清单](0x003D/flight/0x003D-flight-manifest.json) |
| `0x0249` 骑乘飞行 · 组 0 | [查看](0x0249/mounted-flight/0x0249-mounted-flight-original-vs-hd-2x.gif) | [查看](0x0249/mounted-flight/0x0249-mounted-flight-original-vs-hd-2x-hue-2944.gif) | [第 04 帧](0x0249/mounted-flight/0x0249-mounted-flight-compare-frame-04.png) | [清单](0x0249/mounted-flight/0x0249-mounted-flight-manifest.json) |

对照左右两栏按同一逻辑尺寸和原锚点排版，原版以最近邻放大 2×，新稿显示 2× 帧。每帧 100 ms 仅供离线比较；实机播放速度由客户端控制。另保存第 00、04、07 帧静态图。

## 原素材与动作身份

- `0x003D` 直接位于 `anim.mul`：步行槽 `6712`，飞行槽 `6807`。
- `0x0249` 在 `Bodyconv.def` 中为 `585 -1 -1 -1 221`，故实际帧是 `anim5.mul` 的动画 ID `0x00DD`、槽 `23367`。交付目录和每张 PNG 仍以 GraphID `0x0249` 命名。
- 本次从 `/Users/forrrest/projects/UO-Memento/Client/Data Files` 重新解码这些槽。`0x003D` 飞行与 `0x0249` 骑乘飞行的十帧 RGBA 像素完全相同，锚点不同。两套飞行交付共用同格板绘颜色，但分别记录原动作、锚点和 MUL 源块 SHA-256。

## 画板制作与合成

步行复用已按[标准流程](../../../docs/hd-animation-frame-production.md#当前标准流程--自动生成到交付)验收的[第 35 轮十格板样片](../player-hd-v1/dragon-walk-board-first-review/README.md)，逐帧 2× / 4× 文件保持原样，另复制到本包的 `0x003D` 路径。飞行从源帧排成三块 2×2 原坐标画板，用获批龙材质母图绘制每个目标姿势。[原画板、成片画板和实际提示词](0x003D/flight/boards/0x003D-flight-prompts.md)均留档。

飞行最终 RGB 取相应画格；源帧只控制透明轮廓、裁框、锚点和在板绘缺笔处选择同类材质颜色。没有将源帧或旧高清帧的 RGB 贴入飞行成片。十帧源轮廓内的直接板绘覆盖率为 **92.1%–98.1%**，其余从同格相应材质的近邻颜色补齐。每帧保留套蒙版前的 4× 画格采样，套蒙版后的成片是 `hd-4x/`；本轮没有另外施加结构明暗校正。由成片派生 `hd-2x/`。画板每格的有效绘画密度约为源帧 2×；4× 文件保留标准交付尺寸，近景细节仍应以游戏画面验收。

## 检查结果与限制

- 重新读取三个 MUL 槽，各 10 帧，顺序、原裁框和 `centerX`/`centerY` 已记录在清单。两档输出均逐帧校验尺寸与成比例锚点。
- 将两档 alpha 缩到源尺寸后，30 帧的二值轮廓均与原帧完全一致；全透明像素的 RGB 为零。`0x003D` 与 `0x0249` 的两组飞行高清图像逐帧一致，各自锚点仍不同。
- 已目视检查步行与飞行的第 00、04、07 帧同尺寸对照，以及 Hue 2944 第 04 帧。翼尖在动态画布中完整显示。其他帧也已输出为同步动图；细小翼钩、动作接缝和骑手叠层仍需慢速查看及实机确认。Hue 动图是从本地 `hues.mul` 生成的离线调色对照，不包含游戏照明。

从仓库根目录重建（需要 Pillow、NumPy、OpenCV）：

```sh
python3 tools/human-animation/bake-dragon-side-motion.py \
  '/Users/forrrest/projects/UO-Memento/Client/Data Files' \
  art/human-animation/player-hd-v1 \
  art/human-animation/dragon-side-motion-0x003D-0x0249-v1
```
