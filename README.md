# 《清明上河图 · 第一卷：汴京春晓》3D 沉浸式交互长卷

基于 **Three.js + Blender (`bpy`)** 构建的第一人称写实水墨融合 3D 交互体验项目，包含《清明上河图 · 第一卷：汴京春晓》主场景以及《宋韵水榭茶坊》独立展示场景。

## 目录结构

```text
.
├── index.html                  # 主场景入口
├── style.css                   # 主场景样式与画卷展开动画
├── src/
│   ├── main.js                 # 主循环、渲染器与场景调度
│   ├── world/                  # 地形、水墨着色器、第一卷场景构建
│   ├── npc/                    # NPC 系统与表情/动作控制
│   ├── player/                 # 第一人称控制器
│   ├── story/                  # 第一卷剧情对话数据
│   └── ui/                     # HUD 与交互提示
├── models/
│   └── manifest.json           # 模型资产清单
├── tools/                      # Blender (bpy) 建筑/人物生成与规范化脚本
├── vendor/                     # Three.js 扩展工具（如 SkeletonUtils.js）
├── renders/                    # 场景渲染与调试截图
└── song_courtyard/             # 宋韵水榭茶坊独立展示场景
    ├── index.html
    ├── style.css
    ├── main.js
    └── tools/
        └── build_pavilion_assets.py
```

## 本地运行

在项目根目录启动任意本地静态 HTTP 服务（以 Python 为例）：

```powershell
python -m http.server 8765 --bind 127.0.0.1
```

启动后在浏览器访问：

- **《清明上河图 · 第一卷：汴京春晓》**：`http://127.0.0.1:8765/`
- **《宋韵水榭茶坊》**：`http://127.0.0.1:8765/song_courtyard/`

## 操作说明

- **入画**：点击页面中央按钮展开宋代画卷进入场景
- **移动**：`W` / `A` / `S` / `D`
- **视角**：鼠标移动控制视角
- **交互**：靠近 NPC 后按 `E` 键交谈
- **调试面板**：按 `F2` 打开/关闭实时调试参数面板

## 3D 模型资产说明

- 由于项目中的 `.glb` 3D 模型二进制文件总计约 878 MB（其中单文件 `models/Tree_Pine_01.glb` 达 535 MB，超出 GitHub 单文件 100 MB 的上传限制），已在 `.gitignore` 中忽略 `*.glb`，模型文件仅保留在本地。
- 完整模型清单见 `models/manifest.json`；建筑类 `.glb` 模型可通过 `tools/*.py` 及 `song_courtyard/tools/build_pavilion_assets.py` 在 Blender 中重新生成。
