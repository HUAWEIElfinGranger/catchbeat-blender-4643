"""Measure both shoe soles and near-palm clearance on the evaluated armatures."""
import sys,csv
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from contacts import pose,parts,roles,point,measure,sc
rows=[]
for f in range(1,433):
    pose(f)
    row=dict(frame=f,tc=f'00:00:{(f-1)//24:02d}:{(f-1)%24:02d}',camera=sc.camera.name,hip_m=round(point('Fly','Hips',(0,0,0)).z,5))
    for role in roles:
        for side in ('A','B'):
            row[role+'_sole_'+side+'_mm']=round(float(parts[role+'.Shoe.'+side].lo[2])*1000,5)
    for role in ['Red','Teal','Blue']:
        for side in ('A','B'):
            k=role+'.Palm.'+side
            gap,dev=measure(k)
            row[role+'_pad_'+side+'_mm']=round(gap,5)
            if role=='Blue' and 312<=f<=340:
                bv=parts['Fly.Spine'].bv()
                row[role+'_palm_spine_'+side+'_mm']=round(min(bv.find_nearest(v)[3] for v in parts[k].v)*1000,4)
            else:
                if role=='Blue':row[role+'_palm_spine_'+side+'_mm']=''
    rows.append(row)
out=Path(sys.argv[sys.argv.index('--')+1])
out.parent.mkdir(exist_ok=True,parents=True)
with out.open('w',newline='',encoding='utf8')as stream:
    w=csv.DictWriter(stream,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
for name in ('Fly_sole_A_mm','Fly_sole_B_mm'):
    print(name,'first ground after fall',next(r['frame']for r in rows[239:] if r[name]<.08))
    assert all(abs(r[name])<=.08 for r in rows[297:303])
for name in ('Blue_palm_spine_A_mm','Blue_palm_spine_B_mm'):
    print(name,[(r['frame'],r[name])for r in rows[311:340]if r[name]!='' and r[name]<10])
