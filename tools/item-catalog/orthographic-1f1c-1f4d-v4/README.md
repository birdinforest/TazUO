# 概念重制 V4 · 普通物品

保留 V2、V3，本次修订 73 个 Graphic。包括 34 个卷轴、30 件骨骼与骨架道具、4 片铺盖、2 块招牌，以及石座 0x1F2A、炭火盆 0x1F2B 和箭袋 0x1F2C。

[高清概念板](../../../art/item/1f1c-1f4d-orthographic-v4/concept-board.png) · [四视图结构稿](../../../art/item/1f1c-1f4d-orthographic-v4/form-studies.svg) · [Three.js 预览](http://127.0.0.1:4181/tools/item-catalog/orthographic-1f1c-1f4d-v4/?graphic=1F2D)

概念板从原图与本轮意见确定材质、部件和体积。结构稿在建模之前定下正、侧、顶、底的相互关系。每件实模四视图从 Three.js 几何渲染，回投和材质对照载入真实 V3 候选。同一 Graphic 共用相机、投影、挂点和定标。

- 卷轴用一张相连纸面、两个卷芯中穿的木轴和各自突出的轴头。
- 长骨按近端骨头、收细弯曲的骨干和双髁建模。下颌、骨盆、椎骨和碎骨使用独立结构与骨孔材质。悬挂骨架增加钩、绳结、胸骨、骨盆和趾骨。
- 铺盖加绗缝、布料填充起伏、线脚和织纹。实地成对组件分别沿地图 X、Y 复测。
- 招牌将字直接绘在实木板上。原图字面不足以可靠辨读，V4 使用概念板上的 BOWYER。
- 石座按较重的底座、较窄的顶帽与较宽的柱身设计。炭火盆使用黑炭、灰面与局部发亮的断缝。箭袋以皮革袋口、缝边、双背带和七支露羽箭组成。

[模型清单](../../../art/item/1f1c-1f4d-orthographic-v4/manifest.json) · [验收记录](../../../art/item/1f1c-1f4d-orthographic-v4/verification.json)

本机重建前请保留绑定到 127.0.0.1 的 4181 HTTP 服务。批处理使用本机 Chrome，TAZUO_PLAYWRIGHT 可指定 Playwright 模块路径。

    batch=tools/item-catalog/orthographic-1f1c-1f4d-v4
    python3 "$batch/plans.py"
    python3 "$batch/bake.py"
    node "$batch/render.cjs" geometry
    node "$batch/render.cjs" bare
    python3 "$batch/pack.py"
    node "$batch/render.cjs" finished
    node "$batch/assembly.cjs"
    node "$batch/browser-qa.cjs"
    python3 "$batch/register.py"
    python3 tools/item-catalog/build.py validate
