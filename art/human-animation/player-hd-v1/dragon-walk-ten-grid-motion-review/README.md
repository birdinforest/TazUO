# 0x003D 十格原画 · 自由步态离线测试

`5.0.0-walk-ten-grid-motion.1`。十张原画来自[单张十格板](../dragon-walk-ten-grid-test/ten-grid-painted.png)，输出 2×、4× 各十帧。以画板姿势决定步态，透明裁框和锚点为此循环统一设置，未导入游戏。

[同尺寸三栏动态对照](walk-comparison.gif) · [放大动态对照](walk-comparison-enlarged.gif) · [逐帧清单与数据](manifest.json)

三栏从左到右为原切片、地面对齐、修整后。三组共用一个缩放比例，每帧 100 ms。横线代表同一地面高度。先从肩部与颈根估计身体位置。校准每帧最低的着地脚点时，将最多 5 个画板像素的竖直位移分配给脚爪附近的局部变形，减少整条龙的上下跳动。尾尖以 00–09 环状坐标平滑，只变形最外侧尾段，单轴最多 6 个画板像素。

尾尖试了 0、0.45、0.8 三个强度。选中 0.8 后，尾尖的循环二阶位移均方根由直接切片的 11.57 降到 6.00，09→00 的尾尖位移由 13.60 降到 6.71。竖直身体估计最大跨度从仅对齐地面的 14 降到 7。十帧均有一个最低着地像素落在同一高度。单脚脚掌的水平滑动和高光抖动仍请以动态对照验收。

本轮直接使用十格原画，局部几何变形通过预乘透明度重采样，头部、鳞片和翼膜沿用画板本身。新增图像生成调用为 0。

```sh
python3 tools/human-animation/animate-dragon-ten-grid.py \
  art/human-animation/player-hd-v1/dragon-walk-ten-grid-test/frames-cut \
  art/human-animation/player-hd-v1/dragon-walk-ten-grid-motion-review
```
