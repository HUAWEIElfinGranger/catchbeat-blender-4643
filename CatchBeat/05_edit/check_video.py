"""Validate all MPEG-4 files against the ordered RGB16 masters with FFmpeg.
Requires Python 3.10+ and FFmpeg 7.1. Run from any directory.
"""
import argparse, csv, hashlib, json, re, statistics, subprocess as sp
from pathlib import Path
R=Path(__file__).resolve().parents[1]
def check(exe,folder,video,start,end,repeat=1,proxy=False):
    dims='640x360' if proxy else '1280x720'
    p=R/video
    base=[exe,'-nostdin','-hide_banner','-nostats','-xerror','-i',str(p)]
    test=sp.run(base+['-map','0','-fps_mode','passthrough','-f','framehash','-'],capture_output=True,check=True)
    header=test.stderr.decode('utf-8','replace').split('Stream mapping:')[0]
    assert 'Audio:' not in header and 'Video: h264' in header and '24 fps' in header and 'bt709' in header,header
    lines=test.stdout.decode('ascii').splitlines()
    assert '#tb 0: 1/24' in lines and '#dimensions 0: '+dims in lines
    frames=[s.split(',') for s in lines if s and not s.startswith('#')]
    count=(end-start+1)*repeat
    assert len(frames)==count,(p,len(frames),count)
    assert all(list(map(int,r[:4]))==[0,i,i,1] for i,r in enumerate(frames))
    hashes=[r[-1].strip() for r in frames]
    if repeat==1:assert len(set(hashes))==count,(p,'duplicate decoded frame')
    vf='[1:v]scale='+dims.replace('x',':')+':flags=lanczos+accurate_rnd:out_color_matrix=bt709:out_range=tv,format=yuv420p[ref];[0:v][ref]psnr=stats_file=-:shortest=1[out]'
    args=base+['-loglevel','error','-f','image2pipe','-framerate','24','-c:v','png','-i','pipe:0','-filter_complex',vf,'-map','[out]','-f','null','-']
    import tempfile
    with tempfile.TemporaryFile() as stream:
        with sp.Popen(args,stdout=stream,stdin=sp.PIPE) as proc:
            for n in range(start,end+1):
                shot=1+(n>120)+(n>240)+(n>336)
                buf=(R/'04_render'/f'SH{shot:02d}'/f'CB_{n:04d}.png').read_bytes()
                for k in range(repeat):proc.stdin.write(buf)
            proc.stdin.close()
            if proc.wait()!=0:raise RuntimeError(video)
        stream.seek(0)
        stats=stream.read().decode('ascii')
    paired=re.findall(r'n:\s*(\d+).*?psnr_avg:([\d.]+)',stats)
    assert [int(x)for x,v in paired]==list(range(1,count+1)),(len(paired),count)
    values=[float(v)for x,v in paired]
    data=dict(video=video,codec='H.264',color='BT.709',dimensions=dims,frames=count,fps=24,seconds=round(count/24,6),audio=False,
              first_source_frame=start,last_source_frame=end,source_repeat=repeat,pts_step='1/24',different_hashes=len(set(hashes)),
              mean_frame_psnr_dB=round(statistics.mean(values),3),min_frame_psnr_dB=min(values),lowest_at_source=start+values.index(min(values))//repeat,
              sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    print(video,count,'frames | PSNR range',min(values),max(values),'dB',flush=True)
    assert min(values)>(25. if proxy else 32.),data
    return data,[(video,i,start+i//repeat,round(i/24,6),values[i],h) for i,h in enumerate(hashes)]
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--ffmpeg',default='ffmpeg')
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    summary=[];all_rows=[]
    targets=[('07_output/CatchBeat.mp4',1,432),('08_preview/handoff-025x.mp4',168,240,4)]
    targets.extend((f'08_preview/SH{i:02d}/proxy.mp4',start,end,1,True) for i,(start,end)in enumerate([(1,120),(121,240),(241,336),(337,432)],1))
    for options in targets:
        obj,rows=check(args.ffmpeg,args.output,*options)
        summary.append(obj);all_rows.extend(rows)
    (args.output/'media.json').write_text(json.dumps(summary,indent=2),'utf8')
    with (args.output/'decoded.csv').open('w',encoding='utf8',newline='')as f:
        w=csv.writer(f);w.writerow(['video','pts_tick_24','source_frame','time_s','psnr_yuv_dB','decoded_yuv420_sha256'])
        w.writerows(all_rows)
    print('VIDEO PASS',len(summary),len(all_rows))
