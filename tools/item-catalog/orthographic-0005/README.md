# 0x0005 石雕 Ankh · 四视图重建

右半件从修订后的[正视图尺寸](../../../art/item/0005-front-v2/front-spec.json)取形。侧视、顶视和底视采用同一坐标原点和毫米尺度。正视确定纵向椭圆、通孔、横梁端部的上下扩张及竖梁加宽的底脚。石料沿 Z 的 219 mm 深度沿用相邻 Ankh 构件的制作尺寸。前后为对称雕石平面，边缘作倒角。这些深度与加工细节属于推定，见 [design.json](design.json)。

单件的局部尺寸为 0.520 × 1.512 × 0.219 m（X、Y、Z），接合面在 X=0，底面在 Y=0。以接合线的底点为挂点，GLB 根节点保留地图朝向 yaw +90°。镜像试拼仅用于确认整件开孔和合缝，试拼用的镜像几何没有作为另一 Graphic 登记。

## 预览与导出

从 TazUO 根目录提供本地 HTTP 服务，打开 `/tools/item-catalog/orthographic-0005/`。预览可切换高低模、崭新与陈旧、素模和镜像试拼。下载按钮导出当前档位和表面状态的 0x0005 单件。Hue 支持颜色选择或从本机 `hues.mul` 读取，修改底色并保留法线和 ORM。

高模有 2444 三角面及 1024 px PBR 贴图，低模有 548 三角面及 256 px 贴图。沿用首批的雕刻石灰岩贴图，两组表面各自嵌入底色、切线法线、AO、粗糙度和金属度。大尺寸输出供近看检查石粒和风化，低尺寸输出共用碰撞参照和挂点。

## 对照与验收

- [正、侧、顶、底视图](../../../art/item/0005-orthographic-v2/four-views.svg)及[原图与素模回投](../../../art/item/0005-orthographic-v2/reprojection.png)。回投使用可见底点和斜线拟合的平行投影，保留原图裁框并记录原游戏挂点。原图本身的透视画法及裁边造成的残差仍可见。
- [自动验收记录](../../../art/item/0005-orthographic-v2/verification.json)记录封闭性、开孔、底脚、接合面和材质通道。`review.mjs` 的 `inspect`、`drawing`、`reproject` 可在预览页的浏览器模块上下文重新运行。
- 四个 GLB 作为新候选登记到 `item:0005`。物品状态为 `verifying`，本地预览走制作文件。队列通过 `python3 tools/item-catalog/build.py validate` 校验。
