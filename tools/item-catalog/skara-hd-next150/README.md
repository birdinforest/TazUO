# SkaraHD 0x0032–0x00C7

按 `pending.csv` 中 `item:0031` 的下一条普通物品开始，取实际 150 条。原图索引、母稿、画板提示与对照存在 `art/item/skara-hd-next150-v1/`。画板使用透明背景。出图时根据对应边线校正投影和可见高度，再导出五张对齐的四倍贴图。原绘制画布在对照中保留。当检测到小于主体面积 1% 的脱离杂点时，量测按主体计算，并记录忽略的原版像素量。

```sh
python3 tools/item-catalog/skara-hd-next150/prepare.py
python3 tools/item-catalog/skara-hd-next150/finish.py
python3 tools/item-catalog/skara-hd-next150/finish.py --publish
python3 tools/item-catalog/build.py validate
```

先审阅同尺寸对照和 `projection-check.json`。不符合投影或 Y 轴验收阈值的条目保持返工状态，只有全批通过时才回填队列。产物位于 `SkaraHD/XXXX/`。批次登记使用 `hdStatus=verifying`，运行时加载清单沿用项目审批流程。
