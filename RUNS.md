# Studio 2.0 · 交付副本实测摘录

Windows x64 · Python 3.12.14 · Blender 5.0.0 · FFmpeg 7.1

下列命令在完整包内的 CatchBeat 目录执行，程序名代表本机对应程序。每段贴出原始标准输出的关键行。三个退出码均为 0。工程校验中的主动停用约束只发生在内存中，复位后重新测量，不保存工程。

~~~text
python -I -B check_files.py
PASS | 4 shots | 432 frames | missing 0 | RGB16 1280x720 | 24 fps | 18 s
SHA-256 OK | 500 checked files | all master PNG CRCs OK | no unlisted files
~~~

~~~text
blender -b 01_project/CatchBeat.blend --disable-autoexec --python-exit-code 1 -P verify.py
CONTROL / deliberately muted / F0196 Red.Palm.A / pad gap mm 41.0272
CATCHBEAT CHECK PASS {"actions": 16, "application": "5.0.0", "armatures": 4, "bones": {"Bones.Blue": 19, "Bones.Fly": 25, "Bones.Red": 19, "Bones.Teal": 19}, "camera_travel_m": [3.8388, 4.7013, 4.5692, 3.6756], "frames": 432, "largest_foot_change_mm": 0.0, "largest_pad_gap_mm": 1.9412, "markers": [[1, "CAM.01"], [121, "CAM.02"], [241, "CAM.03"], [337, "CAM.04"]], "materials": 65, "meshes": 386, "red_A_muted_pad_mm": 41.027, "restored": true, "samples": 212, "screen_min_px": 120.99}
Blender 5.0.0 (hash a37564c4df7a built 2025-11-18 11:06:54)
~~~

~~~text
ffmpeg -nostdin -v error -xerror -i 07_output/CatchBeat.mp4 -progress pipe:1 -f null -
frame=432
out_time=00:00:18.000000
dup_frames=0
drop_frames=0
progress=end
~~~

## 网格接触检查

以下为生成母帧时的检查记录。清理发布工程的文件浏览器目录后，逐帧复核人物姿态和变形结果一致。

~~~text
blender -b 01_project/CatchBeat.blend --disable-autoexec --python-exit-code 1 -P contacts.py -- ../new-contact-check
{'version': '5.0.0', 'whole': 432, 'subframes': 2481, 'checked_pairs': 1714, 'candidate_pairs': 62440, 'seam_samples': 6843, 'set_boxes': 37, 'minimum_set_box_gap_m': 1.02415, 'min_sole_mm': -0.0006, 'locked_drift_mm': 0.0, 'max_pad_mm': 4.54289, 'max_pin_mm': 0.0, 'transfer_points': 212, 'transfer_max_mm': 1.94117}
SECTIONS 0 [] 0 []
~~~

工程 SHA-256 为 4b1be0a5f1bf78fa2abfdf9e2cde8d6c77b7bd95f099ba21214ce3d78ff82d32。

正片 SHA-256 为 bbafacc7c375e1e53ef182a7cf744cb93a9428e2a58d3287bc9fb48d1a88a592。
