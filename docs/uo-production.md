# UO 其他静态 4× 制作与验收

## 不列颠城市全部静态

默认仅处理其他静态。已核实的城市清单可在每次命令前加 `UO_CITY_ALL=1`，包括续跑和排障。例如

    UO_CITY_ALL=1 tools/uo-comfy-ids --doctor
    UO_CITY_ALL=1 tools/uo-comfy-ids city-selected.txt --plan-only
    UO_CITY_ALL=1 tools/uo-comfy-ids city-selected.txt

全分类仍限 Sosaria/base/city，排除地表、隐藏或空白项、已登记、已在运行时及审核表内的物品。先核对旧批次候选、原图和地图摆位，仅提交独立物品及已定义且成员齐全的拼接组。未定义的组件必须暂缓。两种模式共享队列锁，不同时投递。

## 日常使用

在 Mac 进入 ~/projects/TazUO，连接 T5，确保 PC26 的 ComfyUI、Ollama 已启动。Astra 由 Mac 已登录的 Codex CLI 调用。整条流程需要 Mac 在线，Windows 单机拖放脚本只做本地阶段。

    tools/uo-comfy-ids list
    tools/uo-comfy-ids my-ids.txt

第一行刷新名单，仅在数据或登记变化时需要。第二行是日常入口。每行一个四位十六进制 ID，允许 0x 前缀。可加 --limit 10。拼接物品需包含全组。不传额外选项即会调用 Astra，发送同尺度对照图和文字检查指令。只想本地出图检查时显式加 --vision windows。日常流程不调用 benchmark。

已有 Windows 批次的 status.json 显示 ready 时，直接运行下面一行，无需重新生成首批。

    tools/uo-comfy-ids --collect /Volumes/forrrest-pc-15/UO_ID_Workflow/runs/pilot30

已收集的批次可直接传 Mac 的批次目录，路径末尾不含 production。重复同一条命令会检查输入与回执。不要把变更后的内容覆盖旧批次。若包含旧意见，优先读取批次根的 production-flags.json，再查 benchmark/production-flags.json。也可用 --previous 指定同批历史意见。先核对它的来源，程序只能校验 ID 和字段。

## Agent 执行与排障

从项目根目录使用以下入口。诊断命令只读，不创建任务、不发起模型推理。先看 --doctor 的 inventory.scope，核对它与用户指定的地图版本、地域和分类是否一致。检查 T5 路径、剩余空间、Codex 登录、ComfyUI 队列和节点。节点存在不保证 Ollama 或绘图模型已加载成功。

    tools/uo-comfy-ids --doctor
    tools/uo-comfy-ids my-ids.txt --plan-only
    tools/uo-comfy-ids my-ids.txt
    tools/uo-comfy-ids my-ids.txt --status
    tools/uo-comfy-ids my-ids.txt --debug 0x13BB

长任务保持单一执行进程，采用同一路径、顺序和 --limit。运行日志保存在该工单的 T5 目录。--status 的 active 代表正在处理或中断时的最后一个任务，paused 记录中断原因。先查 exceptions 和 blocked，再只看对应 ID。--debug 支持 ID 文件或现有批次根目录，汇总单件和拼接组的阶段、错误、工作目录、ComfyUI prompt_id、首审与复验意见。小批显式队列沿用 --queue。status.json 报错时展开对应的 sprites/report.json 或语义报告，按需读取 attempt 目录下的 workflow.json、receipt.json 和 analysis.json，不将全批图片或大型 JSON 塞进上下文。若请求已提交但没有本地回执，先按工作站任务历史确认状态。

先排除共享卷、服务和快照问题，再定位单件生成、通道校验、合图或返工阶段。修复后保留原队列，重跑原命令续作，隔离失败和暂停类别按下文处理。不要删除回执绕过检查、擅自解除熔断、自动登记或运行付费对照实验。报告区分清单已生成、任务已投递、工作站开始执行和待人工验收。

## 大批量任务队列

新 ID 队列采用 [klein4-local-v1 多图参考与局部重绘](../tools/uo-comfy-ids.md#多图参考和局部重绘-klein4-local-v1)。对已拒绝物品保留原制作目录和 .pc15 回执，用来定位被拒绝的确切母图。

Mac 正式入口提交 ID 清单时统一走队列，包括 10 件以内的小批次。Windows 独立拖放入口、--collect 和 --vision windows 等单阶段入口不运行这个调度器。运行期间 Mac 需要保持在线。先预排不会启动模型或写生产目录。

    tools/uo-comfy-ids my-ids.txt --plan-only
    tools/uo-comfy-ids my-ids.txt
    tools/uo-comfy-ids my-ids.txt --status

首批按输入顺序选约 10 件，之后按材质及是否拼接集中排批，每批约 20 件，依次执行。认不出材质时按名称分组。已定义拼接组即使 ID 相距很远也归入同一任务，遇到边界允许整组超出件数。缺件标为 incomplete，并列出缺少的 ID，不会擅自补做。可另交只含该完整组的清单。组装阶段和返工阶段均不拆组。审图依旧每张至多十件，超出的部分会增加一次审图请求。

每件或完整组生成并检查后保存进度。每批先合图首审，再仅返工明确问题，集中复验后才进入下一批。首审明确缺陷、本地语义要求修改、实测共边失败及执行失败计入质量统计。普通纹理预警、未测共边、uncertain 等留给人看。一个拼接任务发生明确缺陷，缺陷率计入整组件数，连续次数只计一次。即使自动返工解决了首审问题，也保留首审缺陷作为生产风险。

同一类别连续三个任务出现同一种明确问题就暂停该类别。本地连续失败在批内拦截，Astra 结果在批次结束时累计，可跨批。整批明确缺陷件数达到 30% 时暂停该批出错的类别。其他类别继续。阈值是初始生产策略，后续应依据实际返工记录校准。不会自动登记。

## 查看进度与恢复

使用相同 ID、顺序和 --limit 参数重跑原命令。小批队列续跑仍需 --queue。不要在运行中覆写清单。队列按有序 ID 摘要定位，保存在 T5 的 comfy-ids/queue-摘要/。plan.json 保存初始计划，queue.json 是总报告和断点。summary 下的 counts 为各阶段件数，blocked 给出暂停类别和原因，exceptions 包含失败、缺件和暂缓任务，localReview 和 astraOutstanding 列出人工复核 ID。requests 与 tokens 汇总已完整记录的审图阶段，不含本地计算和聊天开销。waves 中可查每批缺陷率。units 中的 source 或 repair 相对于队列根目录，进入对应 sprites/review.html 查验，batch-编号/initial 和 recheck 保存合图和回执。

网络中断或审图服务异常时，修复服务后重跑原命令。各阶段保留已完成任务和可用回执，尚未落盘的请求需先检查服务历史。任务失败会隔离，队列在有隔离或暂缓项时以退出码 2 结束。先看 --status，排查失败原因后再重试。下列 wood 必须换成 blocked 中的实际类别。解除暂停后命令会立刻继续生产。

    tools/uo-comfy-ids my-ids.txt --retry-failed
    tools/uo-comfy-ids my-ids.txt --release wood
    tools/uo-comfy-ids my-ids.txt --release wood --retry-failed

--retry-failed 只重试未被暂停的失败任务，返工阶段失败时保留该件的首审和原图。重试建立新的批次路径，可能产生新请求。已完成的任务保持待人工审核。若有中断的批次，先正常续跑到批次结束，再使用恢复选项。共享卷离线需先恢复挂载。源数据摘要变化或文件被修改时请先核对对应批次，避免混用。

## 什么会自动发生

1. Mac 按登记表和城市清单校验 ID。PC26 从 MUL 读取原图和属性，Qwen3-VL 观察原图，ComfyUI 生成 4× 透明彩色图、normal、roughness、ao、faces。拼接件整组出图再分切复测。技术检查与语义检查沿用每任务最多三次的本地策略。
2. 按输入顺序每十件一张对比图，每件左原图右成品，组内按高度排版。Astra 每张只审一次。各批相互独立。明确缺陷按物品、材质、问题类别选固定提示和参数，中文意见保留在工单里。模型原文不会直接执行。不确定项留给人看。
3. 有明确问题时只重绘受影响的物品。拼接件扩展到完整组件。使用同一台 Windows 的提取、绘图、五通道和视觉节点，独立保存一轮候选。复核原图、快照、尺寸与通道摘要后集中复验，每十件最多一张，不足十件合在一张。没有返工就不发第二次请求。
4. 复验仍有问题、技术预警或模型意见冲突时交人处理。全部候选均需人工决定。不会自动登记、覆盖上一版、发布或启动下一批。失败查命令输出、report.json、各任务 receipt.json。已有有效回执按图像和请求参数复用。请求发出后意外中断且尚未落盘时，先核对服务端历史，重试可能产生费用。

## 文件在哪里

Mac 工程根目录是 ~/projects/TazUO。脚本在 tools 下，以下省略 uo_ 前缀和 .py 后缀。

- uo-comfy-ids 是入口。queue 负责大批量调度、进度和熔断。production 负责整批首审、返工、复验。workstation 负责本地生成及自动重试。collect 校验并收集 Windows 批次。
- comfy_ids 负责任务组装、调用 ComfyUI、分切、验收页。detail_check 负责纹理与物理共边。sheets 负责合图。astra_review 负责模型调用和用量回执。
- extract、stage_mul 负责源数据。semantic、semantic_node、comfy_vision 负责视觉判断。comfy_material 负责五通道。item-catalog/catalog_data.py 提供 TileData 解析。art_storage.py 管理 T5。hd_static_queue.py 读取登记状态。
- benchmark、benchmark_page 只用于成本与错配实验。test_uo*.py 是离线回归测试。uo-comfy-ids.md 有安装与历史模式说明。
- art/storage.json 记录外盘路径。art/item/britain-hd-inventory/inventory.json 是城市范围。docs/hd-static-registry.json 和 docs/hd-static-review.json 是登记与复核索引。
- art/item/britain-other-statics-hd/comfy-ids/ 指向 T5，存放 unfinished.txt、catalog.json、inventory.json、engine 缓存及批次。默认批次名为首尾 ID、序列摘要和 production 后缀。
- 批次下 status.json 是本地阶段，sprites/input 是原图和 Meta，sprites/jobs 是提示、参数、workflow.json、母图、回执和检查，sprites/4x 是原候选。sprites/review.html 是初版对照。sprites-semantic-windows-v3 保存本地语义意见。
- ID 清单以 queue.json 为准。每件或拼接组的 trials 保存各轮检查和意见，selected 指向送审版本，quarantined 为真时须人工核实未解决的缺陷。批次目录的 initial、recheck 和 recheck-2 分别保存首审和最多两次复验。PC15 对照页保留各轮报告。
- 旧式已生成目录下 production/result.json 是最终索引。initial 和 recheck 各有合图、receipts 和 production-flags.json。repair-plan.json 是返工单。repair/sprites/4x 仅保存返工候选，repair/sprites/review.html 可核对五通道。astraOutstanding 为空仍要查看 repairWarnings、repairSemantic 及原批次未返工件的 initialWarnings。requests 和 tokens 是本批回执累计，重复读取不会再次计费。

PC26 的工作根目录是 D:\ComfyUI_windows_portable。UO_MUL 保存游戏数据快照和校验清单。ComfyUI\custom_nodes 下有 uo_comfy_material.py 和 uo_local_review。模型在 ComfyUI\models 或其配置的模型目录，实际文件名查各任务的 workflow.json。Ollama 使用 qwen3-vl:4b。UO_Batch 是 Windows 独立运行副本，uo-run-windows.cmd 接收 ID 文件，默认在 UO_Batch\runs 输出。这个入口不启动 Mac。

家庭共享盘是 \\forrrest-pc-15\L。UO_ID_Workflow\engine 存放三个固定版本引擎和工作流模板，runs 是手动指定的跨机批次。ComfyUIOutput 是节点原始输出。UO_ID_Workflow\docs 是文档镜像。Mac 通过 /Volumes/forrrest-pc-15 访问。iPhone 在“文件”App 选择“连接服务器”，输入 smb://forrrest-pc-15，登录已有家庭账户，进入 L → UO_ID_Workflow → docs，收藏该目录。共享主机和磁盘需在线。

## 开发和维护

只编辑主仓库的脚本与文档。PC26 的独立脚本和节点是部署副本，更新时按安装说明同步受影响的文件并核对 SHA-256。节点变化需重启 ComfyUI。共享盘的文档和旧暂存脚本都不能直接当作生产源码。引擎变化需同步更新校验值和测试。原图、模型、回执、账号和密钥不放入文档目录或 Git。

在 Mac 上克隆时指定 expedition-client-dev 分支，远程默认分支为 main。Git 克隆本身不会执行仓库脚本。首次运行 ./dev-run.sh 或 tools/uo-comfy-ids 时会自动调用根目录 setup.sh，安装当前仓库的 post-commit 钩子并保留 Git LFS。若首次启动前就要提交文档，克隆和初始化可合为一条命令。

    git clone --branch expedition-client-dev https://github.com/birdinforest/TazUO.git && cd TazUO && ./setup.sh

初始化可重复执行，不需要挂载共享盘。自定义钩子或共享 hooks 目录将保留原状并提示冲突。自动安装失败时仍可启动开发或制作流程。安装不改变全局 Git 设置。

每次在 expedition-client-dev 提交后自动检查已提交的工作流文件。说明或源码摘要发生变化时，将两份说明和 SHA-256 清单同步到家庭共享盘并回读验证。不会发布未提交内容，也不会推送 Git 或部署工作站代码。其他分支、网页提交和单纯拉取不会触发本机 post-commit。

共享盘离线时提交仍然有效，Git 公共目录下的 uo-docs/pending 保存待同步版本。重新挂载后，下一次主分支提交会自动补发最新版本，也可以手动执行 --publish。--check 比对共享盘与当前提交。多个克隆连接同一共享盘时，应从同一份最新的工作流版本提交，避免旧副本覆盖新版。重建 Git LFS 钩子后，下次启动会自动重新检查安装。

离线测试和手动补发、验证命令如下。

    P="$HOME/.pyenv/versions/3.13.1/bin/python3"
    "$P" -B -m unittest discover -s tools -p 'test_uo*.py'
    "$P" -B tools/uo_docs.py --publish
    "$P" -B tools/uo_docs.py --check

新增依赖或改入口时同步更新本页、技术说明、测试和清单。修改评价提示或模型后用新的批次验证，保留旧回执。不要用正式批次运行错配实验。
