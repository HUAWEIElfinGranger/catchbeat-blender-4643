"""CatchBeat package audit. Python 3.10+ stdlib, run with python -I -B check_files.py."""
import csv, hashlib, json, struct, zlib, sys
from pathlib import Path
R=Path(__file__).resolve().parent
def require(test,detail):
    if not test:raise ValueError(str(detail))
def read_csv(rel):
    with (R/rel).open(encoding='utf-8-sig',newline='')as st:return list(csv.DictReader(st))
def master(data,f,cam):
    require(data[:8]==b'\x89PNG\r\n\x1a\n'and struct.unpack('>IIBB',data[16:26])==(1280,720,16,2),('RGB16',f))
    pos=8;text={};chunk_ids=[]
    while pos<len(data):
        n=int.from_bytes(data[pos:pos+4],'big')
        c=memoryview(data)[pos+4:pos+12+n];pos+=12+n
        require(len(c)==n+8 and zlib.crc32(c[:-4])&0xffffffff==int.from_bytes(c[-4:],'big'),('PNG CRC',f))
        kind=bytes(c[:4]);chunk_ids.append(kind)
        if kind==b'tEXt':
            k,v=bytes(c[4:-4]).split(b'\x00',1);text[k.decode('latin1')]=v.decode('latin1')
    require(pos==len(data) and chunk_ids[0]==b'IHDR' and chunk_ids[-1]==b'IEND' and b'IDAT' in chunk_ids,('PNG chunks',f))
    require(int(text['Frame'])==f and text['Camera']==cam and text['cycles.ViewLayer.samples']=='24',('Frame / Camera / samples',f,text))
    require(not {'File','Date'}.intersection(text),('Private PNG path',f))
def audit():
    files={p.relative_to(R).as_posix():p for p in R.rglob('*') if p.is_file()}
    require(all(not p.is_symlink()for p in R.rglob('*')),'Symlink detected')
    sums={}
    for line in (R/'SHA256SUMS.txt').read_text('utf8').splitlines():
        h,rel=line.split('  ',1)
        require(rel not in sums,('Duplicate entry',rel));sums[rel]=h
    expected=set(sums)|{'SHA256SUMS.txt'}
    require(expected==set(files),('Missing',sorted(expected-set(files))[:8],'Unexpected',sorted(set(files)-expected)[:8]))
    manifest=json.loads(files['manifest.json'].read_text(encoding='utf8'))
    rows=manifest['files']
    require(len(rows)==len(sums)-1 and {r['path']:r['sha256']for r in rows}=={k:v for k,v in sums.items()if k!='manifest.json'},'Manifest mismatch')
    for r in rows:require(files[r['path']].stat().st_size==r['bytes'],('Size mismatch',r['path']))
    cuts=read_csv('shotlist.csv')
    require(len(cuts)==4 and cuts==manifest['shots'],'shotlist.csv')
    png={}
    for i,(a,z) in enumerate([(1,120),(121,240),(241,336),(337,432)],1):
        r=cuts[i-1];shot=f'SH{i:02d}';cam=f'CAM.{i:02d}'
        require((r['shot'],r['camera'],int(r['first']),int(r['last']),int(r['frames']),int(r['fps']),int(r['seconds']))==(shot,cam,a,z,z-a+1,24,(z-a+1)//24),r)
        for n in range(a,z+1):
            key=r['frames_path']%n
            require(key==f'04_render/{shot}/CB_{n:04d}.png',key)
            png[key]=(n,cam)
        for item in ['contact.png','match.png','proxy.mp4',f'CB_{(a+z)//2:04d}.png']:
            require(f'08_preview/{shot}/'+item in files,(shot,item))
    require(len(png)==432 and set(png)=={p for p in files if p.startswith('04_render/')},'Master list mismatch')
    require(len([p for p in files if p.lower().endswith('.blend')])==1,'Project count')
    log=read_csv('08_preview/QA/render.csv')
    require(len(log)==len(png),'render.csv')
    scene=sums['01_project/CatchBeat.blend']
    provenance=manifest['provenance']
    require(provenance['delivery_blend_sha256']==scene and scene=='4b1be0a5f1bf78fa2abfdf9e2cde8d6c77b7bd95f099ba21214ce3d78ff82d32','Delivery source')
    render_scene=provenance['render_blend_sha256']
    require(render_scene=='93e8dfd7bf53a60655b13a86af374240c63aa5a440daf9ff662ce4c9f4284242','Render source')
    for name,sha in sums.items():
        data=files[name].read_bytes()
        require(hashlib.sha256(data).hexdigest()==sha,('SHA-256',name))
        if name in png:
            f,cam=png[name];master(data,f,cam)
            entry=log[f-1]
            require(int(entry['f'])==f and entry['scene']==render_scene and entry['packed_sha']==sha,('Render log',name))
    require(len(set(sums[n]for n in png))==432,'Duplicate master file')
    qa=json.loads((R/'08_preview/QA/media.json').read_text('utf8'))
    require(len(qa)==6 and all(sums[m['video']]==m['sha256']for m in qa),'Video hash')
    require(qa[0]['frames']==432 and qa[0]['fps']==24 and qa[0]['seconds']==18,'Duration mismatch')
    comparison=json.loads((R/'08_preview/QA/character_check.json').read_text('utf8'))
    require(comparison['source_signatures_match'] and comparison['studio_source_sha256']==scene and comparison['frames']==432,'Cast and motion')
    require(len(comparison['per_role'])==4 and sum(v['rig']['count'] for v in comparison['per_role'].values())==82,'Actor rigs')
    require(manifest['version']=='2.0' and all(x['batch'] in {'studio_preview','studio_completion'}for x in log),'Version or batch')
    require(sum(x['batch']=='studio_preview' for x in log)==129,'Studio reference set')
    require(sum(m['frames'] for m in qa)==1156,'Preview frame count')
    info=json.loads((R/'08_preview/QA/geometry.json').read_text('utf8'))
    require(info['whole']==432 and info['subframes']==2481 and info['overlaps']==[] and info['issues']==[] and info['transfer_max_mm']<=8.,'Contact audit')
    print('PASS | 4 shots | 432 frames | missing 0 | RGB16 1280x720 | 24 fps | 18 s')
    print('SHA-256 OK |',len(sums),'checked files | all master PNG CRCs OK | no unlisted files')
if __name__=='__main__':
    try:audit()
    except Exception as e:
        print('CHECK FAILED:',e,file=sys.stderr);sys.exit(1)
