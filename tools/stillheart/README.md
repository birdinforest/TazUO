# FE 永心遗物 · 本地配套构建

基线 expedition-client-dev 5f5778045，配合相邻 fe-relic-server 的 feat/fe-relics。原生 Mac 与 win-x64 使用同一份 FE 数据。原有 WorldModels3D 由角色配置启用，2D 物品通过 SkaraHD 的 world-statics.json 注册。物品栏、网格和 Gump 使用 StillheartArt 缓存，缺贴图回退原生 MUL。纪念章由 TazUO 原有 frostward 工具提供，两个朝向和网格特效都保留。新增六件只制作物品精灵，穿戴沿用原装备的动画索引。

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
npm ci --prefix tools/stillheart
node tools/stillheart/build.cjs
python3 tools/stillheart/pack.py '../Client/Data Files' 'bin/Stillheart/Data Files'
python3 ../../TazUO/tools/frostward/install.py 'bin/Stillheart/Data Files' 'bin/Expedition/Data Files' src/ClassicUO.Client
dotnet publish src/ClassicUO.Client -c Release -r win-x64 --self-contained true -o bin/Expedition/TazUO
dotnet publish src/ClassicUO.Client -c Release -r osx-arm64 --self-contained false -o bin/Expedition/Mac
python3 tools/stillheart/verify.py
```

服务器 UO_FE_MAP_PATCH_DIRECTORY 使用同版 fe-verdata.mul、fe-tiledata-base.sha256 和 FE 地图差异。只更新服务器会使旧数据包看不到新图形。当前两个平台各验 8 个图形与 48 张通道图。交互实机截图在 ../fe-relic-qa/。特效用服务端已有固定效果包，霜为 374A 染色 481，烬为 3709 原色。代码提交不含本地大文件。
