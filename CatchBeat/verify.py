"""CatchBeat post-unpack check. Blender 5.0.0, read only, use --python-exit-code 1."""
from pathlib import Path
import sys,json,math,os
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from contacts import *
from bpy_extras.object_utils import world_to_camera_view
def verify():
    assert b.app.version[:2]==(5,0),b.app.version
    assert not b.data.libraries and not b.data.movieclips and not b.data.sounds
    assert not b.utils.blend_paths(absolute=True,packed=False)
    assert not [i for i in b.data.images if i.source in {'FILE','TILED','MOVIE','SEQUENCE'} and not i.packed_file]
    assert not [m for m in b.data.materials if m.users<1]
    for x in b.data.meshes:
        assert x.users and len(x.vertices) and len(x.polygons)
        copy=x.copy()
        try:assert not copy.validate(verbose=True),x.name
        finally:b.data.meshes.remove(copy)
    assert not b.data.texts
    for category in ('meshes','materials','objects','actions','images','cameras','lights','curves','armatures','collections','textures','worlds','node_groups'):
        assert not [v.name for v in getattr(b.data,category)if v.users==0],category
    assert len(b.data.scenes)==1
    assert sc.view_settings.look=='AgX - Medium High Contrast'
    assert abs(sc.view_settings.exposure+0.2)<1e-5
    expected=[1.24,1.68,1.8,1.42]
    for i,v in enumerate(expected,1):
        dof=O['CAM.%02d'%i].data.dof
        assert dof.use_dof and abs(dof.aperture_fstop-v)<1e-5
    woven=[m for m in b.data.materials if m.node_tree and any(n.label=='Fine woven dye'for n in m.node_tree.nodes)]
    assert len(woven)==8 and len(b.data.lights)==11
    assert sorted(m.name[:4]for m in sc.timeline_markers)==['SH01','SH02','SH03','SH04']
    assert sc.render.engine=='CYCLES' and sc.cycles.samples==24 and sc.view_settings.view_transform=='AgX'
    assert sc.render.resolution_percentage==100 and (sc.render.resolution_x,sc.render.resolution_y)==(1280,720)
    img=sc.render.image_settings
    assert (img.file_format,img.color_mode,img.color_depth)==('PNG','RGB','16')
    assert sc.render.filepath.replace(chr(92),'/').startswith('//../04_render/'),sc.render.filepath
    assert sc.unit_settings.system=='METRIC' and abs(sc.unit_settings.scale_length-1)<1.e-7
    assert (sc.frame_start,sc.frame_end,sc.render.fps,sc.render.fps_base)==(1,432,24,1.)
    marks=sorted((m.frame,m.camera.name)for m in sc.timeline_markers)
    assert marks==[(1,'CAM.01'),(121,'CAM.02'),(241,'CAM.03'),(337,'CAM.04')]
    assert len(b.data.armatures)==4 and len(b.data.cameras)==4
    for role in roles:
        rig=O['CH.'+role];su=O['Suit.'+role]
        assert rig.type=='ARMATURE' and rig.animation_data.action and len(su.vertex_groups)==15
        assert su.modifiers[0].object==rig and len(su.data.materials)>5
        for suf in ('.A','.B'):
            for k in ('Fore','Calf'):
                constraint=rig.pose.bones[k+suf].constraints[0]
                assert constraint.type=='IK' and constraint.chain_count==2 and not constraint.use_stretch
        shape=su.data.shape_keys.key_blocks
        for sk in list(shape)[1:]:
            if sk.name.startswith('Neck'):
                for v in su.data.vertices:
                    if su.vertex_groups[v.groups[0].group].name=='Head':assert (sk.data[v.index].co-shape[0].data[v.index].co).length<1.e-6
    names=('Red.Palm.A','Red.Palm.B','Teal.Palm.A','Teal.Palm.B')
    height={};foot={};prev=None;margins=[];drift=0.;samples=[];meters=[0.]*4
    for f in range(1,433):
        sc.frame_set(f);cam=sc.camera;idx=(f>120)+(f>240)+(f>336)
        assert cam.name==marks[idx][1],f
        if prev and f!=marks[idx][0]:
            dist=(cam.matrix_world.translation-prev).length
            assert 0.00001<dist<.2,(f,dist)
            meters[idx]+=dist
        prev=cam.matrix_world.translation.copy()
        if 180<=f<=240:
            pose(f);height[f]=point('Fly','Hips',(0,0,0)).z
            pts=[point('Fly','Spine',(0,.355,0)),point('Fly','Thigh.A',(0,.26,0))]
            for k in names:
                ro,_,suf=k.split('.')
                pts.append(point(ro,'Palm.'+suf,(0,.071,0)))
                a,c=measure(k)
                if f==187:assert a>70,(k,a)
                if f>=188:
                    assert max(a,c)<=8,(f,k,'grip failed',a,c)
                    samples.append(a)
                    shoe=parts[ro+'.Shoe.'+suf].v
                    foot.setdefault(k,shoe.copy())
                    drift=max(drift,float(np.linalg.norm(shoe-foot[k],axis=1).max())*1000)
            projections=[world_to_camera_view(sc,cam,p)for p in pts]
            assert all(p.z>0 and 0<p.x<1 and 0<p.y<1 for p in projections)
            margins.append(abs(projections[1].x-projections[0].x)*1280)
    assert len(samples)==212 and drift<.2
    for f,z in [(180,2.400),(188,1.855),(196,1.310),(228,1.565)]:assert abs(height[f]-z)<.001,(f,height[f])
    assert min(height,key=height.get)==196
    # Real reversible fault in memory. The base pose is a relaxed hand, folded away from the wrist control.
    pose(196)
    c=O['CH.Red'].pose.bones['Palm.A'].constraints['03 | Palm lock']
    old=c.mute
    try:
        c.mute=True
        pose(196);fault=measure('Red.Palm.A')
        assert fault[0]>8,('negative test missed',fault)
        print('CONTROL / deliberately muted / F0196 Red.Palm.A / pad gap mm',round(fault[0],4))
    finally:
        c.mute=old
        pose(196)
    assert max(measure('Red.Palm.A'))<8
    res=dict(application=b.app.version_string,frames=432,markers=marks,camera_travel_m=[round(x,4)for x in meters],
             armatures=len(b.data.armatures),bones={x.name:len(x.bones) for x in b.data.armatures},materials=len(b.data.materials),
             meshes=len(b.data.meshes),actions=len(b.data.actions),samples=len(samples),largest_pad_gap_mm=round(max(samples),4),
             largest_foot_change_mm=round(drift,4),screen_min_px=round(min(margins),2),red_A_muted_pad_mm=round(fault[0],3),restored=True)
    print('CATCHBEAT CHECK PASS',json.dumps(res,sort_keys=True))
    if '--'in sys.argv:
        args=sys.argv[sys.argv.index('--')+1:]
        if args:Path(args[0]).write_text(json.dumps(res,ensure_ascii=False,indent=2),'utf-8')
verify()

