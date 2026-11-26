# 0x003D 龙侧向步行 · 斑点修整

`5.0.0-walk-review.2` 提供完整十帧的 2×、4× 离线候选。

第 05 帧腿部的灰斑来自配准把母图中的浅粉色采样到红鳞上，再和上一版的深色局部混合。此版在原帧明确为红鳞的内部区域用邻近的有效红鳞替换异常颜色，并压低混合后残留的灰暗点。重建时使用本目录的两张姿势板和 [原生成记录](../dragon-walk-repaint-review/masters/prompts.json)。

[原色动态对照](walk-game-size.gif) · [Hue 2944 动态对照](walk-game-size-hue-2944.gif) · [逐帧清单](manifest.json)
