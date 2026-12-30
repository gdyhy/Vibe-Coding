# Radar Learning Inbox / 雷达待吸收学习清单

> **Generated (UTC)**: `2026-12-30T07:38:58Z` · **Targets**: `3`

从 `tools/radar_data/latest.json` 自动拉取高潜项目的 `README.md` / `AGENTS.md`，供沉淀到 `codex-skills-kit/skills/*/SKILL.md` 与 `memory.py`。

## 1. [wrong-nebula/sculta](https://github.com/wrong-nebula/sculta)

- ⭐ Stars: `42112` · 🚀 Stars/Day: `1559.7`
- [ ] 已完成源码/文档拆解并沉淀至 `SKILL.md` / `memory.py`

### `AGENTS.md` 摘要

```markdown
# Using Sculta with AI Agents
Sculta is a ~6–9 MB native (~3 MB WASM) pure-Rust headless 3D polyhedral modeling engine built so any LLM or coding agent can create, inspect, and export watertight 3D models in milliseconds with minimal token overhead.
---
## 1. Connect via MCP (`sculta-mcp`) — Recommended
`sculta-mcp` is a stateful stdio JSON-RPC 2.0 server with **4 tools** totaling **~1,300 `o200k` tokens** (including the compact `Sculta-Pipe` syntax spec and advertised topic ops), with full Native ↔ WASM parity, automatic zero-token-when-clean lint on `eval`, and optional `--log <path>` / `SCULTA_MCP_LOG` JSONL session journaling.
Build the binary once:
```bash
cargo build --release
```
Add to your MCP client config (Claude Code, Cursor, Codex, Antigravity, etc.) — either zero-install via npm (`sculta-3d`) or pointing directly at the compiled native binary:
```json
{
"mcpServers": {
"sc…
```

### `README.md` 摘要

```markdown
# Sculta
**3D modeling for AI agents.** Describe a part in a few lines of text and get a checked 3D model, a preview image and a CAD file. No Blender and no GPU needed.
```bash
npx -y sculta-3d eval --out flange.glb --render flange.png <<'EOF'
flange = box(4, 2, 0.4)
| mat("steel", color=(0.55, 0.68, 0.85), metallic=0.9)
| cut(cyl(0.5, 1))
| cut(cyl(0.25, 1), at=[(-1.4,-0.5,0), (-1.4,0.5,0), (1.4,-0.5,0), (1.4,0.5,0)])
EOF
```
</p>
## Why Sculta
- **Made for language models.** Scripts are short, and you pick edges by name (`top_rim`, `vertical`) instead of by number.
- **Mistakes don't slip through.** Every result is checked for gaps and broken edges. A step that fails is undone, with an error that says why.
- **The agent can see its work.** Each run reports size, volume and defects as text, and can render a preview image.
- **Small and portable.** Native programs under 9 MB each, or 3 MB of WebAssembly for Node.js, browsers and edge workers.
In tests of an earlier version with 12 AI models, Sculta scripts passed **95.5%** of tasks within three tries, against 79.1% for Blender's Python API, and took **3.5× fewer tokens** to write. [See all benchmarks](docs/BENCHMARKS.md).
## Insta…
```

## 2. [doorlessai/explainer-video](https://github.com/doorlessai/explainer-video)

- ⭐ Stars: `7812` · 🚀 Stars/Day: `339.65`
- [ ] 已完成源码/文档拆解并沉淀至 `SKILL.md` / `memory.py`

### `AGENTS.md` 摘要

```markdown
# Explainer Video (`doorlessai/explainer-video`) — Agent Guide
Welcome! This repository is an open-source (MIT) pure-code motion graphics & YouTube explainer video studio for AI coding agents (**Google Antigravity**, **Claude Code**, **OpenAI Codex**, **Cursor**, and **Gemini CLI**).
## Key Entry Points
- **Main Skill Workflow**: [`skills/explainer-video/SKILL.md`](skills/explainer-video/SKILL.md)
- **Director & Retention Playbook**: [`skills/explainer-video/references/director-playbook.md`](skills/explainer-video/references/director-playbook.md)
- **Engine & CLI Architecture**: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)
- **100+ YouTube 3D & Animation Styles and Developer Launches** (133 templates): [`styles/INDEX.md`](styles/INDEX.md)
- **Antigravity Interactive Studio MCP Server**: [`core/mcp/server.mjs`](core/mcp/server.mjs)
## Golden Guardrails
1. **Deterministic Frame Function…
```

### `README.md` 摘要

```markdown
<div align="center">
**🇺🇸 EN** · [🇨🇳 简中](docs/i18n/README.zh-CN.md) · [🇯🇵 日本語](docs/i18n/README.ja.md) · [🇰🇷 한국어](docs/i18n/README.ko.md) · [🇫🇷 FR](docs/i18n/README.fr.md) · [🇧🇷 PT-BR](docs/i18n/README.pt-BR.md) · [🇹🇷 TR](docs/i18n/README.tr.md) · [🇮🇩 ID](docs/i18n/README.id.md) · [🇪🇸 ES](docs/i18n/README.es.md)
# Explainer Video
**Recreate the visual styles of 100+ viral YouTube channels in pure code — $0 AI video cost.**
<a href="https://github.com/doorlessai/explainer-video/stargazers"><img src="https://img.shields.io/github/stars/doorlessai/explainer-video?style=flat-square&logo=github&color=18181b" alt="GitHub Stars" /></a>
<a href="#styles"><img src="https://img.shields.io/badge/YouTube_Styles-100%2B-ef4444?style=flat-square&logo=youtube&logoColor=white" alt="100+ YouTube Styles" /></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-16a34a?style=flat-square" alt="MIT License" /></a>
</p>
💬 **One prompt** → 🎨 **Pick from 100+ viral YouTube styles** → 🎬 **Finished 1080p MP4 (voice, captions & sound)**
<br/>
133 deterministic `Three.js`, `WebGL` & `Canvas` templates — **100+ inspired by top YouTube explainer channels** (Vox, Kurzgesagt, Fern, 3Blue1Brown &…
```

## 3. [nexu-io/opengame](https://github.com/nexu-io/opengame)

- ⭐ Stars: `8110` · 🚀 Stars/Day: `238.53`
- [ ] 已完成源码/文档拆解并沉淀至 `SKILL.md` / `memory.py`

### `AGENTS.md` 摘要

```markdown
# OpenMotion repository guidelines
OpenMotion is a standalone npm application at the repository root. Run commands here with the Node version pinned in `.github/workflows/ci.yml`. Preserve `package-lock.json` and `scripts/runtime-lock.json`; do not introduce workspace-only dependencies. Follow the [migration guide](docs/repository-migration.md), keep user data and credentials outside the checkout, and preserve third-party licenses.
## Local development
Use the single unified `npm run dev` command for all local Studio development so the local browser always renders the exact cloud UI variant (including server-injected cloud shell `<meta>` tags):
- **Frontend UI / product / ops development (default, zero Docker required):** set `APP_REMOTE_STUDIO_ORIGIN=https://<your-staging-host>` in gitignored `.env.local` (or pass `npm run dev -- --target=https://<your-staging-host>`). Studio HMR start…
```

### `README.md` 摘要

```markdown
> [!TIP]
> **☁️ Skip local setup — build and remix playable games instantly in [OpenGame Cloud](https://open-design.ai/studio/game?utm_source=github&utm_medium=referral&utm_campaign=repo_to_cloud&utm_content=opengame_top_en).**
> Zero Node.js, Playwright, or API keys required — pick a viral template and ship 3D mini-games or playable ads in your browser. **[Launch Game Studio →](https://open-design.ai/studio/game?utm_source=github&utm_medium=referral&utm_campaign=repo_to_cloud&utm_content=opengame_top_en)**
</p>
<a href="package.json"><img src="docs/readme/badges/node.svg" alt="Node.js 22.18+"></a>
<a href="LICENSE"><img src="docs/readme/badges/license.svg" alt="Apache 2.0 license"></a>
<a href="https://github.com/nexu-io/open-design"><img src="docs/readme/badges/built-by-opendesign.svg" alt="Built by OpenDesign"></a>
</p>
<a href="https://go.open-design.ai/?utm_source=github&amp;utm_medium=referral&amp;utm_campaign=opengame&amp;utm_content=readme_en"><img src="docs/readme/badges/opendesign-go.svg" alt="OpenDesign Go model subscriptions" /></a>
<a href="https://discord.com/invite/M7NnHS9gNa"><img src="docs/readme/badges/discord.svg" alt="Join the OpenGame Discord" /></a>
<a href="…
```
