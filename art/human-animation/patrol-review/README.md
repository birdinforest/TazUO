# Skara 巡卫：首轮离线素材评审

本目录保存 [玩家角色、装备与动画高清化研究报告](../../../docs/human-animation-and-equipment.md) 的第一轮样板，源自 [共享对话](https://chatgpt.com/share/6b04e447-5414-83ec-a523-6a0b62ee3d3f)。样板只有一个朝向，包含站立 1 帧、持械步行 10 帧、持械跑步 10 帧。它用于评审画风、轮廓和 1×／2× 清晰度；尚未接入 TazUO 客户端。

- [静态三栏对照](sprite-comparison.png)：经典素材、原创巡卫 1×、同一巡卫 2×。判断分辨率收益时应比较后两栏。
- [走跑动态对照](motion-comparison.gif)：同一组姿势的离线预览，播放时长不是客户端实测值。
- [评审清单](review-manifest.json)：21 帧的逻辑锚点、可见范围和图集矩形。这是评审清单，不是运行时清单。
- `atlases/`：整体及人体、护甲、靴子、披风、剑、盾六层 RGBA 图集。图集没有完成运行时所需的采样边距、mipmap 和混合验证。

复建脚本位于 `tools/human-animation/`：[Blender 母稿](../../../tools/human-animation/bake-patrol-sprite.py)输出逐帧透明图和 `anchors.json`；[Pillow 配准脚本](../../../tools/human-animation/package-review.py)读取这些母稿和本地 UO 客户端的 `anim.idx`、`anim.mul`，生成本目录的评审产物。复建需要 Blender、Pillow 和合法可用的客户端素材数据。原始母稿未随这批评审图集归档，运行脚本时需重新生成。

后续先由用户评审画风。继续制作时按报告核对动作姿势、装备附着、五个存储方向与镜像、染色和客户端实机表现。
