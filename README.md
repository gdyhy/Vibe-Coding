<div align="center">

# Vibe Coding · Codex Skills & Experience Kit

**Drop-in AI Agent Skills & Experience Memory for Codex · Automated Blender `bpy`, Hunyuan3D, Mixamo Rigging & Offline Three.js**

**开箱即用的 Codex 方法论 Skill 套装 + 实战经验记忆库（3D 自动化建模 · 绑骨门禁 · Three.js 离线渲染）**

[![Download Kit](https://img.shields.io/badge/Download-codex--skills--kit.zip-16A34A?style=flat-square&logo=github)](https://github.com/gdyhy/Vibe-Coding/raw/main/codex-skills-kit.zip)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](./LICENSE)
![Codex](https://img.shields.io/badge/Codex-Drop--in%20Skills-2563EB?style=flat-square)
![Blender](https://img.shields.io/badge/Blender-5.x%20Headless%20bpy-EA7600?style=flat-square&logo=blender)
![Three.js](https://img.shields.io/badge/Three.js-0.170.0%20Offline-000000?style=flat-square&logo=three.js)

[One-Click Install / 一键安装](#one-click-install--一键下载安装) · [Skills & Memory / 核心方法论](#skills--experience-memory--核心方法论清单) · [Workflow / 闭环工作流](#closed-loop-workflow--闭环工作流) · [3D Showcases / 效果展示](#3d-showcases--效果展示3-个开源模型) · [Daily Radar / 每日情报榜](./docs/RADAR_REPORT.md)

</div>

> [!IMPORTANT]
> **What is this repo? / 这个仓库是干嘛用的？**
> This repository open-sources a **ready-to-use bundle of Codex methodology Skills + distilled engineering experience memory** (covering automated Blender `bpy` modeling, Hunyuan3D raw-mesh `>= 8.5` QA gates, Mixamo rigging, offline Three.js verification, multi-model orchestration, and self-learning memory). The 3D models and WebGL scenes below are **real-world showcases** produced by these skills.
>
> **📦 One-Click Download / 一键下载压缩包（解压丢进 Codex 直接用）：**
> **[👉 Download `codex-skills-kit.zip`](https://github.com/gdyhy/Vibe-Coding/raw/main/codex-skills-kit.zip)** ([View file](./codex-skills-kit.zip))

---

## One-Click Install / 一键下载安装

Download **[`codex-skills-kit.zip`](https://github.com/gdyhy/Vibe-Coding/raw/main/codex-skills-kit.zip)** (privacy-sanitized, zero personal paths or secrets), unzip it, and run:

### Windows (PowerShell)
```powershell
.\install.ps1
```

### macOS / Linux
```bash
bash install.sh
```

> Or manually copy `skills/*` and `_memory/` into `~/.agents/skills/`, and merge `AGENTS.md` into `~/.codex/AGENTS.md`.

---

## Skills & Experience Memory / 核心方法论清单

| Component / 组件 | Path / 路径 | Capabilities / 核心能力 |
| :--- | :--- | :--- |
| **3D Production & Rigging Gate** | `codex-skills-kit/skills/ai-3d-production/` | Open-source asset reuse, Hunyuan3D raw-mesh `>= 8.5` gate before rigging, `audit_ai_glb.py`, `dual_judge_score.py` |
| **Blender + Three.js Pipeline** | `codex-skills-kit/skills/blender-threejs/` | Headless `bpy` modeling, Cycles/OPTIX rendering, Box UV/PBR baking, offline Three.js WebGL verification |
| **Multi-Agent Orchestrator** | `codex-skills-kit/skills/multi-agent-orchestrator/` | Codex primary execution + secondary model fallback + read-only cross-model audit |
| **Self-Learning & Memory** | `codex-skills-kit/skills/self-learning-evolution/` | Online community research first, 2-attempt stop-loss pivot, `memory.py` persistence |
| **Experience Memory** | `codex-skills-kit/_memory/` | Distilled real-world `lessons.jsonl` & `recipes.json` |
| **Global Rules Template** | `codex-skills-kit/AGENTS.md` | Fact-based reporting, destructive-action confirmation, AI mesh gates, and wrap-up SOP |

---

## Closed-Loop Workflow / 闭环工作流

```mermaid
flowchart LR
    A["Online Research / Memory Lookup"] --> B["Multi-Agent Execution"]
    B --> C["Automated QA + 10-Point Rubric (>= 8.5)"]
    C -->|"< 8.5 Auto-Clean & Pivot"| A
    C -->|">= 8.5 Pass"| D["Live WebGL Check + Distill to Memory"]
```

---

## Playable Demos / 在线试玩与 Godot 4.8 工程

| Project / 项目 | WebGL Online Play / 网页在线试玩 | Native Godot 4.8 Project / Godot 4.8 工程 |
| :--- | :--- | :--- |
| **清明上河图 · 汴京春晓** | [👉 Play Online (`index.html`)](https://gdyhy.github.io/Vibe-Coding/) | [`godot_qingming/`](./godot_qingming/) (Forward+ · 水面 Shader · 风场 · 4 NPC 对话) |
| **Rolly Cheese · 滚奶酪老鼠跑图** | [👉 Play Online (`experiments/rolly_cheese/`)](https://gdyhy.github.io/Vibe-Coding/experiments/rolly_cheese/) | [`godot_rolly_cheese/`](./godot_rolly_cheese/) (Forward+ · 3 世界 · 5 轮子 · 蓄力跳物理) |
| **Godot 4.8 昼夜光影与风场展厅** | — | [`godot_wind_showcase/`](./godot_wind_showcase/) (风吹树叶/衣物/毛发 + 昼夜灯笼) |

---

## 3D Showcases / 效果展示（3 个开源模型）

All 3 `.glb` models below are open-sourced under the MIT License—download directly or preview live in WebGL:

| Northern Song House R21 (`8.60 / 10.0`) | Song-Style Mouse R23 (IoU `94.7%`) | Song Commoner · 90° T-Pose T4 (65 Bones, 4K PBR) |
| :---: | :---: | :---: |
| ![Song House R21](experiments/blender_3view_lab/out/song_house_r21.png) | ![Mouse R23](experiments/blender_3view_lab/out_mouse/mouse_r23.png) | ![Song Commoner T4](experiments/blender_3view_lab/out_tpose_commoner/idle_check_t4.png) |
| [Download `song_house.glb` (26.6 MB)](https://github.com/gdyhy/Vibe-Coding/raw/main/experiments/blender_3view_lab/out/song_house.glb) · [Live Demo](https://gdyhy.github.io/Vibe-Coding/experiments/blender_3view_lab/viewer.html?model=house) | [Download `mouse.glb` (37.8 MB)](https://github.com/gdyhy/Vibe-Coding/raw/main/experiments/blender_3view_lab/out_mouse/mouse.glb) · [Live Demo](https://gdyhy.github.io/Vibe-Coding/experiments/blender_3view_lab/viewer.html?model=mouse) | [Download `song_tpose_mixamo.glb` (28.5 MB)](https://github.com/gdyhy/Vibe-Coding/raw/main/experiments/blender_3view_lab/out_tpose_commoner/song_tpose_mixamo.glb) · [Live Demo](https://gdyhy.github.io/Vibe-Coding/experiments/blender_3view_lab/viewer.html?model=commoner_tpose) |

---

## Repository Structure / 目录结构

```text
.
├── codex-skills-kit.zip        # [1-Click Download] Drop-in Codex Skills & Memory bundle
├── codex-skills-kit/           # Source of the 4 Skills + _memory + AGENTS.md + installers
├── docs/RADAR_REPORT.md        # [Auto-Updated Daily] GitHub AI-Skill & 3D-Automation Radar
├── tools/github_radar.py       # Zero-dependency GitHub Search API radar script
├── experiments/                # 3D modeling, rigging & WebGL showcases
├── src/ & models/              # Offline Three.js base scene showcase
└── LICENSE                     # MIT License
```

---

## Daily AI-Skill & 3D Radar / 每日开源情报榜

Powered by [`tools/github_radar.py`](tools/github_radar.py) + GitHub Actions (`.github/workflows/radar.yml`), automatically tracking fast-growing open-source projects across **Agent Skills**, **Blender `bpy`/MCP**, **AI 3D Rigging**, and **Three.js WebGL**:

- **[👉 View Latest Radar Report / 查看每日最新情报榜 (`docs/RADAR_REPORT.md`)](./docs/RADAR_REPORT.md)**
