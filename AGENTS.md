# TazUO 项目指南

## 渲染与高清材质任务必读

所有涉及渲染的任务，以及所有高清材质制作任务，开工前都必须查阅以下四份文档。设计、实现、素材制作、排障和验收均按任务涉及的章节执行。

- [高清渲染性能优化与诊断](docs/hd-frame-pacing.md)　先读「当前策略简报」。查阅 P0–P21 技术总览、设计原理、实验结论、回退开关及验收标准，区分当前默认行为与历史实验。
- [世界动态表面光照](docs/world-surface-lighting.md)　核对四档画质、PBR 光照、采样分辨率与运行时配置。
- [高清素材制作与验收](docs/hd-world-art.md)　核对源图倍率、实际图集倍率、世界缓冲与画质验收规则。
- [世界材质与渲染](docs/world-materials.md)　查阅世界材质的使用条件，以及性能优化与光照文档导航。

## 项目开发与素材制作

- **UO 4× 静态素材执行与排障**。用户委托批量生产时，在主目录先用 `tools/uo-comfy-ids --doctor` 检查依赖和清单范围，预排后直接执行 `tools/uo-comfy-ids my-ids.txt`。用同一列表加 `--status` 查看队列，或加 `--debug 0x13BB` 定位单件及拼接组回执。按 [Agent 操作说明](docs/uo-production.md#agent-执行与排障) 排查后续跑，保留原始回执与人工验收环节。
- **远征客户端唯一产品基线为 `~/projects/TazUO` 的 `expedition-client-dev`。** FE、中文化、2D／3D 混合渲染、4× 素材加载和发行修复均在此维护。原渲染分支已合入并归档。默认直接复用主目录、构建输出和测试环境，参见[版本与构建说明](docs/ultima-expedition-version-map.md)。
- **临时 worktree 仅用于确需隔离的工作。** 完成后先核对合并历史、未提交改动、忽略资源、引用和回退点，迁移独有内容后逐个清理。Unity 完整移植独立使用 `~/projects/TazUO-unity-mvp`，保留已有研发和旧批次现场。
- [Gump 动态图片文字](docs/gump-image-captions.md)。原图识别、中文绘制、手册保护区、缓存与发布验证。另见 [Gump 字体与语言设置](docs/gump-fonts.md)。
- [项目待办](TODO.md)。记录待验证的功能建议、实施顺序和验收条件。
- [PixelFX效果添加](docs/PixelFX效果添加.md)。记录霜护激活、离线图集、Launcher 更新及 FE 测试入口。
- [工作区目录索引](workspace.json)。登记 TazUO 客户端、Memento 服务器、Launcher、客户端数据和美术资源。路径以索引所在目录为基准，目录用途见[工作区路径与资源约定](docs/local-art-assets-and-runtime-layout.md#工作区路径)。
- [物品高清素材原型归档](docs/item-hd-prototype-archive.md)。按所含 Graphic 范围命名批次与画板分组目录，登记画板编号、用途、源文件和校验值。
- **所有高清素材与高清动画遵循原图投影。** 静态物从真实地图摆位和原图锁定各面、前缘、接地点、挂点及共边，再画母本。人物及其他动画逐方向、逐帧锁定原姿势的投影、透视缩短、接触点、遮挡和装备层配准。参见[静态投影与试拼](docs/grok-bot-hd-static-sprite-workflow.md#在目标投影下绘制母本)和[动画投影验收](docs/hd-animation-frame-production.md#原帧投影与人物分层)。
- [Skara HD 素材制作与验收](docs/hd-world-art.md)。后续高清素材任务须依照此规范建立对照、制作分辨率档与远近变体、处理石路法线与地块过渡、保留地图和动画约定，并完成适用的验证。
- [高清静态精灵制作顺序](docs/grok-bot-hd-static-sprite-workflow.md#当前制作顺序)。新的静态高清素材先辨认物体、组成部分和材质，再按原版轮廓画母本；母本通过后缩小到原版尺寸的 4 倍，边缘和内部线条用像素混合，并同时交 normal、roughness、faces、ao。方向和部位按同一文档的[理解方向与部位](docs/grok-bot-hd-static-sprite-workflow.md#理解方向与部位)，用物体自身坐标系，不以画面左右为准。
- [静态物体 3D 建模标准流程](docs/uo-static-item-modeling-workflow.md)。新增和重建 UO 静态物体模型均遵循此流程。先查原图和地图数据，锁定正视结构并推导四视图，完成素模回投与结构验收，再制作高低模、崭新与陈旧 PBR 材质及 Hue，最后按 Graphic 登记为 `verifying`。[从斜视精灵拟定建模设计图](docs/uo-item-model-dimensions.md#从斜视精灵拟定建模设计图)提供投影和定尺寸方法。
- [Grok 高清素材制作流程](docs/grok高清素材制作流程.md)。索引待完成名单、待审核页和 `authored_statics` 登记快照。生成候选时严格按[高清静态精灵制作指导](docs/grok-bot-hd-static-sprite-workflow.md)执行。候选只在审核页点击「通过」后登记，并从待完成名单移除。
- [玩家角色、装备与动画高清化研究及首轮素材](docs/human-animation-and-equipment.md)。制作人体或装备动画时先查报告；首轮巡卫的对照图、动态预览、七张图集和锚点清单见 [素材说明](art/human-animation/patrol-review/README.md)。这批素材仅供离线评审，接入客户端前须验证分层、染色、遮挡、方向和时序。
- [玩家可控角色 HD 原型](docs/player-character-hd-workflow.md)。参考 Outlands 的人物与装备统一制作效果；记录玩家限定范围、实机基线采集命令和后续验收顺序。
- [画格动画帧／HD 动画帧制作指南](docs/hd-animation-frame-production.md#制作方式名称与开工确认)。开始高清动画帧任务前先向用户确认是否采用“画格动画帧”；若请求已明确指定，复述确认并执行。当前方式先逐姿势绘制原生 RGBA 画格，在原生尺寸调整整段动画，再保留画格自身轮廓、直接用 alpha 感知 Lanczos 一次导出约 4× 帧。源帧提供姿势、参考轮廓、锚点和时序，不再作为成片硬蒙版；旧版只用于对照和单独标记的回退。代表样片通过自动检查后按同一流程扩展到指定范围。Grok 的后续制作和流程更新以[Grok 工作副本](docs/grok-hd-animation-frame-production.md)为准；新指令与该副本已有规则抵触时，先向用户确认再改副本。
- [玩家、龙与装备动画高清工作区](art/human-animation/player-hd-v1/README.md)。记录目标 ID、全部原帧、2× 对照、当前包、版本归档及客户端导入。`review-2x` 仅供对照，`hd-2x` 是人物和装备的基础导入包；`0x003D` 与 `0x0249` 的新版龙帧由 GraphID 包覆盖。`0x660D` 缺少原始动画，其高清帧基于另一种护脖姿势重建。接入后用 `-hdanim on` 和 `-hdanim off` 做实机新旧对照。无参数 `-hdanim` 只报告状态。
- [按 GraphID 加载高清动画](docs/graphid-hd-animation-pack.md)。后续动画素材以原 GraphID 命名目录、PNG 和清单，经安装脚本进入独立运行包；运行时 `runtimeGraphic` 记录客户端实际查询 ID，新增世界生物设置 `worldEnabled`。新增 ID 不写死在加载器中。
- 动画高清验收应核对近景世界缓冲的采样密度：先在目标分辨率绘入客户端实际选中的 4× 帧或明确标记的兼容 2× 帧，再做视口合成；若先缩到旧缓冲再放大，会抹掉材质细节。排查时用 `-hdanim status` 区分可用、已缓存和最近实际绘制的帧；缓存数大于零不代表当前开关处于 on。
- 动画画板使用共用材质母图指导绘画，核对相邻帧细节并保留原始裁框和锚点。透明 PNG 在上传动画图集时转换为预乘 alpha。验收要看带 Hue 的边缘和循环动作，见[白边与第二版素材](art/human-animation/player-hd-v1/README.md#白边修复与第二版素材)。
- [世界材质和照明](docs/world-materials.md)。世界材质着色器、环境照明和实机性能的参考。

- [世界物体动态表面光照](docs/world-surface-lighting.md)。记录 normal、AO、roughness 的数据约定，shader/客户端接入、局部灯光、旧素材回退、素材制作要求和验收流程。新增或修改世界材质光照须先遵循此文档。
- [高清资源本地存放与运行时约定](docs/local-art-assets-and-runtime-layout.md)。今后所有高清静态素材、动画帧、3D 建筑模型及实验资源的制作、修改、替换和接入都必须遵循本文的目录、命名、清单与运行时路径规则；大型资源二进制不得提交到 Git，提交代码前核对忽略规则和 `git status`，并确保资源通过标准相对路径、清单及构建步骤供客户端运行。任何路径或格式调整须同步更新加载器、构建/安装/验证脚本及文档。
- [Parallels Windows 11 编译 Shader](docs/shader-compilation-parallels.md)。修改世界 Shader 后按此流程用 Windows `fxc.exe` 生成并核对 `.fxc`，再构建客户端和实机验收。
- [Skara HD 素材中的法线与材质参数](docs/hd-world-art.md#高度法线和材质参数)。从素材侧查看法线制作、AO/roughness、坡地及过渡地块约定。

## Agent 团队与交接

- 主会话担任交付负责人。按任务委派 `tazuo_technical_art`、`tazuo_game_engineering`、`tazuo_liveops` 和 `tazuo_independent_qa`，需要交接负责人时使用 `tazuo_delivery_lead`。角色定义在 [`.codex/agents/`](.codex/agents/)。独立工作可并行，共享文件和清单由负责人排序集成。
- 一张主工单贯穿交付，优先沿用现有 Issue、PR 或会话。开工记录预期玩家结果、验收入口、各仓库的基线 SHA、任务分支、worktree、每个产物的唯一写入人和授权范围。已有 checkout 的未提交内容只在任务确实依赖时纳入，并记录具体文件与来源。在跨仓库任务中也遵循目标仓库规则。
- 交付物按任务记录客户端、服务器和 Launcher 候选版本、地图或内容包版本、素材与清单的校验值。交接同时提供构建或安装命令、实测证据、未覆盖项、负责人和下一步。共享素材按 Graphic 或 GraphID 划定写入范围，生产数据、凭据与大型素材二进制按各自约定管理。
- 独立 QA 对实现只读，使用候选构件、隔离测试角色和存档，从真实玩家入口复验。构建、安装、实玩、发布分别记录。传送、强制刷怪等辅助步骤如实注明。验收失败退回原写入人，重打包后复验受影响的步骤。
- 负责人直接推进范围内的可逆制作、实现、返工及隔离演练。按授权范围处理同风格素材批次、测试渠道投放和例行活动；记录候选版本、允许环境、停止条件及回退。素材制作、独立复核和实际登记由相应角色完成，审核页的「通过」和 `verifying` 状态遵循各自现有处理流程。
- 新美术方向、玩法或经济规则，以及超出现有授权的正式发布、对外发送、玩家处置和存档变更，由负责人集中提交 Derek。决策包给出实测、建议、取舍和缺口。例行进度留在工单，有待决事项时按周汇总，达到约定严重度的事故及时升级。涉及持久化变更时，在隔离环境验证备份恢复和数据损失范围。
