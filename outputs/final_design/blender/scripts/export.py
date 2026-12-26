"""只导出关盖状态下选定的外观网格，记录回读基准。"""
import json,bpy,sys,argparse
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True)
B=p.parse_args(sys.argv[sys.argv.index('--')+1:]).root.resolve()
s=bpy.data.scenes['B01_full_bow'];bpy.context.window.scene=s
white=json.loads((B/'config/cameras.json').read_text('utf8'))[s.name]['visible_sets']
bpy.ops.object.select_all(action='DESELECT')
objects=[ob for n in white for ob in bpy.data.collections[n].objects]
assert len(set(objects))==len(objects) and all(o.type=='MESH' for o in objects)
deps=bpy.context.evaluated_depsgraph_get()
def basis(o):
    q=o.evaluated_get(deps);me=q.data
    pts=np.empty(len(me.vertices)*3,dtype='f');me.vertices.foreach_get('co',pts)
    assert np.isfinite(pts).all() and np.abs(pts).max()<180
    pts=pts.reshape(-1,3)+np.array(q.location)
    return dict(ref=o['来源'],lo=pts.min(0).tolist(),hi=pts.max(0).tolist(),mats=[m.name for m in me.materials])
details={}
for ob in objects:
    ob.select_set(True);details[ob.name]=basis(ob)
assert len(bpy.context.selected_objects)==len(objects)
(B/'qa/exterior.json').write_text(json.dumps(details,ensure_ascii=False,indent=2),encoding='utf8')
out=B/'model/B3_33500_Exterior.glb'
result=bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',use_selection=True,use_active_scene=True,export_yup=True,export_apply=True,export_cameras=False,export_lights=False,export_animations=False,export_texcoords=False,export_normals=True,export_extras=False,export_materials='EXPORT')
assert result=={'FINISHED'}
print('外观白名单',len(objects),'件，字节数',out.stat().st_size)
