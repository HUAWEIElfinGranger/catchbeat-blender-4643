# 由工程到成片

Studio 2.0 的调色和灯光均保存在 Blender 工程内。四台相机共用一条时间轴，借助相机标记直接切换。切点见 [shotlist.csv](../shotlist.csv)。主片没有转场、额外变速、外部调色、片头片尾或隐藏音轨。`assemble.py` 按表读入 04_render 下的已交 PNG，直接通过管道传给 FFmpeg。合片脚本和分镜表共同保存剪辑步骤，无外部剪辑工程。

## 复现

在完整解压的 CatchBeat 根目录执行。使用 Blender 5.0.0、Python 3.10 以上及带 libx264 的 FFmpeg 7.1。工具没有随包分发。若未加入 PATH，请将命令里的程序名替换为本机路径。以下路径均指向包外，避免改变校验表覆盖的原文件。

```text
blender -b 01_project/CatchBeat.blend --disable-autoexec --python-exit-code 1 -P 05_edit/render.py -- ../midframes sample
blender -b 01_project/CatchBeat.blend --disable-autoexec --python-exit-code 1 -P 05_edit/render.py -- ../one-shot 180 187 188 196 228
blender -b 01_project/CatchBeat.blend --disable-autoexec --python-exit-code 1 -P 05_edit/render.py -- ../allframes all
python -I -B 05_edit/assemble.py --ffmpeg ffmpeg --output ../new-encodes
python -I -B 05_edit/check_video.py --ffmpeg ffmpeg --output ../new-video-check
```

- `sample` 选 60、180、288、384 帧。`all` 输出 432 帧。每组命令用独立空目录。原工程缺省 CPU。兼容 NVIDIA 显卡可在渲染命令末尾加 `--optix`，或用 `--optix=3090` 指定设备名片段。正式渲染使用后者对应的设备。处理器、降噪器和图形驱动会造成少量像素差异。
- 重渲命令只生成 PNG。合片脚本默认使用与自身同包的 `04_render`。如需合成重渲结果，把 `05_edit` 目录与 `shotlist.csv` 复制到独立工作副本，在该副本创建 `04_render` 并把四个新 SH 子目录放入，然后从该副本运行合片命令。原包无需修改。
- 只重编码正片可加 `--select main`。其他选项为 `slow`、`SH01`、`SH02`、`SH03`、`SH04`，可列出多个。成片 x264 CRF 15，慢放 CRF 17，小样 640 × 360、CRF 26、峰值限制 950 kbit/s。统一 YUV 4:2:0、BT.709、24 fps、无音频，首帧及三个切点为关键帧。
- `check_video.py` 核对同包视频与母图。视频属于有损预览和放映格式，16 位母帧由 `04_render` 提供。合片未给画面增加编号或水印。
