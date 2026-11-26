# 龙 0x003D · 完整动画离线评审

侧向步行样片已获批准。此包扩展到 `0x003D` 未骑乘龙的全部已导出动作。共 17 个有源数据的动作组、五个存储方向、85 条动作序列和 455 帧。批准的侧向步行 10 帧直接沿用原样片，另制作 445 帧。每帧有 4× 母稿与 2× 候选。缺源动作槽沿用原清单中的空位。2× 帧已导入本地开发客户端，整套素材的美术验收仍待确认。

## 查看

- [版本元信息](meta.json)将本包标记为 `4.0.0-review.1`，包含优化项目、各动作帧数、素材来源、验收与导入状态，以及逐帧清单的 SHA-256。
- [动画评审页](review.html)在浏览器打开后选择动作与方向。三栏同时显示原版、第三版及新稿，可暂停、逐帧查看，并切换底色、Hue 2944 或背景。默认 100 ms 每帧，用于离线比较。
- 可直接查看 [正面步行](previews/walk-front.gif)、[斜后步行](previews/walk-quarter-back.gif)、[侧向攻击](previews/attack-side.gif)、[侧向飞行](previews/flight-side.gif)、[背向飞行](previews/flight-back.gif)、[斜前倒地](previews/falling-front-quarter.gif)和[空中倒地](previews/aerial-fall-side.gif)。
- [逐帧制作清单](manifest.json)记录原组号、方向、帧序、两档尺寸和锚点、所用母图及可见区的平均母图混合权重。

## 制作与复建

原始 455 帧提供剪影、孔洞、接地位置和动作相位。以[已批准的母图](../dragon-walk-review/reference-master.png)为材质标准，以各方向的真实源关键姿势为投影参考。正面、背面、斜面、翼展和倒地分别有 ImageGen 画面参考。生成的画面板原件、源姿势板和裁出的姿势图均在 `masters/`，[实际提示词](masters/prompts.json)随板保留。飞行低翼参考的方向槽 2 多画了一个头，该格由[独立侧飞母图](masters/flight-side-master.png)替换。[侧飞补画提示词](masters/flight-side-prompt.txt)也已保存。侧面地面动作优先使用已批准母图。

将参考图配准到对应方向的关键姿势。走路以一张参考图跟踪完整循环。翼展、降落、施法、空中倒地等投影变化较大的动作使用多张关键参考并随源帧过渡。对挥翼攻击结束姿势、施法最高抬翼及空中倒地末段补做了三个姿势板。去除画面板残留的浅色背景后才采样母图。清单中的权重描述母图与备用材质的混合。局部匹配不可靠时，保留原轮廓及第三版的明暗，再补入已批准母图提取的局部纹理。飞行转折和肢体交叠适合慢速看片。

从仓库根目录复建，需已保存的参考图、源帧、批准的样片、第三版包、`hues.mul`，以及 Pillow、NumPy 和 OpenCV。

```sh
python3 tools/human-animation/bake-dragon-full-review.py \
  art/human-animation/player-hd-v1 \
  art/human-animation/player-hd-v1/dragon-003d-full-review \
  '../UO-Memento/Client/Data Files/hues.mul'
```

只更新版本元信息和清单链接时使用以下命令，现有 PNG 可直接复用。

```sh
python3 tools/human-animation/bake-dragon-full-review.py \
  art/human-animation/player-hd-v1 \
  art/human-animation/player-hd-v1/dragon-003d-full-review \
  --metadata-only
```

生产流程见 [HD 动画帧制作指南](../../../../docs/hd-animation-frame-production.md)。4× 母稿保存在评审目录。导入和回退步骤见[第四版龙的本地测试](../README.md#第四版龙的本地测试)。

## 已验证

- 455 个源帧索引按原顺序对应，2× 和 4× 共 910 张 PNG。两档逐帧核对尺寸、锚点、透明像素颜色及缩回源分辨率后的轮廓。可见轮廓差异为 0 个像素。
- 20 张已批准侧向步行样片文件与本包逐字节一致。构建输出的 455 张龙帧与本包 2× 候选逐字节一致，其余 5,505 张帧与第三版归档一致。
- 用浏览器打开本地评审页，验证 17 个动作、五个存储方向、飞行方向槽 2 的染色及逐帧查看。挥翼攻击和空中倒地的个别中间帧仍较依赖第三版明暗与母图局部纹理的合成，请以慢速循环看片为准。
- 2026-11-24 本地 Memento 实机测试。下马后客户端记录 `HD dragon 0x003D 4.0.0-review.1 drawn: group 17, direction 2, frame 1`，确认待机画面使用第四版。独立 Metal 检查通过客户端的载入器和图集读取全部 455 帧，逐帧检验锚点、尺寸和实际绘制，并验证关闭高清后不再取用已缓存的高清帧。其余动作的游戏内连贯性待复核。
