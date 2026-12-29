from pathlib import Path
import sys,json,collections
sys.dont_write_bytecode=True
P=Path(__file__).parent.resolve()
sys.path.insert(0,str(P.parent))
from contacts import *
def raster(f,cam,k,dg,combined,names):
    # Projected footprint at output pixel centres, pinhole of CAM.02 (no lens blur).
    proj=np.asarray(cam.calc_matrix_camera(dg,x=1280,y=720),dtype=float)
    view=np.asarray(cam.matrix_world.inverted())
    p=proj@view
    g=parts[k]
    v=g.v@p[:,:3].T+p[:,3]
    screen=(v[:,:2]/v[:,3:4]+1)*[640,360]
    near=np.floor(screen.min(axis=0)).astype(int);far=np.ceil(screen.max(axis=0)).astype(int)
    eye=cam.matrix_world.translation
    rot=cam.matrix_world.to_3x3()
    c=collections.Counter()
    for y in range(near[1],far[1]):
        for x in range(near[0],far[0]):
            ray=rot@V((((x+.5)/640-1+proj[0,2])/proj[0,0],((y+.5)/360-1+proj[1,2])/proj[1,1],-1))
            if g.bv().ray_cast(eye,ray)[2] is None:continue
            idx=combined.ray_cast(eye,ray)[2]
            c[names[idx] if idx!=None else 'none']+=1
    return dict(f=f,group=k,px=c[k],total=sum(c.values()),by_blue=sum(v for n,v in c.items() if n.startswith('Blue.')),first=dict(c))
rows=[]
for f in range(188,241):
    dg=pose(f)
    names=[];verts=[];polys=[]
    for key,part in parts.items():
        names.extend([key]*len(part.faces))
        polys.extend((np.asarray(part.faces)+len(verts)).tolist())
        verts.extend(part.v.tolist())
    combined=BVHTree.FromPolygons(verts,polys,all_triangles=True)
    assert sc.camera.name=='CAM.02'
    for k in ('Red.Palm.A','Red.Palm.B','Teal.Palm.A','Teal.Palm.B'):
        rows.append(raster(f,sc.camera,k,dg,combined,names))
if '--' in sys.argv:
    output=Path(sys.argv[sys.argv.index('--')+1])
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(rows,indent=1),encoding='utf8')
assert len(rows)==212 and all(r['px']>0 and r['by_blue']==0 for r in rows)
for k in sorted(set(t['group'] for t in rows)):
    a=[r for r in rows if r['group']==k]
    print(k, min(a,key=lambda r:r['px']), 'Max masked by Blue',max(r['by_blue']for r in a),'invisible',[r['f']for r in a if not r['px']])

