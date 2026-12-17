# Ultima Expedition 版本与构建

Ultima Expedition 使用自己的产品版本号。每一版同时记录 TazUO 基线提交和远征构建提交，便于复现客户端，以及核对配套的服务端和地图。

| Ultima Expedition | TazUO 基线 | 远征客户端提交 | 配套环境 |
| --- | --- | --- | --- |
| `1.0.0` | `5.31.2`，`0dc8872bd`（`feat/fe-map-region-client`） | `2ec63ec59` | Memento `birdinforest-server-dev` 的 `4f97d897`，FE Britain HQ 迁址地图。Windows 本地实机复验通过 |
| `5.31.2.1`（测试预览） | `5.31.2`，`0dc8872bd`（`feat/fe-map-region-client`） | `c5c0ce90a` | Memento `6685269a`，Launcher `ba6aadb9`，[R2 测试清单](https://pub-ffad3de23a3b4488a89e17a5df7e638c.r2.dev/fe-windows-20261213-hq/manifest.json) |

`0dc8872bd490ede1a409a50720a4bf08cd71e681` 已包含 FE 地图加载和逐地图 FE 能力检测。远征产品版本显示在登录界面和窗口标题，TazUO 程序集版本继续供 TazUO 诊断和兼容性识别使用。上述 FE 测试环境使用 UO 登录协议版本 `7.0.15.1`。Launcher 的游戏更新清单使用自己的版本标识，按文件哈希校验更新。

## 开发基线

远征客户端统一在 `~/projects/TazUO` 的 `expedition-client-dev` 开发。服务端沿用 `birdinforest-server-dev`。Unity 完整移植独立使用 `~/projects/TazUO-unity-mvp`。临时工作区在合并、核对独有资源与引用、保存验收证据后逐个清理。

2026-12-15，Derek 确认完成本轮 Launcher 验收。验收客户端为 `b3948a762`，Launcher 为 `ef0a418`。Windows 实测从 Launcher 更新并进入本地 FE，线上由用户自行登录，独立配置产生了角色和界面记录。Mac 实测更新并打开客户端。未发布公网更新或部署服务器。

`6db7b53e8` 将验收客户端和渲染分支 `10fd95dad` 的完整历史合入产品基线，包含混合渲染、4× 素材加载及配套工具和测试。合并后 `src` 与验收提交相同。两平台重新构建并核对更新清单，受管文件路径与游戏素材一致。重建程序的二进制哈希有变化，原验收包保留。历史版本可从 `archive/fe-launcher-accepted-b3948a762` 和 `archive/memento-world-rendering-10fd95dad` 查找。

## Windows 和 Apple Silicon 构建

在主目录运行。先核对 [Gump 动态图片文字](gump-image-captions.md#发布与验证)和[字体与语言设置](gump-fonts.md)。按 [workspace.json](../workspace.json) 定位 GraphID、SkaraHD 和客户端 Data，保留 QuestJournal、Frostward、WorldModels/Statics 以及 0x7818、0x7819、0x7820–0x7825 的材质和图标。将 FE 项追加到现有 world-statics.json，保留原有静态物。原画按 art/storage.json 在 T5 维护。上述本地资源并非全部由 Git 提供。

```sh
cd ~/projects/TazUO
git submodule status --recursive
python3 -B tools/install-fe-journal-assets.py --font-only
for rid in win-x64 osx-arm64; do
  dotnet publish src/ClassicUO.Client/ClassicUO.Client.csproj \
    -c Release -r "$rid" --self-contained true -p:ExpeditionBuild=true \
    -o "bin/Release/net10.0/$rid/publish" || exit 1
done
dotnet test tests/ClassicUO.UnitTests -c Release -p:ExpeditionBuild=true
```

Launcher 使用同级仓库的 `scripts/stage-client-release.py`，将 `--tazuo-root` 指向主目录，`--publish-dir` 指向对应平台的 publish，另传 `--fe-release-dir` 和 `--fe-reward-art`。若发行片段仍含旧址数据，须用 `--fe-patch-dir` 指向与服务端一致的 HQ41 和 Stillheart 补丁目录。两平台均校验 12 个文件。见 [FE P0 实施与 Mac 双端验收](fe-p0-mac.md)。验收包及个人配置与日常构建输出分开保留。
