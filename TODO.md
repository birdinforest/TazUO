# TazUO 项目待办

## PixelFX 特效与动画

《霜与烬》的霜护激活已完成测试。其余原型建议先用火球和强效治疗验证移动与附身两种接入。环境效果沿用 Skara 的渲染和天气入口。需要确认服务端事件语义的项目排在后面。

### 首轮原型

- [x] **霜护激活验收**。Derek 已确认完成测试。2D 播放原版雪花，3D 保留网格并叠加同一雪花图集。原验收口径包括单次触发、墙边遮挡、普通和近景缩放及缺资源时的回退。验收入口见 [PixelFX效果添加](docs/PixelFX效果添加.md)。
- [ ] **火球与强效治疗**。火球沿现有移动效果轨迹加短尾焰，在既有视觉爆点加余烬。强效治疗在现有受术者锚点加暖光和上升光点。接入前核对 `0x36D4` 和 `0x376A` 的其他用途及玩家色相设置。用双客户端检查近远距离、移动目标、对自己与他人治疗，以及视觉时序和服务端结算。参考 [GraphicEffect 入口](src/ClassicUO.Client/Network/PacketHandlers/GraphicEffect.cs)、[PixelFX 火球](https://github.com/patch-gg/pixelfx/blob/main/src/fx/fire/fireball.js) 和 [PixelFX 治疗](https://github.com/patch-gg/pixelfx/blob/main/src/fx/holy/heal.js)。

### 环境效果

- [ ] **Skara 火把、火盆与萤火**。保留原物件，在对应锚点叠加火舌、余烬与淡烟，复用现有局部光源。森林萤火按世界坐标稀疏分布。固定同一夜景比较角色前后遮挡、不同高度、亮度和多火源同屏帧时间，再定远景和数量预算。参考 [表面光照规范](docs/world-surface-lighting.md) 和 [PixelFX 火把](https://github.com/patch-gg/pixelfx/blob/main/src/fx/fire/torch.js)。
- [ ] **雨滴、水面与岸线**。在现有增强天气中调节石地短溅水与水面椭圆涟漪，沿用水格和遮盖判断。岸线泡沫作为后续候选，以实际水陆边界和高度为准。沿屋檐、石路、码头和水面走一遍，检查落点、遮挡及稳定性。参考 [EnhancedWeather 入口](src/ClassicUO.Client/Game/EnhancedWeather.cs) 和 [PixelFX 涟漪](https://github.com/patch-gg/pixelfx/blob/main/src/fx/water/ripples.js)。

### 依赖事件时序的效果

- [ ] **飞龙着陆与吐息**。先在一次实际触地时播放尘环，按地表评估雪尘或水花变体。吐息要先确认起止事件，再接各方向的嘴部锚点或骨骼锚点。用骑手和旁观者核对斜坡、高低差、方向、遮挡与单次播放，并覆盖经典投影与旋转场景。参考 [飞龙阶段入口](src/ClassicUO.Client/Game/Scenes/GameSceneDragonFlight.cs) 和 [PixelFX 吐息](https://github.com/patch-gg/pixelfx/blob/main/src/fx/fire/fire-breath.js)。
- [ ] **月门与任务完成**。让月门边缘轻微缓动，成功传送时在两端分别播放短促的收束与展开。任务完成时沿用已有日志徽章，收到可确认的首次完成变化后播放一次铜金扫光。验证传送成功与失败，以及首次打开日志、重登、重复快照和真实完成。参考 [任务日志更新入口](src/ClassicUO.Client/Network/PacketHandlers/Helpers/QuestJournalPackets.cs) 和 [PixelFX 效果目录](https://github.com/patch-gg/pixelfx/blob/main/docs/CATALOG.md)。
- [ ] **挥砍与 Boss 预警**。选一个能确认动作和结算事件的武器或 Boss，按前摇、释放、命中及收招安排刀光或地面提示。预警范围与时机取自服务端实际事件，短暂停顿仅用在局部视觉。验证打空、命中、高延迟和密集团战，并核对原有移动、攻击和伤害时序。参考 [PixelFX 动作时序](https://github.com/patch-gg/pixelfx#acting)。

### 素材与验收记录

- 图集保留逻辑锚点、方向、帧时长与循环信息。按需分别导出前层、后层和发光，验收世界深度、混合及透明边缘。复用图集，并按现有约定安装到 `Data/`，保留原版回退。详见 [资源目录与运行时约定](docs/local-art-assets-and-runtime-layout.md)。
- 已离线验证 PixelFX `5294518` 的四组默认 30 fps 导出。按 RGBA8 理论展开量，霜暴约 22.8 MiB，火球约 1.05 MiB，火把约 1.98 MiB，涟漪约 1.62 MiB。霜护首轮原型计划先试缩短时长、裁掉透明边，再比较画面。后续特效按任务核对游戏内播放、遮挡、显存驻留与帧时间。

## 远征客户端发布前最后阶段

- [ ] 界面功能定稿后，执行 [Gump 中文图片低配置电脑性能优化和验收](docs/gump-fonts.md#发布前最后阶段待办--低配置电脑性能)，记录低配置 Windows 集显与 Mac 的对照结果。
