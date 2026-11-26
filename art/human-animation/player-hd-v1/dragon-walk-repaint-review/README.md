# 0x003D 龙侧向步行重绘

`5.0.0-walk-review.1` 覆盖源动作组 0、存储方向 2、帧 00–09。交付 10 张 2× PNG、10 张 4× PNG 和两份动态对照。

- [原色动态对照](walk-game-size.gif)与 [Hue 2944 动态对照](walk-game-size-hue-2944.gif)采用同一个世界逻辑尺寸和动画锚点。四栏从左到右为原始帧、上一版高清、新版 2×、新版 4×。预览每帧 100 ms。
- [逐帧清单](manifest.json)记录原动作索引、两档裁框及中心偏移和采用的姿势母图。[4× 第 05 帧](frames-4x/frame-05.png)适合单独观察龙角、爪尖和翼骨。
- [ImageGen 提示词](masters/prompts.json)记录两张姿势板的对应帧。输入为独立的原始姿势和[图 3 方形母图](../dragon-walk-review/reference-master-square.png)。

独立重绘 00、01、02、03、05、06、07、08 八个姿势，重点处理头角、两侧趾爪、翼骨及远侧腿露出的部位。其余两个姿势使用相邻母图的双向光流配准，帧 09 同时参考帧 08 与循环首帧。遮挡或配准置信度较低的位置混合上一版的纹理与色块。

本轮直接保留原动画的透明覆盖率，用源轮廓约束爪尖和脚点。超过原轮廓的角尖或趾爪形状会被裁掉。2× 由同一套 4× 重绘帧缩得，动态对照以游戏逻辑像素输出。染色对照使用本地调色板。

此版本仅供离线验收。重建命令从仓库根目录运行。

```sh
python3 tools/human-animation/bake-dragon-walk-repaint.py \
  art/human-animation/player-hd-v1 \
  art/human-animation/player-hd-v1/dragon-walk-repaint-review \
  '../UO-Memento/Client/Data Files/hues.mul'
```
