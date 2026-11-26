# Skara 树墩 0x0E57 · 自然树皮

素材版本 `0E57-bark-v1`（补记），生成方法 `fixed-canvas-v1`。

[4× 成品](0E57.png) · [浅底对照](comparison-light.png) · [深底对照](comparison-dark.png) · [两次实际提示词](prompts.json) · [合成参数](fixed-canvas.json)

目标为树皮仍完整贴附、切面可辨识的旧橡木树墩。本次把树皮、切面、裸根和散落木屑作为四种表面处理。树皮仅保留少量纵向浅沟和连续的宽面。年轮集中在切面。裸根沿走向保留细木纤维。散落木屑各自保留源位置和外形。

首次使用放大原图作为固定坐标输入，去掉密集翘皮。复修从[首轮母本](first-painted-master.png)出发，保留安静的树皮，补画切面年轮、裸根细纤维和散落木片。采用[复修母本](fixed-canvas-master.png)，在完整画布上按同坐标采样，不使用地标变形。原图负责结构、主明暗和 alpha。

新版和上一版的 4× alpha 逐像素相同。两版缩回 47 × 60 后，`alpha ≥ 128` 遮罩与源图相差 0 像素，保留主体和九块独立木屑。4× 样片固定树皮区域的平均亮度细纹响应由 14.56 降至 7.99，切面区域由 15.96 降至 12.12。该值用高斯 `σ=0.6` 与 `σ=2.7` 的亮度差绝对值衡量，采样区域按 4× 像素为树皮 `x=68:129, y=61:109`、切面 `x=66:123, y=14:43`，区间右端不含。数值用于确认纹理收敛，外观以双底色对照为准。

从仓库根目录重建。

```sh
python3 tools/bake-stump-fixed-canvas-review.py \
  ../UO-Memento/art/skara-resource-catalog/png/static-0E57.png \
  art/skara-static-stump-fixed-review/0E57.png \
  art/skara-static-stump-bark-review \
  --prior-label 'Previous fixed canvas HD'
```

本次是离线底色样片。[静态精灵标准流程](../../docs/skara-hd-static-sprite-guide.md)。
