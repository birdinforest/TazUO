# 使用 Grok Bot 制作高清静态精灵

本流程是 Grok 高清静态精灵的制作指导。生成和重出候选时按这里的顺序执行，缩小按[缩小技术方案](#缩小技术方案)。钱袋 `0x0E76` 的 v6 用一次像素混合完成缩小，浅底和深底的线条都来自这次混合。树墩 `0x0E57` 的 v2 是此顺序确定前已验收的导出。静态资源包的构建、加载和游戏内检查仍按[静态精灵重绘指引](skara-hd-static-sprite-guide.md)执行。

## 理解方向与部位

指令里对物体方向和部位的描述，默认用物体自身的坐标系，不用画面的左右和上下。先找到这张图形的 facing，把该方向定为「前」。之后的「横向」「纵向」「左」「右」都从这条前轴推出。

判定「前」时用物体自己的使用面，不用画面里更靠下或更靠左的那一面。箱子的前是开合的一面：搭扣、锁，以及箱盖朝向使用者的那一面。`0x0E43` 是 `WoodenChest` 的默认图形，与 `0x0E42` 互为 90° 翻转。这张图的前是带搭扣的长侧面；两个短端面是箱子自己的侧面。

| 说法 | 在物体自身坐标里 |
| --- | --- |
| 前 / 后 | facing 所指的一面，以及与它相对的一面 |
| 左 / 右 | 面对「前」时，物体自己的左侧和右侧 |
| 纵向 | 沿前后轴 |
| 横向 | 沿左右轴，与前后轴垂直 |
| 侧面 | 左面或右面，不是正面 |

「箱盖由横向的条板组成」因此是：每块条板的长向顺着箱子的左右轴，平行于正面，从一侧延伸到另一侧；条板再沿前后方向一块接一块铺满箱盖。条板材质跟同一句里点名的主体。木箱的主体是箱身那种深色粒面，黄铜包边、搭扣和侧面拉环仍是黄铜。画面上的「横过来」或「左边」不能单独决定条板方向。动笔前先写明这张图的前、左、右。

## 当前制作顺序

新的静态高清素材按这八步完成。前三步写进该 Graphic 的提示词和归档说明，后面的步骤才改母本、世界材质条目和贴图。

**重新工作从第 1 步开始。** 重新工作指丢掉正在重做的这个 Graphic 在本轮已经画出的结果，再从第 1 步重读目录里的原版静态图。丢掉的结果包括这一轮的母本、缩小后的底色、法线、粗糙度、面标记、AO，以及为了修正这些图而追加的提示和裁切。下一张的画面、参考图和贴图只使用原版静态图。已验收的其他 Graphic 不在此列。钱袋母本只作画质参照，不作为这只物体的画面或轮廓来源。第 6 步对照不通过、绘图工具画出别的物体，或用户要求重做时，执行重新工作。同一次要求里最多重画 5 张。每一张都从第 1 步重读原版，不沿用上一张的画面或修正提示。5 张都未通过时停住，不把未通过的母本交出去。未通过的母本上不改颜色、不裁进原版遮罩、不把上一张的颜色留到第 7 步。

1. **分辨原版物体。** 从目录精灵读出它是什么、在游戏里做什么、由哪些部分组成。钱袋 `0x0E76` 是闭合的灰色钱袋，画布 44×30，不透明区域 14×17，组成部分是袋身、收口和金色绳结。
2. **分辨组成部分的关系。** 记下谁包住谁、谁在前面、孔洞和分开的碎片在哪里。方向和部位按上文「理解方向与部位」取物体自身的轴。钱袋的绳结勒在收口上，袋身是一块闭合的布。树墩的切面、树干、裸根和九块木屑则是分开的形状。
3. **分辨各部分的材质。** 给每个部分写明材质，供母本和后续粗糙度使用。钱袋袋身是布，绳和结是捻制的金绳。树墩的切面、树皮、裸根和木屑是同一种木材的不同表面。
4. **补齐世界材质条目。** 打开 `src/ClassicUO.Client/Data/WorldMaterials/materials.json`。文件版本为 1，按 `category` 与十进制 `graphic` 查找。没有该条目时，沿用现有格式追加一行：

   ```json
   { "category": "static", "graphic": 3702, "material": "foliage", "strength": 1 }
   ```

   `category` 只使用 `land` 或 `static`。`material` 只使用加载器接受的 `grass`、`water`、`stone`、`foliage`。`strength` 取 0 到 2，0 表示关闭该条目。布、绳、金属、木纹这些组成部分的材质写在第 3 步和 SkaraHD 清单的 `material` 字段里，并交给第 8 步的贴图。`materials.json` 不新增这四种以外的材质名，未知名称会在加载时被跳过。名称不会被推断成草地、水面或石面时，不必为了占位添加条目。
5. **按原版轮廓画母本。** 用绘图工具支持的最低出图分辨率画一张手绘母本。最近邻放大的原图只能作为轮廓、视角、材质方向和明暗方向的输入。母本的颜色来自一次新的手绘，不把原图的像素阶梯、低分辨率 RGB 或上一张成图像素涂进母本，也不对原图像素做插值、模糊或锐化后再当作母本。把原图放大或模糊后交给缩小，成品会和原图没有区别，这一步不算完成。先画出游戏尺寸仍能辨认的材质分界和大块明暗，再加细纹。每个部分写明哪一侧更亮、细纹的方向和密度。钱袋母本因此保留布纹和绳股；提示词若写成「平整近黑块」，母本就会变成大块纯色。记录工具实际返回的尺寸。钱袋已验收的母本是 `art/skara-static-bag-grok-fullflow-review/grok-v1-master.jpg`，实测 864×1152，可见区域约 30845 种颜色，4×4 纯色块占比为 0。

   **画板优先透明。** 能交透明通道时，物体以外的像素 alpha 为 0，RGB 为 0。绘图工具不支持透明时，改用纯白画板，不用黑底、灰底或棋盘底。

   **不透明画板的成图。** 画板没有透明通道时，不把页色抠成轮廓。用 `tools/hd_static_fit.py` 从这份 JPEG 取颜色，再把原版静态图的 alpha 写回去，得到同编号的 `<Graphic>-albedo.png`。透明像素的 RGB 写 0。原版静态图是目录里的那张源 PNG，alpha 只取自它。

   **分区填色不是母本。** 2026-11-26 提灯、金属盒、床和折毯被做成了构成形状的色块。绘图工具改了物体之后，没有重画，而是用原图轮廓填了几块材质：每个部分一张遮罩、一种底色，再乘整张图重复的条纹。提灯 `0A1A` 的母本约 1292 种颜色。钱袋母本在物体范围内约 30430 种颜色，4×4 纯色块占比为 0，布纹顺着袋身曲面走，绳是拧成的股。色块母本缩到 4 倍后仍是青铜一块、灯罩两块、床垫一块。缩小不会把平涂变成手绘。

   以后按这三条停住：

   - 母本是连续手绘。细纹跟着曲面、折边、木纹或绳股走，质量以钱袋母本 `art/skara-static-bag-grok-fullflow-review/grok-v1-master.jpg` 为准。
   - 绘图工具画出别的物体时，执行重新工作，从第 1 步重读原版。不用轮廓填色、遮罩乘底色、正弦条纹或按原图分区上色来代替手绘，也不把未通过的母本裁进原版 alpha。
   - 进入第 7 步之前数物体范围内的颜色。母本短边达到数百像素时，物体范围内要有数千种以上颜色，4×4 纯色块占比接近 0。只有几块大色的图，第 6 步不通过。
6. **对照原版并修改母本。** 并排看视角、材质观感、组成部分、关系和孔洞。对照不通过时执行重新工作：这一轮的母本和由此改写的提示作废，从第 1 步重读原版后再画下一张。母本缩到与成图相同的尺寸时已经发灰或变成色块，同样重新工作，并在新的第 1 至第 5 步里写明明暗分界和手绘要求。母本清楚而成品发软时，检查是不是做了第二次缩放、经过低分辨率中间图，或做了全图平滑；是则丢掉该次缩小，从通过的母本只做一次第 7 步。母本通过之后才进入缩小。
7. **缩小到原版尺寸的 4 倍，并用像素混合平滑线条。** 按下方[缩小技术方案](#缩小技术方案)执行。目标画布是原版宽高各乘 4。钱袋为 176×120。母本保持自己的比例，高清颜色只从母本采样一次：先按软遮罩预乘，再用 Lanczos 混合每个输出像素，然后还原颜色。半透明像素保留下来。全透明像素的 RGB 写 0。钱袋 v6 的袋身是 90×120，居中放在整张 176×120 上，透明度 197 级，4×4 纯色块占比为 0。脚本和结果见 `art/skara-static-bag-grok-fullflow-review/export_soft_downscale.py` 与 `0E76-v6.png`。新的物体改放进原版不透明包围盒的 4 倍框，见缩小技术方案。锚点仍按原版逻辑尺寸计算，为 `(22 - floor(width / 2), 44 - height)`。
8. **同时交出物理光照贴图。** 底色按第 7 步确定后，用同一张图、同一像素坐标和同一覆盖范围生成四张辅助图。不把昼夜光照画进这些图。

   | 文件 | 内容 |
   | --- | --- |
   | `normal` | RGB，单位长度的源贴图法线。轮廓外为 `(128, 128, 255)`。客户端再转为八面体编码。 |
   | `roughness` | 单通道。布更粗糙，金属和收紧的绳更光滑。数值按第 3 步的材质分配。 |
   | `faces` | 单通道。单面物件的可见像素为 85，透明处为 0，并与清单里的 `faceNormals` 对应。 |
   | `ao` | 单通道，对应清单的 `occlusion`。只压低缝、折边和接触处。轮廓外为 255。 |

   四张图与底色同为 8 位、同尺寸。法线和粗糙度按线性数据保存。导入和验收见下文「材质贴图导出」与[世界物体动态表面光照](world-surface-lighting.md)。运行时的 albedo 和这四张图在这一组离线检查通过后一起替换。

树墩流程里和母本画质直接相关的要求已写入第 5、6、7 步：手绘、原图只提供轮廓和明暗、先大块明暗再细纹、母本发灰就重画、缩小只采样一次。树墩案例的精确 4× 最近邻遮罩和缩回原尺寸后轮廓差为 0 像素，只保留给已经按该方式验收的 `0x0E57`。钱袋母本的画质来自连续手绘，不来自把原版阶梯原样放大。

## 缩小技术方案

透明画板的第 7 步按已验收的墙火把 `0x0A0C` v3 执行。参考实现是 `art/skara-static-torch-0A0C-grok-fullflow-review/export_soft_downscale.py`。`0A0C-v3.png` 为 176×176，有 208 级透明度、1755 个半透明像素。这条路径读回时，半透明像素数必须大于 0，透明度级数必须多于两级，alpha 为 0 的像素 RGB 为 0。纯白 JPEG 不走这条软边，按第 5 步把原版静态图 alpha 写回同编号 PNG。

### 页色杂点

母本常由绘图工具存成 JPEG，页边是白、黑，或被压扁的棋盘灰。这些像素若留在 Lanczos 的采样核里，会在 4 倍画布上变成物体外缘的孤立浅点。比两个输出像素更窄的笔触和压缩反差，也会在同一次缩小后剩成单像素盐粒。火把、肋骨、瓶子和盘子上最明显。大理石长凳这类大块平面几乎看不到。

杂点在底色 PNG 里。审核页的棋盘只铺在 alpha 为 0 的像素后面。判断时把底色按最近邻放大，并分别铺在纯色浅底和深底上。平坦区域相对 1.4 像素模糊的残差，带页色杂点的候选 95 分位大约 30–78；同编号的现用 SkaraHD 底色大约 6–14。

透明画板缩小时直接读母本 alpha，不再按页色做洪水填充，因此灰布和白床单不会因为彩度低而被删掉。alpha 为 0 的 RGB 必须已经是 0。半透明只出现在物体外缘。纯白 JPEG 按第 5 步处理：颜色取自 JPEG，alpha 写回原版静态图，输出同编号 PNG。

树墩 v2 这类已经验收的旧母本仍按下述页色步骤保留。新的纯白画板不走页色抠图，按第 5 步从 JPEG 取色并写回原版 alpha：

1. 色度不超过 22、最暗通道大于 90，且连到页边的区域，涂成白色。色度不超过 22、最暗通道小于 40，且连到页边的区域，同样涂成白色。连通域用 8 连通，只去掉碰到页边的块。
2. 软遮罩取两者的较大值。色度项是 `clip((色度 - 8) / 12, 0, 1)`。明暗项是 `clip((255 - 最暗通道 - 6) / 22, 0, 1)`。透明母本跳过这两步，覆盖率就是母本 alpha。
3. 覆盖率大于 0.04 的包围盒向外留 6 像素，再裁切。
4. 颜色乘覆盖率，alpha 乘 255，得到预乘 RGBA。
5. 等比缩小，使裁切图放进原版不透明包围盒的 4 倍框，取宽和高里更紧的那个比例。滤镜只用一次 Lanczos。
6. 还原直通颜色。alpha 为 0 的像素 RGB 写 0。被物体包围的像素补回不透明，只留最外一圈半透明。薄顶盖若整圈都落在采样边上，半透明会透出审核页底色，看起来像掉色。
7. 结果居中贴进该包围盒。画布仍是原版宽高各乘 4，框外保持全透明。

不透明页色会把连到页边的浅灰布、白床单和浅色金属顶整块删掉。透明画布不靠颜色区分页和物体，这些部分留在母本 alpha 里。近白布料不要改成别的色相来躲避页色规则。

采样前把前景向内腐蚀两像素、再把孤立点换成邻域中值，只能换掉浅点，外轮廓仍是硬台阶。先缩到逻辑尺寸再拉回 4 倍，会抹掉母本里的 4 倍细节。这两步不进入导出。

### 边缘锯齿

原版精灵的 alpha 只有 0 和 255。Lanczos 之后若把这份 alpha 用最近邻铺回 4 倍画布，每个原版像素的直角都会变成 4×4 的硬块，软遮罩留下的半透明过渡被盖掉。外轮廓就回到原图的台阶。墙火把 v3 的木杆和铁条外缘是连续过渡，因为那次导出留下了半透明像素。

新图保留第 6 步的半透明像素。面标记在 alpha 大于 0 的像素上写 85，透明处写 0，并与底色同一网格。法线、粗糙度、AO 在底色确定后按第 8 步重算。树墩 `0x0E57` v2 已按最近邻遮罩验收，那一份保持原样。

审核时把候选铺在纯色浅底和深底上。半透明边缘会和底色混合，轮廓是否平滑以这两张为准。

## 1. 准备源图和交付条件

- 导出原版 Graphic 的完整透明 PNG，保留裁框、留白、方向、孔洞和独立部件。记录逻辑尺寸、倍率、绘制偏移和关键结构位置。树墩为 `0x0E57`，源图 `static-0E57.png` 是 47 × 60，目标是 188 × 240，逻辑偏移为 `(-1, -16)`。
- 在专用绘图会话只上传该原版 PNG。若用于图像生成的参考需要放大，用整数倍最近邻放大原图。原图轮廓用于画母本，原图 RGB 用于判断外形、材质和明暗方向。母本通过第 6 步之后，最终颜色和边缘都来自第 7 步的一次缩小。
- 在提交时写明交付实际可下载的 RGBA PNG、未合成母本、浅底和深底全图对照、处理方式及验收结果。母本的文件格式、尺寸及透明度以下载文件实测为准。树墩实测母本为 864 × 1152 白底 JPEG。

## 2. 生成、对齐和导出

新 Graphic 按「当前制作顺序」执行。下面保留树墩 v2 当时的生成和导出记录。

1. 让 Grok Imagine 按原图重绘。先保证主要材质分界和明暗在游戏尺寸可读，再加入细纹。树墩的切面前唇要比切面暗，年轮要疏密交替。树皮保留连续的深纵沟，裸根要有顺向的浅色纤维，木屑的切面与侧面要有明暗差。
2. 若母本带不透明背景，先分离物件，检查根间空隙和九块木屑附近的白边。按切面前唇、树干、根尖等内部地标做局部对齐，九块木屑逐块对位。小缺口从同材质补色，只在窄边缘延拓邻近像素。全图查拉丝和错位。母本结构严重错位时先修母本。
3. 各部件的高清颜色直接采样到 4× 目标画布，缩放可用 Lanczos。合成时以高清母本为采样来源，避免来回缩放或全图平滑。47 × 60 游戏尺寸对照从 4× 成品另行生成。
4. 按「缩小技术方案」写入最终画布：去掉连到页边的页色，软遮罩预乘后做一次 Lanczos，半透明像素保留，全透明像素的 RGB 清零，保存无损 8-bit RGBA PNG。树墩 `0x0E57` v2 是此顺序之前的导出，它的 alpha 是原版的精确 4× 最近邻。
5. 下载 PNG 后独立读回核验。保存母本、上一版、候选、提示词、对照图和结论。按版本目录归档，发布时再按项目命名要求取对应 Graphic 的 PNG。

## 3. 树墩 v2 实际提示词

以下为提交给 Grok Bot 的完整提示词。用于新物件时替换 Graphic、画布尺寸、倍率、偏移、关键地标、部件数量和材质要求。首轮生成时把上一版对照替换为原版与候选。原英文提示词亦存于[素材档案](../art/skara-static-stump-grok-fullflow-review/prompt-v2.txt)。

```text
Redo 0x0E57 as v2 and finish the whole workflow yourself. The only source/reference is the original attached static-0E57.png from this conversation (47×60). Use its alpha and landmark positions for geometry. Source RGB is a reference for the lighting and shape only. Build the actual final colors entirely from a fresh Grok Imagine repaint. A nearest-neighbor enlargement of the original is allowed for Imagine input only. Do not use, interpolate, blur, blend, or sharpen the tiny source RGB or the previous final raster into the replacement. Restrict work to your sandbox and this asset.

PAINT: Generate exactly one new high-definition hand-painted isometric oak stump in the original pose and proportions, with the full shape and nine chips. Aim for crisp structure when reduced to 47×60: a clearly defined dark front lip under a warm cut face, several broken but readable light/dark growth-ring bands of different spacing, a single small drying check, a few dark continuous longitudinal grooves with warm raised ridges, and a clear pale fiber running along the diagonal exposed root. Separate light cut surfaces and darker faces of each chip. Preserve directional source lighting and brown saturation. Keep the larger relief and color contrasts, then add subtle fine grain. No radial crack pattern, smooth brown wash, softened rims, white halos, peeling strips, floor, shadows outside the object, text or extra chips. Preserve the isometric view and the cut-face outline, root tips and chip locations from the source.

ALIGN AND EXPORT: Matte the repaint if needed. Move or align each component using the landmarks and sample the painted RGB directly from the high-resolution master onto the final 188×240 grid in one resampling pass using a high-quality filter, e.g. Lanczos for resizing. Do not use a logical-size intermediate for the final RGB, repeated resizing, broad smoothing, or global sharpening. In areas of mismatch, preserve cut-face and bark separation and use local material-colored patches; restrict nearest-pixel extension to narrow edges of the same material. Review the entire cut face, trunk and roots for streaking, checking both light and dark backgrounds. The original mask is the only source of final alpha: exact 4× nearest-neighbor original alpha, invisible RGB zero, draw offset (-1,-16). Save and attach an actual lossless RGBA PNG named 0E57-v2.png. Attach the raw Imagine master and a separate full-image side-by-side of previous final and v2, at both 4× and 47×60, if possible. Never enlarge the 47×60 preview to create the final. Reopen the final bytes and report verification of 188×240, RGBA, exact alpha equality and remaining visual issues. If brightness or contrast is too low after output, use small selective material-contrast adjustments inside the sprite, not blanket sharpening.
```

## 4. 验收标准

- **文件和几何。** 树墩 v2 的下载文件为 188 × 240 的 8-bit RGBA PNG，alpha 与原版 4× 最近邻遮罩逐像素一致，透明像素的 RGB 为 0。面积平均缩回 47 × 60 后，用 `alpha ≥ 128` 比较，原版与候选的轮廓差为 0 像素。核对偏移、根间空隙、完整树墩和九块独立木屑。按「缩小技术方案」完成的新图，画布为原版宽高各乘 4，边缘 alpha 来自那一次像素混合，半透明像素数大于 0，透明度级数多于两级，透明像素的 RGB 为 0。浅底和深底上都看外缘是否还有页色浅点和原图像素台阶。
- **全图和游戏尺寸。** 浅底、深底上都看原版、上一版、候选。4× 检查切面、树皮、木屑和根部的连续性、材质方向、内部地标、边缘色污染和补色拉丝。47 × 60 检查切面前唇、树干纵沟和浅色裸根是否仍可辨识，同时检查整体体积、明暗和木屑的侧面。局部指标仅作辅助。
- **失败时回到对应步骤。** 母本缩到同尺寸时已偏淡，先加强生成提示词中针对具体部位的明暗分界。母本清楚、成品偏软时，检查重复重采样、低分辨率中间图和补色跨度。发现错位、白边或异常裂纹时，修正对应部位后重查两种背景下的全图。
- **归档与状态。** 记录工具和输入、完整提示词、生成张数、母本实际尺寸、处理参数、核验结果和当前验收阶段。自动处理与人工补绘耗时分别记录。若工具未披露 token 或费用，记录为未披露。Codex 日志的累计 token 差值仅表示会话用量。

树墩 v2 使用一次新生成。Grok 报告在高清稿局部修整了额外的放射裂纹。独立核验表明 v2 的切面、树干和裸根局部明暗高于 v1，两版几何检查均通过。游戏尺寸下微小年轮仍会合并。本版通过离线复核和用户美术验收，尚无游戏导入记录。[4× PNG](../art/skara-static-stump-grok-fullflow-review/0E57-v2.png) · [浅底全图](../art/skara-static-stump-grok-fullflow-review/comparison-light.png) · [深底全图](../art/skara-static-stump-grok-fullflow-review/comparison-dark.png) · [独立核验](../art/skara-static-stump-grok-fullflow-review/verification.json) · [工作记录](../art/skara-static-stump-grok-fullflow-review/README.md)

## 5. 材质贴图导出

这一节是「当前制作顺序」的第 8 步。底色按第 7 步确定后，用同一张底色、像素坐标和覆盖范围构建辅助图。树墩沿用 [v2 提示词](../art/skara-static-stump-grok-fullflow-review/prompt-v2.txt)，再向 Grok Bot 发送[材质导出提示词](../art/skara-static-stump-grok-material-review/prompt-material-maps.txt)，从已完成的 v2 继续处理。辅助图以确定性的数值处理生成，保持木纹和小尺度凹凸。宽泛的画面明暗不用于推导地面阴影或材质光泽。导入规范见[世界物体动态表面光照](world-surface-lighting.md)。

- `0E57-albedo.png` 为 RGBA，所有像素与已验收 v2 一致。
- `0E57-normal.png` 为 RGB，存单位长度的源贴图 XYZ 法线。客户端读取后转换为静态精灵数据图集的八面体编码。轮廓外使用 `(128, 128, 255)`。
- `0E57-ao.png` 为单通道灰度，对应清单的 `occlusion`。凹槽内适量降低，轮廓外为 255。
- `0E57-roughness.png` 为单通道灰度，干燥木材约 207，切面和裸根略低，树皮略高。轮廓外为 207。
- `0E57-faces.png` 为单通道灰度。此 Graphic 使用现有的单面朝向，可见像素为 85，透明处为 0。

五张 PNG 均为 8 位每通道、188 × 240。离线读回核对尺寸、模式、底色一致性、法线长度、外部中性值和面遮罩。替换运行时资源前，按材质验收流程检查方向光下的凸凹方向、AO 强度和木面高光。
