# 0x003D 侧向步行动画 · 5.0.0-walk-review.5 版本记录

2026-11-25。源动作组 0、方向槽 2、帧 00–09。交付 2× 和 4× 各十张透明 PNG，供离线验收。[帧清单](manifest.json) · [全图动态对照](walk-enlarged.gif) · [标准制作流程](../../../../docs/hd-animation-frame-production.md#当前标准流程)

## 实际制作流程

1. 将十个源帧置于同一锚点坐标。以图 3 为角色与材质基准，把原动画的落脚、跨步和循环接缝分为两张 2×2 源姿势板。
2. 进行两次 ImageGen 编辑，每次输入一张源姿势板和同一张方形母图，产出各含四个姿势的画板。新绘 00、01、03、04、05、06、08、09，复用先前画板的 02、07。总共十个逐帧姿势母本。
3. 从板中取出每格主体，配准本帧母本。沿原动画光流把前一和后一帧母本分别配准到当前帧。第 00 帧前参照 09，第 09 帧后参照 00。只转入配准可靠且材料一致的颜色、细纹和结构明暗。原锚点、裁框、透明轮廓和帧序用于导出。
4. 比较仅相邻母本、保守、均衡、强细节四组。首轮四组都增加了全身红鳞暗灰命中。第二轮仅对新增命中局部羽化恢复原颜色，四组均通过门槛。按配准母本高可信区的局部细节误差选择强细节组。用同一 4× 母稿派生 2×，输出原色、染色及放大循环。
5. 最终权重为本帧 0.76、前后各 0.12、细纹 0.96、结构 0.48、颜色 0.15，最低配准置信度 0.41。所有备选参数、阈值及逐帧读数见[审计 JSON](detail-audit.json)，各参数的作用和重建命令见[制作记录](README.md)。

## 实际提示词

母本板 `contacts-painted.png` 对应帧 00、04、05、09。图 1 为 `contacts-source.png`，图 2 为方形龙母图。使用内置 ImageGen，透明背景开启。

```text
Image 1 contains the exact four walk phases 00, 04, 05, 09, in a 2x2 grid, row major. Image 2 is the painted dragon identity and quality reference. Repaint each phase as a detailed red dragon animation key pose in its original grid cell, following Image 1 closely for proportions, angle, hind-leg overlap, wing positions, ground contact, head tilt, tail curve and silhouette. All four cells show the very same dragon with stable horn count, eyes, nostrils, jaw seam, neck plates, shoulder and thigh muscles, hand-painted scale clusters, claw shape and translucent amber membranes supported by the same hard wing bones of Image 2. Show all anatomy visible in each source phase and use detailed brushing on the parts newly exposed as the foot lifts or the wings shift. Preserve deep red occlusion shadows and chromatically clean red scales, no gray mottling, pastel flecks or edge matte. No extra anatomy, props, labels, scenery, floor or cast shadow. Four isolated full figures, substantial transparent space between cells and around perimeter. Transparent RGBA, two columns and two rows.
```

母本板 `passing-painted.png` 对应帧 01、03、06、08。图 1 为 `passing-source.png`，图 2 为方形龙母图。使用内置 ImageGen，透明背景开启。

```text
Image 1 contains the exact four walk phases 01, 03, 06, 08, in a 2x2 grid, row major. Image 2 is the painted dragon identity and quality reference. Repaint each phase as a detailed red dragon animation key pose in its original grid cell, following Image 1 closely for proportions, angle, hind-leg overlap, wing positions, ground contact, head tilt, tail curve and silhouette. All four cells show the very same dragon with stable horn count, eyes, nostrils, jaw seam, neck plates, shoulder and thigh muscles, hand-painted scale clusters, claw shape and translucent amber membranes supported by the same hard wing bones of Image 2. Show all anatomy visible in each source phase and use detailed brushing on the parts newly exposed as the foot lifts or the wings shift. Preserve deep red occlusion shadows and chromatically clean red scales, no gray mottling, pastel flecks or edge matte. No extra anatomy, props, labels, scenery, floor or cast shadow. Four isolated full figures, substantial transparent space between cells and around perimeter. Transparent RGBA, two columns and two rows.
```

复用姿势板的提示词另见[上一版生成记录](../dragon-walk-repaint-review/masters/prompts.json)。

## Token 的对比口径

从同一聊天的本地 Codex 会话记录读取各轮最后一条 `token_usage_record.turn_token_usage`。单母本基线选择同一条龙的十帧侧向步行样片制作轮，轮次 ID 为 `01a20bfa-c434-76e3-a179-faef412ff971`。该轮复用先前已生成的单张母图。多母本 `.5` 的轮次 ID 为 `01a210ef-ad16-70a2-b629-7565fa328eb8`，该轮还包括两次画板生成、筛选迭代、补导出 `.4` 的逐帧 PNG 和文档更新。

- **单母本样片制作轮**共 4,112,883 tokens，输入 4,102,442，其中缓存输入 4,082,432，未缓存输入 20,010，输出 10,441。
- **多母本 `.5` 制作轮**共 7,366,856 tokens，输入 7,355,798，其中缓存输入 7,032,448，未缓存输入 323,350，输出 11,058。
- 多母本轮记录总量约为 1.79 倍，输出约为 1.06 倍，未缓存输入约为 16.16 倍。不同轮次的历史上下文和缓存命中差异较大，数据只能比较这两轮实际运行开销。

上述为 Codex 整轮记账。会话记录没有提供这两次 ImageGen 的独立输入、输出 token 或账单。单母本生产轮使用现成母图，多母本轮新增两次四格画板生成。单母本的原始生成轮还做了其他工作，把整轮记账加进来无法隔离母图生成成本。

## 制作质量与成本判断

以第 05 帧为例，在 alpha ≥192 的像素范围内，图 3 的龙体约 1145 × 884，这次四格母本板中该姿势的龙体约 517 × 353。交付的 4× 帧为 800 × 544，部分纹理必须通过插值放大。配准还会移动爪尖、眼口和翼骨来服从源姿势。遮挡、材料不匹配或低置信区域的采样权重会降低，原轮廓也限制了能画出的边缘细节。更多母本能填补新露出的部位，现有十姿势都已有母本，继续增加近似姿势的收益会小于提高每姿势的制作分辨率与结构贴合度。

逐帧按母本方式重绘可让单帧更接近图 3。对十帧试样，可以让每次生成集中处理一个角色姿势，固定头角、翼骨、脚点与裁框，用相邻已通过的帧约束鳞纹位置和遮挡切换。逐帧重绘需要按同尺寸循环检查闪烁、再修帧和验证首尾接缝。两次四格画板生成相较于十次单帧首次生成，调用数约相差五倍。若每帧平均作两次尝试，则约为二十次，调用数约相差十倍。调用数与计费比例还取决于分辨率、模型及失败重做。

对十帧的高质量样片，可限定重试次数来控制试验预算。对 455 帧及多个方向，主要开销还包括保持同一角色、检查和修正动画跳变。适合按动作分配人工重点，将高成本重绘优先用在特写、抬脚、转向和遮挡变化明显的帧。
