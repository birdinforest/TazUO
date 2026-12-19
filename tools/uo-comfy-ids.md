# Britain 其他静态的 ID 批处理

在 TazUO 主目录执行。入口使用本机 Python 3.13.1，可用 UO_PYTHON 覆盖。需要 Pillow、numpy、OpenCV、requests、项目 T5、原 MUL 与 Windows 上运行中的 ComfyUI。首次运行从共享盘 UO_ID_Workflow/engine 读取三个版本固定的 UO 脚本并校验 SHA-256，之后复用 T5 缓存。

```sh
tools/uo-comfy-ids list
tools/uo-comfy-ids art/item/britain-other-statics-hd/comfy-ids/unfinished.txt --limit 10
tools/uo-comfy-ids my-ids.txt
```

只输入 ID 文件或再加 --limit 时，默认走 uo_production.py，自动执行 Windows 本地阶段、Astra 整批验收、一次定向返工与集中复验。详见 [日常入口与目录](../docs/uo-production.md)。显式 --vision windows 仅运行原有本地模式。Mac 负责 ID 清单、调度、技术检查和汇总。Windows 通过 UOMulExtract 从本地 MUL 读取图像和属性，随后由 ComfyUI 和本地 Ollama 完成出图前观察、绘图与语义判断。Windows 不可用时不会自动切换到 Mac。保留原有 --semantic、--semantic-only、--offline 模式用于旧批次。只复核 Windows 成品请同时指定 --vision windows --semantic-only。

输入每行一个四位十六进制 Graphic，可带 0x，支持逗号、空格、# 行注释。按顺序去重。list 以 Sosaria base.city 的其他静态减去已登记项，输出 unfinished.txt、inventory.json 和包含原图摘要、挂点、摆位、tiledata 的 catalog.json。不会因通过脚本检查就移除 ID。每次运行只处理所选 ID，已登记或范围外的 ID 在提交前拒绝。整组的所有 ID 需同时列出，缺件会隔离。

Mac 默认生产入口超过十件时走 uo_queue.py。--plan-only 预览，--status 只读进度，--retry-failed 和 --release 类别用于修复后的恢复。清单提取按每次不超过 512 个 Graphic 分段。队列按单件或完整拼接组使用独立的本地生成目录，每完成一件或一组原子替换 queue.json。执行阶段按 generate、initial、repair、recheck、done 推进。每批按组装顺序汇集对比卡片，复用五通道校验、语义回执、Astra 缓存和固定返工配方。作业目录与批次总览见[队列操作说明](../docs/uo-production.md#大批量任务队列)。新队列与原独立批次不共享付费回执，首次执行前应核对清单。普通队列进程通过共享锁串行运行。

在 art/item/britain-other-statics-hd/comfy-ids 下按 ID 序列保存批次。jobs 存放每次 API 工作流、回执、母图和复拼结果，4x 存放透明 PNG 和 normal、roughness、faces、ao，report.json 记录警告、错误与校验值，review.html 为同尺度对照。相同 ID 序列重用该批次的母图，换序或增减 ID 会生成另一个批次。加 --offline 只用该批次已有母图重新分切和检查。脚本不会登记或安装。

## 4× 材质复测 v2

Windows ComfyUI 的 custom_nodes 需要安装 tools/uo_comfy_material.py 并加载 UOSpriteMaterial。工作流把原始 alpha、RealESRGAN 4× 和 Z-Image Turbo 输出一起送入该节点。调整降噪和边缘约束，保留原始暗边，降低白底影响。原始扩散输出保存在 jobs/*/master.png，最终图的轮廓受原图透明度约束。对比页同时给出扩散输出原轮廓内非白占比，浅色区域可能被该指标低估。

ComfyUI 节点根据不同尺度的明暗变化、边缘距离和材质先验估算 normal、roughness、ao，faces 为单一表面索引 85。没有调用外部付费模型。保存独立回执和 API 图，Mac 仅做分切、格式转换与核验。五通道结果写到原批次名加 -pbr-v2 的新目录，旧版用于比较。

FAMILIES 中 11 组按实际地图摆位拼接，分切时在各成员原画布内按投影轮廓距离分配。脚手架先核对互斥分切结果，再为前件完全遮住的背件恢复原有覆盖。遮挡区沿用整组可见表面，单独使用时不保证背面纹理。最终用落盘素材按绘制顺序做 alpha 合成，并比对五通道。未定义的 ID 按单件处理。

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

Windows 使用本地 Ollama 和 ComfyUI。将 tools/uo_semantic_node.py 安装为 ComfyUI/custom_nodes/uo_local_review/__init__.py，同目录安装 tools/uo_semantic.py、tools/uo_extract.py 和 tools/item-catalog/catalog_data.py。将 tools/uo_comfy_material.py 安装到 custom_nodes。UOLocalDescribe 接收原图和透明掩码、物品名及基础描述，输出提示词。UOLocalSemantic 接收两张图和各自的透明掩码，输出判定及修改建议。只能传一件或一幅完整拼图，掩码使用 LoadImage 的透明度约定。客户端脚本分阶段提交，避免在生成时占用同一推理队列，且在送进绘图节点前过滤预测。Ollama 只需监听回环地址，Mac 通过已有的 ComfyUI 连接提交图片和节点，无须对外开放 Ollama。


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
