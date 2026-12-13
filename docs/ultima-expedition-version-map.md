# Ultima Expedition mapping tazuo.

Ultima Expedition 使用自己的产品版本号。每一版同时记录 TazUO 基线提交和远征构建提交，便于复现客户端，以及核对配套的服务端和地图。

| Ultima Expedition | TazUO 基线 | 远征客户端提交 | 配套环境 |
| --- | --- | --- | --- |
| `1.0.0` | `5.31.2`，`0dc8872bd`（`feat/fe-map-region-client`） | `2ec63ec59` | Memento `birdinforest-server-dev` 的 `4f97d897`，FE Britain HQ 迁址地图。Windows 本地实机复验通过 |
| `5.31.2.1`（测试预览） | `5.31.2`，`0dc8872bd`（`feat/fe-map-region-client`） | `c5c0ce90a` | Memento `6685269a`，Launcher `ba6aadb9`，[R2 测试清单](https://pub-ffad3de23a3b4488a89e17a5df7e638c.r2.dev/fe-windows-20261213-hq/manifest.json) |

`0dc8872bd490ede1a409a50720a4bf08cd71e681` 已包含 FE 地图加载和逐地图 FE 能力检测。远征产品版本显示在登录界面和窗口标题，TazUO 程序集版本继续供 TazUO 诊断和兼容性识别使用。上述 FE 测试环境使用 UO 登录协议版本 `7.0.15.1`。Launcher 的游戏更新清单使用自己的版本标识，按文件哈希校验更新。

## 开发基线

建议从眼下跑通 FE 的 `codex/fe-expedition-client` 建立长期客户端分支 `expedition-client-dev`。服务端沿用 `birdinforest-server-dev`。配套地图已通过上版测试预览的 Launcher 公网更新验证，`1.0.0` 通过 Windows 本地客户端复验了普通玩家登录与新总部显示。之后的 FE 工作从对应仓库的开发基线开短分支。

`feature/memento-world-rendering` 继续作为独立渲染开发线。需要引入的渲染提交先在 FE 客户端基线上验证地图显示和登录，再纳入远征开发分支。

## Windows 构建

```sh
dotnet publish src/ClassicUO.Client/ClassicUO.Client.csproj \
  -c Release -r win-x64 --self-contained true -p:ExpeditionBuild=true \
  -o bin/expedition-1.0.0-win-x64
```
