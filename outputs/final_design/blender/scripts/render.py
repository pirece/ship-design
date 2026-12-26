"""在干净进程中选取已存镜位，输出透明主图。"""
import bpy,sys,argparse,json,time
from pathlib import Path
parser=argparse.ArgumentParser()
parser.add_argument('--root',type=Path,required=True)
parser.add_argument('--quality',choices=['preview','final','reopen'],default='preview')
parser.add_argument('--only',nargs='*')
parser.add_argument('--device',choices=['CPU','OPTIX'],default='OPTIX')
a=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
B=a.root.resolve()
if a.device=='OPTIX':
    p=bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type='OPTIX';p.refresh_devices()
    for d in p.devices:d.use=d.type=='OPTIX'
    assert any(d.use for d in p.devices)
cams=json.loads((B/'config/cameras.json').read_text('utf8'))
for name,config in cams.items():
    if a.only and name not in a.only:continue
    if not (name.startswith('B') or name.startswith('参考_')):continue
    start=time.time()
    s=bpy.data.scenes[name];bpy.context.window.scene=s
    s.cycles.device='GPU' if a.device=='OPTIX' else 'CPU'
    s.cycles.use_adaptive_sampling=True
    s.cycles.adaptive_threshold=.03;s.cycles.use_denoising=True
    s.cycles.denoiser='OPENIMAGEDENOISE'
    if a.quality=='final':
        s.cycles.samples=20
        path=B/'renders'
        if name.startswith('参考_'):path=path/'overlays'
    else:
        s.cycles.samples=5;s.render.resolution_x=1280
        s.render.resolution_y=round(1280*config['height']/config['width'])
        path=B/'qa'/a.quality
    path.mkdir(exist_ok=True,parents=True)
    s.render.filepath=str(path/(name+'.png'))
    print('开始',name,s.render.resolution_x,s.render.resolution_y,flush=True)
    bpy.ops.render.render(write_still=True,scene=name)
    print('完成',name,round(time.time()-start,1),'秒',flush=True)
bpy.context.window.scene=bpy.data.scenes['B01_full_bow']
