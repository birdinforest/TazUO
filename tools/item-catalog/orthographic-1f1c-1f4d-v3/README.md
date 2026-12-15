# 普通物品体积修订 V3

本次修订包括最近一批 0x1F1C–0x1F4D 的 50 件，以及前一批的 30 件骨骼道具。V2 候选保留。逐件对照读取对应磨损状态的实际 V2 GLB。

[Three.js 预览](http://127.0.0.1:4181/tools/item-catalog/orthographic-1f1c-1f4d-v3/?graphic=1F22) · [建模前的四视图设计稿](../../../art/item/1f1c-1f4d-orthographic-v3/form-studies.svg) · [模型清单](../../../art/item/1f1c-1f4d-orthographic-v3/manifest.json) · [验收记录](../../../art/item/1f1c-1f4d-orthographic-v3/verification.json)

先以本体坐标确定颅腔和下颌、长骨截面、纸卷剖面和晶簇的高度层次，再制作实体。回投用项目的 UO 等距相机，几何拟合共用三轴等比缩放与挂点位移。头骨回投使用各个静态姿态，成品四视图以本体坐标显示结构。骨骼的关节、眼窝、背面等未显细节和晶体不可见棱面按体积关系推定。

卷纸由两个有厚度的螺旋纸端和连接纸面组成。展开件保留较宽中纸，合卷件的两个纸芯间保留凹槽，以绑带束住。晶体由主棱柱、短副晶和有框的基座组成。铺盖继续用两组实际地图坐标核对接合面。

每个 Graphic 有四个自包含 GLB，使用高 1024 px、低 256 px 的底色、切线法线和 ORM。Hue 试色保留法线和 ORM。布料、纸质和金属沿用本批 V2 的材质母本。

## 本地重建

在仓库根目录保留绑定到本机的 4181 HTTP 服务。以下命令使用项目自带的 Three.js 和本机 Chrome。TAZUO_PLAYWRIGHT 可指定本机 Playwright 模块路径。

    batch=tools/item-catalog/orthographic-1f1c-1f4d-v3
    python3 "$batch/plans.py"
    node "$batch/render.cjs" geometry
    node "$batch/render.cjs" bare
    python3 "$batch/pack.py"
    node "$batch/render.cjs" finished
    node "$batch/assembly.cjs"
    node "$batch/browser-qa.cjs"
    python3 "$batch/register.py"
    python3 tools/item-catalog/build.py validate
