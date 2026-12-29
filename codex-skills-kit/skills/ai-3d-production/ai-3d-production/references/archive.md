# 单资产打包与入库

在 PowerShell 中将 $S 设为本技能根目录。使用本机 Blender 和 Python 3.11 以上版本。路径均取绝对路径。先运行以下检查。

```powershell
$Blender = (Get-Command blender -ErrorAction SilentlyContinue).Source
if (-not $Blender) { $Blender = 'blender' }
& $Blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$S\scripts\pack.py" -- --check
python "$S\scripts\archive.py" list --latest
```

从 assets/prompts.md 复制出每件独立的提示词记录，保存实际使用的完整内容、参数和迭代差异。未用 Flow 时标明“未使用”，仍须写足可重新制作的建模提示词与尺寸。禁止凭空编造历史提示词或存入账号信息。仅把自己编写且已检查不含密钥的 Python 配方传给 --recipe，不自动运行入库的配方。

准备一个仅包含单件资产的米制 BLEND 或 GLB，保持前向 -Y，Z 向上。移除无关对象和隐藏的其他资产，链接库本地化，散布实例先在导出副本中转为实际几何。检查动态贴图、模拟缓存与程序节点是否需烘焙，保留原始工程。平面资产若侧视无面积，先做有实际厚度的展示底板或明确标注为待补视图，不能拿别的角度冒充。脚本用独立进程操作，不要在用户正在编辑的窗口运行。

```powershell
& $Blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$S\scripts\pack.py" -- --source "$source" --id "$id" --prompts "$promptFile" --stage "$pending" --size 1024
```

常用可选参数：`--device auto|gpu|cpu`（默认 `auto` 自动启用 OPTIX/CUDA GPU 加速）、`--iso`（额外渲染 3/4 等轴测 `iso.png`）、`--allow-thin-side`（超薄平面资产放宽极薄侧视空白校验并自动补 `iso.png`）、`--clean-degenerate`（打包前自动溶并极小退化碎面）、`--keep-failed`（失败时保留现场目录用于排查，默认自动清理）。

$id 采用稳定简短的中文或英文名称，可带数字、下划线和短横线。运行前将 $source、$promptFile、$pending 分别设为源模型文件、提示词文件、项目暂存目录。可追加 --recipe 及脚本路径。读取 STAGED 后面的版本目录作为 $version。非零退出或缺 manifest.json 均为失败。此目录保留以备恢复。

- front.png、right.png、top.png 是从相同模型和帧渲染的等比例透明正交视图。model.blend 保留局部可编辑数据，model.glb 供跨项目复用。另存 prompts.md、manifest.json 和可选 recipe.py。
- 脚本检查包围盒、退化面、外部图片、透明度、裁切和 GLB 回读。逐项审阅 mesh_checks 中的边界、方向、近邻点和 UV 告警，真实检查预览与材质。脚本不会自动判定美术质量或所有几何问题。骨骼、动画和复杂修改器要另验动作与材质，必要时用独立的静态展示副本，不能丢掉可编辑原件。
- 通过人工或主管复核后，按以下顺序执行。多个独立版本目录可在同一条 publish 后用空格分隔。写库由单一执行者串行负责。

```powershell
python "$S\scripts\archive.py" verify "$version"
python "$S\scripts\archive.py" publish "$version"
# 省额检索与安全复用（同时检索 3D模型库 与 catalog.json）：
python "$S\scripts\archive.py" search "关键词" --latest
python "$S\scripts\archive.py" copy "<asset_id>" --to "$projectAssetsDir"
# 开源资产入库打标并直接复制到项目：
python "$S\scripts\archive.py" register --source "<glb_or_dir>" --id "<asset_id>" --category "<cat>" --style "<style>" --tags "tag1,tag2" --source-url "<url>" --license "CC0" --pack "KayKit" --to "$projectAssetsDir"
```

核对 PUBLISHED 或 UNCHANGED 指向的库内目录，再对目标执行 verify。默认库为 <ASSET_LIBRARY_DIR>\3D模型库，打开 index.html 可按名称检索、看图和取模型。index 可重建索引。list 不验证哈希，复用前必须 verify。仅当测试或明确指定时才用 --root 换库。重复提交同一包不会覆盖。无法写入时保留 pending 和待发布版本路径，提交前再次检查权限，恢复后重跑 publish。项目记录中注明未完成入库，禁止改写系统权限。
