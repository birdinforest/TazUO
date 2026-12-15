# 王冠与灯火纪念章

双线通关对应同一枚家居纪念章。客户端用 `0x7818` 显示朝向 A，用 `0x7819` 显示朝向 B。朝向登记、原生尺寸参考、模型引用、4× 和 2× PBR 贴图放在本地素材目录 `art/item/frost-and-ember-dual-route-medallion-v2`。安装脚本将 2× 底色按原地面锚点放入 44×56 的 MUL 画布，让两种朝向的可见宽高约为原来的两倍。

## 构建素材

当前播放行为及 Launcher 更新流程见 [PixelFX效果添加](../../docs/PixelFX效果添加.md)。以下是雪花图集、3D 网格和纪念章的素材安装步骤。

在 Trilium 笔记 `OAoW9lOLT39G` 的 PixelFX 推荐中选用 `ice/snowflake-burst`，来源为 [PixelFX](https://github.com/patch-gg/pixelfx) 的 `5294518ce7c72e48b6100a744596e0acf57f2826`。素材包包含 PixelFX 的 `LICENSE` 和 `NOTICE.md`，后者记录此效果改编自 Hugo Duprez 的 Sprite Fusion sparkle。

在 PixelFX 检出目录运行下列命令。将输出目录和许可证文件放在 `art/item/frost-and-ember-dual-route-medallion-effects-v1/pixelfx/`。

```sh
node tools/render.mjs ice/snowflake-burst --sheet --bg none --no-actor --out /path/to/pixelfx
```

在 TazUO 仓库根目录用 Blender 导出原有动画 GLB 的逐帧 XYZ 三角形。TazUO 运行时使用世界投影绘制这些三角形。

```sh
effects=art/item/frost-and-ember-dual-route-medallion-effects-v1
blender --background --python tools/frostward/export-mesh-frames.py -- \
  "$effects/frostward-effect.glb" "$effects/frostward.mesh"
blender --background --python-exit-code 1 --python tools/frostward/export-static-model.py -- \
  art/item/frost-and-ember-dual-route-medallion-v1/models/medallion-low-aged.glb "$effects/static-models"
```

## 安装和使用

构建客户端后运行 `python3 tools/frostward/install.py BASE_MUL PATCHED_MUL CLIENT_BUILD`。需要 Pillow。输出目录是独立的客户端数据目录，安装脚本会校验两个 Graphic 的空槽和静态精灵裁框。存在《霜与烬》`fe-verdata.mul` 时，脚本校验基准 tiledata 的 SHA-256，将新 tiledata 组追加到补丁，并保留基准文件。服务端测试副本使用新生成的 `fe-verdata.mul`，加载它的原始 tiledata 必须与现用客户端基准一致。

游戏内用装饰工具对锁定的纪念章执行 Turn。领取角色在有共同房主权限的房屋中靠近并双击纪念章，就能获得 30 分钟的霜护。60 分钟冷却从成功激活起算。GM 输入 `[ResetFrostward` 后点选该角色，可清除正在生效的霜护和冷却，操作留有 GM 日志。

在 **Options → Video → Game Window → Renderer** 可勾选 **HD world assets**、**3D world models** 或 **Original / HD comparison slider**。对比时左侧是原版素材，右侧是高清 2D 素材。在选项内调节 Original share (%)，或直接拖动画面分隔线。关闭 3D 时，激活播放原版雪花。开启 3D 时，已登记的纪念章显示 3D 模型，激活时网格叠加同一套雪花效果。各地图按 Graphic 复用已安装的资源，缺少对应资源时显示原有精灵。
