# uo static item work flow

## 返工验收与失败分流（klein4-rework-v2）

本节适用于通过默认 ID 列表入口新建的生产队列。旧回执和实验记录仍按原版本保存。相同清单不自动触发制作，PC15 审核同步只登记或撤销。新批次的脚本版本、人工拒绝版本及笔记共同决定队列编号。

1. 仅处理清单内、未登记、未占用的物品。PC15 返回最新拒绝版本，空笔记可沿用同一原图连续拒绝中的最近一条非空意见。曾通过或更换原图后不跨版本继承。缺少拼接成员时隔离整组。
2. 描边问题开放内外边缘。色彩与材质优先局部修改。身份、结构、投影、拼接、原因不明或空笔记从原图重新生成。种子随版本及尝试轮次变化。最后一次复验前从原图重画。保留既定投影、四张风格参照与颜色检查。
3. 每件最多三轮视觉审核（首稿及两轮修复）。每轮内部仍可能有本地技术重试。被拒稿按 PC15 版本锁定，用原图、被拒稿、新稿同尺度复验。普通新件在首次明确失败后也进入此流程。逐条查看 corrections.html、correction-goals.json、receipts 及 combined-flags.json。
4. 透明度预乘后的像素无有效变化、重复失败稿、缺少逐项解决证据、复验不确定、色彩超限、明确技术或语义失败均不能送正常审核。只接受通过复验的当前版本。人工决定仍是登记前提。
5. 达到上限的单元标记 repair-failed，拼接组整组分流到 PC15「返工失败」独立项目。保留自动失败原因和已发布版本。编辑者可追加笔记、暂缓、通过或拒绝。暂缓不触发登记或返工，人工通过后校验版本和五通道并登记，改判拒绝只撤销匹配版本。拒绝笔记随下次明确投产读取，故障和缺件单独记入队列异常。--retry-failed 只处理执行异常，不会清空质量失败记录。修正原因后以新版本明确发起下一次生产。



在 TazUO 主目录执行。入口使用本机 Python 3.13.1，可用 UO_PYTHON 覆盖。需要 Pillow、numpy、OpenCV、requests、项目 T5、原 MUL 与 Windows 上运行中的 ComfyUI。首次运行从共享盘 UO_ID_Workflow/engine 读取三个版本固定的 UO 脚本并校验 SHA-256，之后复用 T5 缓存。

```sh
tools/uo-comfy-ids list
tools/uo-comfy-ids art/item/britain-other-statics-hd/comfy-ids/unfinished.txt --limit 10
tools/uo-comfy-ids my-ids.txt
```

只输入 ID 文件或再加 --limit 时，默认走 uo_production.py，自动执行 Windows 本地阶段、Astra 整批验收、最多两轮定向返工与集中复验。详见 [日常入口与目录](../docs/uo-production.md)。显式 --vision windows 仅运行原有本地模式。Mac 负责 ID 清单、调度、技术检查和汇总。Windows 通过 UOMulExtract 从本地 MUL 读取图像和属性，随后由 ComfyUI 和本地 Ollama 完成出图前观察、绘图与语义判断。Windows 不可用时不会自动切换到 Mac。保留原有 --semantic、--semantic-only、--offline 模式用于旧批次。只复核 Windows 成品请同时指定 --vision windows --semantic-only。

输入每行一个四位十六进制 Graphic，可带 0x，支持逗号、空格、# 行注释。按顺序去重。list 以 Sosaria base.city 的其他静态减去已登记项，输出 unfinished.txt、inventory.json 和包含原图摘要、挂点、摆位、tiledata 的 catalog.json。不会因通过脚本检查就移除 ID。每次运行只处理所选 ID，已登记或范围外的 ID 在提交前拒绝。整组的所有 ID 需同时列出，缺件会隔离。

Mac 默认生产入口对任何长度的 ID 清单都走 uo_queue.py。--plan-only 预览，--status 只读进度，--retry-failed 和 --release 类别用于修复后的恢复。清单提取按每次不超过 512 个 Graphic 分段。队列按单件或完整拼接组使用独立的本地生成目录，每完成一件或一组原子替换 queue.json。执行阶段按 generate、initial、repair、recheck、done 推进。每批按组装顺序汇集对比卡片，复用五通道校验、语义回执、Astra 缓存和固定返工配方。作业目录与批次总览见[队列操作说明](../docs/uo-production.md#大批量任务队列)。新队列与原独立批次不共享付费回执，首次执行前应核对清单。普通队列进程通过共享锁串行运行。

在 art/item/britain-other-statics-hd/comfy-ids 下按 ID 序列保存批次。jobs 存放每次 API 工作流、回执、母图和复拼结果，4x 存放透明 PNG 和 normal、roughness、faces、ao，report.json 记录警告、错误与校验值，review.html 为同尺度对照。相同 ID 序列重用该批次的母图，换序或增减 ID 会生成另一个批次。加 --offline 只用该批次已有母图重新分切和检查。脚本不会登记或安装。

## 写实材质基线与返工

### 多图参考和局部重绘 klein4-local-v1

默认 ID 清单从 PC15 读取最新拒绝笔记，按版本隔离目录。Windows 独立入口、旧目录重放和显式单阶段参数不会自动切换。新物品先用原配方制作投影底稿，随后 ComfyUI 将底稿和四张参考图分别编码为五个 ReferenceLatent，交给 FLUX.2 Klein 4B 的四步采样。成品仍走 CleanV4 材质节点、五通道检查与人工登记。

PC26 在 ComfyUI/models 下安装 [Comfy-Org 的 4B 蒸馏版及 VAE](https://huggingface.co/Comfy-Org/Flux-2-Klein-4B/tree/5b3abca5c0dc1ecd4eaf3340868d09063fc1c965/split_files)，复用 text_encoders/qwen_3_4b_fp8_mixed.safetensors，以 flux2 类型加载。安装后运行 tools/uo-comfy-ids --doctor。

| 文件 | SHA-256 |
|---|---|
| diffusion_models/flux-2-klein-4b.safetensors | ec3d4e733a771f61c052fb4856c48b336c55eaf2c65487c2a1faeb9bbda7a343 |
| vae/flux2-vae.safetensors | 868fe7b343cc8f3a19dbcfcafbc3d5f888802be3f89bd81b65b3621a066ce8f3 |

返工从拒绝版本或刚被 Astra 审核的母图开始。Astra 输出 region，以可见物体包围盒为基准，按左、上、右、下给出 0 到 100 的百分比。拼接组件先换算回整组坐标。木条箱框架笔记有专门的侧板遮罩。无可定位区域时编辑物体内部，保留外缘。用同一遮罩控制采样、母图合成和五通道导出。检查 attempt-* 的 region.png、region-check.json 及 workflow.json，遮罩外任一通道变化或底色完全未变化时停止送审。PC15 的报告索引包含遮罩及核查记录。风格参考用于引导，仍须查看结构、色彩和材质。

### 投影底稿和旧批次参数

普通单件的首轮采用 `reference-v1`。参照 PC15 的 `UO_Batch_Output/_hd_masters` 四张原始 PNG 内嵌工作流，沿用节点 13 的写实材质描述并明确屏幕投影，固定 1 MP、9 步、种子 108、降噪 0.68、ControlNet 0.52、Canny 0.12 / 0.30。原图按现有规则裁切并回贴，五通道仍走 UOSpriteMaterial。纸张、织物、锁子甲、脚手架沿用专用参数。已配置的物件表面描述见 uo_detail_check.py 的 SURFACES，视觉模型只能补充过滤后的短语。核查实际提交内容请看 jobs 下各 attempt 的 workflow.json，不要用 before.json 的原始回答代替。

所有配方（含纸张、织物、锁子甲、脚手架及返工）共用 `uo_detail_check.REFERENCE_STYLE`。地面轴向量为 (22,22) 和 (-22,22)，指屏幕对角线 45°，不指定相机俯角。竖直结构保持竖直，自由放置物体保留原朝向、透视缩短与接触点。先取游戏名称、材质类别、可见特征，再加经过筛选的视觉模型短语。未知材质保留原色与可见界面，避免凭空补画。不要按 Graphic 复制整条提示词。

Astra 的首审和复验每张合图仍用一次请求，另附脚本目录 `tools/sample/static/` 下剑、矛、锤、拉杆四张成品作为风格参照。首次请求前核对四张 SHA-256。四张成品从 PC15 的 UO_Batch_Output 原样复制，与同目录 workflow.json 一起保管，首审及复验均不依赖该共享目录。其他工作流使用各自的 tools/sample/<类型>/ 和独立清单。文件缺失或变更时从已核实版本恢复，不能静默跳过风格检查。回执含每件 checks、style、reason 和 repair。缺件或重复判定会报错，风格不符单独触发返工，不确定保留人工判断。每次返工按英文 repair 描述具体部位，过滤视角、风格和参数等指令后再加统一后缀。被过滤或缺失的建议在 settings.repairFallbackIds 标记并回退到类别提示。复验读取 repair-targets.json，检查原问题及新偏差。原始候选和旧回执不覆盖。

旧版 style-lock-v2 队列只用文字约束生成风格。普通物品在本地重试和结构返工时都限制降噪为 0.68–0.74，ControlNet 为 0.35–0.52。首轮外部返工使用 0.71 和 0.46，仍有明确缺陷时再用 0.74 和 0.36。外轮廓保留原 Canny，物体向内收一像素后用 0.23 / 0.48 过滤弱内部线。四张样图供 Astra 审核，当前 Turbo 模型未直接接收图片风格条件。首审和复验均附人工修改要求。

在每件或拼接组的 trials 中优先选择技术错误、明确缺陷、风格偏差和疑点依次较少的版本，最后才按最低纹理占比择优。仍有明确问题的版本标记质量隔离，PC15 保留各轮对照及选用标记。所有版本均须人工决定。

对 SURFACES 所列物件，母图有效纹理块占比低于 0.40 会触发本地纹理预警。该值仅供筛查，受形状和边缘影响。选优后仍低于 0.18 且没有更明确的视觉意见时，按细节问题进入集中返工。仅有不确定意见时留给人工。surface-flags.json 单列本地意见，production-flags.json 保留 Astra 原判。只修材质或细节时采用降噪 0.71 和 ControlNet 0.46。不要把低纹理直接判为不合格或自动登记。

旧批次保留原有回执。变更配方后使用独立批次，避免在旧的未完成作业里混用输入指纹。Mac 的 ID 列表入口在本地组装请求。PC26 单机入口另需同步下文所列脚本。

## 城市全部静态

`UO_CITY_ALL=1 tools/uo-comfy-ids list` 在 comfy-ids/city-all 单独保存待筛选清单和提取回执。不要把该清单直接投产，未登记 ID 仍可能有旧候选或尚未定义拼接组。默认和全分类均跳过登记表、运行时及待验收项。全分类生产按[城市说明](../docs/uo-production.md)指定筛选后的 ID 文件，每次提取比对城市摆位与名称。新增双门组合 06A5/06A7、06AD/06AF、06D5/06D7、086E/0870、烟囱 08D8/08D9 和台阶 071F/074F/0782、0722/072B/072C、078A/078E/078F。uo_stage_mul.py 始终同步全部非排除静态物的服务器摆位，原有其他静态入口仍按 ID 筛选。

## 4× 材质复测 v2

Windows ComfyUI 的 custom_nodes 需要安装 tools/uo_comfy_material.py 并加载 UOSpriteMaterialCleanV4（同时提供 UOSpriteMaterial 兼容入口）。工作流把原始 alpha、RealESRGAN 4× 和 Z-Image Turbo 输出一起送入该节点。调整降噪和边缘约束，保留原始暗边，降低白底影响。原始扩散输出保存在 jobs/*/master.png，最终图的轮廓受原图透明度约束。对比页同时给出扩散输出原轮廓内非白占比，浅色区域可能被该指标低估。

### clean-v4 外缘与清晰度

模型输入保留训练所用的白底。材质节点按原图前景和母图局部暗边抑制白底混色，按连续覆盖率平滑过渡。内部仅加强亮度细节，限制在邻域极值以内。整组在分切前统一处理。新节点输出回读时对可见且局部覆盖率低于 59.5% 的外缘核对每通道，超过原图前景 1.1 色阶会报错。这个数值用于发现混色回归，不能代替深浅底目测。细节对比度上升本身不代表纹理正确。

单件队列的同母图复测用 `python3 -B tools/uo_replay_material.py <已完成的队列目录>`。用选中母图和原参数指纹重算五通道，不调用扩散或 Astra，输出在相邻的 -clean-v4 目录。旧件的自动意见仅供参考。使用 `sprites/review.html` 在灰、白、黑底复核明暗、缺口、斜边和小部件，确认后由 uo_pc15.publish 单独送审。保留历史候选，勿对同一编号重复通过。含拼接组的队列继续使用正式整组流程。


ComfyUI 节点根据不同尺度的明暗变化、边缘距离和材质先验估算 normal、roughness、ao，faces 为单一表面索引 85。没有调用外部付费模型。保存独立回执和 API 图，Mac 仅做分切、格式转换与核验。五通道结果写到原批次名加 -pbr-v2 的新目录，旧版用于比较。

全分类另将跨类的柜体与抽屉 1E7A、1E79 整组处理。FAMILIES 中原有的 19 组按实际地图摆位拼接，分切时在各成员原画布内按投影轮廓距离分配。脚手架先核对互斥分切结果，再为前件完全遮住的背件恢复原有覆盖。遮挡区沿用整组可见表面，单独使用时不保证背面纹理。最终用落盘素材按绘制顺序做 alpha 合成，并比对五通道。未定义的 ID 按单件处理。

IoU 低于 0.80、主斜边不可测或角差大于 5° 是本次预警值。主斜边可能随轮廓变化选到另一条边，不等同于物体投影角。PNG 复拼零差异不能证明物理共边偏差小于 0.03 原图像素。未测共边保持未验证。退出码 0 表示任务执行完毕，质量警告另看报告。

## 内部细节复测 v3

同一入口现输出到 -detail-v3，保留 -pbr-v2 作为对照。面积小于 20% 的单件以不透明包围盒加每侧至少 8 像素留白生成，允许裁框起点为负数，五通道按原点乘四整数回贴。保留源图黑色边缘和原透明度。只有脚手架使用建筑投影词。锁子甲关闭内部 Canny，使用连续环网描述。彩色纸牌采用低降噪，拼接件保持整组工作流。

每次生成检查母图和最终分辨率的内部区域。检查局部纹理、原画明暗相关、非白占比，另测纸牌彩色像素保留率和锁子甲多方向细纹。自动返工时改变描述、随机种子和对应条件。纸牌仍丢色时第三次直接用原图合成的图像放大作为扩散输入，保留超分支路辅助材质生成。失败不无限重跑，优先选择预警少的版本并保留每次记录。阈值仅为本批启发式筛查，多方向高频也可能来自噪点。无法证明图案语义、实际铁环数量或背面纹理正确。

脚手架的两片均覆盖同一构件，重叠边缘按 source-over 分配 alpha。读取最终文件，使用地图位置和挂点投到原画布，在 7 段可辨识的立柱、栏杆和平台上逐行插值 50% 透明度交点并换算成法向偏差。任一点缺失或偏差达到 0.03 原图像素都不通过。此检查只覆盖该组，不能证明其它拼接件通过。原图、上版和新版采样在 jobs/scaffold-12B1-12B2/*-seam.json。五通道回读另查 finalLayers。

锁子甲用 4× 内部区域结构张量区分单向亮条和多方向细纹。旧版头罩为 5.83%，参考样本为 21.89%。本轮以 18% 作为候选筛查值，来源仅为这对样本，不能推广为通用验收标准。第二轮锁子甲、织物或纸牌仍出现对应预警时最多再试一次。材质细纹和墨色指标仅用于同类型择优，结果保留人工复核。轮廓整体主轴用于辅助判断斜边识别是否稳定，不替代原有斜边预警。

## 本地语义初筛

Mac 上的 Ollama 需有 qwen3-vl:4b，调用地址固定为本机回环接口。首次部署可执行 `ollama pull qwen3-vl:4b`。运行时检查模型的视觉能力及远端标记，接口不可用不会改用外部服务。

```sh
# 复核现有 v3，不启动 ComfyUI
tools/uo-comfy-ids art/item/britain-other-statics-hd/comfy-ids/unfinished.txt --limit 10 --semantic-only
# 为新 ID 序列生成后附加语义初筛
tools/uo-comfy-ids my-ids.txt --semantic
```

语义复核要求 ID 及顺序与生成时一致。脚本先检查 4× 文件尺寸和 SHA-256，再单独给模型看成品，随后用另一个无上下文请求传入同尺度原图和成品以及物品名，核对物品身份、结构和材质。模型只看彩色图，法线和其它材质通道仍由原检查脚本负责。拼接件另看整组。模型不接收先前提示词、原检查预警、IoU 或拟定结论。模型给出的返工文字仅用于复核，不自动执行。

输出在同级 -semantic-qwen3vl4b-v3 或 -semantic-windows-v3 目录。review.html 引用本地批次 PNG，report.json 里 semanticCounts 为单件语义判断，counts 另计技术预警和整组意见。responses 保存模型摘要、请求参数、按实际送入模型的图像计算的摘要和回答。相同输入复用结果。两项对照不计入批次数量，不用于推算准确率。模型意见不触发登记，也不代替共边实测。

## 原图观察、提示词和出图后复核

```sh
# Mac 上的模型观察原图，PC26 上的 ComfyUI 生成，Mac 独立复核
tools/uo-comfy-ids my-ids.txt --vision mac
# Windows 节点完成前后两轮模型调用
tools/uo-comfy-ids my-ids.txt --vision windows
# 仅请 Windows 复核同一批已经在 Mac 观察下生成的 v4 成品
tools/uo-comfy-ids my-ids.txt --vision mac --semantic-only --judge windows
```

--vision 将成品放在 -vision-v4-meta-mac 或 -vision-v4-meta-windows-alpha，取决于观察原图的机器。--semantic-only 只读对应的已生成批次。--judge 可以单独指定复核方。原图观察记录在 jobs/物品或组名/before.json，实际进入 CLIPTextEncode 的文本在同目录 workflow.json 的节点 13。对组合物件先按地图摆位拼成原图再分析，防止只看到一片就判断物品缺件。按物品类型排除与既有材质冲突的描述、数量、像素画风和不确定的字段。没有可靠短语时使用原有配方。图像描述是模型推测，仍需人工审查。

Windows 使用本地 Ollama 和 ComfyUI。将 tools/uo_semantic_node.py 安装为 ComfyUI/custom_nodes/uo_local_review/__init__.py，同目录安装 tools/uo_semantic.py、tools/uo_detail_check.py、tools/uo_extract.py 和 tools/item-catalog/catalog_data.py。将 tools/uo_comfy_material.py 安装到 custom_nodes。UOLocalDescribe 接收原图和透明掩码、物品名及基础描述，输出提示词。UOLocalSemantic 接收两张图和各自的透明掩码，输出判定及修改建议。颜色与外轮廓独立判断，斜边方向波动超限时会增加局部剪影放大检查，原始答复单独保留。亮度偏暗及锯齿筛查属于返工或复核提示，不能代替整体视觉验收。只能传一件或一幅完整拼图，掩码使用 LoadImage 的透明度约定。客户端脚本分阶段提交，避免在生成时占用同一推理队列，且在送进绘图节点前过滤预测。Ollama 只需监听回环地址，Mac 通过已有的 ComfyUI 连接提交图片和节点，无须对外开放 Ollama。


### 出图前如何使用游戏记录

脚本从 artidx.mul 和 art.mul 取图，从 tiledata.mul 按 Graphic 读取名称、标志、重量、层、高度等记录。城市清单提供地图摆位和 Hue。原图仍保留基础颜色。两份名称只消除空白差异，有实质冲突则暂停该件。TileData 无材质字段。模型看到游戏名称、ID、高度、适用的可穿戴或组合提示和按名称推断的材质。地图染色值不当作物理材质。

before.json 的 gameFacts 保留身份和摆位色号，materialPrior 记录推断，observations 是原始模型回答。自动流程只从部件与纹样中筛选补充词，丢弃模型猜测的视角、数量和冲突材质。没有可用描述时再独立询问颜色，只有原图像素印证的灰色可作为补充。acceptedTerms 与实际生成的 workflow.json 一起核查。请用批次脚本组装最终提示词，单独的 UOLocalDescribe 输出仍是未过滤草稿。

旧版 v4 目录保留。--semantic-only 优先读取对应的 v4-meta 批次，缺失时读取旧版 v4。同一模型的不同请求并非两个独立模型，不能据此自动批准素材。


### 语义复核中的证据和建议

盲辨请求只给成品。对照请求另发同尺度原图和成品，携带 Graphic、名称、高度、单片或整组信息及按类别推断的材质。材质提示可能影响判断。脚本核对盲辨描述中的冲突词，即使单片允许类别不确定，也会把冲突标为待复核。同一原图与成品的旧版返工证据保存在 previousConcern。

adviceKind 区分 repair（明确返工）、conditional（条件建议）、none（没有触发请求）和 missing（无有效回答）。comparison.repair 未产生时为 NONE。reviewAdvice 是脚本按类别、材质冲突和技术预警给出的条件式建议，不能直接当作重绘指令。核对 Windows 批次可查看 jobs 下的 before.json、responses 下的工作流及回执，以及 report.json 里的 reviewContext 和 materialAlert。

PC26 使用计划任务 UO-Ollama-Local 在系统启动时运行 D:\Ollama\run_ollama_local.bat，仅监听 127.0.0.1:11434。任务启动服务，模型在首次图像请求时加载。此任务不启动 ComfyUI。


## Windows 提取与透明版复核

```sh
tools/uo-comfy-ids art/item/britain-other-statics-hd/comfy-ids/unfinished.txt --extract-only --limit 10
```

仅提取走 PC26 的 UOMulExtract，不调用扩散或视觉模型。节点只接收十六进制 ID。windows-extraction.json 记录机器、快照摘要、ComfyUI 任务号。PC26 端可在 ComfyUI 的 UOMulExtract 节点直接填写逗号分隔的 ID。PNG 和 Meta 随任务结果返回。list 也走此节点，空白图保留诊断。默认生产仍由 Mac 读取城市清单检查范围和登记状态，并核对名称及摆位。旧的 --vision mac 为旧版对照入口。

源数据版本变化后，在 Mac 运行 python3 -B tools/uo_stage_mul.py，同步原始 art、artidx、tiledata、staidx1、statics1 以及城市范围、枚举和服务器补充摆位。Windows 登录用户执行以下命令。更新期间暂停新提取，节点在使用前校验每个摘要。服务器专属摆位来自清单快照，不读取在线存档。

```bat
robocopy L:\UO_ID_Workflow\mul-v1 D:\ComfyUI_windows_portable\UO_MUL *.mul scope.json manifest.json /R:1 /W:1
```

透明版在原有输入和绘图参数摘要完全匹配时复用历史 RGB 母图，记录 paint-source.json。ComfyUI 根据原图覆盖率和内部颜色限制半透明边的白色溢出，再计算其余通道。4x 下无后缀的 PNG 为透明彩色图。master.png 是白底中间图。验收页可切换底色。判断与建议分次请求，responses 中 rawResponse 记录模型的 JSON 字符串。建议含低清线索时保留原始回答并从自动返工参考中排除。不自动重绘或登记。

## PC26 独立执行与 Astra 对照实验

PC26 的批处理程序放在 `D:\ComfyUI_windows_portable\UO_Batch`，依赖同级目录下已有的 python_embeded、ComfyUI、UO_MUL 和三个已校验的引擎脚本。把 ID 文件拖到 `uo-run-windows.cmd`，或在该目录执行以下命令。默认在 runs 下按 ID 顺序的摘要隔离结果。Ollama、ComfyUI 与本地节点需处于运行状态。使用原有 L 盘输出配置时，运行账户需要能访问该卷。

```powershell
.\uo-run-windows.cmd .\my-ids.txt
```

安装或同步时复制 tools 下的 uo_workstation.py、uo_comfy_ids.py、uo_comfy_vision.py、uo_semantic.py、uo_detail_check.py、uo_extract.py、uo_sheets.py 和 uo-run-windows.cmd。用 list 命令产生的 unfinished.txt 更新允许名单。名单是离线快照，登记或源版本变化后要刷新。PC26 执行时不需要 Mac 在线。Windows 通过本机 8188 上的 UOMulExtract 和 UOLocalDescribe 读取原图和属性，出图、组装复测和 UOLocalSemantic 复核均在 Windows 运行。status.json 为 ready 时才可收集。若中断，对相同目录重新提交相同 ID，脚本按输入指纹复用回执。已失败的 ComfyUI 任务需先查明报错，不能把失败图片纳入报告。

每件或整组最多三次绘图。纹理、图案、覆盖、明暗及环网分别触发受限配方。明确语义不符时，按身份、结构和材质再分流，首次结论写入 first-verdict.json，计划写入 retry-plan.json。单片疑点需要整组检查。硬性复拼错误、缺数据、次数用尽或仅不确定均不自动通过。脚本不执行模型返回的自由文本。未获人工确认不登记。

### 单独调试旧版分类网格审图

此入口仅写意见。正式使用 tools/uo-comfy-ids --collect 加共享批次路径，或者直接传 ID 文件。

```sh
python3 -B tools/uo_collect.py /Volumes/forrrest-pc-15/UO_ID_Workflow/runs/pilot30
python3 -B tools/uo_astra_review.py "$RUN/sheets"
```

RUN 取第一条命令返回的 T5 逻辑路径。收集时逐文件校验，源端保留。第二条命令单独使用已登录的 Codex 和 GPT-6.3-Astra，每张网格一个独立只读请求，仅附一张图，输出异常 ID、类别和简短证据。只发送验收对照图，不发送游戏数据文件、日志或答案。astra-flags.json 供人审，未报警不自动批准。拼接任务另有整组图片，可放大核对。每次调用保存图片和请求摘要、输入、缓存和输出用量。缓存按图片与参数严格复用。

### 前十件实验

```sh
python3 -B tools/uo_benchmark.py "$RUN" --workers 2
python3 -B tools/uo_benchmark_page.py "$RUN"
```

仅用于本次前十件。运行前逐像素确认网格与单件卡片相同。原批次和故意换错成品的独立对照集分别跑逐件和网格，错配只写入 benchmark/controls。五个同类和五个跨类错配作为已知阳性。没有明确预警或只报 uncertain 算漏报，任一明确缺陷预警算拦截。另记录完全无预警率，以及未报告身份、结构或投影的 ID，便于识别拦截了但说错原因的情况。自然成品没有独立金标准，不据此估算自然漏检率；十个阳性无法估计误报率。

总 Token 等于输入加输出，缓存命中属于输入，推理属于输出。命令行回执含固定上下文开销，结果不能直接外推给不同接口。并发、缓存和模型输出波动都会影响复测。用 --prices 指定每百万未缓存输入、已缓存输入、输出的实际费率，生成同单位估算成本。无费率时留空，不把订阅用量换算为现金。

## PC15 项目审核与本地登记

默认 Mac 生产命令 `tools/uo-comfy-ids my-ids.txt` 在集中复验后调用 `uo_pc15.publish`，小批次与队列都打印 PC15 项目链接。仅预排、诊断、离线检查和 Windows 独立生成不会送审。临时本地测试用 `--no-publish`。需要 Mac 的 `pc15-ts` SSH 别名和 PC15 的 homelab-docker / arm-svc。上传后在服务器逐文件核验 SHA-256。项目编号由批次名和候选版本生成，同批同版本重复运行复用项目。

项目只为可人工审核的候选显示按钮。已经返工的物件采用复验版。卡片包括原图、4× 五通道、警告、初稿及返工的技术报告和语义报告。全部 HTML 报告页还列出合图、Astra 回执、队列与意见文件。仅生成了报告而没有候选的项目不自动登记。历史报告的缺失附件保留文字标记，不推断检查结论。

从「项目与审核」列表或项目详情顶部打开「全部 HTML 报告及批次对照」。审核卡显示入选稿的首轮或返工阶段、阶段内生成次数、配方名（如有）和版本摘要前 8 位。生成时间取自该稿 ComfyUI 回执的 execution_success，按墨尔本时区显示。缺少执行记录的旧稿单独标明文件时间。拼接件共享整组生成时间，按单件版本审核。

项目和「全部 HTML 报告及批次对照」共用 PC15 的人工决定及登记回执。打开的页面每 15 秒更新，历史报告保持原状。

PC15 的通过和拒绝都需要二次确认。首次拒绝保留档案，不安装。项目中所有静态卡都已通过或拒绝后标记为「已处理」。可从已通过或已拒绝筛选中改判，历史笔记和决定保留。通过改为拒绝时制作 Mac 核对本地五通道，撤销对应版本的登记，保留文件。只有报告显示撤销成功并重启游戏后才会恢复原图。改回通过时重新校验、登记。若有版本冲突，请核对冲突版本，切勿直接删除素材。

Mac 用户级 LaunchAgent 每 60 秒读取一次决定，对照本机 T5 候选摘要，调用 hd_static_queue 的同一登记和备份逻辑。写入 authored_statics、world-statics.json、五通道及现存 Debug / Release 资源包。已有其他版本或本机同编号待审核会阻止覆盖。Mac 登录、T5 挂载、Tailscale 在线时生效。客户端重新启动后用世界高清素材模式查看。不会推送到 Launcher 或正式服。

在制作 Mac 根目录执行以下命令。Python 选用已安装 Pillow、OpenCV 和 NumPy 的工作流环境。

```sh
# 安装或修复本机登录任务
~/.pyenv/versions/3.13.1/bin/python3 -B tools/uo_pc15.py --install
# 随时主动读取审核决定
~/.pyenv/versions/3.13.1/bin/python3 -B tools/uo_pc15.py --sync
# 只补送已经完成的批次，路径指向含 queue.json 或 production/result.json 的目录
~/.pyenv/versions/3.13.1/bin/python3 -B tools/uo_pc15.py "$RUN"
```

只有特意汇集以往 ComfyUI 批次与城市生产记录时才在补送命令加 `--history`。本地收据与最近连接时间在 `comfy-ids/.pc15/`，故障日志在 `~/Library/Logs/local.tazuo.pc15-review.log`。若需暂停本机登记，执行 `launchctl bootout gui/$(id -u)/local.tazuo.pc15-review`，已保存的决定不会丢失。


### 审核人笔记与下一轮修改

PC15 单件卡支持 500 字以内笔记。保存笔记只记录文字，点击通过或拒绝也会保存当前内容。拒绝后可以补写，不能借修改笔记更改决定。笔记会显示在家庭审核页及报告中，建议直接写清部位、改法和保留项，避免写私人信息。通过笔记仅留档。

使用 `tools/uo-comfy-ids my-ids.txt` 重新提交需要修复的编号，拼接组包含所有成员。脚本从 PC15 读取同一工作流每个编号最近一次正式决定。只带入拒绝且非空的笔记，校验原图摘要。新笔记和被拒版本参与队列编号计算，避免复用上一版。若清单含其他编号也会一同制作。单纯拒绝不会触发出图，材质回放不执行扩散。

在 `sprites/reviewer.json` 核查采用的笔记、来源项目、原图及候选摘要。在 `jobs/<编号或组>/attempt-*/workflow.json` 的节点 13 核查实际正向提示词。笔记加入首次绘制、本地重试和 Astra 返工，沿用投影及风格后缀。已启动队列使用冻结笔记，补写后重新提交列表生效。状态查询与断点恢复使用上次启动的队列。

### 样图提醒与三组盲评

正式登记时，如 tools/sample/static/ 缺少该物品种类，制作 Mac 会在 PC15 审核卡和报告的登记结果中提示补充样图。使用 [样图目录约定](sample/static/README.md)。审核通过只触发登记与建议。未经 Derek 单独明确确认该件及版本，任何素材都不能放入 sample 或作为新增生成参考，含试验用途。

tools/uo_blind_trial.py 是固定批次的离线对照入口。默认仅制作候选，使用 --review 启动三次独立的 Astra 审核并生成 comparison.html。复跑时校验回执，沿用 protocol.json 的分组。A 复用 9 件首次完整生成记录，木条箱重新按双模型生成。B 用原图近邻放大，C 用 RealESRGAN 超分。三组使用相同的 Klein 四步采样区间和材质重建。B 在生成前不经超分，材质节点仍与其他组共用超分锚点。实验输出只在原项目的报告页提供对照，不能用于自动登记。

### C 方案调度与材质对照

在仓库根目录用环境中的 Python 3.13 执行 `tools/uo_strength_trial.py`。这会使用 PC26 和四次计量的盲评，沿用首轮 10 件原图和冻结的首次设置。实际采样均为四步，分别取 8、6、5、4 步调度的末四步。标签 50、67、80、100 只表示保留步数占比，不等同于实际噪声振幅。4/6 直接使用上次 C 组文件。按综合通过数、结构类错误少、风格符合数、平均 IoU 顺序选择复验档。

历史材质实验已封存，`--materials` 停用。旧报告只读取实验目录的历史副本。运行 `tools/uo_strength_report.py` 汇总。所有新试验保存在 comfy-ids/blind-eed38abf-*，保留已有审核项目与游戏登记。手机聊天展示用的对照表为 abc-phone.png、strength-phone.png 和 sample-phone.png。用 Cindy 的媒体导入功能发送这些文件，PC15 内网链接供浏览器进入完整报告。

### 木色和锯齿复核 · Palette V5

PC26 的 uo_comfy_material.py 同时提供 UOSpriteMaterialPaletteV5、UORoundGuide 与旧版兼容节点。生产入口对独立木件、纺车及钟壳用原图有效区域内的低频 RGB 偏差修正木色，随后生成五通道。仅独立 barrel 在生成前和导出时使用等面积平滑轮廓。拼接件、轮辐与开口不能套用实心桶的轮廓。保持四张已确认风格参照和原有投影。

检查平均亮度和斜边方向变化。明显变暗或锯齿预警进入返工计划，Qwen 对锯齿预警放大局部剪影，Astra 需给部位和具体修复要求。保留双方原话与本地测量。技术合格不能代替材质和风格审核。tools/uo_finish_trial.py 使用冻结 C 组 4/5 的八件木质物品做对照，未切换默认采样强度。样图须由 Derek 对具体版本单独确认。

### 逐件色彩检查和返工

每次绘制检查母图导出的 4× 彩色图，分切及回贴后再逐 ID 读取磁盘 PNG，与 input 中同 ID 的原图比较。报告 checks[ID].color、技术网页和新建 PC15 审核卡显示各项数值。只读历史实验不覆盖已发出的审核卡。

- 亮度取 0.299R + 0.587G + 0.114B 的透明度加权均值，成品减原图，绝对值大于 12/255 返工。正值偏亮，负值偏暗。
- 预乘 alpha 后缩回原画布，局部平滑再除以覆盖度。按重叠度和两侧较小色度加权，计算对应区域 HSV 色相的平均绝对最短角距，超过 12° 返工。RGB 极差小于 12 的区域不测色相。无有效彩色区显示空值。
- 色度取 RGB 最大值减最小值。对应区域色度绝对差按重叠度加权，超过 20/255 返工，覆盖染色和褪色。没有任何重叠也返工。试行上限见 uo_detail_check.COLOR_LIMITS。

初次绘制的自动重试优先选颜色达标版本。生产队列把独立数值超限与 Astra 意见合并到 combined-flags.json。分切件单件超限触发整组返工。最多两轮队列返工，未解决项隔离复核。数值达标仍保留视觉判定。uo_color_trial.py 是冻结样本回归入口，仅取最新十件的超限项交给原 ComfyUI 生成入口，保留两轮 Astra 复验。2026-12-20 获批的 0993 和 103A 留在分类样图库，通用风格基准仍为原四张。

### PC15 返工版本送审

只新增 HTML 报告不会切换审核卡。对已选定的返工版本，使用 tools/uo_review_revision.py 的 promote(root, selection) 同时更新预览、五通道、复验意见、日期和制作 Mac 的登记来源。脚本直接运行仅处理 eed38abf 这一组明确选定的十件。试验中其他候选不自动送审。原图、成员、报告页数或旧版校验不一致，以及已有笔记或审核决定时，停止原地更新，保留原审核记录。T5 的 .review-versions 保存选用的字节及回执，PC15 保留上一个项目快照。

送审后 verify(pid, record) 通过 HTTPS 读取每件的审核卡、版本、原图、全部贴图及关联报告，对照 Mac 的登记源。旧网页提交的版本号不匹配时拒绝登记。重新发布报告沿用已选版本。

### PC15 审核端版本

资源管理仓库 art-resource-management 的审核改动为 8457cfc。若在干净基线 7dda5db 上恢复，在该仓库执行
`git apply --check --unidiff-zero ../TazUO/tools/pc15/uo-review.patch`，检查通过后去掉 `--check` 应用。
补丁只包含审核代码、测试与说明。已部署同版本的 PC15 无需重复应用。保留线上 data 和项目目录。

## Mac 本地巡检

在制作 Mac 用工作流 Python 执行一次 `python3 -B tools/uo_patrol.py --install`，安装用户级 LaunchAgent `local.tazuo.production-patrol`。登录期间每 300 秒本地执行。之后用默认 ID 入口启动生产时自动记录本单 PID 和进程启动时间。预排、查询、历史结单不会启动生产。每单在生产和送审步骤都结束后停止跟踪。

巡检只使用 Python 标准库、本地进程信息、队列和校验副本，不调用模型、联网、恢复或重投。运行进程消失、断点损坏或超过 15 分钟未更新、备份异常、熔断、失败、完成时写入本地事件记录，同一状态不重复写入。脚本不发送系统通知。Mac 休眠期间不执行。检查 `~/Library/Application Support/TazUO/production-patrol/` 的 queue-*.json、events.jsonl 和 patrol.log。异常先核对 --status、--debug 和原始回执。

只停巡检可执行 `launchctl bootout gui/$(id -u)/local.tazuo.production-patrol` 并移走对应的 LaunchAgents plist。PC15 审核同步、生产队列与 Astra 视觉验收独立运行。不要同时启用旧的定时 AI 巡检。

### Cindy 完成和严重异常通知

在生产 Mac 登录 Cindy，用 schedule_set_pre_run_hook 安装 scripts/schedule-checks/uo-production-events.mjs 的内容，绑定启动生产的主会话。使用返回的 command 配置每 5 分钟运行的 preRunHook，超时 15 秒。设置 `silentWhenIdle=true`、`notify.desktop=false` 和 `notify.feishu=false`。任务仅在绑定会话中汇报，不调用恢复提醒工具。脚本按当前生产机的 ~/projects/TazUO 和 pyenv 3.13.1 定位程序。Git 拉取本身不创建自动化。保留本地 LaunchAgent，关闭旧的定时 AI 巡检。

前置脚本只读本地巡检结果，写入同目录的 delivery.json。没有新事件退出 2，跳过模型。生产结束、进程异常退出、断点异常、巡检超过 15 分钟未更新、暂停、熔断、执行异常或缺件时放行。单件质量返工失败与暂缓留到结束汇总。完成与严重异常会产生对话用量。两次检查各有最多约 5 分钟的正常间隔，休眠或离线会延迟通知。

收到事件后只读执行 python3 -B tools/uo_patrol_events.py，按 queue 核实最新状态与 PC15 回执，准备在绑定会话通知用户，随后给脚本传 --ack 和已处理的事件 ID。持续异常在确认后不重复唤醒，未确认事件若仍存在，1 小时后可重试。恢复会清除异常，新的异常或结单单独通知。不要手动用 --claim 查询状态，它会占用本轮通知。确认表示会话已处理。
