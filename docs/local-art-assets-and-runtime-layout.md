# 高清资源本地存放与运行时约定

本文约定高清静态素材、高清动画帧、Skara 3D 建筑和其他大型实验资源如何保存在本地，同时让客户端代码通过稳定的相对路径、清单和构建步骤找到它们。目标是：资源二进制不进入 Git 提交；加载规则、格式、版本和验证方式仍能随代码协作。

## 工作区路径

[workspace.json](../workspace.json) 的 `paths` 是本地协作索引。以 JSON 文件所在目录解析相对路径。以下路径按主 TazUO checkout 的相邻目录布局登记。使用不同布局或独立 worktree 时，工单要记录任务实际使用的仓库和资源绝对路径，开工先确认目录与候选版本。游戏构建和发布继续使用各自的相对运行时路径和清单。

- `client`、`server`、`launcher` 分别指 TazUO、UO-Memento（`ultima-memento`）和 Ultima Expedition Launcher 三个源码仓库。服务端运行入口在 `serverWorld`，对应仓库 `World/SERVER-OPERATIONS.md`。Launcher 构建和更新入口见其 `README.md` 与 `docs/README.md`。
- `clientInstall` 是本机 Memento 客户端安装位置，`clientGameData` 是它的 `Data Files`，包括供客户端使用的游戏数据。`serverFeMapPatch` 指向 FE 服务端地图差异包。测试任务按候选指定隔离安装、数据副本和测试存档。此索引仅供定位。
- `clientRuntimeData` 指向 TazUO 代码仓库的客户端资源输入，构建后由客户端从 `Data/` 读取。`itemHdMaterials` 是 SkaraHD 材质目录，`graphIdAnimationPack` 是供构建复制的本地动画包。
- `artSources` 是 TazUO 的美术制作区，包含母本、导出候选和审核资料。`itemHdPrototypes` 是物品高清画板归档，`mementoArtSources` 是工作区内相邻的 Memento 美术资料目录。跨仓库传递资源时，在工单记录来源、版本和校验值。

## 约定原则

1. **代码与资源协议进 Git，体积大的资源文件留在本机或资源库。** 提交代码、资源清单 schema、安装/验证脚本、路径约定和小型场景配置。高清 PNG、GLB、烘焙纹理、原始工程、动画帧和打包档案按本机或团队资源包管理。
2. **源文件与运行时文件分开。** 源素材可有多个版本；运行时目录只放当前启用版本。程序不扫描 `review`、`backup` 或任意导出目录来猜测使用哪一份素材。
3. **运行时路径以 `Data/` 为根，不能写开发者的绝对路径。** 构建时从指定的本地资源根安装/复制到标准路径。输出目录中的资源应和清单一致。
4. **缺资源时明确回退或明确报错。** 动画和材质允许按各自管线回退原版；房屋模型等必需实验资源应在实验启动或资源校验时报告缺项，不能静默加载旧模型。
5. **不把“本机忽略”当成团队分发。** `.git/info/exclude` 只保护当前克隆。团队共用资源必须通过核准的资源包/共享存储传递；代码仓库提交其版本标识和校验信息。

## 当前仓库的加载路径

以下描述以当前 `ClassicUO.Client.csproj` 和运行时清单格式为准。调整资源布局时，必须同步改加载器、项目文件、打包脚本和本文件。

| 资源 | 本地源/工作目录 | 构建后的运行时目录 | 当前连接方式 |
|---|---|---|---|
| 玩家/装备高清动画基础包 | `art/human-animation/player-hd-v1/hd-2x/` | `Data/HDAnimations/` | `ClassicUO.Client.csproj` 通过 `Link` 复制；清单记录帧路径、尺寸和锚点 |
| 按 GraphID 的高清动画帧 | `art/human-animation/graphid-hd-runtime/` | `Data/HDAnimations/GraphID/` | 项目文件复制；`manifest.json` 用 `graphic`、`runtimeGraphic`、动作、方向、帧号索引 |
| PixelFX 霜护激活 | `art/item/frost-and-ember-dual-route-medallion-effects-v1/` | `Data/Frostward/` | 项目文件复制旧版雪花图集、3D 网格与授权。Launcher 安装至客户端根。打包见 [PixelFX效果添加](PixelFX效果添加.md) |
| 高清动画制作、评审、母本与旧版归档 | `art/human-animation/player-hd-v1/` 及 `art/human-animation/<任务名>/` | 不直接加载 | 由安装脚本把选定版本写入上面的运行包；`review-*`、`masters`、`previews` 不应被运行时扫描 |
| Skara 高清地表/静态材质 | `src/ClassicUO.Client/Data/WorldMaterials/SkaraHD/` | `Data/WorldMaterials/SkaraHD/` | 项目文件把 `Data/WorldMaterials/**/*` 复制到构建/发布目录；`SkaraHD/manifest.json` 索引贴图文件 |
| 全地图静态物品高清材质 | 物品的图形编号及配准贴图 | `Data/WorldMaterials/SkaraHD/world-statics.json` 与同目录 PNG | 在 Video 开启高清或对比后按 Graphic 匹配；保持原静态画布和锚点 |
| 全地图静态物品 3D | 物品 GLB 及底色纹理 | `Data/WorldModels/Statics/manifest.json` 与同目录网格和 PNG | 在 Video 开启 3D 后按 Graphic 匹配；有 Hue 或缺资源时使用原精灵路径 |
| Skara 3D 房屋与实验场景 | `src/ClassicUO.Client/Data/SkaraHybridLab/` | `Data/SkaraHybridLab/` | 项目文件复制整个目录；场景、模型索引和房屋 JSON 决定加载内容 |
| 3D 房屋制作输入和导出 | `tools/house-3d/assets/`、`tools/house-3d/output/` | 不直接加载 | 网页/导出工具的工作区；客户端实际使用 `Data/SkaraHybridLab/House/` 中的运行时网格和纹理 |

动画包的制作、安装与验证细节见[按 GraphID 加载高清动画](graphid-hd-animation-pack.md)和[HD 动画帧制作指南](hd-animation-frame-production.md)。材质规范见[Skara HD 素材制作与验收](hd-world-art.md)及[世界材质和照明](world-materials.md)。

## 标准目录与命名

### 高清静态素材与材质贴图

静态精灵以原始 `Graphic` 作为身份键，使用四位十六进制大写编号；同一素材的各通道必须共享编号和版本。世界材质运行时文件当前使用类似下列名称：

```text
WorldMaterials/SkaraHD/
  manifest.json
  0006-albedo.png
  0006-normal.png
  0006-ao.png
  0006-roughness.png
  0006-faces.png
```

贴图文件名按 `manifest.json` 中的材质基名和通道生成；上例展示当前常见命名。`Data/WorldMaterials/materials.json` 是 Graphic 到材质响应参数的另一份配置，不是 SkaraHD 贴图索引。实际通道以清单和 `docs/hd-world-art.md` 为准，不要只凭文件名推断格式。运行清单中的条目需要记录 `Graphic`、尺寸档、各贴图文件名、生成/素材版本及来源。远景档或缺图的回退策略沿用材质加载器已有约定。

制作过程、候选、对照、母本、审阅意见和旧版本放在素材工作区，不与运行时文件混放。对尚未审核或搁置的素材，不要覆盖已登记的运行时版本。

静态 3D 物品的版本 1 清单可为 `parts` 中的部件声明 `specular`（0 到 1，省略时为 0）。纪念章的导出脚本只为两条青铜边框写入该值，安装脚本将部件参数随清单一起复制。游戏内可在同一机位输入 `-modelambient 0.90` 固定环境光，再用 `-modelspecular off` 和 `-modelspecular on` 比较边框高光。

### 高清动画帧

动画身份由原 GraphID、运行时 Graphic、动作组、方向和帧号共同确定。使用清单列出的精确大小写与字段，不另造按文件夹顺序猜帧的规则：

```text
human-animation/
  graphid-hd-runtime/
    manifest.json
    0x003D/
      frames-2x/group-00/direction-0/0x003D-g00-d0-f00.png
      frames-4x/group-00/direction-0/0x003D-g00-d0-f00.png
```

每帧清单至少记录来源 Graphic、`runtimeGraphic`、`group`、`direction`、`frame`、实际宽高、逻辑锚点和素材版本。4× 与兼容 2× 帧分别放入 `frames-4x`、`frames-2x`；不能只改目录名冒充分辨率。更完整的命名、安装参数和逐帧锚点规定见动画指南。

### 3D 建筑模型

制作输入、贴图和导出候选按建筑/版本分目录；不要覆盖尚需比较的候选：

```text
tools/house-3d/
  assets/                         # 本地制作工具输入，建议只放非运行时源资源
  output/<building>-<version>.glb # 导出候选，不作为客户端运行时路径

src/ClassicUO.Client/Data/SkaraHybridLab/
  scene.json                      # 场景与实验区设置
  meshes.json                     # 模型索引/配置
  House/
    house.json                    # 模型元数据
    house-mesh.bin                # 客户端运行时网格
    textures/000.png              # 与网格材质索引一致的纹理
```

建筑标识使用稳定名称（例如 `House`），候选版本写在制作侧文件名或清单 `assetVersion` 中。运行时只保留一份已选版本，并把转换步骤、坐标单位、轴向、原点/脚底基准、材质槽顺序、纹理编号和预期包围盒写入小型元数据。`textures/NNN.png` 编号须与导出网格材质索引一致；不得单独重排纹理而不重导网格。

### 场景、灯光及其他实验资源

`Data/SkaraHybridLab/scene.json`、`meshes.json`、`House/house.json` 等小型配置定义场景标识、模型相对路径、坐标和显示选项。地表、建筑、贴图和网格的引用都使用相对于 `Data/SkaraHybridLab/` 的路径或清单内逻辑 ID。灯光参数若需要持久化，应置于明确的场景配置字段；临时截图、相机状态和调试缓存不应混进运行时资源包。

## 忽略与防误提交

当前根 `.gitignore` 忽略整个 `art/`，所以动画素材不会因普通 `git add` 自动加入；但 `src/ClassicUO.Client/Data/WorldMaterials/`、`src/ClassicUO.Client/Data/SkaraHybridLab/` 和 `tools/house-3d/output/` **当前没有统一的根级忽略规则**。仅忽略 `art/` 不能保护这些目录中的大文件。

在本机 `.git/info/exclude` 中加入仅适用于本克隆的规则，示例：

```gitignore
# 本机生成/安装的实验运行时资源
/src/ClassicUO.Client/Data/WorldMaterials/SkaraHD/*.png
/src/ClassicUO.Client/Data/WorldMaterials/SkaraHD_backup_*/
/src/ClassicUO.Client/Data/SkaraHybridLab/House/house-mesh.bin
/src/ClassicUO.Client/Data/SkaraHybridLab/House/textures/
/src/ClassicUO.Client/Data/SkaraHybridLab/*.png
/tools/house-3d/assets/
/tools/house-3d/output/
```

示例按文件扩展名/目标文件排除，不会屏蔽 `scene.json`、`meshes.json`、`House/house.json` 或材质清单等小型配置。不要简单忽略整个 `Data/`，否则客户端配置、资源索引和其他随代码发布的数据也会一起隐藏。请用以下命令检查实际规则：

```sh
git check-ignore -v src/ClassicUO.Client/Data/SkaraHybridLab/House/house-mesh.bin
git status --short
```

`.git/info/exclude` 不随仓库共享。团队成员需要重复设置，或由项目维护者另行批准一组精确的仓库 `.gitignore` 规则。添加忽略规则不会自动从 Git 索引移除已经跟踪的文件；检查 `git ls-files <路径>`，已跟踪的大文件需在明确评估历史与协作者影响后单独迁移/清理。

## 资源包登记与构建流程

每次资源更新都登记一个轻量级版本记录（可提交），包含：

- 稳定资源包 ID 和 `assetVersion`；
- 资源类别、目标 Graphic/GraphID 或模型 ID；
- 文件相对路径、尺寸/帧数/材质数等必要结构信息；
- SHA-256 校验值；
- 本地/团队资源包位置及其版本标识；
- 安装到运行时目录的命令或脚本版本；
- 是否可选、缺失时的回退，及最后一次验证的构建目标。

本地更新流程：

1. 从已登记的资源包获取文件，校验版本和 SHA-256。
2. 先安装到制作/临时目录；通过素材验证后再更新当前运行时包。
3. 用项目安装脚本将资源放入上表规定的源路径，并验证清单内所有相对路径均存在。
4. 构建客户端，确认构建输出 `Data/` 下的运行时清单和二进制与源包版本、校验值相符。
5. 实机检查实际加载的资源 ID、分辨率/帧、材质和回退；把构建命令、结果与必要截图记在对应的素材验收文档。
6. 提交代码、配置 schema、清单/校验记录和验证脚本；提交前查看 `git status`，确认没有运行时图片、模型、压缩包或本机备份。

对动画，可用 `tools/human-animation/install-graphid-hd-pack.py` 和 `validate-graphid-hd-pack.py` 完成安装及清单校验。其他资源类别也应提供等价的安装和验证步骤；若资源不在 Git 中，干净克隆在未取得对应资源包时应清楚报告“本地资源缺失”，而不是误报为完整验收通过。

## 给代码实现的稳定契约

- 加载器只依赖标准运行时相对路径和小型清单，不直接引用 `art/`、`tools/`、临时评审目录或用户主目录。
- 每个资源引用有稳定逻辑 ID、格式/schema 版本和目标文件；清单路径大小写要能在大小写敏感文件系统上工作。
- 构建/发布必须显式复制所需资源，不能依靠 IDE 偶然复制本机文件。运行时根目录与本文表格一致。
- 开发构建可以从本机资源库安装/链接资源，但最终输出必须是应用可独立寻址的相对 `Data/` 路径；符号链接目标不能是用户绝对路径。
- 资源缺失、校验失败或版本不兼容时，日志指出资源 ID、相对路径和期望版本。支持回退的功能继续使用规定的原版资源；必须资源应阻止该实验功能启动。
- `review`、`archive`、`backup`、`preview`、`source` 和 `output` 目录不作为运行时自动发现目录。已选资源通过显式安装步骤进入运行包。

## Memento 飞龙的 3D 运行包

客户端构建从 `src/ClassicUO.Client/Data/WorldModels/mob.dragon.normal/` 复制
`manifest.json`、`rider.json` 与清单指定的 GLB 到输出目录同名路径。清单定义
GLB 的文件名、SHA-256、轴向、脚部锚点、动作时序、拾取盒与阴影范围。
`rider.json` 的 `localPosition` 是骑手在指定 glTF 骨骼局部坐标系中的挂点，单位为米。
大型 GLB 保留在本地资源包中，通过 Git 忽略规则排除。

打包前在仓库根目录运行 `python3 tools/dragon-3d/validate-world-model.py`。
构建后将输出目录中的 `Data/WorldModels/mob.dragon.normal` 传给同一脚本，
核对实际打包的文件。客户端也会检查哈希，加载失败时回退到 2D。

### 连接 Memento 测试服

- 用启用飞龙脚本的 Memento 测试服。GM 输入 `[Add FlyingDragon` 并选择开阔的陆地生成龙。
- 连接该测试服的骑手和旁观者都给 TazUO 加 `--memento-flight`，例如
  `./dev-run.sh --memento-flight`。该参数让客户端订阅 Memento 的版本化飞龙数据。
- 左击飞龙打开原生上下文菜单并选「驯服」。驯服后，主人可从同一菜单使用普通龙的宠物指令。
  学习龙骑卷轴后双击自己的飞龙上马。视口左下角显示「起飞、上升、下降、着陆」。
- 空中按住右键朝指针方向持续定高飞行，松开即悬停。仍可左击地面指定 `(X,Y)`。
  绝对高度上限是 `Z=120`。高度足够可飞越房屋，也可降落到有净空的屋顶，
  包括私人房屋的屋顶。飞行中无法穿过屋面或进入房间，地面进出继续使用原有房屋权限。
- 验收覆盖地面、较高楼板、房屋权限、不同方向、撤销上升、镜头缩放、断线和强制下马。

### Classic 镜头和动作面板

Classic 视图按原地图投影确定龙的落点和绘制深度，然后用正交投影绘制龙体的形状。
Classic 和旋转 3D 视图都以本次起飞面为基准缩放世界画面。地形、场景物件、NPC 和其他
玩家一起缩小。升高 10 Z 时其线性尺寸约为原来的 93%，升高 120 Z 时约为 77%。
本地龙和骑手单独补偿。下降和着陆恢复地景比例，鼠标拾取使用同一镜头变换。

更新客户端和服务端后，骑乘面板第二排提供吼叫、环顾、伸展、抖翼和喷火动作。
地面静止时可播放全部五项，悬停时可播放空中喷火动作。
动作通过服务端同步给旁观者。喷火动作从模型 `FireSocket` 按清单中的
`vfx_fire_on` / `vfx_fire_off` 事件生成短寿命粒子，为视觉效果，不造成伤害。
下降与着陆以每 120 ms 最多 2 Z 逐级检查表面与权限，速度为原来的两倍。

## UO 物品目录与 3D 制作队列

`art/item/` 是本地制作目录。生成命令为
`python3 tools/item-catalog/build.py build --data "<本机 MUL 数据目录>"`。
可附加 `--save "<Memento 快照的 Saves/Items>"`，按 Graphic 汇总服务器物品用法。用 `--server-source "<Memento World/Source>"` 识别快照中使用 Multi ID 的房屋和船只。
`items.jsonl` 和 `multis.jsonl` 分别使用 `item:XXXX` 和 `multi:XXXX`，
`pending.csv` 列出普通物品与 Multi；装备、玩家角色、NPC 和生物 Body 的制作队列在
`characters-equipment.csv`，元数据在 `characters-equipment.jsonl`。
装备沿用 `item:XXXX`，角色使用独立的 `mobile:XXXX`。`npc-types.jsonl` 按服务器 NPC 类别索引 Body。`models.json` 保存本地模型相对路径、版本来源及 SHA-256。

完成新模型后，运行 `python3 tools/item-catalog/build.py register item:XXXX "<模型.glb>"`
复制模型并将对应状态设为 `verifying`。运行
`python3 tools/item-catalog/build.py validate` 校验清单、队列及模型。
`art/item/` 下的目录和二进制由既有 `art/` 规则忽略。客户端构建仍从已登记的运行时目录取资源。

物品模型的格宽、层高、挂点、LOD 与材质验收见 [UO 物品建模尺寸规范](uo-item-model-dimensions.md)。
