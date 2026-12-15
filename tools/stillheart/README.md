# FE 永心遗物 · 本地配套构建

当前基线为主目录 `expedition-client-dev`，配套服务端为 `birdinforest-server-dev`。下文独立构建记录来自 `5f5778045` 和 `feat/fe-relics`，日常构建请用[产品基线说明](../../docs/ultima-expedition-version-map.md)。原生 Mac 与 win-x64 使用同一份 FE 数据。原有 WorldModels3D 由角色配置启用，2D 物品通过 SkaraHD 的 world-statics.json 注册。物品栏、网格和 Gump 使用 StillheartArt 缓存，缺贴图回退原生 MUL。纪念章由 TazUO 原有 frostward 工具提供，两个朝向和网格特效都保留。新增六件只制作物品精灵，穿戴沿用原装备的动画索引。

本地源图在 art/item/stillheart/。concept.png 是概念稿，master.png 是 1536×1024 RGBA 母图，preview.png 为 4× 排列图。编号、原生边长、4× 边长如下。

|ID|对象|1×|4×|
|---|---|---:|---:|
|7820|断誓|48|192|
|7821|余烬行囊|38|152|
|7822|永心残卷|30|120|
|7823|永心兽铃|24|96|
|7824|先锋团护符|26|104|
|7825|永心工匠印|24|96|

辅助材质以 2D 浮雕近似，法线、粗糙度和 AO 来自亮度，faces 采用单面。原图与运行贴图受本地资源忽略规则管理。独立构建需保留母图、外部依赖、QuestJournal 目录、龙 GLB 和主 TazUO 的两份纪念章资产。目录中的 Windows 与 Mac 均已发布至本地 bin/Expedition。仅数据目录使用安装工具生成的本地链接，转移时须跟随链接复制。

从客户端根目录在新的输出目录构建。若目录已存在，换到新的候选路径，避免覆盖。基准 Client/Data Files 已含 FE 地图补丁，不含纪念章；编号占用或区块重叠会中止。工具依赖 Node/npm、Python Pillow 和 .NET 10。

```sh
python3 tools/install-fe-journal-assets.py --font-only
npm ci --prefix tools/stillheart
node tools/stillheart/build.cjs
python3 tools/stillheart/pack.py '../Client/Data Files' 'bin/Stillheart/Data Files'
python3 ../../TazUO/tools/frostward/install.py 'bin/Stillheart/Data Files' 'bin/Expedition/Data Files' src/ClassicUO.Client
dotnet publish src/ClassicUO.Client -p:ExpeditionBuild=true -c Release -r win-x64 --self-contained true -o bin/Expedition/TazUO
dotnet publish src/ClassicUO.Client -p:ExpeditionBuild=true -c Release -r osx-arm64 --self-contained false -o bin/Expedition/Mac
python3 tools/stillheart/verify.py
```

服务器 UO_FE_MAP_PATCH_DIRECTORY 使用同版 fe-verdata.mul、fe-tiledata-base.sha256 和 FE 地图差异。只更新服务器会使旧数据包看不到新图形。当前两个平台各验 8 个图形与 48 张通道图。交互实机截图在 ../fe-relic-qa/。代码提交不含本地大文件。

## 第二版 · 任务日志和动态特效

右击顶栏 Journal → Quest Journal → 进行中 → 永心共鸣。服务端在任务快照中加入 stillheart 卡片，客户端使用现有任务日志操作通道，服务端复核通关资格。经典任务窗口使用回复 27102。顶栏左击仍打开普通日志。

运行 build.cjs 时同时生成六张原生尺寸的 Lanczos 图标。UI 加载时执行透明度预乘，避免白边。世界贴图保留 4×，网格裁剪沿用原高清坐标。素材备份为 bin/Stillheart-source-v2.zip，包含 SHA256.json。verify.py 同时检查图标尺寸。

与霜护章相同，EffectManager 按 FixedXYZ 特征匹配。Graphic 0x7820–0x7825，速度 10、时长字段 15，色号 0x480 + 2 × 事件编号 + 火相位。事件 0–6 依次为共鸣、轻击、领取、联结、铭刻、回收和爆发。只在完整匹配时分流。新效果由 StillheartEffect 在世界坐标绘制投影环、三角面、光晕与粒子，2D/混合模式共用，无新增模型文件。轻击 330ms、爆发 650ms、领取 1560ms、其他 1120ms。共享纹理随 EffectManager.Clear 释放。

配套服务器与客户端同时更新。原版客户端不能解读新事件，可能显示静态物品图。Mac 证据在 ../fe-relic-qa/。gallery5.png 为客户端收到隔离服逐项发送的事件后的截图裁切，行序为霜、烬、轻击、爆发，列序同上表。包括仅用于校对的组合，工匠印在玩法中没有攻击。

## 第三版 · 首次体验与物品入口

配套使用 V8 任务存档的服务端。背包及已装备的六种遗物经原有延迟单击管理器请求物品菜单，跳过 Shift 要求，保留双击。服务端仅对有资格且持有物品的角色发出菜单编号 65210（中）、65211（英）。PopupMenuGump 收到 3000000 偏移后显示转换操作。响应仍由服务器验证，冒险日志入口保留。

断誓收据及选择窗口的 StaticPic 后附 tooltip 1114057，参数 FETIP: 加本窗口 Unicode 字符串索引，避免 ASCII 布局丢字。只对 0x7820–0x7825 图标识别该索引。带提示图标使用完整方形区域。Tooltip 在文本含汉字时使用冒险日志已检测的中文字体，其他文字沿用原设置。玩家关闭全局提示时仍可通过行按钮查看规则。双平台构建与校验路径不变。

## 第四版 · 方案 B（当前）

上述第三版转换入口已调整。任务日志 stillheart 卡片在进行中和已完成列表均显示，服务端用摘要前导 ! 标出待领取，客户端显示金色提示。原有 open stillheart 动作进入「霜与烬 · 奖励」，所有状态由服务端读取，客户端不计算领取资格。旧版日志底部按钮也进入记录页。断誓改为查看说明，其他五件保留转换。纪念章两个朝向均支持左键菜单及 FETIP 图标说明。右键 Journal → Quest Journal 即可重开。

|服务端编号（中 / 英）|操作|
|---|---|
|65210 / 65211|转换五件遗物|
|65212 / 65213|查看纪念章|
|65214 / 65215|激活霜护，与双击共用校验|
|65216 / 65217|查看断誓|

未改动 Graphic、材质、FE 地图或特效协议。打包时使用现有 Stillheart-source-v2.zip 与霜护章资源。客户端须配套更新，以识别新菜单编号。服务端交接文档在 ../fe-relic-server/World/Documentation/Stillheart.md。

## 奖励和五选一的文字验收

服务端用 `<FEUI role=note><BASEFONT COLOR=#211B16>…</BASEFONT>` 标记单色文本。支持 title、name、body、note、button 及换行。普通 HTML、链接及无可用中文字体的环境继续使用经典渲染。远征构建内嵌 Noto Sans CJK SC Regular，按全角字宽校准并以约两倍逻辑分辨率生成字形。界面整体缩放仍使用客户端原有设置。

在独立测试服运行 World/Source/Tools/StillheartQA/LayoutProbe.cs，导出两个面板各状态的本地化文本。把下方路径换成实际导出文件即可用随包字体检查固定高度区域及中文断行。实机从 Journal 右键菜单进入 Quest Journal，打开「霜与烬 · 奖励」，检查选择、预览、长说明滚动和确认后的倒计时。

```sh
STILLHEART_LAYOUT_TSV=/absolute/path/stillheart-layout.tsv dotnet test tests/ClassicUO.UnitTests -c Release -p:ExpeditionBuild=true
```
