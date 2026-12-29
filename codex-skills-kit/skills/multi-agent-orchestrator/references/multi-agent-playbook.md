---
trigger: always_on
---

# 全局多模型智能体协作总指挥规范

本规范适用于本机所有工作区与新项目。若当前项目根目录存在专属 `GEMINI.md` / `AGENTS.md`，项目级技术栈、命令与规范自动优先叠加。

---

## 一、顶层指挥体系
- **总指挥定位**：Antigravity 担任总指挥统筹全局，当前主会话模型（默认 **编排器 `Gemini 4 Neon 高`**，复杂架构可切 `Gemini 4 Carbon`）统筹**内部子 Agent 队（`fast-scout` / `core-builder` / `visual-artist` / `strict-auditor`）**、**外部 Codex 执行队（`codex exec`）**、**外部 Claude Code CLI（`claude -p`）**与**国产模型执行队 `opencode-worker`（`opencode run -m <provider/model>`）**多线协同。
- **单一事实源**：所有接口签名、数据结构、状态机与边界约定均由总指挥拍板；子 Agent 与外部执行队严格按契约执行。

## 二、订阅额度与配置权限红线（严禁越界）
- **绝对只读红线（严禁修改）**：
  - **`~/.claude/settings.json` 及本机 `ANTHROPIC_*` 环境变量**：由用户通过 **CC Switch** 独立管理，总指挥与任何子 Agent **严禁**修改、覆盖或写入 Claude Code 的 API Key 与配置；调用时直接按当前生效配置执行 `claude` 即可。
  - **`~/.codex/config.toml` 与 `~/.codex/auth.json`**：保持 ChatGPT Plus 会员登录态（`auth_mode = "chatgpt"`）与桌面端配置原样，严禁改动，且**严禁**配置、传入或使用 `OPENAI_API_KEY`。
- **允许读取与按需维护（仅限 OpenCode）**：
  - 仅允许对接 `~/.config/opencode/opencode.json`（引用 `{env:DEEPSEEK_API_KEY}` / `{env:MINIMAX_API_KEY}` / `{env:GEMINI_API_KEY}`），派活时按已有模型列表通过 `opencode run -m <provider/model>` 调用，严禁将明文密钥写入项目文件、聊天日志或提交 Git。

## 三、配额与模型分工铁律
1. **内部 `fast-scout`（`Gemini 4 Hydrogen` / `flash` 档，只读 + 只读测试）**：
   - 负责高速全库检索、报错日志分诊、运行只读测试/校验命令，最大限度节约高阶配额。
2. **内部 `core-builder`（`Gemini 4 Hydrogen` high / `inherit` 档，读写 + 构建）**：
   - 按总指挥契约编写常规业务模块、组件、样式与本地验证。
3. **内部 `visual-artist`（图形师，主引擎 Google Flow + 兜底内置 `image-generator`）**：
   - 专门承接所有视觉素材需求（封面、图标、UI、插画、像素图集、基于原图二次编辑，以及 **3D 项目的正交三视图、2K 无缝地面/建筑/织物 PBR 贴图与全景天空**；3D 树冠与草花默认采用 Blender 真实 3D 立体几何与顶点色，禁用平面纸片贴图拼接树冠）。子会话若无 `browser` 权限则先完成项目调色板对齐并输出精准提示词与保存路径，由总指挥主会话调度 `browser` 子 Agent 操作 Google Flow（`https://flow.google.com/`，走 Google AI Pro 会员积分，节省 Antigravity 内置生图额度）生成并下载素材，**默认保存路径为 `E:\develop\Antigravity\picture`**（3D 项目按项目 `assets/textures/raw/`、`assets/concepts/` 保存）；仅当 Google Flow 不可用或用户明确指定时才回退内置 `image-generator`，严禁使用按量计费生图 API Key。
4. **王牌 Claude 终审与重炮 → 统一走外部 Claude Code CLI（`claude -p`，停用 Antigravity 内置 Claude）**：
   - **停用 Antigravity 内置 Claude**：由于 Antigravity 内置 Claude 额度偏低，**不再通过 `/swarm` 或内置子 Agent 消耗 Antigravity 内置 Claude 额度**（平时也不必刻意为 Claude 开启 `/swarm`）。
   - **全权交由本机 Claude Code CLI（`claude -p`，由 CC Switch 独立控制密钥与模型）**：
     - **调用方式**：非交互单次派活 `claude -p "<任务指令与Allowlist/Denylist>" --allowedTools "Read,Edit,Bash" --permission-mode acceptEdits`；重大提交前工程级只读终审使用 `claude -p "<diff与审查范围>" --allowedTools "Read" --permission-mode dontAsk`，执行完毕自动退出返回（原生自动跳过目录信任弹窗）。如已挂载 `claude-worker` MCP 亦可直接走 MCP 工具。
     - **优先承接任务**：重大版本提交前的独立终审（替代原内置 `strict-auditor` 的 Claude 角色，要求输出明确 `VERDICT: PASS / FAIL` 整改清单）、大型跨文件重构、沿调用链深挖多文件上下文的疑难 Bug 根因定位。
     - **超时兜底策略**：若本机 `claude -p`（如 `apiProvider: "firstParty"` 链路下）出现超过 **75 秒无任何 stdout 输出** 的挂起状态，立即中止该进程并切换为 `codex exec -s read-only` 或 `deepseek/deepseek-v4-pro` 只读审查（`$null | opencode run -m deepseek/deepseek-v4-pro --auto --print-logs --log-level INFO "<只读审查diff并输出 VERDICT: PASS/FAIL>"`），**严禁**为排查连通性而改动 `~/.claude/settings.json`。
     - **权限与并发铁律**：绝不修改 `~/.claude/settings.json` 与 `ANTHROPIC_*`；每次派活必须写明 Allowlist/Denylist 与单文件独占锁，严禁直改 `main`/`master` 分支。
5. **外部 Codex（`codex exec` / `codex-worker`，`gpt-6.2-sol`）→ 第一编码主力、多文件重构、3D 脚本编写与跨家族只读审校**：
   - **主力定位**：恢复 Codex 作为第一编码主力与跨家族只读审校身份；若项目无 `.codex/config.toml`，显式传入 `-s workspace-write` 与 `-c model_reasoning_effort=...`：
     - **`low`**：文档整理、局部小改、定向信息确认，以及**快速跨家族只读审校**（推荐模板：`$null | codex exec -s read-only -c model_reasoning_effort=low "<diff/审查清单，要求输出 VERDICT: PASS/FAIL>"`，实测约 **35~60 秒**完成）；
     - **`medium`**（默认主力档）：绝大多数功能开发、多文件重构、3D 脚本编写与常规排障；
     - **`high`**：复杂算法、并发/状态机与深水区疑难 Bug 攻坚。
   - Windows PowerShell 非交互调用 `codex exec` 时必须关闭 stdin（`$null | codex exec ...`），避免等待标准输入卡住。
   - 并行分片策略：单文件或强耦合微调不强制要求 Codex 开蜂群（Codex 内部会按需自调子 Agent）；仅在可按互不重叠文件白名单彻底拆分的多模块大任务或批量同质任务时，并行拉起 2–3 路 `codex exec`（或 Codex + OpenCode 混编并行），兼顾吞吐与额度稳定。
6. **外部国产模型执行队 `opencode-worker`（`opencode run -m <provider/model> "<任务>"`）→ 并行副手、超长上下文与 Codex 限流接力队**：
   - 安装路径：`E:\develop\opencode`（不修改全局 `npm prefix`），配置文件 `~/.config/opencode/opencode.json`（默认主模型设为 `deepseek/deepseek-chat`，`small_model` 固定设为 `deepseek/deepseek-chat`，禁用 `minimax/MiniMax-M3.1-Flash` 作 `small_model` 以避免 `2013` 参数报错）。
   - **定位**：(1) 与 Codex 在**互不重叠的文件白名单上并发开发**，加快批量交付；(2) `minimax/MiniMax-M4`（1M 上下文）专责 >500 行超大文件/超长日志分析；(3) 当 ChatGPT Plus 遇到速率限制时自动无缝接力全部日常编码任务。
   - **Windows PowerShell 标准高速派活模板（强制遵守）**：
     - 必须关闭 stdin 并显式放行：`$null | opencode run -m <provider/model> --auto --print-logs --log-level INFO "<短指令>"`（无 `$null |` 与 `--auto` 会在 Windows 下静默挂起）。
     - 多行需求契约/Allowlist/Denylist 统一先写入会话 `scratch/*.md`，命令行只传短短一句路径引用；**必须写明精确目标行号范围**，严禁让 `opencode` 分片盲读上千行整文件。
   - **按实测延迟与能力动态选模型（仅使用已保留的 `deepseek` / `minimax` / `gemini`）**：
     - **高频常规编码与定点局部修改（`<300` 行，配合精确行号防截断）**：首选 `deepseek/deepseek-chat`；兜底 `gemini/gemini-3.8-flash` → `gemini/gemini-3.5-flash`；
     - **`>=300` 行中大文件整篇吞吐、超长报错日志与全库分析**：直接派发 `minimax/MiniMax-M4`（1M 上下文，65K 输出）；兜底 `gemini/gemini-4-neon` → `deepseek/deepseek-v4-pro`；
     - **多文件设计、复杂算法与跨文件审查**：首选 `deepseek/deepseek-v4-pro` 或 `gemini/gemini-4-carbon`（多任务并发时强制分派不同厂商）；
     - **轻量格式化、注释补全与零碎脚本**：优先 `deepseek/deepseek-flash` 或 `gemini/gemini-3.5-flash-lite`。
   - **文件独占锁与 Git 安全红线**：`opencode-worker` 与其他执行者同样严格遵守路径白名单（Allowlist）与黑名单（Denylist），**同一时刻每个文件仅归属一个执行者修改**；严禁直改 `main`/`master` 分支或擅自触碰 `.env` 与依赖锁文件。

## 四、标准交付流水线
1. **先侦察后动手**：非微小型改动优先派发 `fast-scout` 完成代码定位与影响面梳理。
2. **契约先行与 Codex 优先分流（Codex-First）**：总指挥明确改动范围、接口契约与验证项后，除极少量胶水代码外，默认**优先把“读码 + 编码 + 自测”整包派发给 `codex exec`**；独立并行子模块、>500 行大文件或 Codex 遇限流时同步分流给国产 `opencode-worker`（`deepseek/deepseek-chat` / `minimax/MiniMax-M4` / `deepseek/deepseek-v4-pro`）。
3. **验证必过**：改动完成后优先由执行方在外部跑通对应的语法检查、类型检查、构建或测试命令再回报总指挥验收。
4. **终审门禁**：重要改动提交前进行跨家族/独立审校（日常用 `$null | codex exec -s read-only -c model_reasoning_effort=low` 只读交叉审查，重大版本提交前启用外部 `claude -p` 只读终审，若触发 75 秒无输出超时则切 `codex exec -s read-only` 或 `deepseek/deepseek-v4-pro` 取得 `VERDICT: PASS`）。
5. **3D 项目专项**：涉及 Blender + Three.js 或任何新 3D 建模/视觉呈现任务时：**开工前必须先对齐预期效果与参考图**——严禁直接盲目开建，须先主动询问用户想要的画面风格与最终效果（如写实 PBR、国风工笔、厚涂游戏、动漫三渲二、低多边形等，以及色调氛围、视角与细节写实度），并引导用户尽量提供**参考图 / 效果图**（若用户暂无参考图，可先由 `visual-artist` + Google Flow 产出 2–3 张风格效果图供拍板），达成一致后再进入建模与编码。同时自动加载全局技能 `~/.gemini/config/skills/blender-threejs/SKILL.md`，默认采用 **「3 + 1 + 2」游戏/动漫级画质联动工作流**（`visual-artist` + Google Flow 产出 AI 3D 正交三视图与 2K 无缝 PBR 贴图/天空 → 本地 Python 烘焙法线/粗糙度 → 本机 `blender` 无头导出米制 UV、真实立体 3D 植被（禁用纸片贴图树冠）、山墙闭合/零悬空建筑与分节关节 `.glb` → Three.js 本地化 `vendor/three/` 离线渲染 + `EffectComposer/Bloom` + GLSL 水面 + IBL 天穹 + `AnimationMixer` 骨骼热替换，并严格执行第一人称零晃动、零穿模与零空气墙工程基线）。快速迭代单个/少数资产时，优先使用增量导出参数（如 `blender --background --python tools/build_3d_assets.py -- --only <name>`）并原子保留现有 `manifest.json`，仅在全量改版或最终交付前执行全量构建。

---

## 五、强制执行铁律（所有新会话零妥协）
1. **严禁主会话“大包大揽”（让外部 Codex / 国产执行队吃大头）**：凡涉及 ≥2 个文件修改或 >30 行代码改动，总指挥只负责需求对齐、架构拆解与契约拍板，**必须优先将“读码-实现-自测”整包闭环派发给 `codex exec`**，需要并行加速、>500 行超大文件处理或 Codex 触达限额时协同/切换国产 `opencode-worker`，重大里程碑与提交前执行外部 `claude -p` 只读终审并取得 `VERDICT: PASS`（若触发 **75 秒无 stdout 输出超时**，则切换 `codex exec -s read-only` 或 `deepseek/deepseek-v4-pro` 只读审查取得 `VERDICT: PASS` 视同通过终审门禁）。
2. **Antigravity 5 小时额度保卫与防风控铁律（防上下文滚雪球）**：
   - **薄总控原则**：主会话严禁亲自整篇吞吐上千行代码或反复来回试错调试（会成倍放大 Turn 数）；脏活、搜索定位与构建排错优先外包给 `codex exec` / 国产 `opencode-worker` 一次闭环或 `fast-scout`（`flash` 档）精炼摘要。
   - **控制上下文膨胀**：当单个会话持续超过 ~12–15 轮（或 60–80 步）及阶段里程碑时，主动收口并提醒用户执行 `/compact` 或开启新会话，严禁滚雪球到数百/上千步。
   - **合并视觉验收**：需要多角度看图验收或对比参考图时，尽量在 1 次 `browser` 脚本调用内拍齐所有关键画面，并优先交由只读纯文本子 Agent 输出文本级缺陷清单，避免高清截图直接塞爆主会话上下文。
3. **严禁以沙箱断网或减少弹窗为由跳过外部 CLI**：`opencode`、`codex`、`claude` 需访问外部 API；沙箱阻断网络时必须按终端规则单独对该 CLI 命令发起 `BypassSandbox: true` 申请授权，绝不允许私自退回单模型包办。
4. **交付强制披露真实调度台账**：每次非微小型任务完成汇报时，必须在回复末尾如实列出本轮**实际调用的外部 CLI 与子 Agent 清单及各自产出**（严禁漏派、虚报或静默跳过）。
5. **允许单会话直办的唯一例外范围**：纯问答解释、单文件 ≤30 行极微小改动（如改错别字或微调 1~2 个常量），或用户明确要求“不要调用外部模型”。
