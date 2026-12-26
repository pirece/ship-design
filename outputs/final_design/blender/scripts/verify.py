"""从空场景导入 GLB，对比全部对象与三个非共线部件中心。"""
from pathlib import Path
import sys,bpy,numpy as np,argparse,json,struct,hashlib
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True)
B=p.parse_args(sys.argv[sys.argv.index('--')+1:]).root.resolve()
path=B/'model/B3_33500_Exterior.glb'
raw=path.read_bytes()
length=struct.unpack('<I',raw[12:16])[0];doc=json.loads(raw[20:20+length])
assert not any(k in doc for k in ['cameras','animations','images'])
assert all('uri' not in b for b in doc['buffers']) and len(doc['scenes'])==1
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(path))
bpy.context.view_layer.update()
original=json.loads((B/'qa/exterior.json').read_text('utf8'))
actual={ob.name:ob for ob in bpy.context.scene.objects}
assert set(actual)==set(original),(set(actual)-set(original),set(original)-set(actual))
err={};bounds=[];base={}
for n,o in actual.items():
    assert o.type=='MESH'
    r=original[n]
    m=o.data;v=np.zeros(3*len(m.vertices),dtype='f');m.vertices.foreach_get('co',v)
    assert np.isfinite(v).all() and np.abs(v).max()>0
    mat=np.array(o.matrix_world);v=v.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
    b=np.array([v.min(0),v.max(0)]);bounds.append(b)
    err[n]=float(abs(b-np.array([r['lo'],r['hi']])).max())
    assert sorted([q.name for q in m.materials])==sorted(r['mats']),(n,r['mats'],[q.name for q in m.materials])
    if n in ('HUB','CR4_SLEW','CR1_GLASS'):base[n]=dict(center_m=b.mean(0).tolist(),error_m=err[n])
print('基准',base,'误差由大到小',sorted(err.items(),key=lambda a:-a[1])[:10])
assert len(base)==3 and max(err.values())<.00005
assert len([n for n in actual if n.startswith('MAU_BLADE')])==4
bbox=np.array(bounds);lo=bbox[:,0].min(0);hi=bbox[:,1].max(0)
result={'GLB_SHA256':hashlib.sha256(raw).hexdigest(),'对象':len(actual),'材质':len(doc['materials']),'离线资源':'全部内嵌','外观件名及各件材质':'与白名单逐件一致','最大包络差_m':max(err.values()),'下界_m':lo.tolist(),'上界_m':hi.tolist(),'三向包络_m':(hi-lo).tolist(),'基准件':base}
(B/'qa/glb_check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
print(result)
