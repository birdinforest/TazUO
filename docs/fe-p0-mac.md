# FE P0 实施与验收工单

2026-12-17 · 本地 Mac · 此会话为主工单

## 玩家结果与范围

在同一台 Mac 的回环测试服上，旧版 Mac 客户端使用未装 FE 的基础数据，能走动，在新总部看到围栏且不能穿过。新版 Mac 客户端加载同版 FE 数据，与旧端同时在线，新址无旧端围栏，能通过正常玩家动作把全新角色的 FE 进度从 0 推进到 1。总部以服务端第二次西迁为准，中心 (2844,1063)，Elira (2838,1055,45)。本次验证到接任务，完整双线通关、正式服部署、CDN 和 Unity 独立移植另列。

## 基线与责任

沿用 /Users/forrrest/projects 下现有 checkout。采用本地提交、隔离候选和验收后合并，不操作生产、玩家存档或远端。仅纳入远征产品 FE、已有中文化、高清、混合渲染和发行能力，逐项查分支差异。保留原有未提交改动，特别是 TazUO 的美术工具及 Launcher 的构建文档。

| 目录 | 起点与目标 | 唯一写入人 |
|---|---|---|
| UO-Memento/ultima-memento | birdinforest-server-dev d5666f8b33bbd7598cbbc08dab909b885c62526e → codex/fe-p0-access → 原基线 | 工程负责源码与本地化，负责人整合与测试环境 |
| TazUO | expedition-client-dev 67d058cfa0bf9a0aeff3f09afcbcae3f175c6d8d | 负责人负责客户端、工单及实机操作 |
| ultima-expedition-launcher | main 52f7409，codex/fe-playable ef0a418e34be95a69431226a87ab4c3e0e8df4f0 → main | LiveOps 负责 FE 数据、发行脚本和候选，负责人合并 |
| 本地隔离验证 | 独立角色、配置、日志、临时数据目录 | 负责人操作，独立 QA 只读复核证据 |

## 实施顺序与判定

1. 审计分支差异。以现有端服代码为准，保留日志、奖励、霜护、中文和渲染。将发掘场、Lornmere、海岸、地窖等区域的围栏、告示、门可见性、移动和传送限制、逐地图握手移入当前服务端。总部边界、告示、安全落点和门跟随第二次西迁。验证 FE 关闭时无拦截，角色断线重连不继承其他连接能力。
2. 用现有迁址工具和七个基础 MUL 的已知哈希确定地图。将西迁 41 格的五个 map1 文件、五个 map3 文件、Stillheart 的 fe-verdata.mul 及基础哈希合成同一版。核对新旧办公室静态物与两端 SHA-256。保留旧版验收包和差异文件用于回退。让发行过程能识别误用的旧址或旧物品补丁。
3. 在本机冻结同一候选，构建服务端、客户端及 Launcher，运行现有测试，检查 Mac 与 Windows 发行清单、高清和模型引用。测试服使用回环地址，开启剧情和同版地图。测试角色不共用存档或配置，旧端无 FE，上报能力仅由真实新端加载数据触发。
4. 分别记录两个客户端版本、进程和连接。旧端截图及服务端位置证明新址围栏显示、行走受限。新端验证同址建筑与通行，再通过真实入口领取首个任务，记录前后阶段和界面。允许仅为缩短路程定位隔离角色，记录辅助措施，禁止直接设置阶段、伪造地图能力或用 GM 通行当作玩家通过。
5. 独立复核候选与截图、双连接、任务状态、资源哈希和基线差异。失败时修正并重验受影响步骤，缺证据明确列出。合并到三个本地产品基线，记录最终 SHA、可复现命令、遗留项及回退点。停止测试进程，只清理本轮可再生临时副本。

## 停止与回退

发现非回环监听、误用正式数据、候选错版、世界异常或测试污染就停下相应步骤并恢复隔离。测试服只使用隔离存档，保留原 QA 现场。代码用原 SHA 或反向提交回退，数据与两端清单成套回退。旧存档不通过关闭开关降级。不要使用本工单作为生产发布授权。

## 本地交付记录

2026-12-17，三仓已在原目录快进合并。下列 SHA 为实测程序的源码，客户端随后的工单和构建说明提交不涉及程序。

| 本地基线 | 实测提交 | 已整合的功能 |
|---|---|---|
| `birdinforest-server-dev` | `5cf37ae63b2cf32cf4d8b2981cfa11f10390fac3` | 保留当前任务、日志、霜护、Stillheart 奖励和西迁后的总部。按新版坐标移植旧围栏分支直到 `234f63e1` 的通行规则，补足换端重登的围栏重发。 |
| `expedition-client-dev` | `3fab993a41ae251f9f6fd67f8571e8089b2ee165` | 经 `codex/fe-p0-client` 合入逐图版本校验。沿用已合入的 FE、中文、任务日志、高清和混合渲染。 |
| Launcher `main` | `bdaf0e52c9a08934b8da1ac3a3902b685fb06a03` | 收入 `ef0a418` 的程序与游戏数据分目录安装、校验、启动及新版 FE 打包检查。 |

旧分支按功能对照整合，保留已在产品基线演进的实现。没有把所有分支逐个合并。独立 Unity 移植和配套 Launcher F8、其他实验、未提交的美术与工具变更未纳入。没有推送、发布或改写原玩家安装。

### 数据与兼容性

- 以第二次西迁结果为准。map1 地形 242 块、静态物 268 块，办公室 (2838,1055,45) 有静态物 10629，原办公室块无覆盖。map1 和 map3 各五个文件，另有 Stillheart 的 `fe-verdata.mul` 及 `fe-tiledata-base.sha256`。两端、两平台和安装目录逐项比对通过，七个基础 MUL 保持一致，旧客户端仅使用原始数据。
- [客户端清单](../src/ClassicUO.Client/Network/EnhancedPackets/fe-patch-sha256.json)的 SHA-256 为 `8debac8560719a63c0301dce6ec7766c32118a023e75e7e1584f8a4bcc04d115`。三仓 JSON 项相同。改版时同步更新三个清单并重新构建。服务器部署前需显式运行校验脚本，补丁目录独立于 Git。
- 新端在地图和物品补丁已加载且对应文件哈希相符时上报 map1 位 4、map3 位 8。早期预览端的 1、2 位按旧端处理。升级要一起分发程序和数据。握手用于兼容性判断，不提供远程身份验证。
- Launcher 版本 `fe-p0-hq41-stillheart`。Mac 清单 SHA-256 为 `0899b4ab4cb671e97fc8659faed862265a342389ad87e7a441331e200f24bcce`，Windows 为 `0a499fcfadab74c3194f588995d5980930f27a980d1ab24cdaca40253ff8e69a`。Mac 内置 `game-update.asar` 为 `9de56b422bc7ea2fb44d5131421087cd9183c3b7e20a376730aa1ca7be4ecf8a`。本机保留 Launcher 仓库的 `release/fe-p0/`，含两平台清单、补丁、Mac 本地签名应用及 `compiled-lock.json`。
- 两平台各包含 SkaraHD 5,966 项、GraphID 3,601 项、WorldModels/Statics 37 项，另有任务日志和霜护。这些是文件数，包含清单。没有把制作目录中的全部实验素材纳入发行。

### 实测与证据

以下相对链接指向本机 `bin/fe-p0/evidence/`，随本机测试记录保留，不提交玩家数据或大文件。A 轮用于排障，曾预放卷轴。B 轮用新隔离存档验证最终修复和自然掉落，C 轮用 B 的存档验证恢复。独立 QA 复核双连接、画面、日志及候选哈希。

| 验收项 | 观察结果 | 证据 |
|---|---|---|
| 构建与回归 | 客户端 1,381 项通过。Launcher 类型检查、14 项 JS、2 项 Python 通过。服务端离线 14 项通行检查、边界与 v0 至 v8 存档检查通过，含 FE 关闭和单图模式。 | [客户端](../bin/fe-p0/evidence/test-final.log) · [离线方法](../bin/fe-p0/evidence/offline/README.md) · [通行](../bin/fe-p0/evidence/offline/access.log) · [数据](../bin/fe-p0/evidence/verification.log) |
| Launcher 安装 | 隔离空程序目录加已有基础数据，Mac 使用内置更新源，安装 10,393 项，复扫缺失和不符均为 0，经开始按钮启动。Windows 校验 10,389 项，两平台共用 9,664 项。 | [界面](../bin/fe-p0/evidence/05-verified.png) · [日志](../bin/fe-p0/evidence/launcher.log) |
| 同服两名 Player | 旧版 TazUO 5.24.5.0 的 Galen 与新版 Ultima Expedition 1.0.0 的 Selwyn 同时连接 127.0.0.1:43276。在总部东侧向西，旧端停在 X=2859，新端走到 X=2853。 | [连接](../bin/fe-p0/evidence/sockets-b.txt) · [旧端](../bin/fe-p0/evidence/B02-fence.png) · [新端](../bin/fe-p0/evidence/B03-hq.png) · [进入](../bin/fe-p0/evidence/B05-inside.png) |
| 换端重登 | A 轮发现总部内改用旧端时，角色被移到安全处但围栏未及时显示。补发后 B 轮从 (2853,1060,5) 移至 (2861,1058,0)，附近 54 个标记可见。改回新端后可见标记归零。 | [修复后](../bin/fe-p0/evidence/B06-return-fix.png) · [状态](../bin/fe-p0/evidence/player-b.log) |
| 正常入口开始任务 | 新端在营地击败教徒，从尸体 0x4000248D 双击自然掉落的「密封的路线命令」 0x4000248B，阶段 0 → 1，冒险日志出现「霜与烬」及下一目标。旧端同时在线。 | [双连接](../bin/fe-p0/evidence/sockets-camp.txt) · [掉落](../bin/fe-p0/evidence/B16-drop.png) · [操作](../bin/fe-p0/evidence/B17-click-orders.png) · [日志](../bin/fe-p0/evidence/B18-journal.png) |
| 停服备份恢复 | 24 个文件校验一致。两端重登后全服标记仍为 468，旧端附近可见 59，新端可见 0 且任务仍为 1。 | [校验](../bin/fe-p0/evidence/save-restored.txt) · [连接](../bin/fe-p0/evidence/sockets-c06.txt) · [状态](../bin/fe-p0/evidence/restored.log) · [旧端](../bin/fe-p0/evidence/C06-old.png) · [新端](../bin/fe-p0/evidence/C05-hd-world.png) |
| 图形选项 | 新端在画面 → 游戏窗口中可同时开启 HD world assets 和 3D world models，关闭设置可返回世界。未逐模型验证画质和性能。 | [两个开关](../bin/fe-p0/evidence/C04b-model.png) |

隔离环境为缩短行程定位角色，并辅助战斗属性、装备和回血。B 轮未直接设置任务阶段、强制击杀、注入任务物品或伪造握手。额外脚本只在测试服使用，见 [B 轮辅助](../bin/fe-p0/evidence/ProbeB.cs)和 [C 轮观察](../bin/fe-p0/evidence/ProbeC.cs)。未覆盖双线通关、自然难度、Windows 实玩或公网分发。旧端中文更新提示有缺字，新端部分渲染设置仍显示英文。构建有既有 NuGet 依赖警告及 Mono 警告，见本地构建日志。

### 复现与回退

1. 在客户端目录按[版本说明](ultima-expedition-version-map.md)准备资源并发布两个平台，运行 `dotnet test tests/ClassicUO.UnitTests -c Release -p:ExpeditionBuild=true`。
2. 在 Launcher 目录按 `docs/fe-dual-root-install.md` 的 HQ41 步骤复用补丁和素材，执行 `npm test`、`python3 -B tests/test_fe_patch.py`、双平台 staging 和 Mac 本地打包。单独指定测试用 Launcher 配置和两套独立客户端根目录。旧端不装 FE，新端从 Launcher 安装，分别指向各自的基础数据。
3. 仅在隔离 World 内操作。使用七个原版 MUL，将同版补丁放入 `Data/Files/FrostAndEmber`，确保 SocketOptions 只监听回环 43276，使用新存档或隔离恢复副本。因 ItemData 改动须重编核心。以下命令在隔离 World 目录执行。

```sh
set -e
bash Source/Tools/compile-world-mac.sh
export UO_FE_MAP_PATCH_DIRECTORY="$PWD/Data/Files/FrostAndEmber"
python3 -B Source/Tools/verify-fe-patch.py "$UO_FE_MAP_PATCH_DIRECTORY"
UO_FE_QUEST_ENABLED=1 mono WorldLinux.exe -service
```

4. 按表中顺序验证两名普通角色，保存、停服、对副本核对 SHA-256 后恢复并重新登录。原基线 SHA 及原版数据作为回退点。已停止本轮测试进程，保留本机隔离检查点、验收证据和发行候选。日常安装及正式存档保持原样。
