<div align="center">

<a name="readme-top"></a>

<h1>《清明上河图 · 第一卷：汴京春晓》</h1>

<p>
  基于 <strong>Three.js + Blender (<code>bpy</code>)</strong> 构建的第一人称写实水墨融合 3D 交互长卷<br />
  附带独立展示场景：<strong>《宋韵水榭茶坊》（<code>song_courtyard/</code>）</strong>
</p>

<p>
  <a href="https://threejs.org/"><img src="https://img.shields.io/badge/Three.js-ESM-000000?style=flat-square&logo=threedotjs&logoColor=white" alt="Three.js" /></a>
  <a href="https://www.blender.org/"><img src="https://img.shields.io/badge/Blender-bpy%20Pipeline-F5792A?style=flat-square&logo=blender&logoColor=white" alt="Blender bpy" /></a>
  <a href="https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API"><img src="https://img.shields.io/badge/WebGL-2.0-990000?style=flat-square&logo=webgl&logoColor=white" alt="WebGL 2" /></a>
  <a href="https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Modules"><img src="https://img.shields.io/badge/JavaScript-ES%20Modules-F7DF1E?style=flat-square&logo=javascript&logoColor=black" alt="ES Modules" /></a>
  <a href="https://github.com/gdyhy/Vibe-Coding/stargazers"><img src="https://img.shields.io/github/stars/gdyhy/Vibe-Coding?style=flat-square&logo=github&color=blue" alt="GitHub Stars" /></a>
  <a href="https://github.com/gdyhy/Vibe-Coding/commits/main"><img src="https://img.shields.io/github/last-commit/gdyhy/Vibe-Coding?style=flat-square&color=brightgreen" alt="Last Commit" /></a>
</p>

<p>
  <a href="#-效果预览">效果预览</a> ·
  <a href="#-核心特性">核心特性</a> ·
  <a href="#-第一卷分区与人物志">剧情与人物</a> ·
  <a href="#%EF%B8%8F-技术架构与目录结构">技术架构</a> ·
  <a href="#-快速开始">快速开始</a> ·
  <a href="#-3d-资产管线与大模型说明">资产管线</a> ·
  <a href="#%EF%B8%8F-五卷开发路线图">路线图</a>
</p>

<img src="renders/part1_overview.png" width="90%" alt="汴京春晓全景" />

</div>

---

## 📸 效果预览

<div align="center">
  <table>
    <tr>
      <td align="center" width="50%">
        <b>开场卷首与五卷章节入口</b><br />
        <img src="renders/part1_intro.png" width="100%" alt="开场卷首" />
      </td>
      <td align="center" width="50%">
        <b>宋代画卷居中展开入画过场</b><br />
        <img src="renders/part1_scroll_unroll.png" width="100%" alt="画卷展开" />
      </td>
    </tr>
    <tr>
      <td align="center" width="50%">
        <b>第一卷 · 汴京春晓写实水墨全景</b><br />
        <img src="renders/part1_overview.png" width="100%" alt="汴京春晓全景" />
      </td>
      <td align="center" width="50%">
        <b>第三人称视角 NPC 交互与表情动作</b><br />
        <img src="renders/part1_npc_dialogue.png" width="100%" alt="NPC 对话交互" />
      </td>
    </tr>
  </table>
</div>

---

## ✨ 核心特性

### 主场景：《清明上河图 · 第一卷：汴京春晓》
- **写实 PBR + 工笔水墨着色器**：通过 `src/world/inkShader.js` 注入自定义着色器，支持在 HUD 中实时调节水墨浓淡与晨昏时辰，兼顾写实光影与宋代青绿/水墨意境。
- **宋代画卷展开入画过场**：点击入画后，画面中央展开宋代卷轴过场，随后无缝切入 3D 汴京东郊世界。
- **第一人称漫游 & 第三人称对话**：平时以第一人称自由漫游（`src/player/firstPersonController.js`），靠近 NPC 按 `E` 触发对话时自动切换至第三人称构图镜头，玩家与 NPC 均会配合台词做出拱手、交谈、作别等骨骼动作与表情变化（`src/npc/expressions.js`、`src/npc/npcSystem.js`）。
- **骨骼动画与动物生态**：引入带骨骼动画的牛、驴、狗、猫、大鹅模型，配合 `vendor/three/utils/SkeletonUtils.js` 实现多实例安全复用与帧 0 贴地校准。
- **实时调试面板（`F2`）**：支持在线调节雾效浓度、太阳高度角、相机 FOV 与移动速度，无需刷新即可实时预览效果。

### 独立展示场景：《宋韵水榭茶坊》（`song_courtyard/`）
- **后处理渲染管线**：基于 `EffectComposer` + `RenderPass` + `UnrealBloomPass` + `OutputPass`，启用 `ACESFilmicToneMapping` 电影级色调映射。
- **自定义宋代工笔片段着色器**：对材质 `onBeforeCompile` 注入工笔宣纸颗粒与墨韵混合，呈现温润典雅的宋代庭院氛围。
- **4 层青绿山水全景天空盒**：动态绘制 `4096 × 768` 四层远山青绿全景，与水榭、拱桥、阔叶林及山石植被融为一体。

---

## 📜 第一卷分区与人物志

### 场景分区（`PART1_ZONES`）

| 分区编号 | 分区名称 | 坐标区间 | 场景风貌 |
| :--- | :--- | :--- | :--- |
| `1A` | **疏林浅汊** | `146 ~ 185` | 东郊疏林、浅水草汊与早春泥路 |
| `1B` | **东郊茅舍** | `128 ~ 146` | 宋代茅舍院落、石井与农家生活 |
| `1C` | **驮炭驴队与溪桥** | `104 ~ 128` | 木构溪桥、赴考书生与驮炭驴队 |
| `1D` | **郊村路市与小酒铺** | `85 ~ 104` | 村店酒旗、酒坛桌案与郊村路市 |

### 可交互人物（`PART1_NPCS`）

| 人物 | 模型 | 所在位置 | 剧情与交互亮点 |
| :--- | :--- | :--- | :--- |
| **柳老丈** | `NPC_VillageElder` | 疏林浅汊 (`x: 176`) | 指引通往东京城的方向，托玩家向井旁二娘打听炊饼之事 |
| **柳二娘** | `NPC_HanfuLady` | 东郊茅舍 (`x: 139`) | 井旁打水，讲述清明插柳习俗并提醒溪桥礼让驮炭驴队 |
| **石书生** | `NPC_Scholar` | 溪桥东侧 (`x: 120`) | 赴京赶考的书生石子敬，托玩家向桥西九娘留一盏姜茶 |
| **村店掌柜娘子·九娘** | `NPC_RedDressLady` | 郊村小酒铺 (`x: 94`) | 招呼客官歇脚吃茶，讲述往西便是汴河帆樯盛景 |

---

## 🏗️ 技术架构与目录结构

### 技术栈

| 领域 | 技术方案 |
| :--- | :--- |
| **3D 引擎** | Three.js (原生 ES Modules，零构建工具直接运行) |
| **渲染与后处理** | `WebGLRenderer`、`EffectComposer`、`UnrealBloomPass`、`ACESFilmicToneMapping`、自定义 GLSL |
| **3D 资产管线** | Blender (`bpy`) 无头脚本生成 + 开源 `.glb` 骨骼/贴图规范化 |
| **前端界面** | 原生 HTML5 / CSS3（卷轴展开动画、宋风 HUD、F2 调试面板） |

### 资产与渲染管线

```mermaid
flowchart LR
    A["Blender bpy 脚本 (tools/*.py)"] --> C["models/*.glb + manifest.json"]
    B["开源骨骼/贴图资产"] --> C
    C --> D["src/world + src/npc + src/player"]
    D --> E["Three.js WebGL + 水墨着色器"]
```

### 目录结构

```text
.
├── index.html                  # 主场景入口
├── style.css                   # 主场景样式与画卷展开动画
├── spring.png                  # 卷首背景图
├── src/
│   ├── main.js                 # 主循环、渲染器、F2 调试与章节调度
│   ├── world/
│   │   ├── terrain.js          # 地形高度与水系构建
│   │   ├── inkShader.js        # 水墨着色器、时辰与雾效控制
│   │   └── part1Scene.js       # 第一卷场景、建筑、植被与动物装配
│   ├── npc/
│   │   ├── npcSystem.js        # NPC 加载、骨骼动画与交互触发
│   │   └── expressions.js      # NPC 对话表情与动作控制
│   ├── player/
│   │   └── firstPersonController.js  # 第一人称漫游与第三人称对话镜头
│   ├── story/
│   │   └── part1Dialogues.js   # 五卷章节列表、第一卷分区与对话剧本
│   └── ui/
│       └── hud.js              # HUD、画卷展开动画与调试面板 UI
├── models/
│   └── manifest.json           # 27 个模型资产清单（.glb 文件本地存放）
├── tools/                      # Blender (bpy) 建筑/人物生成与规范化脚本
├── vendor/three/utils/         # Three.js 扩展工具（SkeletonUtils.js）
├── renders/                    # 场景渲染与预览截图
└── song_courtyard/             # 宋韵水榭茶坊独立展示场景
    ├── index.html
    ├── style.css
    ├── main.js
    └── tools/
        └── build_pavilion_assets.py
```

---

## 🚀 快速开始

本项目采用原生 **ES Modules**，无需 `npm install` 或打包构建，在项目根目录启动任意本地静态 HTTP 服务即可运行：

```powershell
# 方式一：使用 Python 内置静态服务器（推荐）
python -m http.server 8765 --bind 127.0.0.1

# 方式二：使用 Node.js serve
npx serve -l 8765 .
```

启动后在浏览器中访问：
- **《清明上河图 · 第一卷：汴京春晓》**：`http://127.0.0.1:8765/`
- **《宋韵水榭茶坊》**：`http://127.0.0.1:8765/song_courtyard/`

## 🎮 操作指南

| 按键 / 交互 | 功能说明 |
| :--- | :--- |
| **点击「入画」** | 展开宋代画卷过场，进入第一卷场景 |
| **`W` `A` `S` `D`** | 前后左右移动 |
| **鼠标移动** | 控制第一人称视角 |
| **`E`** | 靠近 NPC 时按 `E` 开始或推进对话 |
| **`F2`** | 打开 / 关闭实时调试面板（雾效、太阳高度角、FOV、移动速度） |
| **右上角 HUD** | 切换水墨浓度、晨昏时辰与章节视图 |

---

## 📦 3D 资产管线与大模型说明

- 本项目的 `.glb` 模型资产总计约 **878 MB**（其中单文件 `models/Tree_Pine_01.glb` 达 **535 MB**，超出 GitHub 单文件 100 MB 的硬性限制），因此已在 `.gitignore` 中忽略 `*.glb`，模型文件仅保留在本地。
- 建筑类 `.glb` 模型可通过 Blender 无头命令行重新生成，例如：

```powershell
blender -b -P tools/build_song_village_archway.py
blender -b -P song_courtyard/tools/build_pavilion_assets.py
```

<details>
<summary>展开查看 27 个模型资产清单（models/manifest.json）</summary>

| 分类 | 模型键名 | 文件名 |
| :--- | :--- | :--- |
| **建筑** | `Arch_SongCottage` / `Arch_VillageGate` / `Arch_VillageShop` / `Arch_WoodenFootbridge` | `Arch_SongCottage.glb`、`Arch_VillageGate.glb`、`Arch_VillageShop.glb`、`Arch_WoodenFootbridge.glb` |
| **人物** | `Player_ModernMale` / `NPC_VillageElder` / `NPC_HanfuLady` / `NPC_HanfuHead` / `NPC_Scholar` / `NPC_RedDressLady` | `Player_ModernMale.glb`、`NPC_VillageElder.glb`、`NPC_HanfuLady.glb`、`NPC_HanfuHead.glb`、`NPC_Scholar.glb`、`NPC_RedDressLady.glb` |
| **动物** | `Animal_Ox_01` / `Animal_Donkey_01` / `Animal_Dog_01` / `Animal_Cat_01` / `Animal_Goose_01` | `Animal_Ox_01.glb`、`Animal_Donkey_01.glb`、`Animal_Dog_01.glb`、`Animal_Cat_01.glb`、`Animal_Goose_01.glb` |
| **植被山石** | `Tree_Pine_01` / `Tree_Broadleaf_01` / `Tree_Broadleaf_02` / `Tree_DeadTrunk_01` / `Foliage_Grass_01` / `Foliage_Fern_01` / `Rock_Boulder_01` | `Tree_Pine_01.glb`、`Tree_Broadleaf_01.glb`、`Tree_Broadleaf_02.glb`、`Tree_DeadTrunk_01.glb`、`Foliage_Grass_01.glb`、`Foliage_Fern_01.glb`、`Rock_Boulder_01.glb` |
| **道具** | `Prop_StoneWell` / `Prop_WineJar` / `Prop_GrainSack` / `Prop_StallUmbrella` / `Prop_Table` | `Prop_StoneWell.glb`、`Prop_WineJar.glb`、`Prop_GrainSack.glb`、`Prop_StallUmbrella.glb`、`Prop_Table.glb` |

</details>

---

## ⚡ 渲染与工程优化

- **像素比封顶**：`renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5))`，兼顾高分屏清晰度与 WebGL 帧率。
- **按需阴影更新**：`renderer.shadowMap.autoUpdate = false`，仅在初始化及切换时辰时刷新阴影贴图。
- **骨骼实例安全复用**：通过 `SkeletonUtils.clone` 克隆带骨骼动物与 NPC，避免多实例共享同一骨架矩阵。
- **统一材质粗糙度**：仅对场景材质做粗糙度与水墨混合统一，避免对人物肤色去饱和。

---

## 🗺️ 五卷开发路线图

- [x] **第一卷：汴京春晓**（完成 4 个分区、4 位 NPC 剧情、5 类动物与水墨着色器）
- [x] **独立展厅：宋韵水榭茶坊**（`song_courtyard/` 后处理与青绿山水全景）
- [ ] **第二卷：汴河漕运**
- [ ] **第三卷：虹桥盛景**
- [ ] **第四卷：城门内外**
- [ ] **第五卷：市井繁华**

---

## 🙏 致谢

- [Three.js](https://threejs.org/) 及其社区示例与 `SkeletonUtils`
- [Blender](https://www.blender.org/) Python (`bpy`) 自动化建模生态
- 北宋张择端《清明上河图》历史文化灵感

<p align="right">(<a href="#readme-top">返回顶部</a>)</p>
