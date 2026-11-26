# 0x0249 骑乘龙 · 第四版高清动画

版本 `4.0.0-review.1`。候选包含 255 帧、9 个有数据的低动作组、5 个存储方向和 45 条动作序列。每帧保存 4× 母稿和 2× 客户端候选。

- [动态评审页](review.html)同步播放原版、第三版和第四版，可暂停逐帧比较，并切换底色、Hue 2944 以及深浅背景。
- [与截图对应的滑翔姿势](previews/glide.gif)是动作组 2、方向槽 1。[斜前飞行](previews/flight-front-quarter.gif)、[侧飞](previews/flight-side.gif)、[喷火](previews/fire-side.gif)和[倒地](previews/fall-side.gif)可单独循环查看。
- [版本元信息](meta.json)、[逐帧清单](manifest.json)和[实际生成提示词](masters/prompts.json)记录源资源、覆盖范围、锚点、优化项目及候选的位置。

## 资源映射

Memento 的小型有翼龙以 `0x003D` 绘制未骑乘龙体。服务器为小龙分支指定骑乘物品 585（`0x0249`）。TazUO 绘制骑乘层时由 `Item.GetGraphicForAnimation()` 取得动画 Graphic，随后独立选取坐骑的动作组。客户端 `Bodyconv.def` 中的小龙条目为 `585 -1 -1 -1 221`，指向 `anim5.mul` 的 `0x00DD`。大型骑乘龙为 `0x024A → 0x00DE`。截图的翅膀位置、头颈朝向和尾巴弧线与小龙动作组 2、方向槽 1 对应。

游戏在坐骑层上绘制骑手和装备。候选沿用原帧裁框、中心偏移、动作索引与透明覆盖率，保留该分层的定位基准。动作组 0 和 1 的源 PNG 及几何信息逐帧相同，两个组输出相同的新画面，并保留各自的组号。

## 制作

以[获批的龙鳞和翼膜母图](../dragon-walk-review/reference-master.png)为材质参照，以骑乘源帧为方向、俯视投影和姿势参照。用内置 ImageGen 分别绘制抬翼、压翼、滑翔、竖身和倒地的五方向板。保存原输出及输入板，再按透明覆盖率提取各姿势。将绘制的鳞片、角、翼骨和膜纹配准到骑乘源姿势，使用相邻帧的双向光流传递细节。翼尖折转和遮挡时按匹配置信度混合第三版明暗与母图纹理。喷火组保护源火焰高亮与邻近烟焰。最终 PNG 使用源覆盖率并清零全透明像素的 RGB。

从仓库根目录复建需要 Pillow、NumPy、OpenCV 和本地 `hues.mul`。

```sh
python3 tools/human-animation/bake-mounted-dragon-review.py \
  art/human-animation/player-hd-v1 \
  art/human-animation/player-hd-v1/dragon-0249-mounted-review \
  '../UO-Memento/Client/Data Files/hues.mul'
```

## 验证与导入状态

- 重新读取本地 MUL，255 张原始图及几何与源清单一致。逐帧核对 510 张 PNG 的锚点、尺寸、帧序及全透明像素。两档缩回源分辨率后，轮廓差异均为 0 像素。
- 独立 Metal 测试使用临时素材目录。TazUO 的高清加载器以 `0x0249` 读取全部 255 张 2× 帧，逐帧核对锚点和尺寸，并在游戏逻辑尺寸绘制。
- 核对动态评审页的 45 条序列引用，并解码了全部八份 GIF。通过静态对照检查了滑翔、飞行、喷火与倒地的代表帧。

## 本地游戏测试

第四版 2× 与 4× 各 255 张已导入本地开发客户端。游戏内输入 `-hdanim test`，骑乘 `0x0249` 后点击 **Original**、**2x HD** 或 **4x HD**。面板显示选择的档位和刚刚实际绘制的档位。原始档使用 MUL，两档高清共用相同的游戏尺寸和锚点。客户端重启后默认选 2×。

在本地 Memento 对同一骑手与坐骑的待机帧（组 2、方向槽 2、帧 0）实测三档切换，客户端分别记录了 1×、2× 和 4× 绘制。独立 Metal 检查也覆盖构建输出中的全部 510 张高清帧，原始档会绕过高清缓存。

从仓库根目录重复导入并启动游戏。

```sh
python3 tools/human-animation/install-dragon-review.py art/human-animation/player-hd-v1 --mounted
bash dev-run.sh
```

要恢复第三版，从归档恢复 `hd-2x/dragon-mounted/` 与清单中的对应条目，移出 `hd-2x/dragon-mounted-4x/`，再重新构建。其他目标的清单条目沿用各自版本。
