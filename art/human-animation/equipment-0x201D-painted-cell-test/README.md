# 0x201D 画格测试

方式：画格动画帧，按 [Grok 工作副本](../../../docs/grok-hd-animation-frame-production.md)。画布 1024×1024，每格等于该源帧裁框的 4 倍，按源清单顺序排入。本板 34 格：步行组 `0`，方向 `0` 的 10 帧、方向 `1` 的 10 帧、方向 `2` 的 10 帧、方向 `3` 的前 4 帧。下一格放不进画布，底部留白。格坐标在 [`board-plan.json`](board-plan.json)。

源板：[`boards/source/0x201D-board-000-white.png`](boards/source/0x201D-board-000-white.png)。

第一张绘制把部分斜向和侧向画成了正面，已弃用：[`boards/painted/0x201D-board-000-v1.jpg`](boards/painted/0x201D-board-000-v1.jpg)。

重绘后的当前画板：[`boards/painted/0x201D-board-000-v2.jpg`](boards/painted/0x201D-board-000-v2.jpg)。提示词在 [`prompt-board-v2.txt`](prompt-board-v2.txt)。提示词里写了每行十帧，实际排版是 9、9、8、8 格，以 `board-plan.json` 为准。抽样里朝向还在，腰带是原帧那种素带，没有宝石扣和开襟。袖长和裙摆相对源轮廓仍有出入，尚未套源蒙版，也还没有导出 2×。

此前的单格试验 [`0x201D-g00-d0-f04-cell.png`](0x201D-g00-d0-f04-cell.png) 保留作对照。那一格把母本的宝石腰带和开襟画进了正面步行帧，后续画格不再沿用。

| 项 | 值 |
| --- | --- |
| 物品 | 吸血鬼长袍 `0x201D`，运行时动画 ID `0x01A4` |
| 动作 | 步行，动作组 `0`，方向槽 `0`（面向镜头的正面） |
| 帧 | `04`。十帧里这一帧裙摆中心最偏，迈步最清楚 |
| 源帧 | `equipment-0x201D-0x1718-0x13FF-v1/source/0x201D/group-00/direction-0/frame-04.png`，27×56，锚点 `(13, -6)` |
| 材质母本 | `equipment-0x201D-0x1718-0x13FF-v1/masters/0x201D-robe.png`，SHA-256 `146be3817644029eb8c0d274ddf4306dd49a0619d4f94c2ad5aeb85f8f919003` |
| 选用画格 | [`0x201D-g00-d0-f04-cell.png`](0x201D-g00-d0-f04-cell.png)，720×1280 RGBA，SHA-256 `4f7d5c147d35c10d5c3959a6ff1303b9bf14c8eb3a189c80dd54862adf36b991` |
| 对照 | [`review-g00-d0-f04.png`](review-g00-d0-f04.png) |
| 选用提示词 | [`prompt-v4.txt`](prompt-v4.txt) |

白底由边缘连通的近白像素去掉，透明像素 RGB 为 0。画格颜色来自这次绘制；源帧只提供姿势和轮廓。

## 这一张看到的结果

正面、空领口、银灰织纹、藤蔓刺绣和镶暗红宝石的腰带已经画出来。和源帧第 04 格并排时，袖子仍偏长，裙子更宽，下摆的左摆不够，前襟还留着一条暗缝。按画格规则，这张还不能切成动画帧。

## 尝试

1. 整张母本加姿势：画成了母本的侧身站立长袍。
2. 材质局部加白底姿势：改成正面，裙子仍是宽摆开襟。
3. 灰色剪影加材质局部：剪影留在袍子外面，没有被当成轮廓。
4. 用第 2 张的材质，按剪影收形状：得到当前这张。袖长和裙摆仍未锁进第 04 帧。
