# 按 GraphID 加载高清动画

客户端在 `Data/HDAnimations/` 读取原有清单，再读取 `Data/HDAnimations/GraphID/manifest.json`。第二份清单按 `runtimeGraphic`、动作组、方向槽、帧号建立索引；相同键覆盖旧包。缺失或损坏的 PNG 回退到客户端原始动画。`worldEnabled` 允许非玩家角色使用该 GraphID 的高清帧；玩家仍可使用已有的高清装备和人物帧。包内每张图片在第一次绘制时才上传图集。

## 文件约定

资源根目录是 [`art/human-animation/graphid-hd-runtime/`](../art/human-animation/graphid-hd-runtime/)。每张 PNG 同时在目录和文件名中保留原 GraphID：

```text
graphid-hd-runtime/
  manifest.json
  0x003D/
    frames-2x/group-19/direction-2/0x003D-g19-d2-f00.png
    frames-4x/group-19/direction-2/0x003D-g19-d2-f00.png
  0x0249/
    frames-2x/group-00/direction-2/0x0249-g00-d2-f00.png
    frames-4x/group-00/direction-2/0x0249-g00-d2-f00.png
```

清单格式中的 `graphic` 是素材原 GraphID，也是目录与文件名前缀；`runtimeGraphic` 是 `MobileView` 传给高清帧加载器的 ID。龙体 `0x003D` 和骑乘龙 `0x0249` 两者相同。装备的物品 GraphID 与内部动画 ID 可能不同，例如龙袍原 GraphID `0x201B`，运行时动画 ID `0x01A5`；这种资源应保持文件名为 `0x201B-…`，并在候选清单中写 `runtimeGraphic: "0x01A5"`。`animationId` 只记录原 MUL/Bodyconv 来源，不作为高清包的索引键。

```json
{
  "schemaVersion": 1,
  "targets": [{
    "graphic": "0x003D",
    "runtimeGraphic": "0x003D",
    "assetVersion": "7.0.2-board-standing-forehead-shin-repair.1",
    "worldEnabled": true,
    "frameCount": 455,
    "frames": [{
      "file": "0x003D/frames-2x/group-00/direction-0/0x003D-g00-d0-f00.png",
      "group": 0, "direction": 0, "frame": 0,
      "width": 348, "height": 488, "centerX": 180, "centerY": 4,
      "4x": {
        "file": "0x003D/frames-4x/group-00/direction-0/0x003D-g00-d0-f00.png",
        "width": 696, "height": 976, "centerX": 360, "centerY": 8
      }
    }]
  }]
}
```

上例展示字段结构；`frameCount` 应等于实际 `frames` 数，完整清单见[运行包](../art/human-animation/graphid-hd-runtime/manifest.json)。旧包的 2× 和 4× 常分别是原动画裁框、锚点的 2 倍和 4 倍。原生画格直接导出的 4× 帧可有独立裁框和锚点；运行清单必须逐帧记录实际值，不能套用旧裁框。`preferredDensity` 可设为 `4`，使该目标默认绘制 4×；缺失或损坏的 4× 帧会按同一键尝试 2× 兼容帧，再回退原动画。未设置时仍默认 2×。骑乘龙的调试密度选择保留优先权。

## 后续新增动画

先按[动画画板流程](hd-animation-frame-production.md#当前标准流程--自动生成到交付)生成逐帧评审目录，结构为 `<GraphID>/manifest.json`、`frames-2x/`、`frames-4x/`。清单中的每帧需要 `graphic`、`group`、`direction`、`frame`、原始裁框与锚点，以及 `2x`、`4x` 文件和尺寸。为非玩家生物安装时使用 `--world`；仅供玩家使用的资源可省略。安装脚本保留运行包中的其他 GraphID，不需要为新 ID 修改客户端的名称映射。

```sh
python3 tools/human-animation/install-graphid-hd-pack.py \
  art/human-animation/dragon-all-actions-0x003D-0x0249-v2 \
  art/human-animation/graphid-hd-runtime \
  0x003D 0x0249 --world

python3 tools/human-animation/validate-graphid-hd-pack.py \
  art/human-animation/graphid-hd-runtime

dotnet build src/ClassicUO.Client/ClassicUO.Client.csproj -c Debug --no-restore
```

构建将运行包复制到 `bin/Debug/net10.0/osx-arm64/Data/HDAnimations/GraphID/`（具体路径随目标框架和平台变化）。可用同一验证脚本检查构建副本：

```sh
python3 tools/human-animation/validate-graphid-hd-pack.py \
  bin/Debug/net10.0/osx-arm64/Data/HDAnimations/GraphID \
  --reference art/human-animation/graphid-hd-runtime
```

当前运行包还包含吸血鬼长袍 `0x201D`、巫师帽 `0x1718` 与武士刀 `0x13FF`，分别映射至运行时动画 ID `0x01A4`、`0x0199`、`0x0273`，每件 1,050 帧。[长袍原生画格版](../art/human-animation/equipment-0x201D-native-4x-v2/)和[武士刀原生画格版](../art/human-animation/equipment-0x13FF-native-4x-v2/)已安装，版本分别为 `2.0.0-native-board-lanczos-4x.1` 和 `2.0.0-native-board.1`，均优先加载 4× 帧。[巫师帽新版](../art/human-animation/equipment-0x1718-native-4x-v3/)也使用画格自身轮廓和 4× 成片。三件装备安装时均不带 `--world`，沿玩家装备路径使用；游戏内效果尚未审查。

当前 `MobileView` 绘制的人物、装备、骑乘物和世界生物会按 `runtimeGraphic` 查询高清帧。其他动画绘制路径若将来需要高清化，仍需在对应绘制点调用 `HdAnimationFrames.TryGet`。用 `-hdanim on` 启用；`-hdanim status` 查看可用帧和最近绘制情况。构建与静态清单校验已完成，游戏内不同 Hue、骑手叠层和动作时序仍需实机检查。

视频设置中的 **World comparison (materials and animation): original left / HD right** 沿用世界画面的中央滑杆。启用后，滑杆左侧的角色、装备和坐骑动画使用原版帧，右侧使用当前 GraphID 高清帧；同一动作时刻按滑杆位置裁成两半绘制。在 Skara 样板区内，现有地表和静态材质对照仍同时生效；区外有可用高清动画帧且 `-hdanim on` 时也显示滑杆。`-hdanim off` 时 Skara 样板区两侧动画均为原版，区外仅用于动画对照的滑杆会隐藏。
