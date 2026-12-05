# PixelFX效果添加

## 霜护激活

《霜与烬》玩家双击纪念章并成功激活霜护时，沿用现有服务端位置特效。客户端识别 `FixedXYZ`、Graphic `0x7818`、Hue `0x0481`、speed `10`、duration `15` 这一组合，在纪念章位置播放。

- 关闭 **3D world models** 时，播放原版 PixelFX `ice/snowflake-burst` 图集。
- 开启 **3D world models** 时，原 3D 霜护网格和同一个雪花图集从同一激活事件同时播放。每层按自己的时长结束。
- 缺少 3D 网格时仍可播放图集。缺少图集时，3D 模式仍可播放网格。当前模式下两者都不可用时沿用原版游戏绘制。

## 制作与构建

霜护使用 PixelFX `5294518ce7c72e48b6100a744596e0acf57f2826` 的原版雪花图集。图集 1400 × 1200，网格布局 10 列，97 帧，30 fps。资源准备见 [霜护素材说明](../tools/frostward/README.md)。构建将 `snowflake-burst.png`、`frostward.mesh`、`LICENSE` 和 `NOTICE.md` 复制到客户端 `Data/Frostward/`。源图集及网格保存在本地素材目录。

后续效果从实际客户端事件选锚点、时序和深度。环绕角色或需要独立加色的效果，按遮挡和混合需求分层离线导出。先在游戏内核对事件可读性，再确定帧数及同屏预算。参见 [资源本地存放与运行时约定](local-art-assets-and-runtime-layout.md) 和 [PixelFX](https://github.com/patch-gg/pixelfx)。

## Launcher 更新

从同一份 FE 客户端发布输出打包 `TazUO.dll`、原版图集、3D 网格及两份授权文件。五个条目都使用 `targetRoot: "client"`，由脚本记录实际大小和 SHA-256。地图、tiledata 补丁和 FE 音乐仍由 FE 内容包安装到游戏数据根目录。

```sh
python3 tools/frostward/stage-launcher-update.py /path/to/fe-publish /path/to/new-update \
  --version fe-frostward-legacy --exe-dir TazUO
```

输出中的 `clientRoot/` 对应 Launcher 下载基址。传入 `--base-manifest /path/to/manifest.json` 可生成合并清单，并从清单去掉已撤下的实验图集条目。先前客户端中已下载的实验图集文件可由原安装管理，当前客户端只加载 `Data/Frostward/`。

## FE 测试客户端验收

在 **Options → Video → Game Window → Renderer** 切换 **3D world models**，用有权限的测试角色双击纪念章。关模式时观察原版雪花，开模式时观察 3D 网格与雪花叠加。记录墙边和不同缩放下的遮挡，并核对每次成功激活只触发一次。
