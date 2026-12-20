# 在 Parallels Windows 11 中编译 TazUO Shader

本文记录 2026-11-24 成功执行的编译流程。世界表面光照的 normal、AO、roughness、太阳光与局部灯光由 `src/ClassicUO.Renderer/shaders/IsometricWorld.fx` 处理；修改它后须同步生成 `IsometricWorld.fxc`、`IsometricWorld2.fxc` 和 `IsometricWorld4.fxc`。`dotnet build` 只嵌入已有 `.fxc`，不会从 `.fx` 自动生成字节码。

| 源文件 | 产物 | 何时编译 |
| --- | --- | --- |
| `IsometricWorld.fx` | `IsometricWorld.fxc`、`IsometricWorld2.fxc`、`IsometricWorld4.fxc` | 世界绘制、Hue、材质或光照 shader 改动后；本次只编译此项 |
| `xBR.fx` | `xBR.fxc` | xBR 缩放效果改动后 |
| `FSR.fx` | `FSR.fxc` | FSR 缩放效果改动后 |
| `ScreenOverlay.fx` | `ScreenOverlay.fxc` | 屏幕叠加效果改动后 |

材质数据图和 `manifest.json` 是运行时素材，不是需要用 `fxc.exe` 编译的 shader。六份 `.fxc` 都由 `Batcher2D.cs` 中的 `FileEmbed` 声明嵌入程序。

## 前提

- 从仓库根目录执行命令；Parallels 中名为 `Windows 11` 的虚拟机正在运行，且共享 Mac 用户主目录。用 `prlctl list -i 'Windows 11'` 核对 `GuestTools` 和 `Host Shared Folders`。
- 仓库内已有 64 位 Windows 编译器 `src/ClassicUO.Renderer/shaders/fxc.exe`。它依赖旧版 `D3DCompiler_43.dll` 和 `d3dx9_43.dll`。本机 Windows 11 未安装这两个 DLL，因此把[微软官方 DirectX June 2010 安装包](https://www.microsoft.com/en-us/Download/details.aspx?id=8109)中的 64 位 DLL 提取到临时目录，与 `fxc.exe` 放在一起；无需安装到 Windows 系统。
- 以下命令使用 macOS 自带的 `curl`、`bsdtar`、`shasum`，以及 Parallels 的 `prlctl`。临时目录位于 Mac 的 `Downloads`，可从 Windows 的 `\\Mac\Home\Downloads` 访问。

## 编译世界 Shader

以下命令逐段在 Mac 终端执行。第一段准备隔离目录和编译器依赖：

```sh
compile_dir=$(mktemp -d "$HOME/Downloads/tazuo-shader-build-XXXXXX")
shader_dir=src/ClassicUO.Renderer/shaders
curl --fail --location --silent --show-error \
  --output "$compile_dir/directx_Jun2010_redist.exe" \
  'https://download.microsoft.com/download/8/4/a/84a35bf1-dafe-4ae8-82af-ad2ae20b6b14/directx_Jun2010_redist.exe'
bsdtar -xf "$compile_dir/directx_Jun2010_redist.exe" -C "$compile_dir" \
  Jun2010_D3DCompiler_43_x64.cab Jun2010_d3dx9_43_x64.cab
bsdtar -xf "$compile_dir/Jun2010_D3DCompiler_43_x64.cab" -C "$compile_dir" D3DCompiler_43.dll
bsdtar -xf "$compile_dir/Jun2010_d3dx9_43_x64.cab" -C "$compile_dir" d3dx9_43.dll
cp "$shader_dir/fxc.exe" "$shader_dir/IsometricWorld.fx" "$compile_dir/"
```

第二段让 Windows 编译临时副本，不直接覆盖仓库中的现有字节码。`/T fx_2_0 /O3` 与仓库的 `compile_shaders.bat` 一致；`.fx` 内部的技术仍分别声明 `vs_3_0` 和 `ps_3_0`。

```sh
compile_name=$(basename "$compile_dir")
for pages in 1 2 4; do
  suffix=$pages
  if [ "$pages" = 1 ]; then suffix=""; fi
  output="IsometricWorld${suffix}.compiled.fxc"
  prlctl exec 'Windows 11' cmd.exe /c \
    "pushd \\\\Mac\\Home\\Downloads\\$compile_name && fxc.exe /T fx_2_0 /O3 /D WORLD_PAGES=$pages /Fo $output IsometricWorld.fx" || exit 1
  test -s "$compile_dir/$output" || exit 1
done
```

三次都应看到 `compilation succeeded`。单页保留原文件名。双页、四页各自也包含单页 pass，供 UI、描边、裂隙等路径使用。核对成功后再写回三个产物。

```sh
for name in IsometricWorld IsometricWorld2 IsometricWorld4; do
  cp "$shader_dir/$name.fxc" "$compile_dir/$name.before.fxc" || exit 1
  shasum -a 256 "$compile_dir/$name.before.fxc" "$compile_dir/$name.compiled.fxc"
  cp "$compile_dir/$name.compiled.fxc" "$shader_dir/$name.fxc" || exit 1
  cmp "$compile_dir/$name.compiled.fxc" "$shader_dir/$name.fxc" || exit 1
done
git diff --check -- "$shader_dir/IsometricWorld.fx"
git status --short "$shader_dir"
```

最后从仓库根目录运行 `dotnet build src/ClassicUO.Client/ClassicUO.Client.csproj -c Release --no-restore`，确认客户端能嵌入新字节码。需要启动本地客户端验收 Skara HD 时，使用 `./dev-run.sh --skara-hd --no-incremental`；它先完整构建 Debug，再启动游戏。进入世界后可用 `-lightingpreview` 命令打开时间和天气对照面板，并按[表面光照验收流程](world-surface-lighting.md#验收流程)固定机位比较。

仓库的 `compile_shaders.sh` 使用 Wine 编译四个源文件，但本机 Wine 10 的内置编译器无法输出本项目的 `fx_2_0` Effect；该脚本也没有遇错即停设置。不要只凭脚本结束判断编译成功，应检查每次 `fxc.exe` 的成功信息和目标 `.fxc`。

## 2026-11-24 执行记录

- Parallels Desktop 26.1.1 中的 Windows 11，仓库附带 `fxc.exe` 版本 9.29.952.3111，`IsometricWorld.fx` 编译成功。
- `IsometricWorld.fxc` 从 13,552 字节变为 13,584 字节；新文件 SHA-256 为 `50c4cac117ca1449dd0fabbb84525c1468f5caa4ebb35b529becff418b6083f3`，与 Windows 编译产物逐字节一致。
- 随后的 Release 构建为 0 错误、82 警告。此次编译没有改动 `.fx` 源码，也没有重编另外三份 shader。

### `dev-run.sh` 构建与实机画面

- 从仓库根目录执行 `./dev-run.sh --skara-hd --no-incremental`。脚本设置 `TAZUO_SKARA_HD=1`，完整 Debug 构建耗时 28.21 秒，结果为 0 错误、89 警告，随后成功启动客户端。为操控画面验收，使用该 Debug 产物、同一环境变量和设置文件重启客户端，登录并进入世界。
- 固定在 Lodor 约 `(6927, 204, 0)`、地图 `[4]` 的石桥与路灯场景，打开 `-lightingpreview`，把天气设为 `Clear`、阴影密度维持 100%，对照 Dawn 06:15、Noon 12:00、Dusk 20:00、Night 22:00。输入命令时先按 `-` 进入客户端命令模式，再输入 `lightingpreview` 并回车；再次执行同一命令可关闭面板并恢复服务器光照、天气。
- 观察到正午草地、石桥、屋顶和石路明显变亮；晨昏呈较暖的光色；夜间场景整体变暗，路灯及火盆附近仍有可见的局部亮区。切换预设时未见黑块、明显材质错位或客户端崩溃。画面显示约 43–49 FPS，仅作为本机即时观察，不是性能基准。
- 同机位截图：[正午](images/lighting-qa-20261124-noon.jpg)、[夜间](images/lighting-qa-20261124-night.jpg)。两张图均为晴朗天气、同一视口和缩放；人物与环境动态元素可能变化。
- 此次覆盖了完整客户端中的时间光照、局部灯光与基本世界渲染。尚未按单变量分别验证 normal、AO、roughness，也未完成八方向移动、全缩放档、旧素材回退和 GPU 像素探针；这些项目仍按[表面光照验收流程](world-surface-lighting.md#验收流程)继续验收。
