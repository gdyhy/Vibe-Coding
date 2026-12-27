<div align="center">

# Vibe Coding Test

**个人 AI Vibe Coding · Three.js 离线渲染 · Blender `bpy` 自动化建模 · 多模型协同研究沙盒**

![Three.js](https://img.shields.io/badge/Three.js-0.170.0%20Offline-000000?style=flat-square&logo=three.js)
![Blender](https://img.shields.io/badge/Blender-5.3.1%20Headless%20bpy-EA7600?style=flat-square&logo=blender)
![Workflow](https://img.shields.io/badge/Multi--Agent-Codex%20%2B%20OpenCode%20%2B%20Flow-2563EB?style=flat-square)
![Status](https://img.shields.io/badge/Status-Active%20Research-16A34A?style=flat-square)

[实景预览](#实景预览) · [核心模块](#核心模块) · [技术栈与架构](#技术栈与架构) · [目录结构](#目录结构) · [快速开始](#快速开始) · [资产与实验清单](#资产与实验清单) · [研究结论与路线图](#研究结论与路线图)

</div>

---

## 项目定位

**Vibe Coding Test** 是一个用于个人研究 **AI 辅助 3D 内容生产与 WebGL 实时渲染** 的综合实验仓库，重点探索：

- **多模型协同工程**：外部 Codex（主力建模/评分）、国产 `opencode`（MiniMax / DeepSeek）、Google Flow（2K 无缝贴图与三视图概念锚点）以及浏览器真机自动化验收；
- **Blender 5.x 无头 `bpy` 闭环**：三视图概念锚点 → 程序化/细分建模 → 10 分倒扣制视觉质检 → 自动清废与 `.glb` 导出；
- **Three.js 全离线 WebGL 场景**：零外部 CDN 依赖（本地 `vendor/three/`），包含水墨/写实双画风主场景底座与多个独立实验子项目。

---

## 实景预览

| 主场景底座（纯自然地形/水体/林木/山石） | 北宋民居 R21（`8.60 / 10.0`） | 北宋民居风格老鼠 R21（轮廓 IoU `94.7%`） |
| :---: | :---: | :---: |
| ![主场景底座](renders/part1_overview.png) | ![北宋民居 R21](experiments/blender_3view_lab/out/song_house_r21.png) | ![老鼠 R21](experiments/blender_3view_lab/out_mouse/mouse_r21.png) |

---

## 核心模块

1. **主场景底座（根目录 `index.html` + `src/`）**
   - 原《清明上河图》测试场景已清理为**纯自然场景底座**：仅保留起伏地形、镜面水体、晨雾/正午/暮色光照、树木、草丛蕨类、山石与基础道具（建筑、生物与人物模型已全部移除）。
2. **集中实验区（`experiments/`）**
   - **统一入口**：`experiments/index.html`
   - **`blender_3view_lab/`**：Blender 三视图建模与评分闭环实验室（含 `song_house.glb` R21、`mouse.glb` R21、Google Flow 2K PBR 贴图与离线 Three.js 预览器 `viewer.html`）。
   - **`song_courtyard/`**：宋韵水榭茶坊临水小品场景测试（工笔 / 写实 / 暮色三画风切换）。
   - **`rolly_cheese/`**：独立 3D 物理跑酷测试小游戏（`Rolly Cheese · 奶酪大冒险`）。

---

## 技术栈与架构

| 层级 | 技术选型 | 说明 |
| :--- | :--- | :--- |
| **前端 3D 引擎** | `Three.js 0.170.0`（离线 ES Module） | 本地托管于 `vendor/three/`，免 CDN 失败 |
| **离线建模与烘焙** | `Blender 5.3.1`（`bpy` 无头 CLI） | Cycles 渲染四视图、Box UV、GLB 导出 |
| **贴图与概念图** | `Google Flow` + `PIL / NumPy` | 2K 漫反射贴图 + Sobel 法线/粗糙度烘焙 |
| **自动化质检** | `dual_judge_score.py` + 浏览器真机 | 10 分倒扣制打分、自动清废、0 报错/0 404 门禁 |

```mermaid
flowchart LR
    A["Google Flow 概念三视图 + 2K 贴图"] --> B["Blender 5.3.1 bpy 建模"]
    B --> C["Cycles 四视图渲染 + GLB 导出"]
    C --> D["外部裁判 10 分倒扣制评分"]
    D -->|"< 8.5 自动删废品并反馈"| B
    D -->|">= 8.5 达标"| E["Three.js 离线预览 + 浏览器真机验收"]
```

---

## 目录结构

```text
Vibe Coding Test/
├── index.html                  # 主场景入口（纯自然地形/水体/林木/山石底座）
├── style.css                   # 主场景样式与 HUD
├── src/                        # 主场景源码（地形、水墨着色器、第一人称漫游）
├── models/                     # 主场景静态资产（Tree_*, Foliage_*, Rock_*, Prop_*）
├── vendor/three/               # 本地离线 Three.js 0.170.0 ES Modules
├── experiments/                # 【集中实验与测试产物区】
│   ├── index.html              # 实验产物统一导航页
│   ├── blender_3view_lab/      # Blender 三视图建模闭环实验（民居 R21 / 老鼠 R21）
│   ├── song_courtyard/         # 宋韵水榭茶坊测试场景
│   └── rolly_cheese/           # 3D 物理跑酷测试小游戏
├── tools/                      # Blender 资产构建与辅助脚本
└── renders/                    # 历史参考截图
```

---

## 快速开始

在仓库根目录启动本地静态服务（Windows PowerShell）：

```powershell
python -m http.server 8765 --bind 127.0.0.1
```

随后在浏览器中访问：
- **实验产物总览**：http://127.0.0.1:8765/experiments/
- **三维模型交互预览（民居 / 老鼠）**：http://127.0.0.1:8765/experiments/blender_3view_lab/viewer.html?model=house （或 `?model=mouse`）
- **主场景底座**：http://127.0.0.1:8765/index.html

---

## 资产与实验清单

<details>
<summary>点击展开：主场景保留资产清单（models/manifest.json）</summary>

- **树木**：`Tree_Broadleaf_01.glb`、`Tree_Broadleaf_02.glb`、`Tree_DeadTrunk_01.glb`、`Tree_Pine_01.glb`
- **植被**：`Foliage_Fern_01.glb`、`Foliage_Grass_01.glb`
- **山石**：`Rock_Boulder_01.glb`
- **道具**：`Prop_GrainSack.glb`、`Prop_StallUmbrella.glb`、`Prop_StoneWell.glb`、`Prop_Table.glb`、`Prop_WineJar.glb`

</details>

---

## 研究结论与路线图

- **已验证结论**：
  - **规整古建/硬表面**：纯 `bpy` + 三视图闭环非常有效（北宋民居 R21 达 `8.60 / 10.0`）。
  - **有机生物/动物**：纯 `bpy` 代码法存在肌理与毛发导出瓶颈（Cycles 渲染毛丝无法直接进入 `.glb`），正式项目优先采用开源精选库或混元 3D，研究向可继续探索 Normal/AO 烘焙与 Hair Cards。
- **后续方向**：
  - 接入更稳定的外部 Claude 评测通道；
  - 在 `experiments/blender_3view_lab` 中继续研究生物毛发贴图烘焙与低模毛片导出。
