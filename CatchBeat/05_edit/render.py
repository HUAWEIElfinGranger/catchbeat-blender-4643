"""Blender background rerender. Default uses CPU and four reference frames.
Use -- output_directory sample or -- output_directory all or pass a list of frame numbers.
Add --optix to opt into a compatible NVIDIA card on the current workstation.
"""
import bpy as b, sys
from pathlib import Path
s=b.context.scene
args=sys.argv[sys.argv.index('--')+1:]
gpu=next((a for a in args if a=='--optix'or a.startswith('--optix=')),None)
if gpu:
    args.remove(gpu)
    selector=gpu.partition('=')[2].lower()
    p=b.context.preferences.addons['cycles'].preferences
    p.compute_device_type='OPTIX';p.refresh_devices()
    for d in p.devices:d.use=False
    cards=[d for d in p.devices if d.type=='OPTIX' and selector in d.name.lower()]
    if not cards:raise RuntimeError('No OptiX device. Omit --optix to use CPU.')
    cards[0].use=True;s.cycles.device='GPU';s.cycles.denoiser='OPTIX'
    print('OptiX:',cards[0].name)
else:s.cycles.device='CPU'
s.render.use_stamp=False
s.render.use_stamp_filename=False
s.render.use_stamp_date=False
out=Path(args.pop(0)).resolve()
frames=[60,180,288,384] if not args or args[0]=='sample' else range(1,433) if args[0]=='all' else list(map(int,args))
for f in frames:
    assert 1<=f<=432
    shot=1+(f>120)+(f>240)+(f>336)
    fn=out/('SH%02d'%shot)/('CB_%04d.png'%f)
    if fn.exists():raise FileExistsError(fn)
    fn.parent.mkdir(parents=True,exist_ok=True)
    s.frame_set(f);assert s.camera.name=='CAM.%02d'%shot
    s.render.filepath=str(fn);b.ops.render.render(write_still=True)
    with fn.open('rb') as fh:assert fh.read(26)[24:26]==bytes([16,2])
    print('OK',f,fn)
