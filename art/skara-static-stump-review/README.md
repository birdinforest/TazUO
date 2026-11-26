# Skara 树墩 0x0E57 · 源轮廓高清样片

[4× RGBA 成品](0E57.png) · [浅底对照](comparison-light.png) · [深底对照](comparison-dark.png) · [ImageGen 母本](painted-master.png) · [配准参数与结果](registration.json)

逻辑尺寸为 47 × 60，贴图为 188 × 240。绘制偏移按原图计算为 `(-1, -16)`。此离线样片提供底色及透明覆盖率。

用 16 倍最近邻放大的原素材约束结构，以现用高清图为材质参考。ImageGen 母本提供年轮、树皮、木纤维及木屑纹理。主体用薄板样条对齐切面后沿、切面前唇、年轮中心、根间凹口及各根根尖。九块木屑分别映射到源图的独立连通块。源色保留原先的材质明暗分布，母本提供纹理及色差。输出 alpha 从源图采样，在保持逻辑覆盖率的约束下收紧部分透明边缘。

在源裁框内缩回 47 × 60，并以 alpha ≥ 128 比较，现用高清版相差 427 像素，样片相差 0 像素。两份对照上排是 4 倍观察尺寸，下排是游戏逻辑尺寸。像素一致性指源尺寸的二值覆盖率，半透明边缘仍有 4× 亚像素覆盖。

从仓库根目录重建。

```sh
python3 tools/bake-stump-contour-review.py \
  ../UO-Memento/art/skara-resource-catalog/png/static-0E57.png \
  tools/skara-sources/statics/0E57.png \
  art/skara-static-stump-review
```

实际生成提示词见 [prompts.json](prompts.json)。
