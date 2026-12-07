# 首批 SkaraHD 物品候选

投影修订走 `projection_batch.py`。先执行无参数检查生成三栏对照和逐件量测，所有适用条目通过后用 `--publish` 更新队列。修订图现存放在各 Graphic 目录根层。首版存放于 `art/item/skara-hd-first50-v1/archived-maps/`，原有子目录迁移由 `promote.py` 完成。测量规则见[投影角与 Y 轴验收](../../../docs/grok-bot-hd-static-sprite-workflow.md#投影角与-y-轴验收)。

本批按 `art/item/items.json` 与 `pending.csv` 的首 50 条普通物品核对 Graphic。参考 PNG、ImageGen 拼板、裁切母稿、对照和提示词存放在 `art/item/skara-hd-first50-v1/`。已选母稿颜色经一次预乘 Lanczos 放进原版非透明包围盒的四倍范围，并保留原逻辑画布和绘制偏移。原图提供形状、朝向和比例参考。窗格透明区域从母稿上画出的内沿提取。

```sh
python3 tools/item-catalog/skara-hd-first50/projection_batch.py
python3 tools/item-catalog/skara-hd-first50/projection_batch.py --publish
python3 tools/item-catalog/build.py validate
```

发布把每件五张同尺寸 PNG 与 `meta.json` 存入本地 `WorldMaterials/SkaraHD/XXXX/`，并给队列表回填 `hdPath`、`hdWidth`、`hdHeight`、`hdScale`、`hdStatus`、`hdMetaPath` 和 `hdSha256`。路径相对于仓库根目录，尺寸单位为像素。重建目录时按物品键保留这些列的数据。两张调试标记列在目录内，元数据标为仅调试用。候选在人工批准前维持 `verifying`，运行时索引仍由现有审批流程管理。
