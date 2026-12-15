# 普通物品 3D 候选 · 0x1F1C–0x1F4D

接续 0x1F1B，从普通物品目录选取 50 个 Graphic。本批包含三件晶体静态姿态、一组四帧头骨摆件、四片铺盖、两块招牌、石台、火盆、弓匠工具及 34 个卷轴。卷轴含一件摊开的手稿，以及不同绑带和方向的纸卷。

[Three.js 逐件预览](http://127.0.0.1:4181/tools/item-catalog/orthographic-1f1c-1f4d/) · [模型清单](../../../art/item/1f1c-1f4d-orthographic-v2/manifest.json) · [验收记录](../../../art/item/1f1c-1f4d-orthographic-v2/verification.json)

卷轴的绑带取色、挂点和朝向分别按 Graphic 记录。铺盖根据地图中成对相邻的实例定装配方向，沿 X 和地图 Y 分别试拼。两个 LOD 共用挂点、格宽及接合边。头骨按四个静态姿态交付，晶体和头骨的动画记录仍保留在来源索引中。

高低模分别使用 1024 px、256 px 贴图。分别交付崭新、陈旧的内嵌底色、切线法线和 ORM。新绘的羊皮纸和编织贴图沿用 sRGB 底色与线性数据贴图的约定。卷轴纸端和绑带都是独立形体。招牌的图案重新设计，背板固定方式、铺盖的暗处折叠及火盆内壁厚度按可见结构推定。

[原图索引](../../../art/item/1f1c-1f4d-orthographic-v2/references.json) · [结构参数](../../../art/item/1f1c-1f4d-orthographic-v2/design.json) · [试拼记录](../../../art/item/1f1c-1f4d-orthographic-v2/assembly.json)

## 重建

在仓库根目录运行本地 HTTP 服务。

    python3 -m http.server 4181 --bind 127.0.0.1

在另一终端执行以下命令。批处理使用本机 Chrome，TAZUO_PLAYWRIGHT 可指定本机 Playwright 模块路径。TAZUO_REPLACE=1 强制重渲，阶段名之后可以指定 Graphic。

    batch=tools/item-catalog/orthographic-1f1c-1f4d
    python3 "$batch/design.py"
    python3 "$batch/bake.py"
    node "$batch/render.cjs" geometry
    node "$batch/render.cjs" bare
    python3 "$batch/pack.py"
    node "$batch/render.cjs" finished
    node "$batch/assembly.cjs"
    node "$batch/browser-qa.cjs"
    python3 "$batch/register.py"
    python3 tools/item-catalog/build.py validate
