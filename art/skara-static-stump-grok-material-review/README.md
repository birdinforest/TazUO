# 树墩 0x0E57 · Grok Bot 材质贴图

沿用通过美术验收的 [v2 底色](../skara-static-stump-grok-fullflow-review/0E57-v2.png)。Grok Bot 在同一会话按[材质导出提示词](prompt-material-maps.txt)计算辅助图，交付五张 8 位、188 × 240 PNG。逻辑尺寸 47 × 60，绘制偏移 `(-1, -16)`。文件名和通道模式与项目的 SkaraHD 清单相符。

- [底色](0E57-albedo.png)为 RGBA，下载文件解码后与 v2 的所有 RGBA 像素一致。
- [法线](0E57-normal.png)为 RGB，保留切面年轮、纵沟和裸根处的局部方向。源法线解码长度最大误差约 0.0051。
- [AO](0E57-ao.png)为单通道灰度，对应清单的 `occlusion`，可见区域读数为 202 至 255。
- [粗糙度](0E57-roughness.png)为单通道灰度，可见区域读数为 185 至 235。
- [面遮罩](0E57-faces.png)为单通道灰度，像素为 0 或 85，并与底色覆盖一致。

独立读回校验见 [verification.json](verification.json)。目视检查五图在同一画布对齐，AO 与粗糙度轮廓外采用中性值。材质已导入项目 SkaraHD 资源包和本地 Debug、Release 客户端。完整资源包在暂存目录构建通过，三处的五张 PNG 均通过哈希校验。客户端以 Skara HD 启用状态启动并初始化 Metal 渲染。尚未在游戏场景中验收树墩光照。详见 [导入记录](installation.json)及[旧版备份](versions/pre-import)。
