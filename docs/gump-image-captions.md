# 远征客户端的 Gump 动态图片文字

[项目指南](../AGENTS.md) · [字体、语言和覆盖范围](gump-fonts.md) · [远征版本与构建](ultima-expedition-version-map.md)

玩家在「更多 + → 设置 → 语言」选择简体中文后，客户端在首次显示指定图片时，用原始图像生成等大的中文副本。切回英文就显示原图。译文由开发者预先写入清单，游戏运行时不做 OCR，也不请求翻译服务。

## 先判断文字来自哪里

| 玩家看到的内容 | 修改位置 | 生效条件 |
| --- | --- | --- |
| 纸娃娃 INFO、技能卷轴底部说明、塔罗牌名 | [图片文字清单](../src/ClassicUO.Client/Configuration/GumpCaptions.tsv) | 远征构建、简体中文界面、原图匹配 |
| 旧版手册正文 | 同一清单的 Manual 行及[手册窗口](../src/ClassicUO.Client/Game/UI/Gumps/LegacyHandbookGump.cs) | 「更多 + → 旧版手册」，原图完整且尺寸正确 |
| 顶栏、技能名、法术名、普通标签 | [界面语言和 Gump 字体](gump-fonts.md) | 由相应控件绘制，部分已打开窗口需重开 |
| 服务器发出的任务、NPC 对话和奖励内容 | 服务器语言资源 | 账号的「帮助 → 设置」语言 |

图片中的中文按原图留白单独定字号，不跟随角色的 Gump 字号滑块。INFO 显示「信息」，点击仍打开本服任务日志。缩写、方位字母及施法咒语保留原样。

## 一张图片如何切换

1. [Client.cs](../src/ClassicUO.Client/Client.cs) 将语言判断和绘制函数交给[图集管理器](../src/ClassicUO.Renderer/Gumps/Gump.cs)。首次加载时，原图先进入图集，原始像素交给点击判定。外部 PNG 皮肤优先，跳过图片文字替换。
2. [GumpCaptions.cs](../src/ClassicUO.Client/Configuration/GumpCaptions.cs) 的 EnabledFor 检查 TazLang.IsSimplifiedChinese 和清单图号。命中后，图集管理器在第一次需要中文时重新解码该图，交给 Apply。
3. Apply 依次检查宽高、像素数量、解码像素缓冲区的 SHA-256 前 8 字节、字体和全部译文字形。同编号不同版本的图、缺字或缺字体均回退原图。指纹取自内存中的像素字节，直接对 MUL 或导出的 PNG 文件求哈希无法复现。
4. 普通图片先保存原始像素，再按文字框执行 Restore 和 Draw。Restore 根据材质恢复背景，例如牌名取邻近纹理，公告板避开斜木边和图钉。Draw 按字形度量排版，用内置 Noto Sans CJK SC 以 4 倍采样绘制字形，按样式、角度合成到原尺寸画布。只在声明的区域内改像素。
5. 成功后将中文副本加入图集，按图号缓存在 `_variants`。失败也记录空结果，避免逐帧重试。英文直接取原图，两种语言共享原图的点击掩码。加载新资源后重启客户端再验证，单纯切换语言会复用缓存。

手册走 DrawPage 分支。先试排标题、段落与目录，避开插图保护区，排得下才清理正文区域、恢复插图并绘制文字。无法容纳时保留整页原图。图号为 23015 加页码，第 73 页整页为历史截图，因此 98 页中有 97 页配置译文。

## 维护清单

当前清单含 21 类、400 个图号、440 个文字框。完整保留项和手册标记语法见[内嵌图字切换](gump-fonts.md#内嵌图字切换)。每个文字框占一行，字段用制表符分隔。同图多行共用原图尺寸和指纹。

以设置页的 Apply 按钮为例，原图 238 的画布为 63 × 23，左上角为坐标原点。

| 字段 | 示例 | 维护要点 |
| --- | --- | --- |
| id、group、English、简体中文 | 238、设置、Apply、应用 | 使用十进制图号。英文用于核对原图 |
| width、height | 63、23 | 解码后的完整尺寸 |
| x、y、w、h | 4、4、55、15 | 覆盖旧字和投影，避开金属边框 |
| em、angle、style | 13、0、Ivory | 依据原字高、旋转角度和材质选择。特殊材质可能使用固定采样坐标 |
| sha256-prefix | 3F0493AD1723D13C | 16 位大写十六进制，取同一版本的原图 |
| illustrations | 此按钮留空 | 手册可填多组左、上、右、下，右下不含，组间用分号 |

新增时先辨认正常、按下、悬停各状态使用的图号。逐图核对尺寸与背景，再写入清单。碰到新版图像时先复查文字框、采样区域和保护区，再更新指纹。若引入新材质，同步检查 Restore、IsInk、Ink 和 Draw 对该样式的处理。

## 发布与验证

按[远征构建步骤](ultima-expedition-version-map.md#windows-构建)准备字体并用 `-p:ExpeditionBuild=true` 发布。客户端工程将清单嵌入 TazUO.dll，资源工程将字体和许可嵌入 ClassicUO.Assets.dll，图集逻辑随 ClassicUO.Renderer.dll 分发。三者随完整客户端同步更新。玩家仍需原版游戏数据，无需再发中文 MUL、PNG 或独立 TSV。经典构建不嵌入该清单。

从客户端仓库根目录运行[图片文字测试](../tests/ClassicUO.UnitTests/Game/UI/GumpCaptionTests.cs)。将 GUMP_DATA 指向实际包含 Gumpart.mul 和 Gumpidx.mul 的目录。

```sh
GUMP_DATA="$PWD/bin/Expedition/Data Files" dotnet test tests/ClassicUO.UnitTests -c Release -p:ExpeditionBuild=true --filter FullyQualifiedName~GumpCaptionTests
dotnet test tests/ClassicUO.UnitTests -c Release -p:ExpeditionBuild=false --filter FullyQualifiedName~GumpCaptionTests
```

没有原始数据时不能据测试通过认定像素已核验。带数据时核对各框发生变化、框外与插图保持原样、陌生图片回退。实机另看按钮各状态、点击动作、斜字边缘、手册图文与页码，切回英文检查原图。

若全部图片仍是英文，先查构建参数、界面语言和内嵌资源。仅个别图片未切换时，依次检查外部皮肤、图号、原图指纹、缺字和手册溢出。首次访问需要解码、绘制和上传，浏览更多大图会增加图集占用。当前没有大图淘汰机制，低配机测量和缓存上限试验见[发布前性能待办](gump-fonts.md#发布前最后阶段待办--低配置电脑性能)。
