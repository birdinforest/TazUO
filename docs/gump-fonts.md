# Gump 中文排版与语言设置

本轮从客户端 feat/fe-relics 2b6f05de8 建立 codex/gump-fonts，在 ~/.codex/worktrees/relic-type/TazUO 开发。配套隔离服务器 4295f676，复用原有账号语言与遗物面板。无需修改服务器或 Launcher。沿用本地依赖、Data、地图、字体及上轮资源包，不修改生产环境。

## 实施和验收顺序

1. 主会话将两个遗物窗口的排版复用于 Label、CroppedText、按钮标题和普通 HTML。保留文字颜色、对齐、点击区域及滚动。链接和复杂标签由原渲染器处理，避免破坏链接命中。图片中的字、输入框、世界文字和独立聊天字体保持原样。
2. 字体设置工程负责 Options → Fonts 和角色配置。检查四种模式、字体选择、字号、平滑、适配、预览、重置及重登。混排以整段为单位选字体，缺字优先回退至可显示中文的字体。
3. 语言工程负责顶栏、菜单、游戏内界面语言和全局保存。切换后核对顶部标题、右键菜单和选项页。账号语言仍在 Help → Settings 独立设置。
4. 主会话跑经典及远征客户端测试，用原 532 个文字框复测换行，构建 osx-arm64 和 win-x64。新增测试覆盖原先缺少的通用 HTML 解析、模式分流、尺寸限制和语言回退。
5. 独立 QA 用隔离角色验证 Mac 和 Windows 的通用面板、遗物领取入口、设置切换及点击。问题退回责任人再验证。保留原 bin/Expedition 便于回退，新客户端放入 bin/GumpFonts。

## 玩家入口

从「更多 + → 设置 → 聊天与文字 → 字体」打开游戏窗口字体，或搜索 Gump。设置按角色保存。基础字号 12–20，默认 15。开启抗锯齿时使用约两倍字形和线性采样。自动适配会缩小超出固定区域的文字，仍无法容纳时使用原版。关闭适配后固定框仍会裁剪，滚动文档按指定字号换行。顶部菜单始终按单行放置。

| 模式 | 中文及混排 | 纯英文 |
|---|---|---|
| 经典 | 原版 | 原版 |
| 自动（默认） | 自动选择中文字体 | 普通控件保留原版，FEUI 保留原有高清设计 |
| 高清 | 默认中文字体 | 默认高清字体 |
| 自定义 | 整段使用选择的中文字体 | 使用选择的英文字体 |

选字体即进入自定义。缺字时整段回退，优先用内置中文字体或可用的系统中文字体。找不到合适字形则继续用经典绘制。带链接、多色、局部样式等复杂 HTML 保留原版，单色 BASEFONT、BODY、CENTER、BR 支持高清显示。未提供宽高的服务器标签利用本行右侧空间，受其他控件位置限制。对独立图片文字、世界头顶文字、文本输入框及 Myra 自有字体无影响。

「更多 + → 设置 → 语言」保存全局界面语言，并重建当前顶部栏与设置窗口。其他已经打开的窗口重开后刷新。账号的任务和 NPC 语言由「帮助 → 设置」控制。不会改动 UO 数据文件语言。

## 构建与重测

先准备与 [永心遗物](../tools/stillheart/README.md) 相同的数据和本地素材，使用独立输出目录。STILLHEART_LAYOUT_TSV 指向隔离服 LayoutProbe 导出的 532 行中英文样本，未设置时仅执行常规测试。

```sh
python3 tools/install-fe-journal-assets.py --font-only
dotnet publish src/ClassicUO.Client -p:ExpeditionBuild=true -c Release -r osx-arm64 --self-contained false -o bin/GumpFonts/Mac
dotnet publish src/ClassicUO.Client -p:ExpeditionBuild=true -c Release -r win-x64 --self-contained true -o bin/GumpFonts/TazUO
dotnet test tests/ClassicUO.UnitTests -c Release -p:ExpeditionBuild=true
dotnet test tests/ClassicUO.UnitTests -c Release
```

## 内嵌图字切换

远征客户端的 425 张候选图中，20 类共 399 张 Gump、439 个文字区域支持图片字幕，逐项见 [GumpCaptions.tsv](../src/ClassicUO.Client/Configuration/GumpCaptions.tsv)。英文原图、其他语言和外部 PNG 仍使用原始图集。全局界面语言为简体中文时，首次显示按图号、原尺寸及解码后 RGBA 的 SHA-256 前 8 字节匹配。版本不符或字体不可用时显示原图。对应图集缓存随客户端进程保留，切换时复用，点击判定沿用原图。

图内字使用内置 Noto Sans CJK SC，按原始文字框和材质设置字号、颜色、倾角及投影，4 倍采样后写入原尺寸图集。独立于动态文字的字号滑块，以免越过按钮边界。INFO 译为信息，不变更其任务日志动作。保留 OK、STR、DEX、INT、STAM、H/M/S、Amt.、Avail. 及罗盘字母。两套塔罗牌共 100 张只替换牌名，保留编号、符号和画面。另有 6 张状态牌、2 张通缉令和 1 张公告板，公告板保留装饰笔迹。26 张原样保留，包括 17 张缩写、7 张标识、历史角色图 7037 和手册第 73 页。

### 旧版手册

顶部「更多 + → 旧版手册」在远征清单可用且 23016–23113 均为 490×628 时出现。98 页保留旧服说明、原插画、游戏截图和页码。第 73 页只含商店截图，其余 97 页随界面语言切换。使用滚轮、上一页、下一页、前后十页及目录按钮浏览，右键关闭。手册介绍历史规则，口令、链接及旧界面示例按原文保留。

清单中 Manual 每页一行，竖线分段，井号开头为标题，目录用大于号分隔条目与页码。可选末列列出原图保护矩形，每组依次为左、上、右、下，右下边界不包含在内，多组用分号分开。修改译文或原图后用下方测试检查插图、页码及图外像素，实机检查段落与插图位置。

### 打包

以 `-p:ExpeditionBuild=true` 发布完整客户端。译文和区域表内嵌在 TazUO.dll，Noto 字体内嵌在 ClassicUO.Assets.dll，需随同一版本的 ClassicUO.Renderer.dll 分发。构建机仍需项目指定的 Noto 字体源文件。玩家使用原有 Gumpart.mul、Gumpidx.mul 等数据，无需另外分发中文 PNG、字体或 TSV。截图与 QA 索引不进入发布包。

测试目录通过 GUMP_DATA 指定，指向含 Gumpart.mul 和 Gumpidx.mul 的远征数据目录。远征构建执行下列命令可检查清单、原图匹配、所有字幕框生效、框外像素一致和同编号陌生图片回退。未提供目录时只做清单与回退检查。经典构建检查未包含远征字幕清单。

```sh
GUMP_DATA="$PWD/bin/Expedition/Data Files" dotnet test tests/ClassicUO.UnitTests -c Release -p:ExpeditionBuild=true --filter FullyQualifiedName~GumpCaptionTests
```
