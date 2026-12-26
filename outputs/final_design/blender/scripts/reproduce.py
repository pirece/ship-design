"""可分段重建。始终从仓库根目录运行，覆盖本目录内同名派生成果。"""
import argparse,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--blender',type=Path,required=True)
p.add_argument('--stage',choices=['data','check','final','verify','video','finish','all'],required=True)
p.add_argument('--device',choices=['CPU','OPTIX'],default='OPTIX')
a=p.parse_args()
b=Path('outputs/final_design/blender');model=b/'model/B3_33500_Final.blend'
def run(*cmd):
    print('正在运行',*cmd,flush=True);subprocess.run([str(i) for i in cmd],check=True)
def py(name,*args):
    run(sys.executable,b/'scripts'/(name+'.py'),'--root',b,*args)
def bl(name,scene,*args):
    run(a.blender,'--background','--factory-startup',*([scene] if scene else []),'--python-exit-code','1','--python',b/'scripts'/(name+'.py'),'--','--root',b,*args)
steps=['data','check','final','verify','video','finish'] if a.stage=='all' else [a.stage]
for step in steps:
    if step=='data':
        run(sys.executable,b/'scripts/extract.py','--source','outputs/stage3','--out',b)
        for s in ('audit_inputs','check_geometry','loads','sections','drawings','load_sections'):py(s)
    if step=='check':
        bl('build',None,'--check')
        bl('render',b/'.cache/check.blend','--quality','preview','--device',a.device,'--only','B01_full_bow','B07_cargo_cut')
    if step=='final':
        bl('build',None)
        bl('render',model,'--quality','final','--device',a.device)
    if step=='verify':
        bl('reopen',model,'--device',a.device)
        bl('export',model)
        bl('verify',None)
        py('check_geometry','--blender',a.blender,'--blend',model)
    if step=='video':bl('orbit',model)
    if step=='finish':py('finish')

