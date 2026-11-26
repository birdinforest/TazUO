# 0x003D 侧向步行 · 全图细节修复

`5.0.0-walk-review.4`，源动作组 0、方向槽 2、帧 00–09。各有 2× 与 4× PNG。本版为离线评审候选。

[同尺寸原色对照](walk-game-size.gif) · [同尺寸 Hue 2944 对照](walk-game-size-hue-2944.gif) · [放大动态对照](walk-enlarged.gif) · [第 05 帧全图](frame-05-full-comparison.png)

四栏依次为原始、去斑前的 `.2`、范围较宽的去斑稿 `.3`、细节修复稿 `.4`。各栏共用源动画锚点和时间，每帧 100 ms。

自动对比包含全图和六个区域的两档细节响应，以及全身红鳞和近侧腿的异常色差计数。选用 0.52 母图细节权重的候选。详见[逐帧测量](detail-audit.json)、[输出清单](manifest.json)及[制作指南](../../../../docs/hd-animation-frame-production.md#5-灰斑诊断与全图细节回归检查)。姿势板沿用[先前的生成输入及提示词](../dragon-walk-repaint-review/masters/prompts.json)。

区域门槛以十帧平均值计算。逐帧复核中，头嘴、颈部、躯干、腿爪和翼区的最低响应仍达到 `.2` 的 98%。尾端单帧的最低细纹响应为 95.3%。

从仓库根目录重建。

```sh
python3 tools/human-animation/bake-dragon-walk-detail-review.py \
  art/human-animation/player-hd-v1 \
  art/human-animation/player-hd-v1/dragon-walk-detail-review \
  '../UO-Memento/Client/Data Files/hues.mul'
```
