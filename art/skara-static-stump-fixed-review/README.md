# Skara 树墩 0x0E57 · 固定画布试做

[4× RGBA](0E57.png) · [浅底对照](comparison-light.png) · [深底对照](comparison-dark.png) · [新母本](fixed-canvas-master.png) · [实际提示词](prompts.json)

对照从左到右依次为原图、上一版地标配准、本次固定画布。上排显示 4× 像素，下排是 47 × 60 逻辑尺寸。样片供离线评审。

## 制作与验收

1. 第一输入是 16 倍最近邻源图，约束画布与切面、树皮、根隙、木屑的位置。第二输入是上一轮生成的高清母本，只提供材质要求。一次 ImageGen 调用输出一张固定画布候选母本。缩回源逻辑画布时，这张母本的剪影交并比是 73.9%，有 230 个像素的覆盖率判定不同。生成稿本身仍有位置偏差。
2. 从原图建立 4× 的结构、明暗和透明遮罩。将生成母本完整画布缩到 188 × 240，从同一坐标提取细纹。点对点保留原图的结构与遮罩。母本的宽频明暗、部件位移和透明轮廓不参与最终覆盖。过程采用整画布分辨率换算，无裁切、移动、地标变形或碎屑重定位。
3. 缩回源尺寸并以 alpha ≥ 128 比较。两版轮廓都达到零像素差异。用源图可见区的亮度绝对误差衡量原明暗保留，地标版为 27.27，固定画布版为 14.33，单位为 8 位亮度。此指标不评价画面是否更漂亮。固定画布版较接近原图根部明暗，地标版提供更完整的母本年轮和树皮细节。

从仓库根目录重建。需要 Pillow、NumPy 和 OpenCV。

```sh
python3 tools/bake-stump-fixed-canvas-review.py \
  ../UO-Memento/art/skara-resource-catalog/png/static-0E57.png \
  art/skara-static-stump-review/0E57.png \
  art/skara-static-stump-fixed-review
```

[纹理参数与轮廓审计](fixed-canvas.json) · [成本记录](cost.md)
