# TazUO 项目指南

- [Skara HD 素材制作与验收](docs/hd-world-art.md)。后续高清素材任务须依照此规范建立对照、制作分辨率档与远近变体、处理石路法线与地块过渡、保留地图和动画约定，并完成适用的验证。
- [高清静态精灵制作顺序](docs/grok-bot-hd-static-sprite-workflow.md#当前制作顺序)。新的静态高清素材先辨认物体、组成部分和材质，再按原版轮廓画母本；母本通过后缩小到原版尺寸的 4 倍，边缘和内部线条用像素混合，并同时交 normal、roughness、faces、ao。方向和部位按同一文档的[理解方向与部位](docs/grok-bot-hd-static-sprite-workflow.md#理解方向与部位)，用物体自身坐标系，不以画面左右为准。
- [Grok 高清素材制作流程](docs/grok高清素材制作流程.md)。索引待完成名单、待审核页和 `authored_statics` 登记快照。生成候选时严格按[高清静态精灵制作指导](docs/grok-bot-hd-static-sprite-workflow.md)执行。候选只在审核页点击「通过」后登记，并从待完成名单移除。
- [玩家角色、装备与动画高清化研究及首轮素材](docs/human-animation-and-equipment.md)。制作人体或装备动画时先查报告；首轮巡卫的对照图、动态预览、七张图集和锚点清单见 [素材说明](art/human-animation/patrol-review/README.md)。这批素材仅供离线评审，接入客户端前须验证分层、染色、遮挡、方向和时序。
- [玩家可控角色 HD 原型](docs/player-character-hd-workflow.md)。参考 Outlands 的人物与装备统一制作效果；记录玩家限定范围、实机基线采集命令和后续验收顺序。
- [画格动画帧／HD 动画帧制作指南](docs/hd-animation-frame-production.md#制作方式名称与开工确认)。开始高清动画帧任务前先向用户确认是否采用“画格动画帧”；若请求已明确指定，复述确认并执行。该方式沿用第 35 轮龙动画画板流程：先逐姿势绘画格，再从对应画格取 RGB 烘焙帧。源帧只提供轮廓、结构明暗与动画数据，旧版只用于对照和单独标记的回退。代表样片通过自动检查后按同一流程扩展到指定范围。Grok 的后续制作和流程更新以[Grok 工作副本](docs/grok-hd-animation-frame-production.md)为准；新指令与该副本已有规则抵触时，先向用户确认再改副本。
- [玩家、龙与装备动画高清工作区](art/human-animation/player-hd-v1/README.md)。记录目标 ID、全部原帧、2× 对照、当前包、版本归档及客户端导入。`review-2x` 仅供对照，`hd-2x` 是人物和装备的基础导入包；`0x003D` 与 `0x0249` 的新版龙帧由 GraphID 包覆盖。`0x660D` 缺少原始动画，其高清帧基于另一种护脖姿势重建。接入后用 `-hdanim on` 和 `-hdanim off` 做实机新旧对照。无参数 `-hdanim` 只报告状态。
- [按 GraphID 加载高清动画](docs/graphid-hd-animation-pack.md)。后续动画素材以原 GraphID 命名目录、PNG 和清单，经安装脚本进入独立运行包；运行时 `runtimeGraphic` 记录客户端实际查询 ID，新增世界生物设置 `worldEnabled`。新增 ID 不写死在加载器中。
- 动画高清验收应核对近景世界缓冲的采样密度：先在目标分辨率绘入 2× 动画帧，再做视口合成；若先缩到旧缓冲再放大，会抹掉材质细节。排查时用 `-hdanim status` 区分可用、已缓存和最近实际绘制的帧；缓存数大于零不代表当前开关处于 on。
- 动画画板使用共用材质母图指导绘画，核对相邻帧细节并保留原始裁框和锚点。透明 PNG 在上传动画图集时转换为预乘 alpha。验收要看带 Hue 的边缘和循环动作，见[白边与第二版素材](art/human-animation/player-hd-v1/README.md#白边修复与第二版素材)。
- [世界材质和照明](docs/world-materials.md)。世界材质着色器、环境照明和实机性能的参考。

- [世界物体动态表面光照](docs/world-surface-lighting.md)。记录 normal、AO、roughness 的数据约定，shader/客户端接入、局部灯光、旧素材回退、素材制作要求和验收流程。新增或修改世界材质光照须先遵循此文档。
- [高清资源本地存放与运行时约定](docs/local-art-assets-and-runtime-layout.md)。今后所有高清静态素材、动画帧、3D 建筑模型及实验资源的制作、修改、替换和接入都必须遵循本文的目录、命名、清单与运行时路径规则；大型资源二进制不得提交到 Git，提交代码前核对忽略规则和 `git status`，并确保资源通过标准相对路径、清单及构建步骤供客户端运行。任何路径或格式调整须同步更新加载器、构建/安装/验证脚本及文档。
- [Parallels Windows 11 编译 Shader](docs/shader-compilation-parallels.md)。修改世界 Shader 后按此流程用 Windows `fxc.exe` 生成并核对 `.fxc`，再构建客户端和实机验收。
- [Skara HD 素材中的法线与材质参数](docs/hd-world-art.md#高度法线和材质参数)。从素材侧查看法线制作、AO/roughness、坡地及过渡地块约定。
