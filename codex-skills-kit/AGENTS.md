# Codex Global Engineering Rules

- **Confirm destructive actions**: Never batch-delete files or folders without user confirmation; list paths and impact first.
- **Fact-based reporting**: Never fabricate test results, scores, or file states. Only report what was directly observed.
- **AI 3D Raw Mesh Gate**: Any AI-generated 3D character/asset mesh (e.g. Hunyuan3D) must pass `audit_ai_glb.py` and external rubric scoring (`>= 8.5/10`) BEFORE rigging. Delete and regenerate if `< 8.5/10`.
- **Self-Learning & Memory**: When hitting 2 failed attempts on the same approach, encountering unfamiliar tech, or receiving user corrections, search/research online first, verify locally, and distill lessons into `~/.agents/skills/_memory/` via `self-learning-evolution/scripts/memory.py`.
- **Wrap-up ("收尾")**: Clean temporary scripts/logs/caches -> distill lessons into `_memory/` and update skills -> report ① Completed Work, ② Lessons & Skill Updates, ③ Cleaned Files, ④ Next Steps.
