# Skara HD 静态精灵重绘指引

本指引适用于 Skara HD 中按 Graphic 替换的静态物件，包括单张精灵和由多张精灵组成的构件。草地、石路、屋面动画和实时光照各有制作约定，见《[Skara HD 素材制作与验收](hd-world-art.md)》。

**静态精灵的标准制作方式为固定画布。** 原资源定义画布、结构、锚点和透明覆盖率。优先保留高清母本中已对齐的底色、明暗和表面细节，再在原坐标局部修正。该流程适用于单件和多 Graphic 构件。每项工作记录 Graphic、实际提示词、制作参数、对照图和已完成的验收阶段。实际提示词随母本归档。

## 1. 查编号并建立基准

1. 用同一机位的游戏截图确定目标。在 UO-Memento 的 `art/skara-resource-catalog/catalog.json` 中查 `kind`、Graphic、尺寸、透明范围、地图实例的 X/Y/Z 和 Hue。外观相近的物件用实例位置再确认一次。
2. 从当前材质清单和构建包读取对应的逻辑尺寸、锚点、材质类别和贴图文件。先保存上一版，便于并排比较和回退。建筑构件与拼装道具同时记录邻件和相对层高。
3. 标出最影响辨识的结构、遮挡和孔洞。树墩标切面前后沿、年轮中心、根尖、根间空隙和独立木屑。灯柱标灯框、玻璃与底脚。石块标顶面、立面和石缝。保存未裁切的源图、逻辑尺寸、锚点和可见遮罩。先在同屏尺寸确认差异来自形状、采样还是照明。

### 生成版本与方法记录

每次新生成或复修另存一个素材版本，在版本目录保留生成记录。区分**素材版本**与**生成方法版本**。提示词、输入或母本改变时更新素材版本。合成流程或其参数发生变化时，记录新的方法版本或参数变体。使用相同方法复做时，可以沿用方法版本。

- **素材身份与沿革。** 记录 Graphic、素材版本、前一版、生成日期、选中的生成稿及验收状态。记录供对照的版本和实际导出的文件。
- **母本生成。** 记录工具名、工具披露的模型或构建版本、输入及各自用途、提示词原文、背景选项、生成稿文件与选稿理由。记录请求与返回的分辨率、质量档、调用次数、生成耗时、服务返回的计费单位和费用。自动合成耗时与人工补绘时间分别记录。工具未返回模型版本或用量时明确记为未披露。
- **合成与核验。** 记录方法名称和版本、源图与母本、脚本和可重建命令，以及缩放、透明度、材质参数和适用的局部配准。保存轮廓差异、同尺寸对照及离线、加载、实机各阶段的实测状态。旧样片有缺项时，可在下次复做时补上可核查的来源。

树墩自然树皮 v3 的[生成记录](../art/skara-static-stump-bark-v3-review/generation.json)保存了原提示词和两张参考图。[母本底色样片的记录](../art/skara-static-stump-bark-v3-master-rgb-review/review.json)保存了采用当前流程时的合成方法和验收数据。

## 2. 生成透明高清稿并复核外形

可用 ImageGen 生成母本，也可选用 **Grok Bot** 从原版透明精灵直接生成并导出 4× RGBA 素材。当前顺序是先辨认物体、组成部分、关系和材质，再按原版轮廓画工具最低分辨率的母本，对照原版改完后，用一次像素混合缩小到原版尺寸的 4 倍，并同时交 normal、roughness、faces、ao。步骤、`materials.json` 的条目格式和钱袋 `0x0E76` v6 的缩小结果见 [Grok Bot 高清静态精灵制作流程](grok-bot-hd-static-sprite-workflow.md)。两种方式都执行本指南的同尺寸全图验收。

- 用**源素材作为图像生成工具的几何参考**，生成透明背景高清稿。小精灵以整数倍最近邻放大，同时保留原裁框与透明留白。单件用对应 Graphic，多件构件用按原地图位置组装的参考图。已有高清稿可作为第二张材质参考。提示词明确两张输入各自的用途，逐一约束视角、主体比例、材质分界、落点、孔洞及独立部件的位置，并说明哪些表面细节需要重绘。先检查缩到游戏尺寸的效果，再决定微纹密度。
- 提示词先写物体的真实材质与状态，再按部位写纹理的尺度、方向、密度和对比度。每个部位区分主结构和微纹，注明哪些区域需要留出安静的色块、哪些破损在原图确实存在。例如这批树墩的树皮应连续贴附，以少量较长的浅纵沟为主；切面保留可读的年轮；裸根顺木纤维走向描绘；散落木屑只采用源图中的位置和数量。对金属、石材和织物分别按真实磨损、裂隙和纤维设定细节。高清采样时检查这些结构在游戏尺寸仍可辨识。
- 保留未配准的原始稿、最终选中的版本和对照图。等高对照只统一显示高度，保留各自宽度。以 alpha ≥ 128 提取可见包围盒，宽度差可用 `(新版可见宽高比 / 原版可见宽高比 - 1) × 100%`。这是外形筛查用的数值，不能代表剪影或内部线条重合。
- 对照顺序为原图、上一稿、修正版。分别看树桩的切面和根幅、灯柱的灯檐和底脚、砂岩的外轮廓和石缝、砧台的木台和斧头。只修有明确偏差的部位。保留已接近的稿件，并记录余差。外形对照只用于选稿，锚点和入画位置在配准时另验。
- 母本若画错物体状态、细节密度或结构位置，先修改该项提示词并重新生成母本，再在固定画布上复核。树墩和同类老化橡木素材可使用下方的 ImageGen v3 提示词，或使用 Grok Bot 指南的单图 v2 提示词。用于其他材质时，按源图替换结构清单和纹理特征。

## 3. 在原坐标的固定画布制作

- 以原裁框建立 4× RGBA 画布，锁定原逻辑尺寸、锚点、地图 Z 和 Hue。用原图的结构底图约束切面前唇、材质交界、落点、堆叠顶点、构件接口、孔洞和独立碎片。母本按完整画布统一换算到 4×，保持原点和透明留白；各部位在同一坐标取样。
- **母本 RGB 作为底色。** 按源画布对齐母本，完成 4× 重采样。在几何对应且覆盖可靠的区域保留母本的完整色彩、明暗与纹理。先核对切面前唇、年轮中心、根尖和遮挡关系。局部错位先对齐或补绘，独立木屑按各自的源位置匹配和对齐。树墩样片在边缘缺色处从同一部件的可靠像素延拓，发现软边、色边或明显拉丝时局部补绘。若必须继承原版主明暗，可使用历史方法 `fixed-canvas-v1`，只转移母本的局部纹理。
- **从原图 alpha 派生最终覆盖率。** 将配准后的母本底色与源遮罩合成，保持原裁框、锚点、透明孔洞和独立部件的位置。透明像素 RGB 清零，保留源边缘的部分覆盖。只有母本提供了相应的 RGB，才可填入源遮罩内。原遮罩能固定外缘，切面和材质交界等内部结构仍需看全图叠合。
- **同尺寸全图验收。** 浅底和深底分别对照原图、现用 HD、母本直接缩到 4× 的预览及套源遮罩后的候选。每组都提供 4× 和游戏逻辑尺寸。记录轮廓差、内部地标、细节与主明暗，也标记边缘局部补绘。做尺寸成本试验时，固定模型、质量、两张输入和提示词，实测各档原生出图与通过验收时的总成本。已有大母本的缩图可以评估细节保留。原生低分辨率出图的质量与账单需实际调用验证。
- 结构与母本持续错位、且局部重绘不足时，记录需要地标约束的区域和原因，再进行局部配准并重验。对需要改变外形的重设计，另记录已确认的目标外形及验收基准。旧树墩的整件地标变形仅作为历史对照。
- 单张精灵的绘制偏移按原图逻辑尺寸计算，为 `(22 - floor(width / 2), 44 - height)`。不要把等高预览图裁成最终素材，也不要用高清文件的尺寸重新算锚点。灯柱可分别对齐灯檐、玻璃、灯杆和底脚，砂岩则按顶面和两侧立面校准，并检查实际堆叠后的边线。
- 检查透明轮廓和实体内部的 alpha。保留轮廓的部分覆盖像素。对原本应不透明的区域，如果生成图普遍存在接近 255 的 alpha，可把高值收敛到 255，再检查边缘和接缝。上一轮在砧台使用了 `alpha >= 247 → 255`，这个值只用于该批画面的修正。
- 把配准后的 PNG 放进 [静态精灵源图目录](../tools/skara-sources/statics/README.md)，按四位大写十六进制 Graphic 命名。新编号登记到 [生成器的 `authored_statics`](../tools/skara-hd.py)，确认木材、金属和砂岩类别正确。生成器会原样打包配准底色。单面静态精灵随源图提供完整的法线、粗糙度、AO 和面标记时，生成器保留整组贴图。其余素材由生成器派生辅助图。派生贴图是对表面的估计，验收时按对应客户端的渲染路径确认使用情况。砂岩三个面的分界应与配准画面一致。灯柱检查发光遮罩有内容且只覆盖灯玻璃，发光锚点仍用逻辑像素。

### 多 Graphic 构件

先做一张完整母图，按地图实例的 X/Y/Z 投影和每张 Graphic 的锚点分配像素，再切入各自的固定画布。斧柄、钢刃、木板等相连形状在母图上检查。必要时在不透明的内部切口留少量相同像素的重叠，带部分透明度的像素只分给一张切片。除尺寸合法外，确认每张切片都有可见内容，再用正序和逆序重组，检查是否与母图逐像素一致。

砧台还需要检查地面深度。它的每张切片沿用实例的 `X+Y` 深度，地面会遮住分给更靠后地图行的像素。用 [砧台切片脚本](../tools/skara-slice-chopping-station.py) 读取地图格和原图矩形，按每个像素下方的地图行筛选切片。仅保留能通过地面深度的候选，再选最近的合格深度。离线重组之后，还要用带深度缓冲的渲染验证，尤其检查跨地块的三角缺口。

**发布前检查。** 跨地块构件先用地图实例、地面 Z 和客户端实际绘制顺序做一次渲染对照。对同一机位分别启用和停用深度测试，统计本应显示的像素有多少被地面盖住。砧台的通过条件是地面遮住 0 个已配准像素。若母图只有少量边缘超出原切片可绘制范围，单独记录裁切数量。出现大块缺失时应回到配准和切片分配排查。砧台脚本只支持此处的平地，坡地或高低错层要按实际地面网格和深度计算。

**保留母图和计算口径。** 目前砧台脚本读取已配准的 `536×572` RGBA 母图，按 `(6916, 204, 0)` 附近的九个实例切片。脚本最多允许裁去可见像素的 0.2%，这是本构件的防误裁阈值。双顺序重组的比较基准是裁去越界像素后的母图。深度测试还要单独报告剩余像素被地面盖住的数量。上游从生成图配准到母图的操作曾用临时脚本完成，仓库内可重复执行的部分从已配准母图开始。

## 4. 暂存构建并更新资源包

从 TazUO 仓库根目录运行。Python 环境需要 Pillow 和 NumPy。下面假设 UO-Memento 与 TazUO 并列检出。

```sh
skara_stage="$(mktemp -d)"
python3 tools/skara-hd.py \
  ../UO-Memento/art/skara-resource-catalog \
  "$skara_stage/evidence" \
  --output "$skara_stage/pack"
```

生成器会检查尺寸、图像通道、面编号和地块过渡。构建通过后，从暂存包把本次目标 Graphic 的底色、辅助图和适用的发光遮罩复制到 [SkaraHD 资源目录](../src/ClassicUO.Client/Data/WorldMaterials/SkaraHD/manifest.json)，同时合入对应的 `tiles` 和 `emitters` 条目。核对宽高、倍率和锚点与旧清单一致，其余清单条目保持一致。完整构建可能重新编码许多未改动的 PNG，审查时优先比较解码像素，并限定实际复制清单。

先备份本次会替换的源图、运行时 PNG 和清单条目，回退时成组恢复。发布前核对九张切片是否来自同一版母图。构建会复制 `Data/WorldMaterials` 到输出目录。若直接同步现成的调试客户端，先确认实际启动目录，再同步其中的同一批 PNG 和对应清单条目。本机 macOS 调试输出示例为 `bin/Debug/net10.0/osx-arm64/Data/WorldMaterials/SkaraHD`。文件同步后重启客户端，让它重新读取清单并创建图集。

## 5. 验收并留存证据

1. **离线几何验收。** 先核对 Graphic、裁框、倍率和锚点。将候选放在与源图相同的逻辑画布，按面积平均缩回原尺寸。以 `alpha ≥ 128` 分别建立二值遮罩，记录仅一方可见的像素数及剪影交并比。标准高清替换要求差异为 **0 像素**，有内容时交并比为 **100%**。核对独立部件数量、透明孔洞、落点和接口。多 Graphic 构件在原锚点组装后按同样口径检查整件，再核对切片重组与实际深度。
2. **离线美术验收。** 明底和暗底并排比较原图、现用 HD 和候选，分别检查游戏尺寸与放大视图。游戏尺寸核对剪影、材质可读性和主明暗。放大核对材质细节的形状、方向、密度与对比度是否符合物体实际特性，检查面与面的交界、透明边缘、色边和错配斑点。只在细节密度影响材质辨识时回调。底色、透明遮罩、对照图、适用的地标和验收结果一并留存。法线、AO、粗糙度、面标记或发光遮罩在适用时另按材质规范检查。
3. **客户端加载。** 用本地渲染测试调用 `SkaraHdMaterials.GetStatic`，确认材质包中的目标编号返回 4 倍图集区域、保留原精灵中心、具有预期的透明和不透明像素。开启原版对比分支后应返回原精灵。上一轮的 Metal 检查使用临时程序，仓库目前没有对应的持久测试入口。
4. **实机画面。** 重新启动加载新资源包的客户端，在同一机位拖动原版／HD 分割线。锁定缩放、照明、Hue 或材质染色及后处理，再测试连续缩放和平移。对灯具补做夜间检查，对带 Hue 的石块查看实际地图实例。分别记录离线、加载、实机三项结果。

现象可帮助定位问题。整件仍显示旧图时，先核对实际客户端目录、Skara 区域和原版对比开关，再查清单、Graphic 和尺寸回退。离线完整但入画露出地块形状时，先查切片深度。静止时完整但移动出现细缝时，查切口覆盖、重叠和图集取样。实机记录注明客户端版本、地图坐标、缩放、Hue 及光照。Metal 图集读取和独立深度测试分别证明加载与遮挡行为，完整场景的昼夜、染色及移动效果应单独验收。

## 案例与更新记录

### 2026-11-25 · 树墩 0x0E57 的 ImageGen 流程与提示词

树墩 `0x0E57` 再生成时，以[放大的原始精灵](../art/skara-static-stump-review/source-enlarged.png)作为输入 1，锁定完整画布、透明留白、外形及木屑位置。以[v2 高清母本](../art/skara-static-stump-bark-v2-review/fixed-canvas-master.png)作为输入 2，参考连续贴附的树皮和整体明暗。使用 ImageGen 透明背景选项。

将最清晰的细节集中在切面和裸根。切面使用疏密不一的细年轮、局部端面木孔和一条轻微干缩裂纹。裸根沿根部走向加强长纤维。树皮在选定的浅纵沟和沟脊间使用中等对比，保留沟间平整的木面。出图后沿用上面的母本底色与源遮罩流程，输出 `188 × 240`，逻辑尺寸 `47 × 60`，偏移 `(-1, -16)`。核对原轮廓、九块木屑，以及年轮、纵沟和木纤维缩至游戏尺寸时的可读性。已验证样片的源轮廓差为 0 像素。与原图相比，切面偏亮，延拓区域的边缘偏软，仍是美术复核项目。本轮新增生成调用为 0，低分辨率原生出图试验待验证。[浅底全图](../art/skara-static-stump-bark-v3-master-rgb-review/comparison-light.png) · [深底全图](../art/skara-static-stump-bark-v3-master-rgb-review/comparison-dark.png) · [样片、耗时与重建命令](../art/skara-static-stump-bark-v3-master-rgb-review/README.md) · [原提示词与输入](../art/skara-static-stump-bark-v3-review/generation.json)。

```text
High-definition hand-painted 2D isometric weathered oak stump. Input 1 is the exact fixed full-canvas geometry of the game tile: in place, retain its narrow trunk, cut-face ellipse and front lip, root forks and diagonal pale exposed root, exactly nine distinct chips at their original positions and original transparent lower margin. Input 2 is the previous quiet intact-bark redraw; preserve its calm bark silhouette and the continuity of its planar surfaces, but add a clearly visible second tier of carefully painted texture and relief. The cut face shows several unevenly spaced, crisp thin wood growth lines alternating earlywood and latewood tones, tiny visible end-grain pores grouped selectively, and a single restrained drying check. On the side, paint a handful of distinct continuous shallow longitudinal furrows with narrower branching grain that hugs the trunk and roots, with medium-contrast subtle golden light on their ridges and a dark narrow edge on the opposite side. The oak bark remains intact and flush: no loose flakes, hanging strips, curlicues, projecting scales or extra chips. The pale diagonal root should show crisp long aligned wood fibers, a subtle color transition into the dark trunk and some tight contrast near the root fork. Sharpen each existing chip's cut face and directional fiber. Concentrate the strongest details on the cut face and exposed root, secondary texture on selected bark ridges with quiet intervening surfaces. The texture and groove details should be visible when viewed small. Preserve the exact full framing and aspect, same original geometry, broad shading and transparency. One isolated sprite, no floor, surrounding shadow, text or other objects.
```

### 2026-11-25 · 树墩早期自然树皮迭代与固定画布验证

- 同一个物体的表面按实际材质分配细节。对树墩，树皮采用连续、低对比的浅纵纹，切面保留清楚但克制的年轮，裸根描绘顺势细纤维。新增翘皮会改变物体破损状态。原图的九块散落木屑从源透明遮罩保留。
- 两次 ImageGen 分别用于减少树皮碎片感、复修切面和木片。最终在原画布提取材质细节。新旧 4× 样片 alpha 逐像素一致，缩回源尺寸后与原轮廓相差 0 像素。两次实际提示词、局部纹理读数和明暗对照见[自然树皮样片](../art/skara-static-stump-bark-review/README.md)。

### 2026-11-25 · 树墩源轮廓试做

- 树墩 `0x0E57` 以原图为几何基准，用 ImageGen 母本提供年轮、树皮和根部材质。主体以切面和根尖地标配准，九块木屑分别配准到原位置。
- 用源图的透明覆盖率约束成品。原尺寸下以 `alpha ≥ 128` 比较，候选与源轮廓差异为 0 像素，当前高清版与源图差异为 427 像素。明暗底色对照、参数和重建命令见[离线样片](../art/skara-static-stump-review/README.md)。

### 2026-11-25 · 固定画布复做

- 当源图结构清楚且只需添加表面纹理时，从原坐标保留结构、明暗和透明度，再用同画布母本的局部高频补材质。以 4× 画布整体重采样，保留原点、透明留白和内部结构。用原布局限制母本影响。地标配准仍适用于需要更完整继承母本内部造型的版本。
- 固定画布试稿和地标配准试稿均通过同一逻辑轮廓检查。前者更贴近源图明暗，后者保留更多母本年轮和树皮细节。试稿与两种成本口径见[固定画布样片](../art/skara-static-stump-fixed-review/README.md)。

### 2026-11-24 · 砧台入画后出现三角缺口

- 旧切片可在离线图中逐像素拼回去，但把部分木板和斧头分给了更靠后地图行的切片。游戏中较前排的地面盖住这些像素，露出的三角形与地面地块形状一致。
- 新切法先检查每个像素对应的地面深度，再分配到能绘出的原切片。保留原 Graphic、X/Y/Z、尺寸和锚点。Metal 测试复现旧版 29,719 个可见像素被地面遮住，新切法为 0。对照图位于 UO-Memento 的 `art/hd-2d-ingame/skara-hd/chopping-station-depth-comparison.png`。
- 随后用同一流程处理外形复核后的四组稿件。砧台新版的母图有 28 个边缘像素超出可绘制范围，切片时已裁去。Metal 复测中地面遮住 0 个砧台像素，12 个 Graphic 的图集加载和原版切换通过。项目资源包及本机调试客户端均已更新。离线对照见 UO-Memento 的 `art/hd-2d-ingame/skara-hd/skara-four-static-installed-v3.png`。

### 外形复核 · 树桩、灯柱、砂岩块与砧台

- 以原图高度为基准，树桩收窄根幅后从约宽 18% 改为约窄 6%，根部走向仍有差异。灯柱先加宽，发现灯檐偏宽后再收窄，最终从约窄 13% 改为约宽 2%。
- 砂岩块约窄 2%，保留该稿，顶面分缝仍有偏移。砧台缩小斧头并收细斧柄，整体宽高比与源图相差不到 1%，斧刃曲线仍有差异。
- 本次修订止于图片评审，未配准或导入。三栏对照存于 UO-Memento 的 `art/hd-2d-ingame/skara-hd/reference-redraw-review/comparison-revised.png`。

### 2026-11-24 · 同批静态精灵按源图参考重做

- 树桩、灯柱和砂岩分别以对应 Graphic 的源图作为图像参考，砧台以原版九块拼合图作为参考。树桩按切面与根部配准，灯柱按灯头、灯杆和底脚分段配准，砂岩分别配准顶面和两侧立面。砧台在整图上对齐木台和斧头，再切回九个原有矩形。
- 新对照图存于 UO-Memento 的 `art/hd-2d-ingame/skara-hd/skara-four-static-reference-comparison.png`，包含原版、上一版 HD 与本次图像参考稿。实际 Hue 和动态光照仍以实机画面验收为准。

### 2026-11-24 · 树桩、灯柱、砂岩块和砧台

- 树桩 `0x0E57` 从 `47×60` 配准到 `188×240`，明确切面外沿、年轮和根部。灯柱 `0x0B24` 从 `26×103` 配准到 `104×412`，分别处理金属框、玻璃和发光遮罩。
- 砂岩块 `0x076C` 从 `44×65` 配准到 `176×260`，顶面和两侧立面分别对准投影，再检查相同 Graphic 按 Z 堆叠的表现。
- 砧台 `0x1274–0x127C` 从同一张母图切成 9 张，按 `(6916, 204, 0)` 附近的地图实例重组。首次加载检查发现 `0x1278` 的最大 alpha 只有 254。将该母图中应不透明的高值收敛后重新切片，实心区域与半透明外沿通过检查。发布时只更新 12 个目标 Graphic 及相关资源和清单条目。
- **已验证**：全包暂存构建，砧台双顺序逐像素重组，Metal 下 12 个新精灵的图集尺寸、中心、alpha 和原版对比分支。**待验收**：游戏内同机位日夜、带 Hue 的石块及连续缩放。对照图存于 UO-Memento 的 `art/hd-2d-ingame/skara-hd/skara-four-static-comparison.png`。生成提示词见 [源图说明](../tools/skara-sources/statics/README.md)。
