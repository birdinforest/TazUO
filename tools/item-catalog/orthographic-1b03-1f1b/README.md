# 普通物品 3D 候选 · 0x1B03–0x1F1B

本批接续 0x1B02，按普通物品目录顺序选取 1,000 件。保留原图透明画布、裁框、挂点、MUL 记录、TileData、地图位置、Multi 拼装位置和动画源数据。[原图工作区](../../../art/item/1b03-1f1b-source-v1/index.html)

[打开 Three.js 预览](http://127.0.0.1:4181/tools/item-catalog/orthographic-1b03-1f1b/) · [设计参数](../../../art/item/1b03-1f1b-orthographic-v2/design.json) · [模型清单](../../../art/item/1b03-1f1b-orthographic-v2/manifest.json) · [验收记录](../../../art/item/1b03-1f1b-orthographic-v2/verification.json)

各件按可见体块、投影外缘、像素连通块、主斜率、TileData 和目录同组信息拟定。网绳、石门、洞口和棺腔在几何里留空。地毯、棺木及长桌拼片保留格距与标高。背面、厚度、表面加工和完整拼装图案仍是建模假设。绘制挂点、可见模型外缘、格占用和 TileData 高度分别记录。

- X 对应地图 X，Y 为高度，Z 对应地图 Y。GLB 根挂点为原点。自由道具允许按原图调整几何相对挂点。拼装件优先保持格距。
- 高低模共用挂点、结构参数和材质槽。底色为 sRGB，法线和 ORM 为线性纹理。ORM 按 R 遮蔽、G 粗糙度、B 金属度打包。高模 1024 px，低模 256 px。
- 可染表面支持 Hue，法线和 ORM 不随 Hue 变化。每个 GLB 内嵌所用 PBR 图片。有动画记录的 Graphic 交付静态姿态，动画引用留在来源索引里。

[九组试拼](../../../art/item/1b03-1f1b-orthographic-v2/assembly.json)使用本地地图的实际坐标。接缝数据是两件在相邻轴上的包围盒间距和顶部高差。接触面的轮廓、局部网格相交、材质接缝及其他实例的组装仍需看图判断。

## 重建

在仓库根目录启动本地服务器。

    python3 -m http.server 4181 --bind 127.0.0.1

在另一终端按顺序执行。TAZUO_PLAYWRIGHT 可指定 Playwright 模块路径，批处理使用本机 Chrome。TAZUO_REPLACE=1 可重新生成已有证据，阶段名后可传入具体 Graphic。

    batch=tools/item-catalog/orthographic-1b03-1f1b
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
