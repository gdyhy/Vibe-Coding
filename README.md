<div align="center">

# Vibe Coding · Codex Skills & Experience Kit

**开箱即用的 Codex 方法论 Skill 套装 + 实战经验记忆库（附 3D/WebGL 实测展示）**

[![Download Kit](https://img.shields.io/badge/Download-codex--skills--kit.zip-16A34A?style=flat-square&logo=github)](./codex-skills-kit.zip)
![Codex](https://img.shields.io/badge/Codex-Drop--in%20Skills-2563EB?style=flat-square)
![Blender](https://img.shields.io/badge/Blender-5.x%20Headless%20bpy-EA7600?style=flat-square&logo=blender)
![Three.js](https://img.shields.io/badge/Three.js-0.170.0%20Offline-000000?style=flat-square&logo=three.js)

[一键安装](#一键下载安装) · [核心方法论](#核心方法论清单) · [闭环工作流](#闭环工作流) · [效果展示](#效果展示showcases) · [目录结构](#目录结构)

</div>

> [!IMPORTANT]
> **这个仓库是干嘛用的？**
> 本仓库开源了一套 **可直接丢进 Codex 使用的方法论 Skill 与实战经验记忆库**（涵盖 3D 自动化建模、Mixamo 绑骨门禁、Three.js 离线验收、多模型协同与自主联网进化）。仓库里的 3D 模型和网页场景只是这些方法论的**效果展示（Showcase）**。
>
> **📦 一键下载压缩包（解压丢进 Codex 直接用）：**
> **[👉 点击直接下载 `codex-skills-kit.zip`](https://github.com/gdyhy/Vibe-Coding/raw/main/codex-skills-kit.zip)**（或查看仓库文件 [`codex-skills-kit.zip`](./codex-skills-kit.zip)）

---

## 一键下载安装

下载本仓库根目录的 **[`codex-skills-kit.zip`](./codex-skills-kit.zip)**（已脱敏，无任何个人路径或密钥），解压后任选一种方式即可直接给 Codex 使用：

### Windows (PowerShell)
```powershell
.\install.ps1
```

### macOS / Linux
```bash
bash install.sh
```

> 或手动将压缩包内的 `skills/*` 与 `_memory/` 直接复制到 `~/.agents/skills/`，并将 `AGENTS.md` 合并到 `~/.codex/AGENTS.md`。

---

## 核心方法论清单

| 组件 | 路径 | 核心能力 |
| :--- | :--- | :--- |
| **3D 资产生产与绑骨门禁** | `codex-skills-kit/skills/ai-3d-production/` | 开源资产三级复用、混元 3D 裸模先过 `>= 8.5` 再绑骨、`audit_ai_glb.py`、`dual_judge_score.py` |
| **Blender + Three.js 闭环** | `codex-skills-kit/skills/blender-threejs/` | 无头 `bpy` 建模、Cycles/OPTIX 渲染、Box UV/PBR 烘焙、Three.js 全离线 WebGL 实测 |
| **多模型协同总指挥** | `codex-skills-kit/skills/multi-agent-orchestrator/` | Codex 主力开发 + 国产模型接力 + 跨模型只读终审 |
| **主动联网学习与记忆库** | `codex-skills-kit/skills/self-learning-evolution/` | 遇阻先联网检索社区实践、2 次失败止损换路、`memory.py` 自动沉淀 |
| **实战经验记忆库** | `codex-skills-kit/_memory/` | 沉淀自真实排障的 `lessons.jsonl` 与 `recipes.json` |
| **全局规范模板** | `codex-skills-kit/AGENTS.md` | 事实汇报、破坏性操作确认、AI 裸模门禁与「收尾」标准流程 |

---

## 闭环工作流

```mermaid
flowchart LR
    A["在线调研 / 查记忆库"] --> B["多模型协同执行"]
    B --> C["自动化质检 + 10分倒扣制 (>= 8.5)"]
    C -->|"< 8.5 自动清废并换路"| A
    C -->|">= 8.5 达标"| D["真机 WebGL 实测 + 经验沉淀入库"]
```

---

## 效果展示（Showcases · 3 个开源 3D 模型）

以下 3 个 `.glb` 模型均已随仓库开源，可直接下载或本地预览：

| 北宋民居 R21（`8.60 / 10.0`） | 北宋民居风格老鼠 R23（IoU `94.7%`） | 北宋平民女子 · Mixamo 动捕 M20（64 骨） |
| :---: | :---: | :---: |
| ![北宋民居 R21](experiments/blender_3view_lab/out/song_house_r21.png) | ![老鼠 R23](experiments/blender_3view_lab/out_mouse/mouse_r23.png) | ![北宋平民女子 M20](experiments/blender_3view_lab/out_commoner_hunyuan/mixamo_audit_m20.png) |
| [下载 `song_house.glb` (26.6 MB)](https://github.com/gdyhy/Vibe-Coding/raw/main/experiments/blender_3view_lab/out/song_house.glb) | [下载 `mouse.glb` (37.8 MB)](https://github.com/gdyhy/Vibe-Coding/raw/main/experiments/blender_3view_lab/out_mouse/mouse.glb) | [下载 `song_commoner_mixamo.glb` (8.4 MB)](https://github.com/gdyhy/Vibe-Coding/raw/main/experiments/blender_3view_lab/out_commoner_hunyuan/song_commoner_mixamo.glb) |

<details>
<summary>本地启动展示页面</summary>

```powershell
python -m http.server 8765 --bind 127.0.0.1
```
- 实验导航页：`http://127.0.0.1:8765/experiments/`
- 模型预览器：`http://127.0.0.1:8765/experiments/blender_3view_lab/viewer.html?model=house`

</details>

---

## 目录结构

```text
.
├── codex-skills-kit.zip        # 【一键下载】可直接丢进 Codex 使用的压缩包
├── codex-skills-kit/           # 开源方法论源码（4 个 Skill + _memory + AGENTS.md + 安装脚本）
├── experiments/                # 3D 建模、绑骨与小游戏展示区
├── src/ & models/              # Three.js 离线主场景底座展示
└── renders/                    # 展示截图
```
