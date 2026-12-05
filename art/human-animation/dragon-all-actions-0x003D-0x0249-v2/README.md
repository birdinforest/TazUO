# `0x003D` / `0x0249` 龙全动作高清帧 · v2 离线评审

本批次补齐首轮侧向步行、飞行以外的所有可解码动画帧。`0x003D` 共 **455 帧、17 个动作组、85 段方向序列**；`0x0249` 共 **255 帧、9 个动作组、45 段方向序列**。两个 GraphID 均写入目录、文件名和逐帧清单。每帧交付透明 `2×` 与 `4×` PNG。本目录保留离线评审源；已将同名帧安装到[客户端 GraphID 运行包](../graphid-hd-runtime/)，加载约定见[文档](../../../docs/graphid-hd-animation-pack.md)。

评审清单的 `runtimeImported: false` 指本评审目录并非构建输入；构建读取上面的 GraphID 运行包。

## 原版与高清对照

- [四种动作的原版／高清静帧总览](comparison-overview.png)；[相邻帧抽样](motion-sample-contact.png)。
- [0x003D 全动作交互对照](0x003D/review.html)、[0x0249 全动作交互对照](0x0249/review.html)：每个动作和方向均可逐帧查看原版 MUL、上一版 HD、本版 HD，并切换 Hue 2944、浅色背景和播放速度。
- 代表循环 GIF：`0x003D` [步行](0x003D/previews/walk-side.gif)、[攻击](0x003D/previews/attack-side.gif)、[施法](0x003D/previews/cast-quarter.gif)、[正面飞行](0x003D/previews/flight-front.gif)、[侧向飞行](0x003D/previews/flight-side.gif)、[空中倒地](0x003D/previews/aerial-fall-side.gif)；`0x0249` [骑乘飞行](0x0249/previews/flight-side.gif)、[喷火](0x0249/previews/mounted-fire-side.gif)、[倒地](0x0249/previews/mounted-fall-side.gif)。攻击、施法、正面飞行、空中倒地、喷火和倒地另有同名 `-hue-2944.gif`。
- [0x003D 逐帧清单](0x003D/manifest.json)、[0x0249 逐帧清单](0x0249/manifest.json)。帧路径分别位于 `frames-2x/`、`frames-4x/`；每帧的套蒙版前板绘裁样在 `stages/pre-mask-4x/`。首轮已通过的 41 个交付帧位不重复存储裁样。

## 原素材与制作方法

原帧来自 `/Users/forrrest/projects/UO-Memento/Client/Data Files`。`0x003D` 来自 `anim.mul`；`0x0249` 依据 `Bodyconv.def` 的 `585 -1 -1 -1 221`，实际由 `anim5.mul` 的 `0x00DD` 解码。每次烘焙都重新解码客户端 MUL，并逐帧对比归档源 PNG 的像素、裁框和锚点。`0x0249` 的 255 个源姿势与 `0x003D` 的源姿势逐像素相同，故引用相应画格颜色，同时各自保留动作组、方向、帧号和锚点。

依照[第 35 轮画板流程](../../../docs/hd-animation-frame-production.md#当前标准流程--自动生成到交付)，其余 435 个 `0x003D` 姿势排成 140 张原坐标画板；按四格、两格和单格布局分别绘制。画板输入为[逐帧源图和画格计划](0x003D-board-plan.json)及[共用龙材质母图](../player-hd-v1/dragon-walk-review/reference-master.png)。[画板提示词与输入校验值](board-prompt-provenance.json)记录每张画板的实际初稿、重绘提示词、源板与成片 SHA-256；[原画板](boards/source/)与[绘成画板](boards/painted/)均保留。存在明显错位的 11 张画板经过局部或整板重绘，旧稿存放于[拒稿目录](boards/rejected/)；第 073 板仅采用重绘后的第 3 格，其余三格沿用原画板。

新帧的可见 RGB 来自对应画格。源帧用于轮廓 alpha、裁框、锚点及缺笔时选择同格的相应材质颜色；站立方向槽 2 的大腿有下述局部 alpha 例外。未把原帧或上一版 HD 的 RGB 贴入新画格。先输出 `4×`，再由同一成片缩成 `2×`。沿用首轮通过成果的 `0x003D` 侧向步行与飞行共 20 帧；`0x0249` 有 21 个帧位指向这些相同的源姿势。本轮新的交付帧位共 **669**，旧成果复用帧位共 **41**。

### 2026-11-26 · `0x003D` 站立方向槽 2 后腿修复

[用户截图](references/0x003D-standing-d2-user-report.png)中的大腿缺口来自源帧 alpha：原[第 010 板](boards/rejected/0x003D-board-010-v1.png)已画出完整大腿，套蒙版时内侧被裁掉。本次以[局部重绘候选](boards/repair-inputs/0x003D-board-010-thigh-imagegen.png)替换该板左下角的方向槽 2 画格，其余三格的归一化像素完全不变；再用[局部蒙版例外](mask-exceptions/0x003D-g01-d2-f00.png)恢复大腿与膝部连接处的 2,270 个 4× 像素。[修复前后对照](0x003D-standing-d2-thigh-before-after.png)和[修复记录](0x003D-standing-d2-thigh-repair.json)保留输入哈希、边界多边形及新增范围。帧的 `191×140` 原裁框、`centerX=53`、`centerY=1` 与动作组、方向、帧号保持不变。运行包版本为 `7.0.1-board-all-actions-thigh-repair.1`。

### 2026-11-27 · `0x003D` 站立方向槽 2 额头与后腿小腿修复

用户再次报告同一侧向站立帧的额头及后腿脚腕上方缺口。核对第 010 板可见两处本来已有完整绘制，缺口来自旧源 alpha 裁边。以现有画格自身的 RGBA 为唯一补色来源，在限定的额头、后腿小腿区域分别恢复 1,890 与 293 个 4× 像素；此前大腿例外保持不变，其他帧与锚点不改。[前后对照](0x003D-standing-d2-forehead-shin-before-after.png)、[修复记录](0x003D-standing-d2-forehead-shin-repair.json)及[重跑脚本](../../../tools/human-animation/repair-dragon-standing-forehead-shin.py)留档。新运行包版本为 `7.0.2-board-standing-forehead-shin-repair.1`。本次仅完成素材及构建校验，游戏内效果尚未审查。

## 检查结果与限制

- [画格审计](0x003D-board-audit.json)：140/140 张板、435/435 格齐全；源轮廓内直接板绘覆盖率平均 **94.16%**，最低 **85.6%**，没有低于 85% 的画格。其余部分从同格同材质的近邻板绘颜色补齐。
- [交付校验](validation.json)：`0x003D` 455 张、`0x0249` 255 张，两档均齐全；除上述单帧局部 alpha 例外外，新板绘帧的 alpha 与源帧逐像素放大一致，透明像素 RGB 清零；逐帧尺寸、锚点、时序、画板校验值、Hue 图片及对照页引用均通过。`0x0249` 与同源 `0x003D` 帧的 2× 像素一致。
- 首轮保留的 `0x003D` 10 张侧向步行帧使用原先已认可的蒙版边缘；与本轮严格源 alpha 的规则相比，二值轮廓差异最多约 **2.85%**。清单将这 10 帧标为旧版复用，不计入本轮新制覆盖率。
- 已目视抽查攻击、施法、正面飞行、骑乘喷火及相邻帧；所有动作和方向均有动态离线对照。客户端构建与运行包文件校验通过。Hue 2944、近景采样密度、骑手叠层与游戏内播放仍需客户端实机验收。

## 重建

在仓库根目录运行；需要 Pillow、NumPy、OpenCV。画板生成后使用内置 ImageGen 绘制，`boards/painted/` 是可复用的烘焙输入。

```sh
python3 tools/human-animation/audit-dragon-all-action-boards.py \
  art/human-animation/player-hd-v1 \
  art/human-animation/dragon-all-actions-0x003D-0x0249-v2

# 如需从保留的重绘候选重建站立后腿修补与局部蒙版：
python3 tools/human-animation/repair-dragon-standing-thigh.py \
  art/human-animation/player-hd-v1 \
  art/human-animation/dragon-all-actions-0x003D-0x0249-v2

python3 tools/human-animation/bake-dragon-all-actions.py \
  '/Users/forrrest/projects/UO-Memento/Client/Data Files' \
  art/human-animation/player-hd-v1 \
  art/human-animation/player-hd-v1/dragon-complete-v6-review \
  art/human-animation/dragon-side-motion-0x003D-0x0249-v1 \
  art/human-animation/dragon-all-actions-0x003D-0x0249-v2

python3 tools/human-animation/make-dragon-all-action-extras.py \
  '/Users/forrrest/projects/UO-Memento/Client/Data Files' \
  art/human-animation/dragon-all-actions-0x003D-0x0249-v2

python3 tools/human-animation/validate-dragon-all-actions.py \
  art/human-animation/player-hd-v1 \
  art/human-animation/dragon-all-actions-0x003D-0x0249-v2
```
