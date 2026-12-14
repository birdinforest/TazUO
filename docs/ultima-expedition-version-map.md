# Ultima Expedition mapping tazuo.

Ultima Expedition 使用自己的产品版本号。每一版同时记录 TazUO 基线提交和远征构建提交，便于复现客户端，以及核对配套的服务端和地图。

| Ultima Expedition | TazUO 基线 | 远征客户端提交 | 配套环境 |
| --- | --- | --- | --- |
| `1.0.0` | `5.31.2`，`0dc8872bd`（`feat/fe-map-region-client`） | `2ec63ec59` | Memento `birdinforest-server-dev` 的 `4f97d897`，FE Britain HQ 迁址地图。Windows 本地实机复验通过 |
| `5.31.2.1`（测试预览） | `5.31.2`，`0dc8872bd`（`feat/fe-map-region-client`） | `c5c0ce90a` | Memento `6685269a`，Launcher `ba6aadb9`，[R2 测试清单](https://pub-ffad3de23a3b4488a89e17a5df7e638c.r2.dev/fe-windows-20261213-hq/manifest.json) |

`0dc8872bd490ede1a409a50720a4bf08cd71e681` 已包含 FE 地图加载和逐地图 FE 能力检测。远征产品版本显示在登录界面和窗口标题，TazUO 程序集版本继续供 TazUO 诊断和兼容性识别使用。上述 FE 测试环境使用 UO 登录协议版本 `7.0.15.1`。Launcher 的游戏更新清单使用自己的版本标识，按文件哈希校验更新。

## 开发基线

客户端从当前 `codex/fe-expedition-client` 的 `ceb8a84cc` 建立长期分支 `expedition-client-dev`，服务端沿用已合并迁址的 `birdinforest-server-dev`。这两个提交与 FE 地图已有联调证据。`feature/memento-world-rendering` 继续独立开发，需要引入的渲染提交先在 FE 基线上实测，再合入远征客户端。

## Windows 构建

发布前核对[动态图片文字的打包与验证](gump-image-captions.md#发布与验证)和[Gump 字体与语言设置](gump-fonts.md)。

```sh
python3 tools/install-fe-journal-assets.py --font-only
dotnet publish src/ClassicUO.Client/ClassicUO.Client.csproj \
  -c Release -r win-x64 --self-contained true -p:ExpeditionBuild=true \
  -o bin/expedition-1.0.0-win-x64
```
