"""Offline deformed-mesh contact audit for CatchBeat. Run inside Blender 5.0.
blender -b 01_project/CatchBeat.blend --disable-autoexec --python-exit-code 1 -P contacts.py -- path/to/new/output
Masks only sewn joints of each performer. No pair of dancers is masked.
"""
from pathlib import Path
import sys, csv, json, itertools, time
import bpy as b
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
O=b.data.objects;sc=b.context.scene
roles=('Fly','Red','Teal','Blue')
class Part:
    def __init__(self,tri):
        self.idx,faces=np.unique(tri,return_inverse=True)
        self.faces=faces.reshape(-1,3).tolist()
        self.count=0
    def pose(self,v):
        self.v=v[self.idx];self.lo=self.v.min(axis=0);self.hi=self.v.max(axis=0)
        self.tree=None
    def bv(self):
        if self.tree is None:self.tree=BVHTree.FromPolygons(self.v.tolist(),self.faces,all_triangles=True)
        return self.tree
def split(role,ob):
    me=ob.data;me.calc_loop_triangles()
    arr=np.empty(3*len(me.loop_triangles),np.int32)
    me.loop_triangles.foreach_get('vertices',arr)
    tri=arr.reshape(-1,3)
    labels=np.array([ob.vertex_groups[v.groups[0].group].name for v in me.vertices])
    assert (labels[tri]==labels[tri[:,0],None]).all()
    return {role+'.'+k:Part(tri[labels[tri[:,0]]==k])for k in np.unique(labels)}
jointset={frozenset(['Hips','Spine']),frozenset(['Head','Spine'])}
for j in ['.A','.B']:
    for a,c in [('Thigh','Calf'),('Shoe','Calf'),('Upper','Fore'),('Fore','Palm')]:jointset.add(frozenset([a+j,c+j]))
    jointset.add(frozenset(['Spine','Upper'+j]));jointset.add(frozenset(['Hips','Thigh'+j]))
parts={};groups={};cache={}
def pose(f):
    sc.frame_set(int(f),subframe=f-int(f));dg=b.context.evaluated_depsgraph_get()
    for role in roles:
        ev=O['Suit.'+role].evaluated_get(dg)
        if role not in groups:
            groups[role]=split(role,ev);parts.update(groups[role])
        W=np.asarray(ev.matrix_world,dtype=np.float32)
        v=np.empty(3*len(ev.data.vertices),np.float32);ev.data.vertices.foreach_get('co',v)
        v=v.reshape(-1,3)@W[:3,:3].T+W[:3,3]
        for k,item in groups[role].items():item.pose(v)
        cache[role]=O['CH.'+role].evaluated_get(dg)
    return dg
def point(role,k,p):
    a=cache[role]
    return a.matrix_world@a.pose.bones[k].matrix@V(p)
def paired(name):
    role,k,j=name.split('.');assert k=='Palm'
    if role=='Teal':return 'Fly.Thigh.'+('B' if j=='A' else 'A')
    if role=='Red':return 'Fly.Spine'
    return 'Fly.Spine' if j=='A' else 'Fly.Hips'
def measure(name):
    role,k,j=name.split('.')
    cloth=parts[paired(name)]
    p=point(role,k+'.'+j,(0,.071,.022))
    # Nearest ACTUAL deformed palm vertex, then closest point on actual garment triangles
    v=parts[name].v
    contact=v[np.argmin(np.sum((v-np.asarray(p))**2,axis=1))]
    assert np.linalg.norm(contact-np.asarray(p))<.0001,(name,'wrong pad vertex')
    gap=cloth.bv().find_nearest(contact)[3]*1000
    target=point('Fly','PIN.'+role+'.'+j,(0,0,0))
    wrist=point(role,k+'.'+j,(0,0,0))
    dev=(target-wrist).length*1000
    return gap,dev
def inside(point,tree):
    # Parity in a non-axis direction. Confirm on a second direction if positive.
    for vec in [(.703,.077,.672),(.102,.836,-.519)]:
        orig=V(point);d=V(vec).normalized();count=0
        for _ in range(64):
            loc,_,idx,_=tree.ray_cast(orig,d,2.)
            if idx is None:break
            count+=1;orig=loc+d*.000003
        if count%2==0:return False
    return True
def first_hit(cam,p,parts):
    src=cam.matrix_world.translation;v=p-src
    # only cast against body parts. No scene set lies between the camera and actors.
    out=[];orig=np.asarray(src);inv=1/np.where(abs(np.asarray(v))>1e-9,np.asarray(v),1e-9)
    lo=(np.array([item.lo for item in parts.values()])-orig)*inv
    hi=(np.array([item.hi for item in parts.values()])-orig)*inv
    keys=list(parts)
    for i in np.nonzero((np.minimum(lo,hi).max(axis=1)<=np.maximum(hi,lo).min(axis=1))&(np.minimum(lo,hi).max(axis=1)<1.05))[0]:
        k=keys[i];dist=parts[k].bv().ray_cast(src,v.normalized(),v.length+.056)[3]
        if dist is not None:out.append((dist,k))
    return min(out)[1] if out else ''
def visible(cam,key):
    # Report the number of unobstructed surface sight lines in the screen-space test area.
    a=parts[key];v=a.v
    if key=='Fly.Spine':
        p=point('Fly','Spine',(0,.355,0))
        v=v[np.abs(v[:,0]-p.x)<.071]
    if key=='Fly.Thigh.A':
        p=point('Fly','Thigh.A',(0,.26,0))
        v=v[np.abs(v[:,0]-p.x)<.069]
    if not len(v):return 0
    origin=cam.matrix_world.translation
    pts=v[np.linspace(0,len(v)-1,19).astype(int)]
    return sum(first_hit(cam,V(p),parts)==key for p in pts)
def audit(dest,start=1,stop=432,quarter=True):
    t=time.perf_counter()
    pose(start);keys=list(parts);assert len(keys)==60
    pairs=[]
    for i,x in enumerate(keys):
        for j,y in enumerate(keys[:i]):
            if x.split('.')[0]==y.split('.')[0] and frozenset([x.partition('.')[2],y.partition('.')[2]])in jointset:continue
            pairs.append((i,j))
    fi,se=np.asarray(pairs).T
    bounds=[]
    dg=b.context.evaluated_depsgraph_get()
    for ob in sc.objects:
        if ob.type!="MESH" or ob.name.startswith("Suit."):continue
        ev=ob.evaluated_get(dg)
        points=np.asarray([ev.matrix_world@V(c)for c in ev.bound_box])
        if points[:,2].max()<=.002:continue
        # A single stand mesh may also include bulbs on the back wall.
        # Partition long sets at triangle boundaries before computing distance bounds.
        if ob.name.startswith('PR.Ladders'):
            ev.data.calc_loop_triangles()
            coord=np.asarray([ev.matrix_world@v.co for v in ev.data.vertices])
            tris=coord[np.array([tuple(t.vertices)for t in ev.data.loop_triangles])]
            back=tris[:,:,1].min(axis=1)>4.
            for zone in [tris[back],tris[~back]]:
                if len(zone):bounds.append([zone.min(axis=(0,1)),zone.max(axis=(0,1))])
        else:bounds.append([points.min(axis=0),points.max(axis=0)])
    blo,bhi=np.asarray(bounds).transpose(1,0,2);set_dist=999.
    logs=[];overlaps=[];bad=[];feet={};hand=[];frame_sight=[]
    sub=0;candidate=0;seams=0;floor_low=0.;lock=0.
    vp=[]
    def samp(f):
        # Whole timeline at quarters, denser on launch, transfer and landing.
        return 24 if 172<=f<=202 else 8 if 64<=f<=123 or 239<=f<=320 else 4
    for n in range(start,stop+1):
        div=samp(n) if quarter else 1
        for jj in range(div if n<stop else 1):
            f=n+jj/div;dg=pose(f);cam=sc.camera
            if jj:sub+=1
            lo=np.stack([parts[k].lo for k in keys]);hi=np.stack([parts[k].hi for k in keys])
            low=float(1000*lo[:,2].min());floor_low=min(floor_low,low)
            dist=np.maximum(np.maximum(blo[None,:,:]-hi[:,None,:],lo[:,None,:]-bhi[None,:,:]),0.)
            gap_set=float(np.sqrt(np.sum(dist*dist,axis=2).min()));set_dist=min(set_dist,gap_set)
            if gap_set<=0:bad.append([f,'check set clearance'])
            if low<-.08:bad.append([f,'below floor',keys[lo[:,2].argmin()],low])
            if jj==0:
                for role in roles:
                    height=min(float(parts[role+'.Shoe.'+s].lo[2])*1000 for s in 'AB')
                    if (role!='Fly' or f<=80 or f>=298) and height>.11:bad.append([f,role,'no planted foot',height])
            if 188<=f<=240:
                for role in ('Red','Teal'):
                    for q in 'AB':
                        k=role+'.Shoe.'+q
                        v=parts[k].v
                        if k not in feet:feet[k]=v.copy()
                        drift=float(np.linalg.norm(v-feet[k],axis=1).max())*1000
                        lock=max(lock,drift)
                        if drift>.2:bad.append([f,k,'plant',drift])
            idx=np.nonzero(np.all((lo[fi]<hi[se])&(lo[se]<hi[fi]),axis=1))[0]
            candidate+=len(idx)
            for i,j in zip(fi[idx],se[idx]):
                ka,kb=keys[i],keys[j];a,c=parts[ka],parts[kb]
                hit=a.bv().overlap(c.bv())
                if hit:
                    # Thigh caps sewn INSIDE waistband, only first 13.2 cm around hip seam.
                    if ka.split('.')[0]==kb.split('.')[0] and {'Thigh','Spine'}=={ka.split('.')[1],kb.split('.')[1]}:
                        item=ka if 'Thigh' in ka else kb
                        seg=parts[item];role,_,q=item.split('.')
                        o=point(role,'Thigh.'+q,(0,0,0))
                        u=point(role,'Thigh.'+q,(0,1,0))-o
                        faces=np.asarray([seg.faces[p if item==ka else r] for p,r in hit])
                        pts=seg.v[faces]
                        mx=((pts-np.asarray(o))@np.asarray(u)).min(axis=1).max()
                        if mx<=.132:
                            seams+=1;continue
                    overlaps.append([round(f,5),ka,kb,len(hit)])
                else:
                    for inner,outer,ki,ko in [(a,c,ka,kb),(c,a,kb,ka)]:
                        if np.all(inner.lo>outer.lo) and np.all(inner.hi<outer.hi) and inside(inner.v[0],outer.bv()):
                            overlaps.append([round(f,5),ki,ko,'contained'])
            if jj==0:
                assert cam.name=='CAM.%02d'%(1+(f>120)+(f>240)+(f>336))
                row=dict(frame=n,camera=cam.name,lower_mm=round(low,4),broad_phase_pairs=len(idx))
                for role in roles:
                    row[role+'_sole_mm']=round(min(float(parts[role+'.Shoe.'+s].lo[2])*1000 for s in 'AB'),4)
                for field,p in [('hip',point('Fly','Hips',(0,0,0))),('back',point('Fly','Spine',(0,.355,0))),('leg',point('Fly','Thigh.A',(0,.26,0)))]:
                    pt=world_to_camera_view(sc,cam,p)
                    row[field+'_x_px']=round(pt.x*1280,2);row[field+'_y_px']=round(720-pt.y*720,2)
                    row[field+'_z_m']=round(p.z,5)
                logs.append(row)
                if 180<=f<=240:
                    sr=dict(frame=n)
                    for item in ['Red.Palm.A','Teal.Palm.B','Fly.Spine','Fly.Thigh.A']:
                        sr[item]=visible(cam,item)
                        if f>=188 and not sr[item]:bad.append([f,'occluded',item])
                    frame_sight.append(sr)
            for role in ['Red','Teal','Blue']:
                for q in 'AB':
                    start_pin,end_pin={'Red':(188,303),'Teal':(188,298),'Blue':(66,174)if q=='A'else(125,180)}[role]
                    held=start_pin<=f<=end_pin
                    if not(held or (not jj and 174<=f<=245)):continue
                    k=role+'.Palm.'+q
                    gap,dev=measure(k)
                    wp=point(role,'Palm.'+q,(0,0,0));pin=point('Fly','PIN.'+role+'.'+q,(0,0,0))
                    hand.append(dict(frame=round(f,5),palm=k,cloth=paired(k),held=int(held),pad_to_cloth_mm=round(gap,5),wrist_to_pin_mm=round(dev,5),
                        wrist_x_m=round(wp.x,6),wrist_y_m=round(wp.y,6),wrist_z_m=round(wp.z,6),pin_x_m=round(pin.x,6),pin_y_m=round(pin.y,6),pin_z_m=round(pin.z,6)))
                    if held and (gap>8 or dev>8):bad.append([round(f,4),k,'miss',round(gap,4),round(dev,4)])
        if n%24==0:print('CHECK',n,round(time.perf_counter()-t,1),len(bad),len(overlaps),flush=True)
    if dest:dest.mkdir(exist_ok=True,parents=True)
    for name,rows in [('timeline',logs),('grip',hand),('camera',frame_sight)]:
        if dest and rows:
            with (dest/(name+'.csv')).open('w',encoding='utf-8',newline='')as stream:
                w=csv.DictWriter(stream,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    active=[x for x in hand if x['held']]
    handoff=[x for x in active if 188<=x['frame']<=240 and x['frame']==int(x['frame'])]
    data=dict(version=b.app.version_string,whole=len(logs),subframes=sub,checked_pairs=len(pairs),candidate_pairs=candidate,
        seam_samples=seams,set_boxes=len(bounds),minimum_set_box_gap_m=round(set_dist,5),min_sole_mm=round(floor_low,5),locked_drift_mm=round(lock,5),max_pad_mm=max([x['pad_to_cloth_mm']for x in active],default=None),
        max_pin_mm=max([x['wrist_to_pin_mm']for x in active],default=None),transfer_points=len(handoff),
        transfer_max_mm=max([x['pad_to_cloth_mm'] for x in handoff],default=None),overlaps=overlaps,issues=bad)
    if dest:(dest/'geometry.json').write_text(json.dumps(data,indent=2,ensure_ascii=False),'utf-8')
    print({k:v for k,v in data.items()if k not in ['issues','overlaps']})
    print('SECTIONS',len(bad),bad[:6],len(overlaps),overlaps[:6])
    assert not overlaps and not bad,'See geometry.json'
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--'in sys.argv else []
    audit(Path(args[0]) if args else None,int(args[1])if len(args)>1 else 1,int(args[2]) if len(args)>2 else 432,'whole' not in args)

