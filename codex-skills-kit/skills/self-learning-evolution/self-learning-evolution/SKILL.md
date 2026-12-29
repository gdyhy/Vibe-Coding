---
name: self-learning-evolution
description: AI 主动联网搜索吸取全网/开源社区实战经验、2次失败止损换路、本地实测验证与经验沉淀技能。在接到陌生/复杂/易踩坑任务前（先联网学全网最佳实践）、同一方案连续调整2次仍未达标需止损换路时、或完成路线突破后激活使用。
---
# 主动联网学习、止损换路与进化技能

把本文件所在目录记为 `$S`，共享持久化记忆库位于 `~/.agents/skills\_memory\`（`lessons.jsonl` 与 `recipes.json`，Antigravity 与 Codex 共用同一份，不产生分叉）。

## 核心四步闭环

1. **先查本地记忆 + 主动联网吸取全网经验（Online Research First）**
   - 先运行 `python "$S\scripts\memory.py" search <关键词>`，复用已验证的本地配方。
   - 凡遇陌生领域、复杂需求、新版本 API 变动或易踩坑任务，**开工前主动发起并行 `search_web`**（无需等失败才搜），多维交叉吸取全网经验：
     - **开源轮子与真实排障**：`site:github.com`（高星项目、Issues、Discussions）；
     - **一线实战与避坑贴**：`site:reddit.com`、`site:stackoverflow.com`、专业社区（Blender Artists / Three.js Forum / 技术博客）；
     - **最新官方文档与免费开源资源平台**：官方文档、Hugging Face、Poly Haven、Sketchfab、Mixamo、itch.io 等。

2. **去伪存真与 2 次失败止损换路（Filter & Pivot）**
   - 过滤营销号与过时旧帖，优先采信近 1–2 年有代码/多源印证的方案，先在本机做最小化实测。
   - 同一思路/参数连续调整 **2 次**仍未达到理想效果时，**严禁继续低效死磕微调**；强制停下并重新联网检索更成熟的开源替代方案。

3. **实测沉淀（Distill to Memory）**
   - 只把**联网学来且本机实测跑通**的精华写入 `~/.agents/skills\_memory\`（`memory.py` 硬限制 `<=220` 字并自动检测 `>=70%` 重复标签，防记忆库膨胀）：
     ```powershell
     python "$S\scripts\memory.py" add-lesson --id "<唯一ID>" --domain "<3d|render|workflow|cli>" --tags "标签1,标签2" --trigger "<触发场景>" --anti "<错在哪里>" --solution "<实测正解>" --source "web+local_verified"
     python "$S\scripts\memory.py" add-recipe --id "<唯一ID>" --domain "<领域>" --tags "标签1,标签2" --goal "<一句话目标>" --steps "<最小可执行步骤>" --source "web+local_verified"
     ```

4. **自维护与技能进化（Prune & Promote）**
   - 定期运行 `python "$S\scripts\memory.py" prune --days 90 --apply` 将长期零命中的冷门条目归档至 `archive.jsonl`；
   - 运行 `python "$S\scripts\memory.py" promote --min-hits 3` 找出高频黄金经验，提炼升格进对应专项 Skill（如 `ai-3d-production`、`multi-agent-orchestrator`）并同步 C/E 双端。
