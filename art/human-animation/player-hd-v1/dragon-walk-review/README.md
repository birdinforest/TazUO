# 龙 0x003D 的侧向步行样片

状态为已批准。范围为未骑乘龙的步行动作组 0、存储方向 2、原始连续 10 帧。方向 2 对应朝左的绘制姿势，朝右可沿用客户端镜像。已批准的 PNG 随后原样纳入 [0x003D 完整离线评审包](../dragon-003d-full-review/README.md)。

母图的原始生成提示词、帧配准原理和后续补画模板见 [HD 动画帧制作指南](../../../../docs/hd-animation-frame-production.md)。

- [同尺度对照](comparison.png)按原版、第三版、候选稿并排展示底色及离线 Hue 2944。
- [底色循环](walk-base-color.gif)和 [Hue 2944 循环](walk-hue-2944.gif)以 100 ms 每帧预览。游戏内速度由客户端决定。
- [用户提供的透明母图](reference-master.png)保留未经配准的文件。`frames-4x/` 为高清评审母稿，`frames-2x/` 为同一配准动作的 2× 档。[逐帧清单](review-manifest.json)记录帧索引、中心、尺寸和母图权重。
- 依照[静态精灵重绘指引](../../../../docs/skara-hd-static-sprite-guide.md)先存档、检查透明母图、按原图配准，再在同屏尺度对照。用眼睛、翼骨、爪尖和尾尖等地标对齐母图与第 0 帧，再沿源图动作从首尾两个方向追踪材质。腿部遮挡及新露出的弱匹配区域混用第三版。母图权重是可见区域的平均混合系数，约为 83% 到 93%。
- 将 4× 和 2× alpha 各自缩回原分辨率后，逐帧的可见轮廓与源帧一致。保留各帧原裁框、锚点与顺序。透明像素的 RGB 清零。对照已离线生成，候选稿尚未接入游戏。

从 TazUO 根目录复建。输入需要工作区中的源帧、第三版归档、用户母图和本地调色板。

```sh
python3 tools/human-animation/bake-dragon-walk-review.py \
  art/human-animation/player-hd-v1 \
  art/human-animation/player-hd-v1/dragon-walk-review \
  '../UO-Memento/Client/Data Files/hues.mul'
```
