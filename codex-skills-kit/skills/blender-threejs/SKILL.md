---
name: blender-threejs
description: 本机 Blender 5.x 无头命令行（bpy）自动化建模导出 GLB 与 Three.js 本地离线渲染标准工作流。在开发 3D 网页游戏、3D 展厅或任何 Blender + Three.js 项目时激活使用。
---

# Blender + Three.js 自动化 3D 开发工作流

本技能沉淀了本机已验证跑通的 **Blender CLI 建模导出 `.glb` → Three.js 本地离线加载渲染 → 浏览器真机验收** 完整规范与避坑清单。

---

## 一、本机 Blender 环境与无头运行

- **安装路径**：`blender`（Blender `5.3.1`，已加入用户 `PATH`）
- **无头批量建导出命令**（无需打开 GUI，秒级完成）：
  ```powershell
  # 全量构建
  blender --background --python tools/build_3d_assets.py
  # 查看可构建资产列表
  blender --background --python tools/build_3d_assets.py -- --list
  # 增量重建指定单个/多个模型（~8-10s，自动原子合并保留 manifest.json 其余条目）
  blender --background --python tools/build_3d_assets.py -- --only sunyang_tavern,song_shop_house
  ```
- **增量导出与 PowerShell 避坑规范**：
  - `tools/build_3d_assets.py` 必须解析 `--` 之后的脚本参数（`--only` 支持逗号分隔与重复传参；`--list` 仅打印资产清单；空 `--only` 如 `--only ","` 或无匹配项必须返回非零退出码 `2` 且绝不破坏现有 `manifest.json`）。
  - 写入 `manifest.json` 必须使用同目录唯一临时文件 `tempfile.NamedTemporaryFile(dir=OUT_DIR, delete=False)` + `flush/fsync` + `os.replace`，读取已有 `manifest.json` 需捕获 `OSError`/`UnicodeDecodeError`/`ValueError` 防止损坏文件被静默清空。
  - Windows PowerShell 下避免将 Blender 标准输出直接管道到交互式命令（如 `| Select-String`），防止进程退出后管道句柄挂起。
- **标准导出 API**：
  ```python
  bpy.ops.export_scene.gltf(
      filepath=out_path,
      export_format="GLB",
      export_yup=True,
      export_apply=True,
      export_materials="EXPORT",
  )
  ```
- **模型摆放与坐标系契约（关键避坑）**：
  - 在 Blender 中统一按 **`+Z` 向上、`+Y` 朝前、底面贴齐 `Z = 0`** 建模，并对缩放执行 `bpy.ops.object.transform_apply(scale=True)`。
  - 开启 `export_yup=True` 导出 `.glb` 后，进入 Three.js 自动映射为 **`+Y` 向上、`-Z` 朝前、底面贴齐 `Y = 0`**。
  - Three.js 网格朝向旋转角约定：上/北 (`-Z`) = `0`，左 (`-X`) = `Math.PI / 2`，下/南 (`+Z`) = `Math.PI`，右 (`+X`) = `-Math.PI / 2`。
  - 使用 PBR `Principled BSDF` 材质（`Base Color` / `Metallic` / `Roughness` / `Emission Color` + `Emission Strength`），导出 GLB 后 Three.js 自动还原金属度、粗糙度与自发光。

---

## 二、Three.js 本地离线化部署（避免国内 CDN 失败）

不依赖外部 CDN，直接通过国内镜像拉取精简 ES Module 放进项目的 `vendor/three/`：

```powershell
$tmp = Join-Path $env:TEMP "three-vendor-fetch"
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
npm --prefix $tmp install three@0.170.0 --registry=https://registry.npmmirror.com --no-audit --no-fund
New-Item -ItemType Directory -Force -Path "vendor/three/loaders","vendor/three/utils" | Out-Null
Copy-Item "$tmp\node_modules\three\build\three.module.min.js" "vendor/three\three.module.min.js" -Force
Copy-Item "$tmp\node_modules\three\examples\jsm\loaders\GLTFLoader.js" "vendor/three\loaders\GLTFLoader.js" -Force
Copy-Item "$tmp\node_modules\three\examples\jsm\utils\BufferGeometryUtils.js" "vendor/three\utils\BufferGeometryUtils.js" -Force
Remove-Item $tmp -Recurse -Force
```

> **重要避坑**：`GLTFLoader.js` 内部写死了相对导入 `../utils/BufferGeometryUtils.js`，因此**必须**把 `BufferGeometryUtils.js` 放在 `vendor/three/utils/` 目录下，否则浏览器会报 404 导致整个模块中止加载！

HTML 入口使用标准 `importmap`：
```html
<script type="importmap">
{
  "imports": {
    "three": "./vendor/three/three.module.min.js",
    "three/addons/loaders/GLTFLoader.js": "./vendor/three/loaders/GLTFLoader.js"
  }
}
</script>
<script type="module" src="./game3d.js"></script>
```

---

## 三、Three.js 渲染与加载最佳实践

1. **阴影与兜底**：`GLTFLoader` 加载 `.glb` 后遍历子节点开启阴影，同时提供简单几何体兜底：
   ```js
   gltf.scene.traverse((obj) => {
     if (obj.isMesh) {
       obj.castShadow = true;
       obj.receiveShadow = true;
     }
   });
   ```
2. **光照标配**：`HemisphereLight` + 开启 `castShadow` 的 `DirectionalLight`（`PCFSoftShadowMap`）+ 弱补光/轮廓光 + `ACESFilmicToneMapping`，立体感与 PBR 材质高光立刻出来。
3. **多视角与手感**：支持一键切换相机视角（如斜 45° 战术视角 / 经典俯视 / 第三人称跟随），并在碰撞与受击中加入粒子碎屑、冲击波与轻微镜头震动。
4. **Three.js 动画编排铁律（`AnimationMixer`）**：
   - **命名查找替代数组下标**：严禁硬编码 `gltf.animations[0/1]`，必须用 `THREE.AnimationClip.findByName(clips, name)` 建立命名映射表。
   - **动作切换与叠加**：移动/待机切换使用 `crossFadeTo`；呼吸/微颤等叠加工夫使用 `THREE.AdditiveAnimationBlendMode`；一次性动作开启 `clampWhenFinished = true`；加载时可用 `AnimationUtils.subclip` + `.optimize()` 裁剪冗余关键帧，模型离屏时暂停 `mixer.update(dt)`。
5. **三机位诊断审计**：每次导出 `.glb` 前，除常规检查外，建议渲染 **3 个固定机位**（`SceneHero` 主视、`SceneReverse` 背面、`SceneDetail` 细节），并用新进程重开导出的 `.glb` 验证骨骼、材质与尺度无损。

---

## 四、标准交付与验收流水线

0. **开工前用途、风格与接口对齐（强制前置）**：启动任何新的 3D 建模/场景任务前，**严禁直接开写模型脚本**，必须先明确：① 模型要拿来干什么、需要哪些动作/物理/风场接口（提前在参考图姿态、网格分层、关节环线与骨骼/顶点权重上预留）；② 目标美术风格与期望效果（如古风工笔/厚涂游戏/动漫三渲二/写实 PBR、光影氛围与写实度），并请用户尽可能提供**参考图 / 效果图**；若用户暂无参考图，先调度 `visual-artist` + Google Flow 出具 2–3 张概念效果图给用户拍板后再开工。
1. **建模导出**：编写/更新 `tools/build_3d_assets.py` → 日常单模型微调优先使用 `blender --background --python tools/build_3d_assets.py -- --only <stem>` 秒级增量导出，里程碑交付前执行全量构建确认全部 `.glb` 体积与 `manifest.json` 正常。
2. **代码实现与多模型协同（Codex 优先吃大头）**：严格遵循全局总指挥规范 `multi-agent-commander.md` —— **优先将“读码 + 3D 建模/渲染代码修改 + 本地校验”整包闭环派发给外部 `$null | codex exec -s workspace-write -c model_reasoning_effort=medium`**（主力消耗 ChatGPT Plus 额度）；当需并行加速、处理 >500 行大文件或 Codex 触发限流时，协同比重派给 `$null | opencode run -m deepseek/deepseek-chat --auto --print-logs --log-level INFO` / `minimax/MiniMax-M4`；重大版本提交前走外部 `claude -p` 只读终审（30 秒无 stdout 输出自动切换外部 `codex exec -s read-only -c model_reasoning_effort=low` 兜底，严禁再走 `/swarm` 消耗内置 Claude）。
3. **静态检查**：`node --check game3d.js`。
4. **真机预览验收**：`python -m http.server 5173 --bind 127.0.0.1` 启动本地静态服务 → 派 `browser` 子 Agent 一次脚本拍齐关键多机位截图并核查 **0 控制台报错、0 网络 404、所有 `.glb` 返回 HTTP 200**；若已配置 `GOOGLE_VERTEX_API_KEY`（`AQ.` 前缀），直接运行 `python ~\.gemini\config\tools\vertex_vision_qa.py qa --ref <参考图> --shot <截图...>`（默认 `gemini-4-neon`）让外置 Gemini 对比产出纯文本 P0/P1/P2 整改单交 Codex 修复，不把截图带入 Antigravity 主会话。

---

## 五、游戏/动漫级画质标准管线（3 + 1 + 2 联动铁律，告别纯色积木感）

当目标是制作游戏/动漫电影级 3D 体验时，**严禁仅用纯色基础几何体堆砌**，应按 **3 + 1 + 2** 三层联动架构落地：

### 【3】AI 3D 英雄高模 + 自动绑骨热替换管线（主骨架）
1. **统一画风三视图产出**：先由 `visual-artist` 撰写对齐项目调色板的纯白 `#FFFFFF` 底正交三视图提示词，再由**主会话调度 `browser` 操作 Google Flow（`https://flow.google.com/`，走 Google AI Pro 额度，不可用时回退内置 `image-generator`）**生成 2K 设定图存入 `assets/concepts/`（建筑/载具用正面/侧面/45°透视；角色用对称 A-Pose / T-Pose 正/侧/背面，且手部无遮挡）。
2. **外部 AI 3D 重建与自动绑骨**：将三视图导入 **腾讯混元 3D（Hunyuan3D）/ Tripo3D / Meshy / Rodin** 产出高精 `.glb`（亦可选用 Sketchfab / 模之屋 VRM/MMD 资产）；角色模型送入 **Mixamo / AccuRIG** 自动绑定骨骼与 `Idle` / `Walk` 动作后，在 Blender 统一减面、烘焙贴图并校准底面 `Z = 0`、`+Y` 朝前。
3. **Three.js 骨骼与关节双轨动画接口**：人物管理器默认内置 **`THREE.AnimationMixer` 自动检测播放 `gltf.animations`**，支持同名 `.glb` 覆盖 `assets/models/` 即刻热替换；未替换的高模占位时，自动回退驱动 Blender 导出的分节枢轴节点（`Part_Head` / `Part_ArmL` / `Part_ArmR` / `Part_LegL` / `Part_LegR`），并附 `assets/concepts/README_AI3D.md` 指引。

### 【1】游戏/动漫级渲染与后处理管线（视觉灵魂）
按项目需要二选一：**国风动漫三渲二（Toon + 墨线描边）** 或 **电影级厚涂写实 PBR（如《逆水寒》风，无硬黑描边）**，标配以下四大模块：
1. **离线后处理管线**：补齐 `vendor/three/postprocessing/`（`EffectComposer.js`, `Pass.js`, `MaskPass.js`, `RenderPass.js`, `ShaderPass.js`, `UnrealBloomPass.js`, `OutputPass.js`）与同级 `vendor/three/shaders/`（`CopyShader.js`, `LuminosityHighPassShader.js`, `OutputShader.js`），避免相对导入 404；使用柔和 Bloom（白昼高阈值微提波光，夜景/暮灯降阈值提升灯笼光晕）。
2. **360° 全景天空穹顶 + 真实 IBL 环境反射**：用 `PMREMGenerator.fromEquirectangular(skyTex)` 生成 `scene.environment`。**关键避坑**：
   - 天穹球 `skyDome` 必须每帧水平跟随相机坐标（`position.x/z = camera.position.x/z`），且 `camera.far >= 2.2 * skyRadius`，否则偏离世界原点时远裁面会把天穹切出明显半圆断层；
   - `SphereGeometry` 默认映射 `180°` 纬度，若全景图地平线远山落在下半部，应裁剪 `thetaLength`（如 `Math.PI * 0.58`）并适当抬升球心高度，同时地形外围加设四向远景草野衔接带避免与天穹硬切。
3. **GLSL 拟真动态水面**：使用自定义 `ShaderMaterial` 实现双层流动波纹法线、视角 Fresnel 天空反射与太阳碎金高光，并随昼夜时辰同步更新天光与雾色 uniform。
4. **真实 3D 立体植被与草花（禁用纸片贴图拼接）**：
   - **严禁**用平直/交叉贴图纸片（alpha-card billboard）堆叠凑树冠；树冠必须由 100% 真实 3D 几何体构建：多级弯曲主干分叉 + `subdivisions=2` 柔和有机体积叶冠团 + 独立 3D 弯折叶片 / 真实 3D 垂挂柳丝与互生披针叶；
   - 地表草丛与野花采用高密度 3D 弯折草叶/多瓣花朵 `InstancedMesh` + 顶点风吹微摆，所有树/灌木/草丛散布必须执行建筑包围盒外扩退距校验（`0 overlap` 零穿墙）。

### 【2】图形师手绘无缝贴图 + PBR 烘焙 + Blender 精细结构建模（质感底座）
1. **图形师 2K 原画与本地 Python PBR 烘焙**：由 `visual-artist` + Google Flow 生成 2K 正射无缝漫反射贴图、纯白底透空叶簇与 2:1 全景天空至 `assets/textures/raw/`；本地编写 `tools/process_textures.py`（`PIL + numpy`）自动完成：
   - 二维余弦偏移融合消除四边平铺接缝 → `*_diffuse.jpg`；
   - 亮度高度场 Sobel 卷积生成切线空间 `*_normal.png` 与肌理 `*_roughness.png`（彻底告别塑料感）；
   - 植被纯白背景扣图 + 6px RGB 边缘扩张（Alpha Dilation）彻底消除双线性滤波白边。
2. **Blender 5.x 精细结构、防穿模与防悬空基线**：
   - **建筑闭合与零悬空铁律**：
     - 建筑屋顶用 BMesh 参数化生成举折凹曲率 + 四角反宇起翘 + 檐下椽子，**所有双坡/歇山屋顶的山墙三角区必须实体封闭**（曲面/三角山墙填充 + 梁架/檩条/椽头），严禁漏天空洞；
     - **所有装饰物必须具备实体承重连接件（零悬空）**：招牌匾额（立柱/檐挂吊杆/斜撑/墙贴）、酒旗（旗杆入地或入柱）、灯笼（L 形挑臂/直连屋檐底面的吊杆）必须与建筑或地面几何相接且不与屋檐/椽子穿插；
     - 城门/大型门扉必须建模立板拼缝、铁箍、双面门钉阵列、铜门环与石门墩，禁止单色扁方块敷衍；
     - 拱桥主拱木、横梁与夹木的最高顶点必须严格低于桥面底面（`rib_maxY < deck_bottom`），严禁结构木刺穿桥面。
   - **Blender 5.x 顶点色与 UV 规范**：
     - 全部网格自动写入米制 Box UV 并使用规范材质名（`Mat_RoofTile`、`Mat_Plaster`、`Mat_Brick`、`Mat_Stone`、`Mat_Wood`、`Mat_WillowLeaf`、`Mat_Lantern` 等）；
     - 凡使用 `FLOAT_COLOR` 顶点色（如 3D 树冠明暗层次），**必须在材质节点树中显式连接 `ShaderNodeVertexColor` → `Principled BSDF.Base Color`**，否则 Blender 5.x 导出 GLB 会丢弃 `COLOR_0` 属性。
   - **人物关节与人脸面片规范**：
     - 拆分 `Part_Head / ArmL / ArmR / LegL / LegR` 时，躯干、衣摆、腰带等主体网格必须挂在 `(0,0,0)` 根空节点下（严禁叠加载体偏移），导出设 `preserve_pivots=True` 并在 `manifest.json` 核验身高；
     - 独立前置微弧 `FacePlate` 必须略微外凸于头颅表面（防被头部球体吞没）、法线严格朝外 `+Y`、V 坐标正向映射（`v = 1.0 - iz * 0.5` 防五官倒置）并配合椭圆羽化 Alpha 遮罩。
   - **严禁使用 Blender 4.1+/5.x 已废弃 API**（禁止 `mesh.use_auto_smooth`、旧版 `Specular`/`Emission` 插槽）。

---

## 六、第一人称零晃动、零穿模与零空气墙工程基线

1. **零不自觉视角晃动**：默认关闭 Head-Bob（眼高恒定 `1.65m`）；`camera.rotation.order = 'YXZ'` 且每帧强制 `camera.rotation.z = 0`；默认免锁鼠画布拖拽环视 + `←/→` 转向，PointerLock 模式硬性丢弃 `|movementX| > 120 || |movementY| > 120` 异常跳变帧；上桥下坡采用 C1 连续余弦高度场与指数平滑接地。
2. **零穿模**：强制 `camera.near <= 0.08 < PLAYER_RADIUS (0.45)`；单一数据源 `worldData.js` 联动 `manifest.json` 尺寸注册碰撞体，建筑台基向下延伸 `0.6m` 防悬空；支持高度区间 `[minY, maxY]` 判定，确保城门拱洞、坊门牌楼与酒楼欢门下方畅通无阻。
3. **零空气墙与滑动防卡死**：采用 `0.15m` 子步进 + 4 次迭代 MTV 最小推出向量平滑贴墙滑动；桥梁与窄通道上的道具/摊位采用**精确旋转 OBB 碰撞体**并至少保留 `1.8m` 中央净宽供玩家与 NPC 畅行；桥梁与栈桥仅注册可见护栏碰撞并自动豁免水体阻挡；所有水缘与世界边界必须配置可见条石驳岸、木桩、城墙、牌楼或竹木栅栏实体；树木/灌木/草丛散布执行建筑占位校验保证零穿模重叠；保留 `F3` 碰撞体线框可视化调试开关。

---

## 七、自主学习三擂台实测优选方法（场景建模 · 渲染 · WebGL 压缩 · 审校红线）

以下结论均经 `self-learning-evolution` 在本机 Blender 5.3.1 / Three.js 同场景三擂台实测量化并由 `fast-scout` 盲评筛选后沉淀：

### 1. 擂台一：规整古建与庭院建模（胜出：`1B` 真实 CC0 PBR + 米制 Box UV + Bevel + WeightedNormal）
- **实测对比**（同款北宋茅舍 + 写实树石参照）：
  - **1B（Poly Haven 1K CC0 PBR + `transform_apply(scale=True)` + 米制 Box UV + `Bevel` + `WeightedNormal`）**：**7.5/10（胜出）**，988 tris / 6.90s，木椽、青石、夯土、茅草肌理与写实树石画风完全统一。
  - **1A（纯程序化节点）**：4.0/10，79 KB 极小但材质塑料/扁平感强，与写实树石严重割裂（**淘汰**）。
  - **1C（Geometry Nodes 散落低模碎石）**：5.5/10，若直接复用建筑石材贴图散落低模多面体碎石，反而生硬破坏自然感；GN 仅建议用于规则阵列或真实高精植物实例（且必须先 `RealizeInstances`）。
- **Blender 5.3.1 零黑面铁律**：必须先 `bpy.ops.object.transform_apply(scale=True)` 并显式写入米制 Box UV，再叠加 `Bevel` + `WeightedNormal`；法线贴图**严禁**接 `Generated` 坐标，必须走 `UV` 切线空间。

### 2. 擂台二：写实 + 宋画水墨混合渲染（胜出：`2A` Cycles OPTIX + AgX + Mist 合成器留白）
- **实测对比**（1280×720 完整庭院实景）：
  - **2A（Cycles OPTIX 64 samples + `AgX - Medium High Contrast` + Mist 合成器淡青灰留白）**：**8.5/10（胜出）**，**11.29s**，间接光暖润、远景地平线被 Mist 自然消融，兼顾写实质感与宋画留白。
  - **2B（Cycles + `Principled Volume` 物理体积雾）**：6.5/10，**17.01s**（慢 50%），且未能柔化远景硬地平线（**慎用**）。
  - **2C（`BLENDER_EEVEE` 实时光追 + Mist）**：5.0/10，7.71s，但背光面偏冷平，且**写实树叶 Alpha 通道在 EEVEE 下会大面积丢失**（**淘汰**）。
- **Blender 5.3.1 Compositor API 坑点**：`CompositorNodeMixRGB` 已移除，改用 `ShaderNodeMix`（`data_type = "RGBA"`, `blend_type = "MIX"`, `inputs["Factor"]`/`A`/`B`/`outputs["Result"]`）。

### 3. 擂台三：WebGL (Three.js) 资产压缩与无损校验（胜出：`3C` glTF-Transform WebP + meshopt）
- **实测对比**（`Player_ModernMale.glb` 23.3 MB，84 骨骼 + 98 表情 Shape Keys）：
  - **3C（`npx @gltf-transform/cli optimize in.glb out.glb --texture-compress webp --texture-size 1024 --compress meshopt`）**：降至 **1.40 MB（压缩率 94.0%）**，且经 Blender 重导入实测 **84 骨骼与 98 个表情 Shape Keys 100% 完整保留**（Three.js 需注册 `MeshoptDecoder`）。
  - **3B（Blender 原生 WebP + Draco）**：仅压缩 **6.3%**（21.8 MB），因未自动缩放 2K/4K 贴图（**淘汰**）。

### 4. 强化版 3D 成品审校红线（防漏审）
- **跨资产画风一致性**：建筑贴图与粗糙度必须与周围树木/人物同量级，禁止纯色积木配写实贴图；
- **骨骼与动作适配性**：严禁对未知骨骼朝向盲目硬编码欧拉角旋转（会导致手臂/肩部拧曲），优先使用 `THREE.AnimationMixer` 原生动作或整身礼貌微躬；
- **零自建人体几何体**：严禁用基础几何体拼凑人体部件（包括第一人称手袖），统一使用真实带贴图/骨骼人物 `.glb` 或过肩双人镜头。

### 5. 带骨骼多实例与跨源画风工程基线
- **Three.js 多实例克隆铁律**：复制多个带骨骼的人物/动物实例**必须使用 `SkeletonUtils.clone(gltf.scene)`**（严禁 `source.clone()` 导致共享骨架破坏蒙皮或模型消失）。
- **静态服务防缓存**：热更新 `.glb` 时必须在加载 URL 附加版本号查询串（如 `?v=20261221`），避免浏览器 HTTP 缓存旧模型。
- **带骨骼动画模型精准接地（防半空漂浮/尺码失真）**：`THREE.Box3().setFromObject()` 会忽略 GPU 蒙皮，读到静态 T-Pose/Rest-Pose！加载含骨骼动画模型后，**必须先执行 `mixer.update(0); model.updateWorldMatrix(true, true);`**，再遍历 `SkinnedMesh` 顶点调用 `boneTransform(i, v)` / `getVertexPosition(i, v)` 计算真实第 0 帧包围盒来对齐 `min.y` 与缩放。
- **参考图锁定 + Hill-Climb 视觉闭环 + 内置 Debug 滑块**：开工前先锁定唯一视觉参考图/色卡；场景内预置可折叠 Debug 滑块（光照/雾效/水墨/移速）实时调手感；每轮迭代用新只读子 Agent 对照参考图跑截屏盲评闭环（Hill-Climb），直到无明显瑕疵。
- **glTF 4-Bone 硬限制与安全统一画风**：导出带骨 `.glb` 前必做 `Limit Total (4)` + `Normalize All` + `export_all_influences=False`；跨源画风统一优先用 `Roughness >= 0.78` + `Metallic = 0` 消去塑料高光，**严禁**对人物共用贴图直接去饱和，统一调色放在 ToneMapping 之后。
- **反毛坯房场景硬标准与交付门禁**：严禁用纯色 `BoxGeometry` 充当河岸地形或仅摆 1–2 棵草敷衍；水景必配连续起伏贴图地形、青石驳岸、真实平面镜面反射水面（`WebGLRenderTarget`）与密集立体草木；**盲评未获 `VERDICT: PASS` 前绝不向用户交付**。

### 6. Blender 三视图概念锚点 + 外部 Codex & Claude 双审 10 分倒扣制闭环（无低轮数上限）
- **Step 1（三视图审核 + 专属贴图生成）**：先生成 **Blender 渲染风格 3D 概念图 + 正交三视图**（正/侧/背或顶 + 3/4 透视）并给用户审核确认后再动工；**专属古风/特定时代材质（如宋代青瓦、青砖、斑驳白灰墙）优先通过 Google Flow（`visual-artist`）生成无缝贴图**，禁止拿欧美石板瓦或程序化假砖硬凑。
- **Step 2（照图建模 + 外部 Codex & Claude 双审 10 分倒扣制）**：照图建模并渲染同布局 4 视图（`Cycles` + 阴影捕捉地面），**交由外部 Codex（`codex exec -i`）与外部 Claude（`claude.exe -p`）双裁判并行打分**（禁止用轻量 `fast-scout` 拍脑袋给分）。先逐一列出正/侧/背/3-4 四视图全部可见差异，再从 `10.0` 分按规则倒扣（漏掉/错位一根可见梁柱或门窗 `-0.5`；屋顶/主体比例偏差 `-1.0~1.5`；贴图穿帮/无做旧 `-1.0~2.0`；任何穿模/悬空件总分封顶 `6.5`）。**最终得分取 Codex 与 Claude 两裁判的平均值（常规建筑平均分 `>= 8.5`、核心地标平均分 `>= 9.0` 方可通过，严禁擅自设置 3~4 轮极低上限提前收口）**。
- **Step 3（停滞联网学习）**：当新一轮分数**停滞（`Δ <= 0.3`）或倒退**时，停止盲调参数，立即联网搜索对应 Blender `bpy`/雕刻/材质技法学习后再重跑。
- **Step 4（先提修改意见再删废品铁律）**：迭代期临时 `.glb` 严禁直接写入正式 `models/` 或 `<ASSET_LIBRARY_DIR>\`；**保留 `bpy` 脚本与贴图增量微调**（中段调参可用 `512px/32spp` 快渲提速，终审再切高清），打分未达标（平均分 `< 8.5` / 地标 `< 9.0`）时，**必须先完整输出 Codex 与 Claude 同步给出的扣分明细与具体修改意见**，随后由 `dual_judge_score.py --glb` 自动删除该轮废品 `.glb`、废品参考图/三视图、废品贴图及旧轮次废弃渲染图，彻底杜绝任何废品被误复用。
- **Step 5（纯 `bpy` 适用边界与量化轮廓对齐实测）**：
  - **适用边界**：规整古建/硬表面（北宋民居 R21 `8.60/10.0`）非常适合纯 `bpy` + 三视图闭环；有机生物/动物若依赖 Cycles 渲染专用毛丝（导出 `.glb` 会被剔除），网页实时裸模无感且写实评分易卡在 `~7.8/10.0`，正式项目动物/人物默认走开源库或混元 3D，研究向生物建模需改用 Normal/AO 烘焙或低模 Hair Cards。
  - **量化轮廓对齐**：多轮调参出现比例来回震荡时，先用 `PIL + numpy` 测量四视图轮廓 IoU 与像素误差（实测侧视图 IoU 从 `87.43%` 跃升至 `96.19%`），再精准改参。
- **Step 6（MPFB2 参数化人模 + 无头布料模拟 + 参考图正交 UV 投影实测经验）**：
  - **MPFB2 无头参数化人模与手部解剖**：在 Blender 5.3.1 中通过 `addon_utils.enable("bl_ext.blender_org.mpfb", default_set=True)` 无头调用 `HumanService` / `TargetService` 生成东亚女性等真实解剖基底（注意：**严禁**在启用前调用 `read_factory_settings(use_empty=True)` 清空扩展注册，改用遍历删除场景对象）；读取原生骨骼权重摆姿（如 15° A-Pose）+ 手腕中心比例微缩（`0.92×`）+ 独立指甲材质槽与 `SUBSURF`，即可彻底解决纯数学手部僵硬问题。
  - **动物爪部同源平替**：MPFB2 仅覆盖人类，动物（如老鼠）爪子可采用 CC0 开源解剖基底 + 权重摆姿，或在纯 `bpy` 中用 `BMesh` 从单一连续掌垫挤出带指节起伏的细趾 + 独立指甲材质槽 + `Subsurf` 平滑。
  - **无头布料物理模拟烘焙（Cloth Sim）**：给身体加 `COLLISION`，给服装设 `Pin` 顶点固定组（固定肩背/腋下/领口/裙腰防撕裂穿模），循环 `scene.frame_set(1..25)` 后通过 `bpy.context.temp_override(scene=scene, active_object=obj, modifier=mod)` + `bpy.ops.object.modifier_apply(...)` 固化形态，再加 `SOLIDIFY` 与内层皮肤 `MASK` 遮罩实现零穿模。
  - **参考图正交 UV 投影贴图（人脸/毛色通用提分法）**：从已审核四视图参考图中裁剪正脸或正侧面区域，边缘经椭圆羽化无缝融入脸颊/底色均值后，通过平面正交 UV 投影贴到 MPFB2 人脸或动物裸模上，兼顾 Cycles 写实度与 Three.js `.glb` 实时观感（弥补 `.glb` 导出丢失渲染毛丝的短板）。
  - **写实人物纯 `bpy` 天花板与混元 3D 路由铁律（R15–R29 实测沉淀）**：即使接入 MPFB2 素体 + 53 骨 `game_engine` 骨架 + CC0 头发 + Cloth Sim 迭代 29 轮，纯代码 `bpy` 写实人物在面部微雕、发量/发际线与自然衣褶上仍稳定卡在 `6.5–7.2/10`。**以后所有写实人物与生物建模默认直接走混元 3D（单张正面图）或开源带骨资产库**，`bpy` 专注规整建筑、道具与后期清废/绑骨管线。
  - **衣物绑骨防粘连与 Three.js 动作工程要点**：
    1. 领口下方严禁将胸背皮肤裁成单层空壳，应保留完整封闭上躯干并向内微收 `2–4mm`；
    2. `DATA_TRANSFER` 投射权重时必须隔离供体：衣袖供体剔除 `pelvis/spine_*` 躯干骨，躯干衣物供体剔除 `upperarm/lowerarm/hand/finger*` 手臂骨并归一化，彻底消除袖子粘连；
    3. 头发 Alpha 导出 glTF 须将 `TEX_IMAGE.Alpha` 直连 `BSDF.Alpha`（禁用 `ShaderNodeMath(ROUND)`），修剪下垂发尾按空间坐标而非连通块误删头皮；
    4. Three.js 驱动未知朝向骨骼须用世界坐标轴转换（`poseBoneWorld`），严禁盲写局部欧拉角导致手臂向后反折；
    5. 评分图应附带第 5 格动作图（如前向挥手 + `Smile`），并在 `dual_judge_score.py` 中纳入骨骼变形扣分项；Windows PowerShell 调用 `codex exec` 须通过标准输入管道传参（`$prompt | codex exec ... -`）防止卡死。
  - **AI 单网格穿衣人物（混元 3D 等）绑骨 SOP 与 Codex + Claude 4 动作双审门禁**：
    1. 先 `Merge by Distance (0.0001m)` + 清理非流形 + `Apply All Transforms`，并按目标网格实测关节点精确缩放对齐 `rig + donor`（严禁未缩放直接 `DATA_TRANSFER` 导致肩肘腕错位）；
    2. 袖子/躯干权重沿完整肩峰腋窝线隔离（严禁中途跳过），肩帽留 `4–5cm` 平滑过渡，长裙平滑混合 `pelvis/thigh/calf`（离线可叠 `Corrective Smooth (Preserve Volume)`）；
    3. **严禁手写 JS 假动作（2 轮止损）**：在 Three.js 中**严禁**用 `Math.sin` / 欧拉角 / 数学瞄准公式硬掰人物挥手、手指屈伸等复杂动作（极易导致肘部拧塌与手势畸变，连续 2 轮不达标立即止损），必须使用 **Mixamo / AccuRIG 自动绑骨 + 真实动捕片段（`THREE.AnimationMixer`）**；绑骨后须渲染 4 动作质检图（`Rest / Wave / Walk / Nod`）并在浏览器 WebGL（`viewer.html`）实测截屏，交由 `dual_judge_score.py --rubric rig` 接受 **外部 Codex + 外部 Claude 双裁判 10 分倒扣制审核**（`>= 8.5/10` 方可通过）。
  - **Blender 5.3.1 动作槽 API 与导出回读双态门禁（吸收自 `EL4CTEO/blender-skills` 源码拆解）**：
    1. **Action Slot / Channelbag 标准写法**：严禁硬编码 `act.layers[0].strips[0].channelbags[0]`，改用 `from bpy_extras import anim_utils` 的 `action_ensure_channelbag_for_slot(ad.action, ad.action_slot)`（只读检视用 `action_get_channelbag_for_slot`）与 `bag.fcurves.ensure(...)`；写关键帧前必须先调 `scene.frame_set(frame)`，多槽 NLA 显式指定 `strip.action_slot`，5.3.1 旋转模式转换可用 `pose_bone.convert_rotation_mode("QUATERNION", bake=False)`；
    2. **`ok` / `pass` 双态分离 + 导出回读验收（Round-Trip）**：质检脚本必须区分执行状态 `ok` 与验收通过 `pass`（`--require-pass` 未通过退出码 `3`）；导出 `.glb` 后须在空场景重新导入核验面数、UV、尺寸与评估网格/关节偏差（如对比导出肘部与源模型首帧偏差），不轻信单向导出日志；
    3. **分模式诊断出图**：排查轮廓用 `solid`、拓扑用 `wire`、分件边界用 `random`、贴图对位用 `material`，最终光影必须在真实 Cycles/WebGL 渲染中复核（Workbench 不评估完整着色器）。
  - **Agensi 高分免费 3D Skill 吸收沉淀（`Concept to 3D Character` / `Three.js Motion Orchestration` / `Anime Character Studio`）**：
    1. **GLB 回读按空间坐标焊接查破洞**：glTF 导入会沿 UV/材质缝拆裂顶点，统计开放边界边前必须先按 3D 坐标焊接（position-weld），避免将正常 UV 接缝误报为网格破洞；
    2. **Three.js 动作平滑与性能优化**：切换动作统一 `0.35s crossFadeTo`，单次动作设 `clampWhenFinished = true`，呼吸等微动用 `THREE.AdditiveAnimationBlendMode` 叠加；加载后调用一次 `clip.optimize()` 清理冗余关键帧，并在角色出视锥时暂停 `mixer.update(dt)`；
    3. **留出角验证（Held-out Angle）与双向转盘**：建模参考 30°/60° 时留出 45° 角专做验收，防止局部视角过拟合导致斜角脸塌或远眼穿帮；转盘正反双向播放查不对称跳变。
  - **MCP Market / `skills.sh` 吸收沉淀（`conceptual-smooth-rigging` / `awesome-gamedev-agent-skills`）**：
    1. **最难交互前置切片验证**：新角色或复杂动作先做最易穿模/塌陷的 4–8 秒（或极限关节帧）并用真实生产骨架 + 无剪辑揭示视角做视觉+技术双判，再做第二动作交叉复核，通过后再扩全流程；
    2. **改网格前先解耦相机、姿态与体形**：单视角怪异或高光发僵时，先分离排查相机透视、姿态角度、法线/材质与几何体形（并明确区分 `requested / observed / inferred / authored` 四类属性来源），不盲目重切衣物；
    3. **最小路由原则（Router-first）**：多技能协同优先按任务路由到最小必要子技能，避免无关上下文污染。


### 零件匹配与挂载点几何实测规范 (Attachment & Socket Matching)
1. **挂载坐标必须实测母体 AABB，严禁凭空猜测**：挂件（灯笼、招牌、壁灯、武器等）安装前，必须先查询母体对应零件的世界包围盒（墙面深度、门柱位置、屋檐底缘），确保支架嵌入母体且挂件本体与屋檐、墙面保持物理净空。
2. **Blender 导出枢轴必须 `view_layer.update()` + `assert` 校验**：修改父级或变换后必须显式调用 `bpy.context.view_layer.update()`（或直接变换网格顶点），并在导出前 `assert` 最终 AABB 符合枢轴约定（如悬挂件 `abs(max_z) < 0.002` 且 `min_z < 0`）。
3. **带细长挂绳/流苏/天线的道具按“视觉主体”定尺**：严禁拿包含挂绳和流苏的总高度去定尺；必须按视觉主体（如灯笼灯球直径 `0.32–0.36m`）计算缩放比。
4. **必须近景特写验收**：除全景图外，必须渲染挂件近景特写图，肉眼确认支架贴合、无穿模且尺度自然。
