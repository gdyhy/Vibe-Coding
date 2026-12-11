# AI 3D 英雄资产正交三视图与热替换使用说明

本目录保存由图形师生成、风格统一的三组《逆水寒》国风厚涂写实英雄资产三视图，供您直接导入 **腾讯混元 3D（Hunyuan3D） / Tripo3D / Meshy / Rodin** 一键生成高精度 `.glb` 模型并热替换进本项目：

- `concept_sunyang_tavern_3view.png` → 对应替换 `assets/models/sunyang_tavern.glb`
- `concept_canal_boat_3view.png` → 对应替换 `assets/models/canal_cargo_boat.glb` 或 `canal_bridge_boat.glb`
- `concept_song_scholar_npc_3view.png` → 对应替换 `assets/models/npc_scholar.glb`

## 无缝热替换步骤（零改代码）

1. 将三视图上传至混元 3D / Tripo3D / Meshy 生成高模，下载 `.glb` 格式。
2. （人物模型推荐）上传至 **Mixamo** 或 **AccuRIG** 自动绑骨，绑定 `Idle`（待机）与 `Walk`（行走）动画后导出 `.glb`。
3. 在 Blender 中对齐朝向与基准尺寸（底面贴齐 `Z = 0`，`+Y` 朝前，导出 `export_yup=True`），覆盖同名文件放入 `assets/models/`。
4. 刷新浏览器即可生效：
   - 若替换的 `.glb` 内置骨骼动画（`gltf.animations.length > 0`），`src/npcs.js` 会自动切换为 `THREE.AnimationMixer` 播放其原生骨骼动画；
   - 未绑定动画的静态高模也会自动保留防穿模碰撞体、物理接地与全局环境光反射。
