# Memento 世界渲染

在角色的视频设置中勾选 **Enhanced world lighting and materials**，立即切换效果。首次进入使用经典模式。增强模式读取当前安装的 UO 地图、精灵、动画、Hue 和灯光。建议用同一角色在相同缩放、时段和天气下切换，以比较细微的变化。

| 场景 | 游戏内可见变化 | 生效条件 |
| --- | --- | --- |
| 草地和林地 | 草地使用场景光照，树冠按原精灵绘制 | 草地名称匹配或显式映射，叶冠由 foliage 标记、树木过滤器或映射识别 |
| 水面 | 世界坐标中的两组移动波纹改变法线，太阳和局部灯光在水面形成镜面高光。关闭表面光照时保留原来的波峰亮纹 | wet 且名称包含 water，或显式指定 water |
| 石质庭院 | 露天路面随雨变暗，间歇出现水纹，火光附近出现局部暖色 | stone 映射或 cobblestone / flagstone 名称。上层屋顶或表面挡雨，开启彩色光源后可接收已识别火源的反光 |
| 夜间裂隙 | 暗部偏冷，特定裂隙边缘有明暗变化 | 世界灯光合成启用，裂隙物品外观 0x1FD4、Hue 0x497 |

## 镜头与绘制

每帧先更新可见列表和当前投影偏移，再把偏移量加回世界顶点的绘制位置，供材质着色器计算波纹和水洼。相机平移、缩放和抖动发生在另一变换中。光照与世界颜色复用同一取样窗口。色相、选中提示和原有绘制顺序优先。潮湿石面从上一帧已接受的灯源中查询同层附近的火源，一格取最近一个，半径三格。建筑避雨仅检查同一地图列中更高的屋顶或表面。

实现入口分别为 `Game/WorldMaterials.cs`、`Game/Scenes/GameScene.cs`、`Game/GameObjects/Views` 和 `ClassicUO.Renderer/shaders/IsometricWorld.fx`。Shader 源码与供运行时加载的 FXC 字节码一起提交。效果复用现有世界和光照渲染目标。

## 为新素材提供信息

随客户端发布的 `Data/WorldMaterials/materials.json` 使用版本 1。按 `category` 与十进制 `graphic` 查找。land 对应地块，static 对应使用静态美术的地图对象、物品或建筑组件。支持 grass、water、stone 及用于精灵的 foliage。strength 的取值为 0 至 2，0 关闭该条目的效果。物品自身有 Hue 时保留原有着色路径。

随包示例为地块 513 配置石面强度。已有 foliage 条目使用原精灵，旧 useWindMask 字段会被忽略。缺失条目使用 TileData 与名称推断。加载失败的条目写入客户端日志并回退。修改清单后重新进入游戏场景。

Skara HD 清单可为素材提供 `normal`、`occlusion`、`roughness` 和 `faces`。材质图以线性数据读入并与底色共用 UV，AO 调节环境项，粗糙度调节高光。现有透明轮廓、色相、雨湿反应及水波继续由各自的绘制步骤处理。更换素材时核对 graphic、锚点、透明边界、帧尺寸及辅助图配准。

水波只扰动水面的着色法线，地形轮廓、地块深度和遮挡沿用原有数据。太阳、晨昏天空反射和邻近灯源可改变水面高光位置。此路径渲染光源高光，不生成建筑、人物或树木的倒影。雨滴碰撞产生的独立涟漪特效仍由天气系统绘制。

## 构建与复核

从本分支创建干净工作树，按仓库记录的版本初始化递归子模块，用 .NET 10 构建。已有开发目录内的外部依赖可能指向其他版本。

```sh
git worktree add --detach ../TazUO-render-build feature/memento-world-rendering
cd ../TazUO-render-build
git submodule update --init --recursive
dotnet build src/ClassicUO.Client -c Release
dotnet test tests/ClassicUO.UnitTests
```

验收使用相同视口和角色，分别在八方向平移、经过地块边缘及往返同一位置时观察。检查草地和水面纹样相对地物的位置、树干轮廓、室内外湿润边界、裂隙与选中描边，以及屏幕边缘的灯光。性能用整帧间隔统计，截图回读放在采样窗口之外。

## 实机测量

在 macOS 15.5、M1 Max、Metal 上，对本地 Memento 的夜间裂隙、滨海农田、雨天村舍和池岸分别测试。视口 1920 × 1080，每个场景、每种模式各三轮，每轮 60 秒。增强模式十二个窗口中最高的 P95 为 **21.21 ms**。该结果包含游戏逻辑、UI 与帧率限制。高密度场景扩大可见范围会增加批绘制提交，CSV 中保留各轮的原始计数。开启原有 Candle flicker 选项可显示灯光闪动。

[四场景实机画面](world-materials-comparison.jpg) · [24 轮帧时与绘制提交](world-materials-frame-times.csv)

八方向固定镜头位移配准的最大背景残差为 0.019 像素。纯水面裁片回移对齐后，八个方向均逐像素相同。额外验证覆盖 0.75 与 1.25 缩放、屋顶避雨、石面火光接收，以及缺失清单或风权重图时进入世界。正式 Release 构建成功，现有 1,258 项测试通过。完整 PNG、动态片段、配准记录和角色移动日志保存在同一工作区 UO-Memento 项目的 `art/hd-2d-ingame/`。
