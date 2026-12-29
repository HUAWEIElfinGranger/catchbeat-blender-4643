"""Offline, no packages needed. Python 3.10+, FFmpeg with libx264.
python -I -B 05_edit/assemble.py --ffmpeg ffmpeg --output ../new-encodes
"""
import argparse,csv,subprocess as sp
from pathlib import Path
R=Path(__file__).resolve().parents[1]
def cuts():
    with (R/'shotlist.csv').open('r',encoding='utf-8-sig',newline='')as f:rows=list(csv.DictReader(f))
    assert [(int(r['first']),int(r['last'])) for r in rows]==[(1,120),(121,240),(241,336),(337,432)]
    return rows
def encode(exe,files,dest,small=False,slow=False):
    dest.parent.mkdir(exist_ok=True,parents=True)
    size='640:360' if small else '1280:720'
    opts=['-crf','26','-maxrate','950k','-bufsize','1900k']if small else ['-crf','15']
    if slow:opts=['-crf','17']
    vf='scale='+size+':flags=lanczos+accurate_rnd:out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    args=[str(exe),'-nostdin','-v','error','-xerror','-n','-f','image2pipe','-framerate','6' if slow else '24','-c:v','png','-i','pipe:0','-map_metadata','-1','-an','-vf',vf,
       '-c:v','libx264','-pix_fmt','yuv420p','-preset','medium','-threads','8',*opts,'-g','48','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-movflags','+faststart+write_colr']
    if slow:args+=['-r','24']
    if not small and not slow:args+=['-force_key_frames','0,5,10,14']
    args.append(str(dest))
    with sp.Popen(args,stdin=sp.PIPE)as proc:
        for p in files:proc.stdin.write(p.read_bytes())
        proc.stdin.close()
        if proc.wait():raise RuntimeError(dest)
    print('Encoded',dest.name,len(files),dest.stat().st_size,flush=True)
def main():
    a=argparse.ArgumentParser()
    a.add_argument('--ffmpeg',default='ffmpeg');a.add_argument('--output',type=Path,required=True)
    a.add_argument('--select',nargs='+',default=['SH01','SH02','SH03','SH04','main','slow'])
    opt=a.parse_args()
    allfiles=[]
    for row in cuts():
        files=[R/(row['frames_path']%i) for i in range(int(row['first']),int(row['last'])+1)]
        if row['shot']in opt.select:encode(opt.ffmpeg,files,opt.output/'08_preview'/row['shot']/'proxy.mp4',small=True)
        allfiles.extend(files)
    if 'slow'in opt.select:encode(opt.ffmpeg,allfiles[167:240],opt.output/'08_preview'/'handoff-025x.mp4',slow=True)
    if 'main'in opt.select:encode(opt.ffmpeg,allfiles,opt.output/'07_output'/'CatchBeat.mp4')
if __name__=='__main__':main()
