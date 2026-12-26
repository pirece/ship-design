"""独立重开各场景，查验成对视图、甲板工作状态及四况液舱，复位再渲染。"""
import bpy,json,sys,argparse,hashlib,numpy as np
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--root',type=Path,required=True)
p.add_argument('--device',choices=['CPU','OPTIX'],default='OPTIX')
B=p.parse_args(sys.argv[sys.argv.index('--')+1:]).root.resolve()
cfg=json.loads((B/'config/cameras.json').read_text('utf8'))
loads=json.loads((B/'config/loads.json').read_text('utf8'))
scenes=bpy.data.scenes;main=scenes['B01_full_bow']
assert bpy.context.scene==main and set(scenes.keys())==set(cfg)
assert not bpy.data.libraries
assert len(bpy.data.collections['11_OPENINGS'].objects)==66
records={};states={'SEA_CLOSED','OPEN_89','AFT_45','LIFT_PAIR','DIAG_CH1','DIAG_STOW'}
for name,c in cfg.items():
    s=scenes[name];bpy.context.window.scene=s
    bpy.context.view_layer.update()
    cols={q.name for q in s.view_layers[0].layer_collection.children if not q.exclude}
    assert cols==set(c['visible_sets'])|{'摄影灯'},(name,cols)
    assert len(cols & states)<=1
    if cols & states:assert c['hatch_state'] in cols
    with bpy.context.temp_override(scene=s,view_layer=s.view_layers[0]):
        deps=bpy.context.evaluated_depsgraph_get()
        deps.update()
        evaluated=np.array(s.camera.evaluated_get(deps).matrix_world)
    assert np.allclose(evaluated,c['matrix'],atol=1e-5),(name,evaluated,c['matrix'])
    obs=[o for o in s.view_layers[0].objects if o.type=='MESH']
    if name.startswith('载况_'):
        cond=name.split('_')[1]
        mass=sum(o['重量t'] for o in obs if '重量t' in o and o['舱号'].startswith('CH'))
        assert abs(mass-loads['conditions'][cond]['cargo'])<1e-5
        wbt={o['舱号']:o['重量t'] for o in obs if o.get('舱号','').startswith('WBT5')}
        if cond=='ARR':assert all(abs(wbt['WBT5'+u]-765)<1e-4 for u in 'PS')
        if cond=='DEP':assert not wbt
        assert '水线_'+cond in cols
    records[name]=dict(可见网格=len(obs),相机=s.camera.name,视图层=s.view_layers[0].name)
for a,b in [('B05a_closed','B05b_open'),('B08a_wbt5_dep','B08b_wbt5_arr')]:
    A,D=scenes[a],scenes[b]
    assert A.camera==D.camera and A.camera.matrix_world==D.camera.matrix_world
    for field in ('resolution_x','resolution_y','pixel_aspect_x','pixel_aspect_y','resolution_percentage','use_border','use_crop_to_border'):
        assert getattr(A.render,field)==getattr(D.render,field)
    assert {o for o in A.objects if o.type=='LIGHT'}=={o for o in D.objects if o.type=='LIGHT'}
    assert len(set(cfg[a]['visible_sets'])^set(cfg[b]['visible_sets']))==2
bpy.context.window.scene=main
assert len([o for o in main.view_layers[0].objects if o.type=='MESH'])==290
file=B/'model/B3_33500_Final.blend'
report=dict(文件=file.name,SHA256=hashlib.sha256(file.read_bytes()).hexdigest(),场景数=len(scenes),对象数=len(bpy.data.objects),外链库数=len(bpy.data.libraries),复位场景=main.name,配对='相机对象、矩阵、灯光、画幅及裁切一致',逐场景=records)
sys.argv+=['--quality','reopen','--only','B01_full_bow']
exec((B/'scripts/render.py').read_text('utf8'))
(B/'qa/blend_check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print('重开、切换与复位实渲通过')
