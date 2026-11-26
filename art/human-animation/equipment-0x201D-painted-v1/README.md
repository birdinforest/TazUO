# 0x201D 画格动画帧

物品 graphic `0x201D`（吸血鬼长袍），运行时动画 `0x01A4`。按画格动画帧制作：每一源姿势单独绘在 1024×1024 画板上，格宽高等于该帧源裁框的 4 倍，按源清单顺序排满。成片颜色只取该格绘制 RGB；源帧提供 alpha、裁框、锚点和受限结构明暗。

- 1050 帧，35 张画板。源图在 `boards/source/`，绘制图在 `boards/painted/`，排版在 `board-plan.json`。
- 共用提示词：`prompt-board.txt`。腰带和衣襟只保留源格里已经能看见的素带，不从外观母本带入宝石扣、绣纹或开衩。
- 4× 在 `0x201D/frames-4x/`，2× 在 `0x201D/frames-2x/`，套蒙版前在 `0x201D/stages/pre-mask-4x/`，逐帧来源在 `0x201D/manifest.json`。
- 整包最低直接板绘覆盖率 0.880。透明像素 RGB 为 0，4× alpha 与源帧最近邻 alpha 一致。
- 板 000 第一轮把侧向画成正面，第二轮按姿势锁定重绘后采用。板 029 第一轮袖口缺笔（最低覆盖 0.817），重绘一轮后该板最低 0.915；第一轮留在 `boards/painted/archive/0x201D-board-029-v1.jpg`。
- 同尺度对照：`review/walk-front-g00-d0.gif`、`review/walk-side-g00-d2.gif`，以及同一段的 Hue 2944 版本。`review/lowcov-g29-d4.gif` 是修补后的格斗姿势。

这批帧已装进 `graphid-hd-runtime`，版本 `1.1.2-fringe-color.1`，运行时动画 ID `0x01A4`，未启用 `worldEnabled`。正在运行的客户端要重新启动后才会读到新清单。
