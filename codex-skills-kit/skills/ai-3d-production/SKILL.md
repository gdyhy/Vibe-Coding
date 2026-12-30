---
name: ai-3d-production
description: 用于 Windows 本地 3D 资产复用、多平台开源/免费模型检索入库（GitHub/Mixamo/Sketchfab/Poly Haven/Kenney/VRoid Hub 等，含人物与动作）与规整建筑 Blender（bpy）建模。接到 3D 需求时优先检索本机 <ASSET_LIBRARY_DIR>，无可用资产则按品类去多平台搜索下载开源/免费 3D 资产转 GLB 打标签入库并调用；仅限规整类建筑模型在找不到满意资产时调用 Codex 按现有 bpy 流程建模、渲染三视图并归档。
---
# 3D 资产复用、多平台开源入库与规整建筑建模

## 一、三级资产获取优先级（严格按序执行）

> **前置铁律（建模前先定用途与预留接口）**：每次生成或获取任何 3D 模型前，必须先明确它的运行时用途与所需动作/物理接口（如：挥手需 90° T-Pose 分离手臂、跪饮/吃草/张嘴需分离腿间隙与口腔内构、风吹树叶需叶片材质分离），提前在参考图姿态、拓扑分层与骨骼接口上预留到位。

默认资产库根目录为 `<ASSET_LIBRARY_DIR>`（包含精选 `3D模型库`、`Assets_Bundles`、`OpenSource` 与统一标签索引 `catalog.json`）。

1. **第一优先：查询本机可用资产**
   - 接到任何 3D 资产需求，先运行 `python "$S\scripts\archive.py" search <关键词> --latest`（同时检索 `3D模型库` 与 `catalog.json` 的分类/风格/中英文标签）。
   - 找到合适资产直接运行 `python "$S\scripts\archive.py" copy "<asset_id>" --to "<项目资产目录>"` 复用，禁止重复建模。
2. **第二优先：多平台搜索并下载开源/免费 3D 资产（不局限于 GitHub）**
   - 本机库无合适资产时，按品类去以下开源/免费 3D 平台检索并下载可授权模型（`.glb`/`.gltf`/`.fbx`/`.obj`/`.vrm`）：
     - **模块化场景 / 风格化通用资产**：**GitHub**（如 KayKit、Kenney、Quaternius）、**itch.io**、**Poly Pizza**（`poly.pizza`）、**Kenney**（`kenney.nl`）；
     - **人物角色 / 带骨骼动画角色**：**Mixamo**（免费带骨骼与动作人物 `.fbx`）、**Quaternius**（CC0 风格化带骨骼人物）、**Sketchfab**（筛选 Downloadable + CC0/CC-BY 人物）、**VRoid Hub**（二次元/动漫风可授权 `.vrm` 角色）、**OpenGameArt**；
     - **写实 PBR 道具 / 自然环境 / 材质**：**Poly Haven**（CC0 写实模型/材质/HDRI）、**Sketchfab**（CC0/CC-BY）、**AmbientCG**。
     - **末位备选（仅当以上平台均找不到合适素材时才考虑）**：**CGTrader**（单文件下载频繁触发 MTCaptcha 人机验证，必须人工介入；严禁作为常规首选，仅在 GitHub / Poly Haven / Mixamo / Quaternius / VRoid Hub / Sketchfab 等平台均无满意替代时作为最后备选）。
   - **格式统一与入库**：若下载到 `.fbx`/`.obj`/`.vrm`，先用本地 Blender 无头脚本统一转为标准米制 `.glb`（保留骨骼与贴图），再执行 `archive.py register` 一键归档到 `<ASSET_LIBRARY_DIR>\OpenSource\<平台或包名>\<asset_id>\`，打好中英文标签（人物注明 `character`/`rigged` 等）写入 `catalog.json`，并加 `--to "<项目资产目录>"` 同步复制到当前项目直接调用：
     ```powershell
     python "$S\scripts\archive.py" register --source "<下载或转换后的glb/目录>" --id "<asset_id>" --category "<character|architecture|prop|vehicle|env|animal>" --style "<stylized|lowpoly|pbr|anime|...>" --tags "中文标签,english_tag" --source-url "<url>" --license "<CC0|MIT|CC-BY|RoyaltyFree>" --pack "<如Mixamo|KayKit|Sketchfab>" --to "<项目资产目录>"
     ```
   - **AI 图生 3D 备选（禁用 Tripo3D，强制混元 3D + 全品类双审自动清废）**：需要按参考图生成定制角色/动物/异形道具时，**严禁使用 Tripo3D**（导出 `.glb` 强制付费订阅）；优先使用免费直接导出 `.glb` 的 **混元 3D**（`3d.hunyuan.tencent.com` / `tencent/Hunyuan3D-2`）或 **TRELLIS**（`trellis-community/TRELLIS`），上传前务必裁剪为单只正面图（禁止把三视图整张传给单图模式）。**所有 3D 建模产出（人物、动物、建筑、道具、载具、植被、完整场景，无论来自 Codex `bpy`、混元 3D、TRELLIS 还是开源改模）**生成 `.glb` 后**必须**先运行 `blender --background --python "$S\scripts\audit_ai_glb.py" -- <glb> --out <audit_dir>` 自动检查拓扑、朝向、接地、骨骼权重并渲染四视图，随后**强制调用外部 Codex + 外部 Claude 双裁判 10 分倒扣制脚本（`dual_judge_score.py --glb <glb> --threshold 8.5`）取平均分**：常规模型平均分 `< 8.5`（核心地标/主角 `< 9.0`）时**先由 Codex 与 Claude 在打分的同时同步给出具体修改意见并完整输出，随后再自动删除该不合格 `.glb`、废品参考图、废品贴图及废弃渲染图**，绝不保留在项目或 `<ASSET_LIBRARY_DIR>\` 中。
3. **第三兜底：仅限「规整类建筑模型」调用 Codex 建模**
   - **适用边界**：仅当需求为**规整类建筑/硬表面建筑构件**（亭台楼阁、殿宇、门楼、围墙、城墙、规整桥梁、街屋等），且本地库与上述多平台开源/免费项目均找不到满意资产时，才允许调用 **`codex exec`** 按照本技能现有的 Blender `bpy` 脚本 + `pack.py` + `archive.py` 流程建模、渲染正交三视图并入库。
   - **绝对禁止**：严禁对人物、动物、有机生物、不规整自然物（岩石/树木花草）或复杂异形道具硬搓 `bpy` 建模（29 轮 MPFB2+bpy 实测已证明写实人物纯代码建模上限仅 `6.5–7.2/10`）；此类需求必须通过第 1 步或第 2 步解决。**植物/树木/花草红线**：严禁对树木/植物使用混元 3D 等 AI 单网格生成（会把叶片融成实心西兰花球，无法做风吹树叶效果），植物一律优先检索并复用**开源分层叶片资产**（Poly Haven / Sketchfab / Quaternius）或在 Blender/Godot 中实例化 3D 叶片。
   - **衣物绑骨权重隔离铁律**：为带骨人物投射衣物权重（`DATA_TRANSFER`）时，衣袖供体须剔除 `pelvis/spine_*` 躯干骨，躯干衣物供体须剔除 `upperarm/lowerarm/hand/finger*` 手臂骨并归一化，防止抬手时袖子与衣身粘连。

## 二、规整建筑建模与入库执行顺序（仅第三兜底触发）

把本文件所在目录记为 `$S`。

1. 先读 [工作流](references/production.md)，检测 Blender（若 `blender` 不在 PATH，优先使用 `blender`）、GPU（RTX OPTIX）与 glTF 接口。确认画风、真实尺度（米制、Z 向上、正面朝 `-Y`）与预算，以 [任务模板](assets/task.json) 建立清单。
2. 由总指挥定好建筑尺度与结构契约并经三视图概念图审核（专属古建贴图优先由 `visual-artist` + Google Flow 生成）后，**严禁主会话手写 `bpy`**，必须派发 **`codex exec`** 编写可复用 `bpy` 配方脚本，完成灰模比例锁定、倒角/门窗内构/屋檐闭合与材质烘焙。
3. 阅读 [打包与验收](references/archive.md)，运行 `pack.py` 在项目 `pending` 目录生成单件版本（`front.png`、`right.png`、`top.png`、`model.blend`、`model.glb`、`prompts.md`、`manifest.json`），并调用 **外部 Codex + 外部 Claude 10 分倒扣制取平均分**（`dual_judge_score.py --glb model.glb --threshold 8.5`，不设低轮数上限，未达标自动删废品 `.glb`）。
4. 检查通过后串行执行 `archive.py verify` 与 `archive.py publish` 入库，并同步更新 `catalog.json` 标签。批量外部处理、下载与质检（`>3` 件）一律由本地脚本后台一次性执行并输出汇总日志，严禁主会话或子 Agent 逐步循环轮询。

---

## 三、选型门槛、人物/动物绑骨协调与跨源画风统一规范（实测沉淀）

1. **模型选型四维硬门槛（入库前强制校验）**：
   - **时代与地域一致**：如北宋汴京东郊严禁混入现代/民国服饰或江南断头白墙；
   - **年龄/性别/职业 1:1 对齐**：入库前必须渲染正面图交只读子 Agent 核实，绝不盲信文件名；
   - **竖直朝向与落地**：导出后必检 `dz > max(dx, dy)` 确认竖直站立、底面贴齐 `Z = 0`；
   - **写实度同档**：高精 PBR 自然物不配纯色低模建筑或卡通大头角色。

2. **人物与动物骨骼绑定及动作协调分级决策**：
   - **第一优先**：直接检索自带作者绑定骨骼与原生动画的资产（Mixamo / Quaternius / Sketchfab 筛选 `animated=true`）。
   - **第二优先（静态无骨人物）**：先在 Blender 清理非流形几何体、`Merge By Distance (0.0001m)`、`Recalc Normals`、`Apply All Transforms`，再经 **AccuRIG / Mixamo** 自动绑骨与同 Rest Pose（T-Pose 对 T-Pose）重定向；导出前必做 `Smooth Weights` + `Limit Total (4)` + `Normalize All` 与 `export_all_influences=False`。
   - **AI 单网格穿衣人物（混元 3D 等）绑骨实战 SOP 与失败教训**：
     1. **骨架精确缩放与关节点对齐**：**严禁**直接用未缩放的 MPFB2 默认人模（~1.70m）向 `1.62m` 目标网格投射权重（会导致肩/肘/腕枢轴错位、抬手鼓包与肘腕拧曲）；必须按目标网格实测切片（头/颈/肩/肘/腕/手/髋/膝/踝）缩放并对齐 `rig + donor` 后再执行 `DATA_TRANSFER`（`POLYINTERP_NEAREST`）。
     2. **宽袖与长裙权重隔离**：袖子与躯干权重必须沿完整肩峰/腋窝线彻底隔离（**严禁**在 `z > 1.045` 处中途跳过），肩帽留 `4–5cm` `clavicle / upperarm / spine_03` 平滑过渡；长裙腰臀以下平滑混合 `pelvis / thigh / calf`（复杂长裙可加辅助 FK 骨链，离线渲染可叠 `Corrective Smooth (Preserve Volume)`）。
     3. **导出与 Three.js 驱动（禁用手写 JS 假动作）**：导出前必做 `Smooth Weights` + `Limit Total (4)` + `Normalize All` + `export_all_influences=False, export_apply=False`；**严禁**在 Three.js 中用 `Math.sin` / 欧拉角 / `aimBone` 手写数学公式硬掰人物挥手或手指动作（极易导致肘部拧塌、手势畸变，连续 2 轮不达标必须立即止损），必须走 **Mixamo / AccuRIG 自动绑骨 + 真实动捕动画（`THREE.AnimationMixer`）**。
     4. **绑骨专项 Codex + Claude 双审门禁（强制）**：绑完骨骼后严禁仅凭静姿放行，必须渲染 4 动作变形质检图（`Rest / Wave / Walk / Nod`），**同时在真实浏览器 WebGL（`viewer.html`）中实测触发挥手、手指屈伸等动作并截屏**，一并调用 `dual_judge_score.py --rubric rig` 由 **外部 Codex + 外部 Claude 双裁判 10 分倒扣制取平均分**（`>= 8.5/10` 才算通过，任何严重塌陷/粘连/反折总分封顶 `<= 6.5`）。
   - **动物与 AI 单网格雕塑红线（本机实测止损）**：Tripo3D / Sketchfab 单网格雕塑常含非流形/拆分 UV 接缝，**严禁**在 Blender 无头脚本中对其硬套 `ARMATURE_AUTO`（极易引发肩部尖角破洞或身体拉扯成尖刺）；无干净重拓扑时，优先采用自带骨骼动物资产，或保留完整无损静态网格配合整体温和呼吸/转向/低头微动。

3. **跨源资产画风兼容安全配方（人物/动物/建筑/植物）**：
   - **安全有效（必做）**：统一 `Metallic-Roughness` 与 OpenGL 法线（DirectX 资产翻转 G 通道）；对非金属资产强制 `Metallic = 0` 并用 `ShaderNodeMath(MAXIMUM, 0.78)` 抬升粗糙度下限（实测可立即消除建筑屋顶与 AI 动物的塑料高光）。
   - **严禁一刀切去饱和角色贴图（实测避坑）**：Sketchfab/AI 人物常将皮肤与服饰共用一张 UV 贴图，直接插 `ShaderNodeHueSaturation` 会把人脸与手部变灰青/死黑；全局色调统一应在 **统一 IBL 环境光 + `AgX`/`ACESFilmic` ToneMapping 之后**，通过后处理 LUT / Mist 雾效完成。

---

## 四、建筑考据与全品类 3D 资产选型铁律（反拼凑 / Anti-Asset-Flip）

1. **人体标尺与比例铁律（Human Scale Anchor）**：所有建筑/门洞/家具/动物入场前必须对照 `1.70m` 人体标尺（门高 `2.0–2.1m`、桌高 `0.75–0.9m`、门前挂灯笼 `0.38–0.48m`、鹅 `0.42–0.46m`、猫 `0.26–0.30m`、犬 `0.45–0.50m`、老鼠 `0.09–0.12m`、牦牛/农耕牛驴肩高 `0.95–1.55m`）。**严禁凭感觉拍脑袋写缩放倍率**：加载任何模型前必须先实测其原始包围盒高度 `raw_h`，按公式 `scale = target_height_m / raw_h` 自动校准（并在导出阶段尽量统一为 1:1 真实米制）。
2. **纹素密度一致（Texel Density）**：同屏资产保持统一贴图清晰度（如 `512 px/m` 或共享 1K PBR Trim Sheet），严禁 4K 写实扫描树配 256px 糊脸人物或纯色块建筑。
3. **建筑时代与地域考据红线**：以北宋中原/汴京（《清明上河图》/《营造法式》）为例，特征为**外露木构、夯土/灰砖泥墙（暖灰赭褐）、茅草或青灰瓦、敞开排门板与低矮竹木篱笆**，**严禁混入江南明清“粉墙黛瓦+马头墙+封闭高白墙+红灯笼”**。
4. **模块化建筑与共享 Trim Sheet**：建筑构件按 `1m/2m` 网格对齐、枢轴落于底面中心/角点，全场景建筑共用同一套木/石/土/瓦 PBR Trim Sheet 与主材质（防拼凑感），并用立柱/梁架/门窗棂格打破呆板方盒轮廓。
5. **人物/动物先审图再入库**：严禁按标题盲下 Sketchfab 免费散件（优先 Fab / Poly Haven / Mixamo / MPFB2 / Sketchfab Staff Picks 或「统一三视图定稿→高精重建→AccuRIG」），下载前必看缩略图/正面渲染确认颜值、时代与主体完整。

6. **AI 裸模先过 `>= 8.5` 门禁再绑骨**：混元 3D 生成裸模后，必须先跑 `audit_ai_glb.py` + 外部 `--rubric human >= 8.5` 评分，不达标直接删除重生成，严禁带病送入 Mixamo 绑骨。
7. **长裙/宽袖与 Three.js DQS 绑定规范**：长裙使用 `6×3` 多节骨链 + Blender `CLOTH` 物理烘焙，待机/步行锁定全部指骨防分叉；Three.js 注入 DQS Shader 时必须包裹 `bindMatrix`/`bindMatrixInverse` 防 FBX `0.01` 缩放归零。
8. **角色绑骨与形变质检铁律（吸收自 `blender-agent-studio`）**：
   - **先粗模验形变，再精修细节**：有网格+骨架不等于绑骨完成；必须在简化/可编辑阶段先测试极限弯曲（`bend`）、伸展（`reach`）、扭转（`twist`）与接地，再加服饰配件，改完配件后复测同一批动作。
   - **保留已验收检查点 & 同框对比**：每次局部修型前保留上一个通过验收的脚本/文件检查点；前后对比必须使用**完全相同的帧号、相机机位与渲染参数**，严禁靠“只挑好看的静姿角度”放行。
9. **修身窄袖 90° T-Pose + 纯几何 OBJ 进 Mixamo 黄金配方（本机实测跑通）**：
   - 需支持大幅抬手/挥手动作的 AI 角色，优先用 Google Flow 生成**修身窄袖、严格 90° 平举 T-Pose**正面单图 → 混元 3D 单图生成高模（腋下天生 0 粘连边）→ Blender 减面至 ~45k 并导出**无内嵌 4K 贴图的纯几何 `.obj`**（避开 Mixamo Verold 500 报错）→ Mixamo 自动绑骨下动作 FBX → Blender 合 NLA 轨道并从原 FBX/GLB 逐字节接回 4K PBR 贴图。
10. **动作制作与形变避坑铁律（实测失败教训）**：
    - **挥手动画**：严禁只摆手腕或把 `RightHand` 硬锁竖直（会与前臂折出 45°–99° 偏心怪角）；必须保持大臂外展 65°–68°、肘角 **85°–95°**，由**前臂 ±14° 主摆 + 上臂 ±3° 联动 + 手腕 ±7° 滞后跟随**（手腕与前臂夹角全程 `<= 15°`）。
    - **形变修补红线**：单帧形态键无法拯救动态抬手过程；补面禁止逐三角随机投影 UV（必出法线马赛克，必须整块连续共享平面 UV）；笼子肘权必须对称居中（`0.50`），严禁加水平 `floor_z` 台阶压扁肘底。


### 零件匹配与挂载点几何实测规范 (Attachment & Socket Matching)
1. **挂载坐标必须实测母体 AABB，严禁凭空猜测**：挂件（灯笼、招牌、壁灯、武器等）安装前，必须先查询母体对应零件的世界包围盒（墙面深度、门柱位置、屋檐底缘），确保支架嵌入母体且挂件本体与屋檐、墙面保持物理净空。
2. **Blender 导出枢轴必须 `view_layer.update()` + `assert` 校验**：修改父级或变换后必须显式调用 `bpy.context.view_layer.update()`（或直接变换网格顶点），并在导出前 `assert` 最终 AABB 符合枢轴约定（如悬挂件 `abs(max_z) < 0.002` 且 `min_z < 0`）。
3. **带细长挂绳/流苏/天线的道具按“视觉主体”定尺**：严禁拿包含挂绳和流苏的总高度去定尺；必须按视觉主体（如灯笼灯球直径 `0.32–0.36m`）计算缩放比。
4. **必须近景特写验收**：除全景图外，必须渲染挂件近景特写图，肉眼确认支架贴合、无穿模且尺度自然。
