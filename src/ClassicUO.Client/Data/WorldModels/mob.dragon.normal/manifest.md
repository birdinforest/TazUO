# WorldModels/manifest.json 字段说明（mob.dragon.normal）

本清单描述 3D 龙模型 `mob.dragon.normal-v10.glb`。前 8 个字段（`schemaVersion` 到 `assetVersion`）是原有字段，保持不变。其后的字段都是新增字段，不改变原有结构，因此 `schemaVersion` 仍为 1。目前客户端代码中没有任何加载器读取 `Data/WorldModels`（已搜索 `src/`），所以新增字段不会影响现有行为。`assetVersion` 仍为 10，因为模型本身没有改动，只补充了元数据。

所有数值都来自 v10 工程 `dragon-0x003D_v10_life.blend` 和 v10 GLB 的实测：在 /tmp 副本上用无界面 Blender 逐帧采样蒙皮网格，副本不保存。生成脚本和原始测量数据见：
`art/human-animation/dragon-0x003D-skeletal-v1/versions/v10_life/manifest_tssr9/`
- `measure_manifest.py`：Blender 测量脚本
- `measure_v10.json`：原始测量结果
- `build_manifest.py`：生成清单的脚本

重新导出模型后，请重跑这两个脚本，不要手改数字。

## 坐标约定
- 单位为米。1 Blender 单位 = 1 glTF 单位，没有任何根缩放。
- 模型坐标系为 **[forward, left, up]**，是右手系（forward × left = up）。清单中所有包围盒和位置都使用这个顺序。
- 模型前向**不与世界轴对齐**：
  - Blender 中 forward = (-0.94113, -0.33805, 0)，即从 +X 逆时针转 199.76°；up = +Z。
  - glTF（Y-up）中 forward = (-0.94113, 0, 0.33805)，up = +Y。
  - 运行时要先按这个前向把模型摆正，再叠加 UO 方向。

## 顶层新增字段
| 字段 | 内容 |
|---|---|
| `_comment` | 简短说明，并指向本文 |
| `files` | GLB 路径、字节数、SHA-256、生成器；制作源 blend；测量脚本位置 |
| `model` | 网格面数和顶点数、材质分段、骨架（92 骨，根骨 `motion`，每顶点最多 4 个权重） |
| `transform.units` | 单位与缩放 |
| `transform.uoScale` | 与 UO 屏幕和 z 的换算。**这是推导值**，来自高清帧拟合的取景：363.6 px/u @2×，即 181.8 UO px/u。1 z = 0.02448 u，tile 菱形宽 = 0.242 u，按水平拟合的 tile 边长 = 0.1711 u。26° 正交相机只在水平方向与 UO 一致 |
| `transform.axes` | Blender 与 glTF 的前向、左向、上向，以及手性 |
| `transform.origin` | 原点在地面（up = 0），即 `motion` 根骨的静止位置 |
| `transform.footAnchor` | UO 锚点（tile 中心）对应模型点 [0.185, 0, 0]，是拟合值 ANCHOR_FWD。四足踝中心为 0.19；转身枢轴在根骨前 0.1815；站姿触地范围 |
| `bounds` | 站姿、待机、飞行、悬停，地面、空中、转身、全部、in-place 各组的最大包围盒，以及身体各部件的盒 |
| `picking` / `collision` / `shadow` | `clientDefault` 记录客户端现有做法：像素拾取、tile 移动、精灵阴影。`recommended3d` 给出以后 3D 路径可用的实测盒和阴影投影范围 |
| `animation` | 全局时序和方向规则，详见下文 |
| `animations[]` | 46 个动作逐条记录，详见下文 |
| `sockets[]` | `FireSocket`：挂在 skull 骨上，+Y 为喷火方向 |
| `materials[]` | 每个材质的 alphaMode、双面、通道、色彩空间、贴图用途 |
| `validation` | 测量时间与来源 |

## 时序（`animation`）
- 25 fps，每帧 40 ms。2 个 Blender 帧对应 1 个 UO 帧槽，即 80 ms（`Constants.CHARACTER_ANIMATION_DELAY`）。服务器设定的动画间隔可以覆盖这个值。
- 帧号从 1 开始。glTF 时间从 0.04 s 开始：第 f 帧的时间为 (f-1)/25 + 0.04 s。
- 循环动作按 `loop.range` 播放。`Walk_v3` 和 `Idle_Breathe_v7` 的末帧与首帧相同，循环时跳过末帧。

## 方向（`animation.directions`）
映射照抄客户端代码 `ClassicUO.Renderer/Animations/Animation.cs` 中的 `GetAnimDirection`，以及 `Direction` 枚举：

| UO 方向 | 存储方向 | 镜像 | 屏幕朝向 |
|---|---|---|---|
| 3 Down | d0 | 否 | 朝向观看者 |
| 4 South | d1 | 否 | 左下 |
| 5 Left | d2 | 否 | 左 |
| 6 West | d3 | 否 | 左上 |
| 7 Up | d4 | 否 | 背向观看者 |
| 2 East | d1 | 是 | 右下 |
| 1 Right | d2 | 是 | 右 |
| 0 North | d3 | 是 | 右上 |

- 烘焙相机来自 `render_dirs.py`：水平偏移 = LEFT·cos t + FORWARD·sin t，其中 t = (2-d)·45°；仰角 26°，正交投影。
- 镜像会交换左右，所以镜像后的 `_L` 动作看起来像 `_R`。
- 3D 运行时不应镜像，而是旋转模型：t = (5 - UO方向)·45°，即 `cameraAzimuthDeg`。这样 L/R 动作保持正确。

## 动作条目（`animations[]`）
| 字段 | 含义 |
|---|---|
| `category` / `categoryLabel` | attack 攻击 · defense 防御（受击反应；龙没有格挡动作）· locomotion 行动 · idle 待机 · death 死亡 · misc 杂项 |
| `domain` | ground · air · ground->air · air->ground |
| `variant` / `pairedClip` | root 版与 `_inplace` 版互相指向 |
| `uoGroups` / `uoReference` | 对应的原版 UO 动作组。只记录 blend 中写明的，没有写明的为 null |
| `frames` | 起止帧、帧数、实际播放帧数、时长（秒）、折合 80 ms 槽数 |
| `loop` | 是否循环、循环范围 |
| `startPose` / `endPose` / `continueWith` | 首尾必须衔接的姿势，以及结束后接哪个动作。死亡动作停在末帧 |
| `rootMotion` | `in-place`：根骨不动，由客户端移动 mobile。`root-motion`：根骨 `motion` 平移（升空、降落、滑动）。`root-yaw`：转身，结束时把烘焙的偏航加到 mobile 朝向上。另有位移量和根高度范围 |
| `events` | Blender pose marker，例如 bite_hit、claw_hit、tail_hit、hit、roar_peak。喷火另加 `vfx_fire_on/off`，并绑定 `FireSocket` |
| `bounds` | 该动作所有帧的最大包围盒和网格最低点 |
| `glbTimeRangeSec` | GLB 中该动作的时间范围 |
| `fireSocketWhileOn` | 喷火期间嘴部插槽的俯角、前向分量和高度范围 |

- 飞行高度：`motion` 根高 0.42 m，其中升空 0.38 m，飞行时另抬高 0.04 m。按推导值约等于 17 个 UO z。
- `_inplace` 动作去掉了 0.38 m 的升空，因此网格最低点会低于地面（最低约 -0.27 m）。运行时需要自行加上飞行高度。

## 材质
| 材质 | 渲染 | 贴图与通道 |
|---|---|---|
| `tripo_mat_447318b5`（身体，108,702 面） | OPAQUE，双面 | `baseColorTexture` 为 sRGB JPEG，RGB = 反照率，不使用 alpha。`normalTexture` 为线性 JPEG，切线空间；GLB 没有 TANGENT 属性，运行时需生成切线。`metallicRoughnessTexture` 为线性 PNG，G = 粗糙度，B = 金属度，R 未用（恒为 1.0）。所有贴图 4096²，嵌入 GLB |
| `Mouth_Interior`、`Mouth_Tongue`、`Mouth_Teeth` | OPAQUE，双面 | 无贴图的纯色（见 `baseColorFactor`、`roughness`，金属度 0）。只在张嘴时可见 |

- Blender 中材质的渲染方式为 Dithered，但所有 Alpha 都是 1.0，所以阴影和排序都不需要透明处理。
- UO Hue 染色尚未制作。
