# HD 动画帧制作指南 · Grok

本文件是 [`hd-animation-frame-production.md`](hd-animation-frame-production.md) 的 Grok 工作副本。Grok 制作画格动画帧，以及以后修改这套流程，都写在本文件。共用标准仍留在原指南。本文件已经写明的规则与原指南不一致时，以本文件为准。

一条新指令和本文件已有规则抵触时，先向用户确认，再改本文件。

本指南适用于 TazUO 的所有高清精灵动画，包括人物、分层装备、坐骑、怪物、特效和世界物体动画。当前标准来自第 35 轮的[十格板原坐标样片](../art/human-animation/player-hd-v1/dragon-walk-board-first-review/README.md)。每一帧使用对应画格的 RGB，原始动画提供姿势、透明度、结构明暗和时序，高清母本指导画风与材质。玩家与装备的接入顺序见[玩家角色工作流](player-character-hd-workflow.md)。

## 制作方式名称与开工确认

第 35 轮龙动画采用的流程正式称为**画格动画帧**：先按目标源姿势逐格绘出高清画板，以画格自身的绘制 RGB 为成片颜色；再切格、检查部件、套源帧轮廓与锚点、修整并导出 4× 和 2× 动画帧。画板原图及格坐标须早于成片帧存在，且可追溯到每张帧。只生成一张材质母图、再用程序给原帧上色并把结果拼成画板，不属于画格动画帧。

**开始任何高清动画帧制作任务前，先向用户确认本次是否采用“画格动画帧”。** 若请求已明确指定该方式，先复述确认并直接执行；未指定时询问并等待答复。若用户选择其他方式，在运行清单和交付说明中明确标为不同流程，不得将其称为画格动画帧。确认后再安排源帧、样片、批量制作和导入。

## 当前标准流程 · 自动生成到交付

### 成片颜色与数据来源

- **画板提供成片颜色。** 同一格直接绘出的 RGB、同格同材质补齐和对该画格的重绘均属于板绘来源。成片的可见 RGB 禁止从源帧、旧版高清帧或其他帧贴片、混色或填洞。高清母本随提示词给生成工具参考。旧版资产用于动态对照和保留整段历史交付。
- **源帧提供约束。** 从源帧读取 alpha、裁框、锚点、姿势、接触点、穿孔、动作时序和结构明暗。可从源亮度提取受限的结构信号，再乘到板绘颜色上。保存修整参数并比较修整前后的全图，确保画格的颜色特征和细纹得以保留。
- **一格对应一个目标源姿势。** 十格是十帧步行样片的布局。按实际帧数、动作和方向分组。格子太小或遮挡差异过大时，拆成更小的画板，必要时用单格重绘。所有分组都执行同一像素来源规则。源清单确认重复的姿势可引用同一画格，并各自保留原帧索引和时序。
- **腰带与衣襟只跟原帧已有的结构。** 某一格的源帧在腰带或衣襟处能看出分界、带扣、缝或开口时，才在该画格上画这些结构，画法与这一格的布料一致，位置和可见程度跟该源帧一致。源帧那里只是一条素腰带、闭合的前襟，或没有分界时，画格保持同样简单的形状。材质母本上多出来的宝石扣、绣纹衣襟和开衩不画进这格。

### 启动输入与动作计划

- 运行输入包含源清单、目标 Graphic 与动作范围、画风母本、输出密度和可用的上一通过版本。可附已有部件标注、游戏 Hue 和装配关系。版本号、运行预算、画板大小、遮罩策略和验收门槛在开始时写入运行清单，供重跑复用。
- **画板优先透明。** 工具能交透明通道时，绘制图是 RGBA，空格、格外和精灵以外保持透明，四角 alpha 为 0。工具不支持透明时，使用纯白画板。不用黑底或棋盘底。纯白画板不抠成透明；成片颜色取自这块画板，轮廓仍按下文的画格软遮罩处理。
- **一张绘制图尽量排满。** 绘图画布固定为 1024×1024。每一格的宽高等于该源帧裁框的 4 倍。按源清单顺序从左到右、从上到下放入；当前行放不下该格时换行，下一格放不进画布时结束这一张。格数由这张画布和各格的 4× 尺寸决定，不另设固定格数。格坐标写入运行清单。单格的 4× 尺寸大于画布时单独成板。成片 4× 使用同一裁框，2× 从该 4× 派生。
- 从源清单展开逐帧索引，锁定动作组、方向、帧序、时长、裁框和锚点。将源图、可用基线以及各输入文件的校验值归档。对读得出的原始透明占位帧照常保留，缺源则单独标记。
- 用源帧和母本自动提出关键部件及区域。角色可包含眼口、关节、角与脚爪，装备包含握点和叠层接触点，翅膀和衣物包含骨架固定点及开口，特效包含作用点和起止时序。逐帧记下连接点、端点、可见状态及置信度。用相邻帧和源结构交叉校验低置信标注，无法确认时将该部件列为待验证，避免把缺画当作正常遮挡。
- 选择一段覆盖主要动作和遮挡变化的样片自动跑完整流程。样片通过后，以同一配置自动扩展到其余目标。样片失败时由下列分阶段回退继续处理。

### 逐阶段生成、检查与修补

1. **在锁定的画格中绘制。** 按源裁框、锚点与覆盖范围排版，把每格与动作、方向和帧索引绑定。提供对应源姿势、共用高清母本和重要部件参考。记录画板原图、实际提示词、参考输入与格坐标。按整板归一化后直接用预定裁框切格。发现单格关键点偏移时修改画格并重新切分。
2. **套蒙版前检查部件。** 自动比较应可见的部件是否存在、是否连接正确、端点和可见面积是否连续。检查全图轮廓及抽样部件放大图。生成时缺画或错画，只重绘对应格或部件，用前后帧对照纠正。取得更可靠的候选后回到本步。循环首尾也是相邻帧。
3. **套源蒙版并修整画格。** 保持原剪影、穿孔、透明边和裁框。源蒙版内的零星缺笔从同一格的邻近同材质板绘补齐，结构性缺笔回到画格重绘。蒙版裁掉翼钩、刃尖等应可见部件时，重绘到源轮廓的可用范围。仅在任务明确允许修改轮廓时记录和应用局部蒙版例外。逐帧留档套蒙版前、套蒙版后、结构明暗修整后及缩小后的对照。
4. **输出试验密度与动态对照。** 从同一套 4× 成片派生 2×，同时合成游戏逻辑尺寸和可用的染色对照。自动解码所有帧，校验透明度、裁框、锚点、顺序、播放时长、白边和分层接合。若问题只发生在缩小或染色阶段，重新制作该密度或颜色处理，再验证所有受影响帧。
5. **做全图、部件和时序回归。** 对整个循环和关键区域测量暗灰斑、细纹、较宽结构、颜色连续性和相邻帧位移。分层资源以装配后的角色与坐骑测试。每次局部修补都比较前一帧、当前帧和后一帧，再复查完整方向与帧序。龙的暗灰斑及细节检查见第 5 节。

### 黑边与动态条纹的定位

先对照同一帧的原始画格、4× 成片、2× 无损 PNG 和 GIF。若 PNG 已有条纹，优先检查绘制、源结构明暗与缩小采样；只有 GIF 独有的变化才归因于调色板量化。边缘出现黑线时，测量源帧极暗描边在画格 RGB 上的乘法权重，并统计轮廓附近暗像素。源亮度只能作为受限的内部结构信号，接近 alpha 轮廓时应渐隐，避免旧版一像素描边放大成高清黑圈。

4× 成片的轮廓用画格自己的软遮罩，不用源帧 alpha。源 alpha 只有 0 和 255，放大后每个原像素都是约 4×4 的台阶，会把画格上的曲线裁成碎块。页白只改颜色：半透明页边，以及比内侧布料更浅的一圈，改用内侧布色。轮廓形状保持画格原样。全透明像素的 RGB 写 0。布料内部仍用该格绘制的 RGB。

4× 派生 2× 时，直接对完整 RGBA 画格使用成熟的 alpha 感知缩小滤镜（小尺寸动画优先比较 Bicubic 与 Lanczos）。颜色和透明度应在预乘 alpha 空间一起采样，再输出直通 RGBA；不要单独缩小 RGB、重建边缘颜色并把 alpha 缩成 0/255。后一种做法会留下原像素的硬台阶，`0x1718` 的[侧向步行缩小测试](../art/human-animation/equipment-0x1718-painted-v2/review/side-resize-test/test-manifest.json)展示了这一差异。动态检查须按锚点对齐相邻帧，比较局部高频变化；窄细纹若逐格漂移，应重绘对应画格组，使纹理随布料或身体部件运动，不能仅用模糊掩盖错位。`0x1718` 的[修复前后审计](../art/human-animation/equipment-0x1718-painted-v2/review/edge-motion-audit.json)给出另一组边缘与时序度量。

### 画板提示词模板

```text
Repaint every cell of the supplied [rows × columns] animation board.
Prefer a transparent canvas. Empty cells and the area outside each
sprite stay transparent. If the tool cannot return transparency, use a
pure white page. Do not use black or a checkerboard.
Each occupied cell maps to [graphic, action, direction, frame index].
Use each source pose for silhouette, openings, overlap, contact points
and crop. Keep the cell positions and intended transparent margins fixed.
Use the appearance master for [palette, materials, lighting and detail].
Paint a belt, buckle, placket, front opening, or placket ornament only
when that source cell already shows it. Match that cell's amount of
detail and the cloth style of the board. Do not import extra buckles,
gems, embroidery, or an open front from the appearance master.
Paint the full visible surface of each sprite, including [critical parts]
and newly revealed surfaces. Keep textures attached to the same moving parts.
For a repair, repaint [cell and region] using its source pose and the
neighboring painted cells as references. Preserve the rest of that cell.
Return a transparent RGBA PNG in the supplied cell order when the tool
can. Otherwise return the same board on a pure white page.
```

### 自动选稿、失败恢复与完成条件

- **先核对颜色来源，再排序。** 每帧清单记录画板文件及校验值、格坐标、直接板绘覆盖率、同格补齐比例与结构修整参数。追溯并拒绝含源帧或旧版 RGB 的候选。尺寸、数量、顺序、锚点、透明格式和关键部件绝对可见性也须通过。透明画板的四角 alpha 必须为 0。工具不支持透明时，纯白画板可以进入烘焙。黑底或棋盘底整板退回重绘。候选按整段动作比较，在同尺寸下检查全图材质是否仍贴近画板和母本，以及循环是否稳定。
- **根据第一处失败分流。** 缺画或结构错误回绘画步骤。遮罩吃掉部件回合成步骤。局部暗斑或闪跳先修对应区域。整幅错位、重复姿势或画板切格错误改用分组板或单姿势重新生成。连续重复同一种失败时，缩小修改区域或更换母本约束。每次尝试记录原因、参数、输出和对应检查，避免重复试同一组参数。
- **按预算收敛。** 画完一张板后先看整板。朝向错了、姿势被画成另一格、腰带或衣襟超出该源帧已经能看出的结构，都算明显问题，回到绘制并重做。同一张画板最多两轮这样的修补。两轮后问题还在，就改用更小的画板或单格重绘，不再用同一张满板重复同一组参数。满板锁不住姿势时，按源板原坐标切成不超过约 40 格的横带；横带锁住后再按原 y 范围拼回 1024 画板。放大后的单格若离开原框，不要缩回原格。外部生成服务恢复后从最近完成的阶段继续。重试耗尽后继续处理其余序列，失败序列单独列出。可整段引用已有合格画板版本并记录来源。运行时需要原版或旧版高清资源兜底时，把该序列记为旧资产回退，排除在本轮新制覆盖率之外。源帧全透明的占位帧写成全透明成片，不向邻格借颜色。
- **输出后复检再结束。** 交付版本化 PNG、逐帧来源清单、同尺寸原色与染色动态对照，以及失败部件的定位和重试记录。验收对照应能依次查看源帧、原始画格、套蒙版后的板绘和最终成片。自动汇总通过、复用合格画板、旧资产回退和缺源的数量。暂存输出通过校验后切到最终输出目录。

第 35 轮可通过[画板底稿烘焙脚本](../tools/human-animation/bake-dragon-walk-board-first.py)复建。其结构明暗参数和对比分数见[样片记录](../art/human-animation/player-hd-v1/dragon-walk-board-first-review/README.md)。参数按动作及材质校准。此脚本针对十帧龙侧向步行，批处理需对照上述标准核验其颜色来源、重试分流与交付清单。

### 历史实现

[多母本样片 `.5`](../art/human-animation/player-hd-v1/dragon-walk-masters-review/README.md)和[龙全动作批次 `6.0.0-dragon-batch-review.1`](../art/human-animation/player-hd-v1/dragon-complete-v6-review/README.md)供对照旧版细节和制作决策。后者从既有高清帧出发修整颜色，只在侧向步行的翼钩局部采样第 35 轮画板。以下第 2、3 节保留更早的单母本实验及历史提示词。

## 1. 查清源资源并归档上一版

1. 记录客户端资料目录、Graphic、实际动画 ID、存储文件、动作组、方向槽、帧索引和场景 Hue。同一件物品的物品 Graphic、装备动画 ID 与 MUL 内的目标 ID 可能不同。骑乘龙也用独立动画。先查映射，再用导出图对照截图。
2. 从客户端资料导出 RGBA 原帧及清单。每帧保留源裁框宽高、`centerX`、`centerY` 和动作组、方向与顺序。透明占位帧也保留，缺源另作记录。见[资源导出脚本](../tools/human-animation/export-player-source.py)和[当前来源清单](../art/human-animation/player-hd-v1/README.md#资源对应)。
3. 把正在使用的 PNG、清单、生成脚本、母图及评审图复制到 `versions/<版本>/`。以清单核对帧总数并比对文件。候选图放入单独的评审目录，游戏继续使用当前包。龙样片开始前已完整归档第三版的 5,960 帧。[第三版归档](../art/human-animation/player-hd-v1/versions/v3-material-detail/README.md)

本例的目标为未骑乘龙 `0x003D`、步行动作组 `0`、存储方向 `2`，源帧序号 `0–9`。用同一帧和同一尺度比较原版、第三版及候选，另外用 `Hue 2944` 检查游戏里预期的灰色效果。

## 2. 历史实验 · 生成一张高精度参考图

### 当时实际使用的提示词

这张母图在用户确认 Graphic 之前生成，`turn_count 5` 随后把目标龙从初步推定的 `0x003B` 修正为 `0x003D`。当时 ImageGen 的图像输入路径为 `source/dragon-unmounted/group-00/direction-2/frame-00.png`，该路径当时指向 `0x003B` 的导出帧，现指向重新导出的 `0x003D` 帧。图像生成使用内置 ImageGen 的编辑模式，`transparent_background=true`。输出 `exec-685c08cf-339f-4453-af7b-01c828086245.png` 与后来用于十帧样片的母图逐字节一致。[保存的透明母图](../art/human-animation/player-hd-v1/dragon-walk-review/reference-master.png)

```text
Edit target: the supplied original Ultima Online dragon animation sprite, a single side-facing frame. Produce a higher-resolution hand-painted 2D game sprite master for later registration into an animation atlas. Preserve the exact dragon identity, view direction, head/neck/body/legs/tail/wing silhouette, limb count, pose, proportions, and approximate original red/orange base coloration (game Hue will make it gray in the screenshot). Improve readable scale clusters, wing membrane ribs, bone and claw edges with restrained detail that survives downsampling. Keep the classic isometric painted-sprite visual language, not photorealism, not 3D render, no new armor or scenery. Transparent background, no ground shadow, no text, complete subject with padding on every side. This is an art direction master only; do not invent a new animation frame.
```

### 选稿与配准前检查

- 新工作以已确认 ID 的原始关键帧作为图像输入。先选视角和部件清楚的代表姿势。生成时锁定朝向、姿势、比例、接地位置和原底色，描述需要补的结构。例如龙鳞分组、翼骨走向、翼膜与翼骨的区别，以及爪尖和角的材质。
- 将草稿与源帧按同一显示高度并排。检查头颈比例、翼骨与关节、四肢、尾尖、透明孔洞和脚点。母图可有少量形体差异，选稿时要确认这些差异能通过配准收敛。本例最初把该图排除在直接替换稿之外，后来由用户选为画风与材质标准，再配准到正确的 `0x003D` 源帧。
- 保存原始输出、输入帧身份、原提示词、透明背景选项和选稿理由。尽可能同时保留当时实际喂给工具的输入图，避免同一路径之后被不同导出覆盖。示例母图是 1,453 × 1,082 的透明 RGBA 图。

## 3. 历史实验 · 用参考图的细节制作其他动画帧

### 本次实际做法

十帧步行样片由 [`bake-dragon-walk-review.py`](../tools/human-animation/bake-dragon-walk-review.py) 完成。此阶段使用同一张高清母图和源动画，脚本执行配准与采样，因此**十帧没有各自的 ImageGen 调用，也没有历史逐帧提示词**。以下步骤足以从本地输入复建样片。

1. **先对齐首帧。** 按 alpha ≥ 128 确定母图可见范围。以源帧为坐标基准，标出眼睛、头角、翼骨关节、胸肩、脚爪、髋部和尾尖。用薄板样条在地标之间平滑配准，保留选定母图的细节分布。首帧通过后再处理整组。
2. **按锚点对齐每个源姿势。** 将不同裁框大小的原帧放入共用逻辑画布，帧的左上角为 `(-centerX, -height - centerY)`。这让脚点与动作的位移继续由源动画控制。龙翼孔洞、爪的位置和尾巴摆动沿用各自的源帧覆盖率。
3. **让材质随动作走。** 用相邻源帧的双向光流追踪皮肤、翼膜与关节。循环从首帧向两个方向计算，靠近各自端点时提高对应方向的混合权重，减少尾帧回到首帧时的纹理跳变。每帧输出同一张母图在当前姿势下的采样，新露出或遮挡造成匹配不可靠的区块混入已配准的第三版。样片中母图的可见区平均混合权重约为 83%–93%，这个数值描述合成权重。
4. **导出 4× 母稿和 2× 客户端候选。** 当前脚本从同一母图与配准坐标分别采样两个密度。尺寸与锚点乘以对应倍率，帧序沿用源资源。用源 alpha 定义最终轮廓，滤波时使用相关联的颜色与覆盖率，输出直通 RGBA，透明像素 RGB 清零。新修补集中在内部，保留窄刃、翼尖等低覆盖率边缘。
5. **核对 Game Hue。** 保存原底色，生成离线灰色调色对照。游戏画面另外验收，因为场景光、调色板采样和世界缓冲也会影响结果。导入时由客户端将直通 RGBA 转为预乘 alpha 再上传，防止半透明边缘被染亮而出现白边。
6. **逐帧留档。** 清单写入动作组、方向、帧索引、两档文件路径、尺寸、锚点与母图权重。以同一机位出循环和同尺度静态对照，分别看源版、当前包和候选版本。将脚点、翼骨、爪尖、尾尖与上一帧对照，并检查循环接缝。

复建龙的 10 帧步行样片，依赖 Python、Pillow、NumPy、OpenCV 以及本地 `hues.mul`。在 TazUO 根目录运行下列命令。评审目录内需要已有的 `reference-master.png`，工作区内需要源导出及第三版归档。

```sh
python3 tools/human-animation/bake-dragon-walk-review.py \
  art/human-animation/player-hd-v1 \
  art/human-animation/player-hd-v1/dragon-walk-review \
  '../UO-Memento/Client/Data Files/hues.mul'
```

### 旧版配准实验的补画提示词模板

以下模板保留当时配准实验的补画方式和提示词。当前流程的修补发生在对应画格，按本指南的标准流程切格和验收。

```text
Image 1 is the target source frame for [graphic], action [group/name],
stored direction [direction], frame [number]. Use it as the geometry
reference and preserve its camera, pose, silhouette, visible limb and
wing count, occlusion order, negative spaces and contact points.
Image 2 is the approved painted master for material and character
appearance. Match its red-orange base palette, scale size and layering,
wing membrane translucency and veins, bony wing ribs, horn and claw
finish, and the scale of its hand-painted detail. Keep the pattern
attached to the same body parts when they rotate or bend. Use this
frame's source position for the joints and feet. Keep the native
lighting direction and draw readable surface forms at game size.
[For a repair: focus the paint on the described region and leave the
rest of the registered candidate in place.]
Output a complete 2D sprite on a transparent background with spare
padding. Exclude scenery, cast shadows, labels and added accessories.
```

装备补画可以替换模板里的材质描述。长袍保持随躯干、袖口和下摆移动的织纹，剑柄与手腕一起移动，头盔跟随头部。人体与装备同组、同方向和同相位离线叠合后再验收。

## 4. 样片通过、扩展与导入

| 阶段 | 交付与验收 |
| --- | --- |
| 样片 | 自动生成一个完整的代表序列，输出画板、4× 成片、2× 成片、同尺度阶段对照及原色与场景 Hue 动态预览。 |
| 离线验收 | 按当前标准流程检查画风、细节、轮廓、脚点、部件与纹理稳定。样片通过后，将样片、母图和提示词作为该对象的制作基准，并自动继续其余范围。 |
| 扩展 | 为指定范围的每个动作与存储方向绘制对应画格。飞行、骑乘和大幅度转向可拆成独立画板，并复核镜像方向。每组复查循环首尾、装束贴合、遮挡和低置信度区域。 |
| 导入 | 任务包含游戏导入时，合入通过验收的帧和匹配的清单条目，其余帧使用已记录的回退。当前动画加载以 2× 绘制比例为基准，4× 文件作为母稿保留。用 `dotnet build` 校验安装目录中的帧数与内容。 |
| 游戏检验 | 重启加载新包，固定机位、缩放、照明和 Hue。用 `-hdanim status` 确认有实际绘制，再用 `-hdanim on`、`-hdanim off` 看轮廓、暗底和亮底边缘、抖动、装备分层、近景采样与性能。离线预览的 100 ms 每帧只用于比较，实机节奏由原客户端控制。 |

龙样片与验收证据见[评审记录](../art/human-animation/player-hd-v1/dragon-walk-review/README.md)、[逐帧清单](../art/human-animation/player-hd-v1/dragon-walk-review/review-manifest.json)和[染色步行预览](../art/human-animation/player-hd-v1/dragon-walk-review/walk-hue-2944.gif)。

批准后的 455 帧扩展示例见 [0x003D 完整动画离线评审](../art/human-animation/player-hd-v1/dragon-003d-full-review/README.md)。该包保留各方向与展翼、倒地关键姿势的实际提示词，评审页可逐帧查看三版对照。

[0x0249 骑乘龙动画](../art/human-animation/player-hd-v1/dragon-0249-mounted-review/README.md)展示如何从独立坐骑动画槽建立五方向母图，并保留骑手叠加使用的源锚点。源文件中的骑乘移动和奔跑组图像与锚点一致，两组复用同一套新帧，沿用各自的动作索引。

## 5. 灰斑诊断与全图细节回归检查

### 追踪异常像素来自哪一层

在同一个源帧坐标对照原始精灵、上一版、姿势母图的配准采样和合成结果。第 05 帧的近侧大腿有两种叠加的误差。配准把姿势母图局部的浅粉色采样移到原本饱和的红鳞上。配准可信度降低时，混合又带回旧版错位的暗纹。以第 05 帧的 4× 坐标 `(383, 420)` 为例，原始采样约为 RGB `172,57,41`，旧版为 `45,14,7`，新母图配准采样约为 `249,205,199`，初次合成约为 `124,88,81`。这解释了为什么斑点既暗又偏灰。该像素不透明，色差已经出现在素材合成阶段。

### 记录每轮修复的副作用

1. `.2` 根据源红鳞和邻近颜色移除最浅的错误采样，仍保留了一些偏灰暗纹。
2. `.3` 扩大暗斑修补范围，以源明暗的邻域估计重建颜色，补回母图纹理，再清理相对邻域异常偏暗偏灰的像素。近侧腿十帧的命中像素从 2,452 降到 0。全图复核发现，较宽的蒙版也改写了健康的头颈、翼骨和躯干纹理。与 `.2` 相比，4× 全图细纹响应下降约 16.5%，头嘴下降约 29.8%。
3. `.4` 以细节较完整的 `.2` 为底，仅在源帧显示为红鳞、合成结果同时偏暗偏灰、且 `.3` 的对应颜色支持修复的位置，羽化引入 `.3` 的局部颜色。缩小扩张半径，降低眼口附近的修补强度。只在姿势配准可靠、材料颜色相符的内部区域，补入同姿势母图的高频细节。透明边和材料交界参与遮挡检查。

### 以全图和所有帧决定交付

- 以 4× 对原始、去斑前后及候选使用相同裁框、锚点和帧序。自动检查全图以及头嘴、颈、躯干肌肉、腿爪、翼和尾端。在不透明区域用两档空间带宽测量亮度变化，分别跟踪细纹与较宽的结构起伏。区域指标是每帧均值再对全循环取均值。
- 对整张精灵扫描符合原始红鳞特征的像素，分别记录全身和已报告的大腿区域的暗灰命中。全身计数可能包含自然阴影，以逐帧不得高于 `.2` 为门槛。近侧腿对该类斑点要求十帧均为 0。
- 第一轮仍损失了头嘴细节，因区域门槛未通过而弃用。收窄蒙版后，用母图细节权重 0、0.28、0.52 生成三组候选，在所有区域两档指标均达到 `.2` 的 97%–108%、全图逐帧暗灰命中不增且大腿零命中的候选中，选全图细纹响应最高的一组。本轮选 0.52。
- `.4` 与 `.2` 相比，全图细纹响应增加约 1.8%，头嘴增加约 0.4%，颈部增加约 3.7%，躯干肌肉增加约 5.8%。翼区较宽结构响应约低 0.9%。十帧全身红鳞暗灰命中由 20,764 降为 4,325，大腿检测区为 0。两档各十帧的透明度逐像素一致。数值用于回归筛选，眼口轮廓、鳞片形状和连续播放仍用全图画面验收。图 3 大图里的微细纹理会随游戏显示尺寸缩小而衰减。

[本轮全图对比、重建命令和自动审计](../art/human-animation/player-hd-v1/dragon-walk-detail-review/README.md)。

## Grok 变更

- 2026-11-26: 从 `hd-animation-frame-production.md` 复制为本工作副本。腰带与衣襟只描绘对应源帧里已经能看出的结构，不把材质母本上的额外扣饰、绣纹和开衩画进画格。
- 2026-11-26: 绘图画布固定为 1024×1024。画格槽等于该源帧裁框的 4 倍，一张图按源清单顺序排入放得下的全部分格。
- 2026-11-26: 明显问题要重绘。同一张画板最多两轮；两轮后仍失败，改用更小的画板或单格，不再用同一张满板重复同一组参数。
- 2026-11-26: 撤回用源 alpha 裁 4× 轮廓的做法。轮廓回到画格软遮罩；页白和更浅的边缘只替换颜色，改取内侧布色。
- 2026-11-26: 画布必须使用透明背景。白底、黑底、棋盘底，以及先画白底再抠透明，都退回重绘。
- 2026-11-26: 画板改为优先透明。工具不支持透明时使用纯白画板。黑底和棋盘底仍然退回。静态素材的不透明 JPEG 由 `tools/hd_static_fit.py` 取色，并把原版静态图 alpha 写回同编号 PNG，见静态制作指导。
- 2026-11-26: 满板两轮仍锁不住姿势时，按源坐标切成约 40 格的横带再拼回。0x1718 与 0x13FF 按此烘焙，未导入客户端。源帧全透明的占位帧写成全透明成片。
