# Skara 树墩 0x0E57 · 自然树皮 v2

素材版本 `0E57-bark-v2`，生成方法 `fixed-canvas-v1`，离线候选。

[4× 成品](0E57.png) · [浅底对照](comparison-light.png) · [深底对照](comparison-dark.png) · [生成与版本记录](generation.json) · [合成参数](fixed-canvas.json)

新母本按源图位置重画，树皮保留连续宽面和少量纵向浅沟。切面年轮像木纹线，裸根和木屑按木纤维方向取样。对照从左到右为原图、树皮 v1 和树皮 v2。

从仓库根目录按记录重建。

```sh
python3 tools/bake-stump-fixed-canvas-review.py \
  ../UO-Memento/art/skara-resource-catalog/png/static-0E57.png \
  art/skara-static-stump-bark-review/0E57.png \
  art/skara-static-stump-bark-v2-review \
  --prior-label 'Bark v1 offline HD'
```
