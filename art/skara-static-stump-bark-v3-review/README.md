# Skara 树墩 0x0E57 · 自然树皮 v3

素材版本 `0E57-bark-v3`，生成方法 `fixed-canvas-v1`，离线候选。

[4× 成品](0E57.png) · [浅底对照](comparison-light.png) · [深底对照](comparison-dark.png) · [生成记录与实际提示词](generation.json) · [合成参数](fixed-canvas.json)

本轮在 v2 的材质布局上提高细节密度。提示词要求切面采用清楚的早材和晚材纹线，裸根与木屑按纤维方向绘制。树皮保留宽面，在少数连续的纵沟加入窄的高光与暗边。母本进入同一固定画布，从源资源继承结构、主明暗和 alpha。

从仓库根目录重建。

```sh
python3 tools/bake-stump-fixed-canvas-review.py \
  ../UO-Memento/art/skara-resource-catalog/png/static-0E57.png \
  art/skara-static-stump-bark-v2-review/0E57.png \
  art/skara-static-stump-bark-v3-review \
  --prior-label 'Bark v2 offline HD'
```
