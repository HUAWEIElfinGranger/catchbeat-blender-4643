# 接住这一拍 · CatchBeat

**BA-021/270　｜　ClawHunt #4643　｜　电影动画试作　｜　18 秒　｜　Studio 2.0**

排练场上，主托滑了一步。白衣舞者在空中失去支撑，红袖从肩背下接住，青袖从两腿下接住。两人一起下蹲，等她的鞋底重新踩实，再先后松手。最后四个人回到胶带标记，重新吸气。

## 从成片开始

- [完整成片](07_output/CatchBeat.mp4)　1280 × 720，24 fps，18 秒，H.264，BT.709，无音轨。
- [接力慢放](08_preview/handoff-025x.mp4)　截取第 168–240 帧，每张母帧显示 4 次，无插帧。慢放和分镜预览均不计入成片时长。
- [逐帧审看](index.html)　完整解压后用支持 H.264 的桌面浏览器打开。点击关键动作，或用左右键切换 PNG 母帧。手掌间距和鞋底高度来自 [实测表](08_preview/QA/support.csv)。若浏览器限制本地媒体，直接打开以上 MP4 和 [对照图](08_preview/views/handoff.jpg)。
- [可编辑工程](01_project/CatchBeat.blend)　原版 Blender 5.0.0，关闭自动执行脚本即可播放。相机视图按小键盘 0，空格播放。可在时间轴直接输入 180、187、188、196、228 或 298 查看姿势。

本版采用深蓝衬幕和暖色舞台主光，降低地板和服装的镜面反射。练功服表面的织物明暗由节点生成，金色饰边保留高光。第二镜随失托动作压低机位，四掌承托时相机沿弧线靠近。角色网格、权重、形态键、骨骼和动作保持原有设计。

[同帧美术对照](08_preview/QA/studio.jpg) · [承托区域可见度](08_preview/QA/visibility.json) · [角色一致性记录](08_preview/QA/character_check.json)

## 四镜一条时间轴

| 镜头 | 帧号，含首尾 | 成片区间 | 观看要点 | 核对 |
|---|---|---|---|---|
| SH01 | 1–120 | 0–5 秒 | 靠近胶带，屈膝起跳，主托接力抬高 | [小样](08_preview/SH01/proxy.mp4) · [首中尾](08_preview/SH01/contact.png) · [重渲](08_preview/SH01/match.png) |
| SH02 | 121–240 | 5–10 秒 | 同一镜中完成失手、下落、接实和缓冲 | [小样](08_preview/SH02/proxy.mp4) · [首中尾](08_preview/SH02/contact.png) · [重渲](08_preview/SH02/match.png) |
| SH03 | 241–336 | 10–14 秒 | 高位跟拍放低，双脚落地后再撤掌 | [小样](08_preview/SH03/proxy.mp4) · [首中尾](08_preview/SH03/contact.png) · [重渲](08_preview/SH03/match.png) |
| SH04 | 337–432 | 14–18 秒 | 交换视线，退回标记，呼吸同步 | [小样](08_preview/SH04/proxy.mp4) · [首中尾](08_preview/SH04/contact.png) · [重渲](08_preview/SH04/match.png) |

[分镜表](shotlist.csv)中的帧号从 1 起，视频时间从 0 起。时间码最后两位表示 1/24 秒。区间的结束时间不包括在本镜内。PNG 内部 Blender 的 Time 字段按工程帧编号记录，定位时用 Frame 字段。全片 432 帧，只计一次。按题目所列每秒 25 元，18 秒合计 450 元。

## 编辑指南

1. 单个场景 `CatchBeat | Stage 21`，米制，Unit Scale 1.0。`SH | Four moves` 内有 CAM.01 至 CAM.04。四个 SH 标记分别在第 1、121、241、337 帧绑定相机。可在曲线编辑器调整镜头位移和焦点动画。
2. 展开 `CH | Ensemble`。白衣 CH.Fly、深蓝 CH.Blue、红袖 CH.Red 和青袖 CH.Teal 各有独立骨架和练功服网格。共 82 根骨骼，16 个动作，65 个材质，386 个网格数据块。每人 15 组蒙皮权重。头颈、四肢采用分段人偶造型，Blink、Breath 和部分角色的 Neck 系列形态键控制表情、呼吸及颈部衔接。
3. 选择骨架进入姿态模式，检查 Hips、Spine、Head、IK.Wrist 和 IK.Ankle。手脚使用二段 IK，关闭拉伸。肘膝朝向由关节旋转和 IK 配合。白衣的 PIN 骨骼保存局部承托位置。补位者的腕控通过 `01 | Support pin` 跟随，手掌骨通过 `03 | Palm lock` 对齐。调整手位时同时核对掌面和衣料厚度。
4. 可在工程副本第 196 帧将 CH.Red 的 Palm.A 上 `03 | Palm lock` 暂停，观察掌面离开肩背，再恢复。`verify.py` 会在内存中做同一试验并恢复，不保存工程。改动动作时先复制工程，避免覆盖原始母帧和校验文件。
5. 练功服的着色器中可调节 Yarn / rest space 和 Fine woven dye 两个节点，无需重新绑定。PR.01 至 PR.05 为木地板与标记、弧形舞台背景、幕布、排灯和排练道具。LX 集合为灯光。模型、材质、表演、机位均保留在工程中。无外链 blend 或本机专属贴图路径。
6. Cycles，24 采样，AgX，Medium High Contrast，曝光 −0.20 EV，1280 × 720 全尺寸，RGB PNG 16 位。工程默认 CPU 和 OpenImageDenoise。正式母图由同一工程在本机用 OptiX 渲染及降噪。输出路径是相对第一镜的 `//../04_render/SH01/CB_`。Blender 本身按标记切相机，按镜分目录请使用 [分镜输出脚本](05_edit/render.py) 并选新的空目录。

## 工程包索引

[内置资源](02_assets/INTERNAL.md) · [缓存说明](03_cache/NO_CACHE.md) · [渲染与合片](05_edit/EDIT.md) · [静音说明](06_audio/SILENT.md) · [四镜联系表](08_preview/contact.jpg) · [复核说明](TESTS.md)

[工程和文件清单](manifest.json) · [SHA-256 校验表](SHA256SUMS.txt) · [创作与权属记录](rights.md) · [第三方清单](third_party.csv) · [未签署的文件及授权附件](annex.md)

只看成片无需安装制作软件。校验原始包请在解压目录运行 `python -I -B check_files.py`。说明和数据按本版工程编写，修改后应另存一份并重新验证。
