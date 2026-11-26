# 钱袋 0x0E76 · Grok 高清底色 v3

[4× 候选](0E76-v3.png) · [浅底对照](comparison-light.png) · [深底对照](comparison-dark.png) · [核验](verification.json)

原版 `static-0E76.png` 为 44 × 30，不透明钱袋落在 `(15, 1, 14, 17)`。目标画布 176 × 120，绘制偏移 `(0, 14)`。运行时的上一版底色留在 `0E76-previous.png`，本次没有替换 `SkaraHD/0E76-albedo.png`。

## 生成

工具是本会话的图像生成。费用和模型版本未披露。参考图只用原版不透明区域的 24 倍最近邻放大 `source-nn-tight.png`。源 RGB 只用于外形、明暗方向和金结位置，不混入成品颜色。提示词结构与竖琴 v2 相同，地标换成闭合束口和小金结。

- v1 见 [prompt-v1.txt](prompt-v1.txt)。母本 [grok-v1-master.jpg](grok-v1-master.jpg) 为 864 × 1152 白底 JPEG，画成开口布袋并多出垂绳，未采用。
- v2 见 [prompt-v2.txt](prompt-v2.txt)。母本 [grok-v2-master.jpg](grok-v2-master.jpg) 仍是开口，未采用。
- v3 见 [prompt-v3.txt](prompt-v3.txt)。母本 [grok-v3-master.jpg](grok-v3-master.jpg) 同为 864 × 1152 白底 JPEG。袋口闭合，金绳收成小结。选这张做底色。

## 合成

`build.py` 去掉白底，把前景包围盒一次 Lanczos 采样到 56 × 68，贴到 4× 不透明包围盒。最终 alpha 是原版 alpha 的整数 4× 最近邻，全透明像素 RGB 为 0。原版金像素只提供位置，亮金和暗金取自母本金绳。缺色从邻近布色补上，共 188 像素，平均距离 1.6，最远 5.8 像素。

自动合成约 0.1 秒。没有手绘。

## 核验

读回 `0E76-v3.png`：176 × 120、8-bit RGBA。alpha 与原版 4× 遮罩逐像素一致。缩回 44 × 30 后，`alpha ≥ 128` 的轮廓差为 0。透明像素没有残留颜色。

## 软边重导出

v3 把上一版底色的 119 级 alpha 收成二值，边缘变成阶梯。v4 不再生成母本，仍用 `grok-v3-master.jpg`。遮罩改走 `tools/skara_sprite_alpha.py`：上一版被判为软边，176 × 120 原样复制，119 级 alpha 与上一版逐像素一致。全透明像素 RGB 为 0。羽化边上的颜色从母本邻近像素补上，230 像素，平均距离 1.6。

[v4](0E76-v4.png) 是当前候选。v3 保留作硬边对照。
