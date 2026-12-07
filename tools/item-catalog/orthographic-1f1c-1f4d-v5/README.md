# 原图轮廓校准 V5

本版覆盖 V4 的 73 个 Graphic。原图约束形体、姿态和落脚位置，V4 的高清概念板指导木轴、骨骼结构、布料、石材、炭火和皮革。V2 至 V4 候选保留。对照读取实际 V4 GLB。

[Three.js 逐件预览](http://127.0.0.1:4181/tools/item-catalog/orthographic-1f1c-1f4d-v5/?graphic=1F49) · [沿用的高清概念板](../../../art/item/1f1c-1f4d-orthographic-v5/concept-board.png) · [模型清单](../../../art/item/1f1c-1f4d-orthographic-v5/manifest.json) · [验收记录](../../../art/item/1f1c-1f4d-orthographic-v5/verification.json)

使用同一等距投影比较精灵和实模的可见区域。对每件尝试有限范围内的刚体转向、三轴等比缩放和挂点位移。铺盖固定地图格距和接合边。散落的三块碎骨及两组双骨从原图可见部件分别读取相对位置和长轴方向，生成有厚度的几何。悬挂骨架调整肘、膝和脚的关节位置。补充了卷轴卷径与轴长、石座的比例、厚皮箭袋和密集箭束的关系。织物、骨质与皮革使用从概念板转译的底色、法线与 ORM。

验收按相同相机和缩放测量原图与实模的非透明区交并比，数值越高表示可见区域重合越多。另存实际的逐件四视图和素模回投。仍需看图判断同一外轮廓里的部件关系与材质，半透明光影也可能改变边缘指标。

从仓库根目录运行。保留绑定到 127.0.0.1 的 4181 HTTP 服务，本机安装 OpenCV、Pillow、NumPy、Chrome 与 Playwright。TAZUO_PLAYWRIGHT 可以指定 Playwright 模块路径。

    batch=tools/item-catalog/orthographic-1f1c-1f4d-v5
    python3 "$batch/parts.py"
    node "$batch/render.cjs" raw
    python3 "$batch/fit.py"
    python3 "$batch/bake.py"
    node "$batch/render.cjs" geometry
    python3 "$batch/pack.py"
    node "$batch/render.cjs" revise
    node "$batch/assembly.cjs"
    node "$batch/browser-qa.cjs"
    python3 "$batch/register.py"
    python3 tools/item-catalog/build.py validate
