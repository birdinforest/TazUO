# Skara 第二批物品构件

本批固定为普通物品队列的 `0005–0068`。完全由 Three.js 生成。墙体采用房屋已有的 1.16 m 格宽，模型高度由 TileData 的 Z 值按 0.126 m/Z 换算。Graphic 只作为身份键、用途和方向依据。石块、木板、砖缝、金属件和磨损都是自制设计。

- `0005` 和首批 `0002` 共用安卡接合面、朝向和石材配方。
- 直墙、转角、立柱、窗洞、箭孔、拱脚、拱顶及压顶用独立的模板。木窗另有木格和透明玻璃。
- 每个 Graphic 有高模和低模，以及各自的崭新与陈旧材质。其 GLB 内嵌 1024 px 或 256 px 的底色、法线、粗糙度与遮蔽数据。材质保留用于 Three.js Hue 的类型信息。

在仓库根目录运行 `python3 tools/item-catalog/next-100/build-pack.py` 生成并登记本批。重复构建固定批次时用 `--rebuild`。生成器需要 Three.js 依赖（`npm ci --prefix tools/house-3d`）、Python 的 Pillow 与 NumPy，以及本地物品目录和首批纹理。生成的独立 GLB 位于 `art/item/models/item/XXXX/`。批次清单位于 `art/item/next-100-v1/manifest.json`。登记后用 `python3 tools/item-catalog/build.py validate` 验证目录、队列和模型。

本机运行 `python3 -m http.server 4181 --bind 127.0.0.1` 后打开
[第二批 Three.js 预览](http://127.0.0.1:4181/tools/item-catalog/next-100/)。
选择任意 Graphic，切换模型和材质档。可以直接选色或从本机 `hues.mul` 取色，导出会保存当前染色。
