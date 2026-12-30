---
name: multi-agent-orchestrator
description: 多模型智能体协作总指挥手册（Codex + 国产 OpenCode + Claude Code + Google Flow）。凡涉及 >=2 个文件修改、>30 行代码开发/重构/排障、多模型并行或重大终审时激活使用。
---
# 多模型智能体协作总指挥手册

完整细则与长命令模板按需读取：[multi-agent-playbook.md](references/multi-agent-playbook.md)。

## 一、角色与多模型均衡路由

1. **外部 Codex CLI（`codex exec`，ChatGPT Plus，`gpt-6.2-sol`）→ 第一编码主力、多文件重构与跨家族只读审查**
   - PowerShell 必加 `$null |`；日常开发用 `-c model_reasoning_effort=medium`，复杂攻坚用 `high`。
   - 快速跨家族只读审校：`$null | codex exec -s read-only -c model_reasoning_effort=low "<diff/清单，要求输出 VERDICT: PASS/FAIL>"`。
   - 并行分片策略：单文件或强耦合微调不强制要求 Codex 开蜂群（Codex 内部会按需自调子 Agent）；仅在可按互不重叠文件白名单彻底拆分的多模块大任务或批量同质任务时，并行拉起 2–3 路 `codex exec`（或 Codex + OpenCode 混编并行），兼顾吞吐与额度稳定。
2. **国产 `opencode-worker`（`opencode run -m <provider/model>`）→ 并行副手、超大文件与限流接力**
   - PowerShell 必加 `$null |` 与 `--auto --print-logs --log-level INFO "<短指令>"`；多行契约先写会话 `scratch/*.md`，命令只传路径与精确行号。多文件改动后**必须**走浏览器真机 0 控制台报错 / 0 网络 404 校验门禁（仅 `node --check` 不算验收）。
   - **常规编码 / 局部修改（`<300` 行）**：首选 `deepseek/deepseek-chat`；兜底 `gemini/gemini-3.8-flash` → `gemini/gemini-3.5-flash`。
   - **中大文件重构 / 长日志分析（`>=300` 行）**：首选 `minimax/MiniMax-M4`（1M 上下文 + 65K 输出）；兜底 `gemini/gemini-4-neon` → `deepseek/deepseek-v4-pro`。
   - **多文件设计 / 复杂算法 / 跨文件审查**：首选 `deepseek/deepseek-v4-pro` 或 `gemini/gemini-4-carbon`（并发时**强制分派不同厂商**防限流）。
   - **`small_model` 固定**：`deepseek/deepseek-chat`（禁用 `minimax/MiniMax-M3.1-Flash` 作 `small_model`，避免 `2013` 参数报错）。
3. **外部 Claude Code CLI（`claude -p`）→ 疑难排障 / 核心重构 / 重大终审**
   - **本机稳定调用方式**：子进程临时注入 `HTTP_PROXY=<PROXY_URL>`、`HTTPS_PROXY=<PROXY_URL>`，并以 `stdin=DEVNULL` 直接调用原生二进制 `~\AppData\Roaming\npm\node_modules\@anthropic-ai\claude-code\bin\claude.exe`（避免 `claude.ps1` 管道挂起与直连超时；**严禁**修改 `~/.claude/settings.json`）；若需读取 `cwd` 之外的文件，必须附带 `--add-dir <目录> --permission-mode dontAsk` 防止静默卡在权限确认。
   - 开发：`claude -p "<任务与Allowlist/Denylist>" --allowedTools "Read,Edit,Bash" --permission-mode acceptEdits`。
   - 只读终审：`claude -p "<diff范围>" --allowedTools "Read" --permission-mode dontAsk`（要求输出 `VERDICT: PASS / FAIL`）。
   - **75 秒超时兜底与单图拼接**：超过 75 秒无 stdout 输出立刻中止，切 `codex exec -s read-only` 或 `deepseek/deepseek-v4-pro`；需对比两张高清图时，先拼接为单张 `<=1600px` JPEG 并加 `--max-turns 4`，避免连续两次 `Read` 触发超时。
4. **视觉与 3D 联动**
   - 生图由 `visual-artist` + `browser` 操作 Google Flow（`https://flow.google.com/`，默认存 `<PICTURE_DIR>`），仅不可用时回退内置 `image-generator`。
   - 3D 项目联动 `ai-3d-production` 与 `blender-threejs`，优先增量导出并严守零晃动/零穿模/零空气墙基线。
5. **内部轻量辅助**：`fast-scout`（`flash` 只读检索、日志分诊、多图纯文本质检）；`core-builder` 仅用于小胶水。

## 二、标准执行流水线与协作约束

1. **先侦察后动手**：非微小型改动先派 `fast-scout` 或 `agy-fast` 定位代码与影响面。
2. **契约先行与文件独占锁**：总指挥定死接口契约、Allowlist/Denylist 与验证命令；**同一时刻每个文件仅归属一个执行者修改**，严禁直改 `main`/`master` 或擅碰 `.env`/锁文件。
3. **Codex-First 整包派发**：除 `<=30` 行极微小改动外，默认把「读码 → 改码 → 自测」整包派给 `codex exec`，独立并行模块或超大文件同步分流国产 `opencode-worker`。
4. **沙箱联网**：外部 CLI（`codex` / `opencode` / `claude`）需联网时单独申请 `BypassSandbox: true`，绝不私自退回单模型硬干。
5. **终审门禁与交付台账**：重要改动提交前执行只读交叉审查；非微小型任务完工回复末尾必须如实列出本轮实际调用的外部 CLI / 子 Agent 及产出。
6. **审美定调与双模型成品终审（仅视觉/UI/3D/前端展示类项目触发）**：
   - **开工定调**：立项或重构前调用外部 `claude -p`（75s 超时自动切 `codex exec`）输出 ≤15 行《审美与体验基线》（色彩、光影、材质/留白、UI 质感与交互节奏），避免“能跑但不好看”。
   - **成品双审**：实机渲染/浏览器截图后，禁止用轻量 `fast-scout` 拍脑袋给高分，必须由 **`codex exec` 与 `claude -p` 双裁判联合终审**（3D 模型统一走 **10 分倒扣制取平均分**，常规 `>=8.5` / 地标 `>=9.0`，未达标自动清除废品 `.glb`），未通过不交付。
7. **任务分级、验证阶梯与交付契约（吸收自 `Codex Grade Coding`）**：
   - **动手前先定级**：按风险分为 `Trivial`（单点微调）/ `Standard`（常规功能）/ `Risky`（跨模块/核心管线）/ `Review`（只读审计）；修 Bug 前**必须先有可复现脚本或失败用例**，重构必须有前后不变量校验。
   - **五段式交付契约**：非微小型任务收尾时，按 `TASK`（目标）/ `SCOPE`（改动范围）/ `VERIFICATION`（实测命令与结果）/ `RISK`（潜在风险）/ `RESIDUAL`（遗留项）简明汇报，严禁虚报未验证的通过。
