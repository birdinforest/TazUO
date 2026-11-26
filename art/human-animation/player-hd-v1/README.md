# 玩家、龙与装备动画：高清素材与客户端接入

2026-11-24。以用户截图为外观参考，导出全部可读取的原始动画帧，并制作保持原时间轴与锚点的高清素材包。原 `hd-2x/` 仍保存第四版龙与第三版人物、装备；开发客户端现在用独立的[GraphID 运行包](../graphid-hd-runtime/)覆盖 `0x003D` 与 `0x0249` 为第七版全动作龙帧。`0x1718` 已换成[画格动画帧版](../equipment-0x1718-painted-v2/)；`0x201D` 已换成[画格动画帧版](../equipment-0x201D-painted-v1/)（`1.1.2-fringe-color.1`）。`0x13FF` 仍为[未达到画格标准的程序化试验帧](../equipment-0x201D-0x1718-0x13FF-v1/)。加载与新增动画方式见[GraphID 包文档](../../../docs/graphid-hd-animation-pack.md)。

完整步骤、母图提示词与后续补画模板见 [HD 动画帧制作指南](../../../docs/hd-animation-frame-production.md)。

## 资源对应

| 截图目标 | Graphic / 物品 ID | 实际动画来源 | 导出帧数 | 状态 |
| --- | --- | --- | ---: | --- |
| 未骑乘的有翼龙 | 用户确认龙体 `0x003D` | `anim.mul`，高动作组 | 455 | 已导出全部有数据的组与五方向 |
| 骑乘的有翼龙 | 小龙骑乘物品 `0x0249` | `Bodyconv.def` 映射为 `anim5.mul` 的 `0x00DD`，低动作组 | 255 | [第四版本地测试](dragon-0249-mounted-review/README.md)涵盖九组及五方向 |
| 男性人物基底 | `0x0190` | `anim.mul` 的 `0x0190`，人物动作组 | 1,050 | 已导出；`0x0190` 不是龙体 |
| 龙袍 | `0x201B` | `tiledata.mul` → `0x01A5`，`anim.mul` | 1,050 | 已导出 |
| 皮帽 | `0x1DB9` | `tiledata.mul` → `0x0230`，`anim.mul` | 1,050 | 已导出 |
| 武士刀 | `0x13FF` | `tiledata.mul` → `0x0273`，`anim.mul` | 1,050 | 已导出；六张原帧透明 |
| 鳞甲护脖 | 用户确认 `0x660D` | `tiledata.mul` → `0x0636`；`Bodyconv.def` → `anim5.mul` 的 `0x0250` | 0 原帧 / 1,050 替代帧 | 本地原槽为空；复用皮护脖轮廓与动作，改成灰银色并加金属细节，尚无真实鳞甲造型 |
| 皮护脖动作参考 | `0x13C7` | `anim.mul` 的 `0x0222` | 1,050 | 仅供未来重建护脖姿势，不能冒充 `0x660D` 原画 |

用户确认未骑乘龙体为 `0x003D`，本地 455 帧均可读取。Memento `RidingDragon.cs` 的小龙掉落分支把骑乘物品设为 585（`0x0249`）。客户端 `Bodyconv.def` 将其映射到 `anim5.mul` 的 221（`0x00DD`），其中动作组 2、方向槽 1 与骑乘截图对应。大型龙骑乘物品 586（`0x024A`）另指向 `anim5.mul` 的 `0x00DE`。原始龙素材为红橙色，灰色可由游戏 Hue 得到。用户已确认护脖编号为 `0x660D`。

## 文件及质量状态

- `references/`：用户提供的三张场景截图。
- `source/`：5,960 张原始解码 PNG（含 1,050 张护脖参考素材）及 [逐帧清单](source/source-manifest.json)。所有原有帧、动作组、五方向和中心偏移均保留。
- `review-2x/`：相同 5,960 帧的 2× 采样稿及 [采样清单](review-2x/review-manifest.json)。使用预乘 alpha 的 Lanczos 缩放，保持动画结构；没有新画鳞片、衣纹或金属细节。
- `hd-2x/`：5,960 张 2× 高清帧、255 张骑乘龙的 4× 测试帧与[导入清单](hd-2x/manifest.json)。其中 455 张未骑乘龙帧和 255 张骑乘龙帧为 `4.0.0-review.1`。1,050 张 `0x660D` 沿用皮护脖替代轮廓。
- [第三版归档](versions/v3-material-detail/README.md)保存完整资源包、母图与生成脚本。[龙侧向步行样片](dragon-walk-review/README.md)已批准。[0x003D 完整离线评审包](dragon-003d-full-review/README.md)收录五个存储方向和全部 455 帧，采用独立目录供验收。
- [0x0249 骑乘龙评审包](dragon-0249-mounted-review/README.md)记录独立的 255 帧动画、绘制提示词、版本清单与动态对照。
- [第二版与第三版对照](hd-v3-comparison.png)和[第三版龙步行对照](hd-v3-dragon-walk.gif)采用 `Hue 2944` 的离线调色。[龙底色对照](dragon-hd-review.png)和[装备底色对照](player-hd-review.png)展示第三版的独立精灵。[原版、首版、第二版对照](hd-v2-comparison.png)和[第二版步行预览](hd-v2-walk.gif)记录之前的迭代。
- `concepts/dragon-wing-shape-rejected.png`：最初因轮廓差异排除在直接替换稿之外的 ImageGen 实验，输入当时为 `0x003B`。用户后来选定这张图作为材质标准。它与步行评审目录中的 `reference-master.png` 是同一文件，配准后用于 `0x003D` 的步行候选。

## 第四版龙的本地测试

从仓库根目录执行以下命令，将评审包中未骑乘龙的 2× 帧装入开发客户端。脚本核对评审清单及第三版的帧序、尺寸和锚点。它只替换 `dragon-unmounted` 的 PNG 和对应清单项。

```sh
python3 tools/human-animation/install-dragon-review.py art/human-animation/player-hd-v1
bash dev-run.sh
```

游戏内输入 `-hdanim status` 查看开关、加载帧数和龙的版本。开关关闭时用 `-hdanim on` 启用。客户端首次绘制未骑乘龙高清帧时会记录版本、动作组、方向槽和帧号。要回退未骑乘龙，从第三版归档恢复 `hd-2x/dragon-unmounted/` 及清单中的 `dragon-unmounted` 条目，再重新构建和启动。

骑乘龙的导入、三档切换与实机记录见[骑乘龙测试](dragon-0249-mounted-review/README.md#本地游戏测试)。

## 复建与后续验收

从仓库根目录运行，需本地可用的 UO 客户端素材、Pillow、NumPy 和 OpenCV。

```sh
python3 tools/human-animation/export-player-source.py \
  '../UO-Memento/Client/Data Files' \
  art/human-animation/player-hd-v1/source
python3 tools/human-animation/build-review-2x.py \
  art/human-animation/player-hd-v1/source \
  art/human-animation/player-hd-v1/review-2x
python3 tools/human-animation/build-player-hd.py \
  art/human-animation/player-hd-v1/source \
  art/human-animation/player-hd-v1/hd-2x \
  --materials art/human-animation/player-hd-v1/concepts/material-master.png
python3 tools/human-animation/make-review-sheets.py
dotnet build src/ClassicUO.Client/ClassicUO.Client.csproj -c Debug --no-restore
```

构建会把 `hd-2x/` 复制到输出目录 `Data/HDAnimations/`。客户端在玩家的男体、指定装备和骑乘龙，以及世界中的 `0x003D` 龙的绘制路径按需载入对应高清帧；2× 和 4× 帧分别按二分之一与四分之一比例绘制，维持原世界尺寸、中心偏移和旧动作时间轴。用 `-hdanim on` 启用、`-hdanim off` 关闭；`-hdanim` 或 `-hdanim status` 只报告状态，`-hdanim toggle` 才切换。高清文件缺失或损坏时使用原动画；重建护脖没有对应原动画，因此关闭高清时该层可能不可见。

### 2026-11-24 未显示高清细节的排查与修正

用户实机截图的龙 Graphic 为 `0x003D`、Hue 为 2944，和本包龙体 ID 相符。前版客户端仅在 Skara 地块高清层启用时才以近景屏幕分辨率绘制世界；否则高清动画先缩到原密度的世界缓冲，再把整张缓冲放大。原首版龙图在缩回 1× 后的代表帧与原图平均每个 RGB 通道只差约 1.8/255，因此画面几乎看不出变化。

现让高清动画包启用时沿用 Skara 的近景原生分辨率世界绘制路径，使 2× 精灵的额外像素有机会进入最终画面。同时增强龙身鳞片和布料细节对比，龙翼膜保持原有较平滑的形态。后续截图显示 `off; 5960 frames available; 100 loaded`：包确实曾加载，100 是缓存数，截图时高清绘制已关闭。新版无参数 `-hdanim` 只报告状态；`-hdanim status` 同时报告最近是否真的绘制高清龙帧。现有游戏进程必须重启后才会加载重新构建的代码和 PNG。

2026-11-24 验证：`dotnet build` 为 0 错误；构建输出有 5,960 张 PNG 与清单；逐帧核对了尺寸和锚点。开发客户端已启动并读入给定客户端数据，日志到达世界渲染目标创建；尚未进入角色场景，因此不能据此宣称染色、装备分层或动态画面通过实机验收。

接下来按 [Skara HD 素材规范](../../../docs/hd-world-art.md)验收：在实机依次核对五个存储方向、镜像后的八个方向、走跑与骑乘、装备分层、Hue、脚点、阴影、夜景和缩放。尤其检查龙翼及长袍的相邻帧是否出现细节游动。若需达到更高的美术质量，应以共用姿势／模型或逐帧修订重新制作母稿，并为 `0x660D` 重建真实鳞甲造型。

### 白边修复与第二版素材

动画加载器原先把直通 RGBA 直接上传，渲染器用预乘 alpha 混合。染色 shader 又把 RGB 除以 alpha 来还原原色。旧输入会把低覆盖率边缘误当作亮色，越过调色板亮度的正常取样位置。现在使用与静态高清一致的预乘上传方式，把裁框边缘复制到图集边缘缓冲。素材端用紧邻像素生成透明过渡，限制亮部和新纹理进入外缘。

按静态流程保留源图、材质母图和三版对照。每个动作的源帧先按动画原点对齐，再用相邻帧的双向光流传递同一材质坐标。置信度低的遮挡和新露出部位降低纹理强度。循环动作从同一个参考姿势向两侧跟踪，并平滑混合两条结果。龙身与翼膜分配不同的材质，长袍沿原褶皱补织纹，皮帽加皮纹，刀刃强化已有亮面。完整实机验收仍需观察快速遮挡与相邻动作切换。

本轮逐帧检查全部 5,960 帧。将透明覆盖率缩回逻辑分辨率后，与对应源轮廓相比为 0 个差异像素。独立 Metal 测试覆盖 256 档 alpha，用客户端实际 Hue shader 和测试调色板复现亮边。50% 覆盖率在黑底上从旧路径的 124 降到修正后的 101，符合预乘覆盖率。

方向槽 2 的龙步行、飞行、骑乘步行和长袍持械步行样本中，在光流判定可靠的区域，随动作追踪的材质样本在对齐后比固定坐标的样本少变化约 53%–57%。这个检查使用相同的运动估计，评估的是材质采样的一致性。飞行和骑乘的高置信度区域只约占三成，翼膜快速转向和遮挡仍是实机复核重点。构建输出已核对，5,960 张 PNG 与清单全部和暂存包一致。

[材质母图](concepts/material-master.png)由内置 ImageGen 生成。提示词如下。

> Use case: stylized-concept. Produce one square game material atlas, four equally sized square quadrants edge-to-edge, absolutely no text, border, margins, objects, characters, or perspective. Top left: tightly layered small irregular overlapping reptilian scales in graphite grayscale with broad restrained highlights and dark seams. Top right: thin wing membrane material in grayscale with faint lengthwise fibres, small branching veins and smooth intervals. Bottom left: grayscale woven heavy linen showing broad twill and irregular fine fibres under flat lighting. Bottom right: grayscale worn leather with small pores and fine short creases under flat lighting. Orthographic flat surfaces for sampling as repeating diffuse detail, consistent feature size, toned down. Each panel fills exactly one quadrant. Keep forms legible at low resolutions. No background or dramatic lighting.

### 第三版材质细节

从同一母图的较高采样档提取细沟纹和方向性亮边，沿第二版的材质坐标叠加。龙身补鳞片边缘和接缝，翼膜补纤维和细脉，长袍补织纹，皮帽补皱纹与毛孔，剑柄补缠纹并加强原有刀面亮部。新增细纹在运动追踪置信度低时减弱。新增色值只施加在完全不透明的像素，逐帧核对了与第二版相同的 alpha、半透明颜色、尺寸、锚点和帧索引。
