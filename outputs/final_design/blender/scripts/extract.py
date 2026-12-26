"""只读拆解三个米制原件。交换层保存原索引和双精度坐标。"""
import argparse,csv,hashlib,json,sys,platform,subprocess
from pathlib import Path
import numpy as np
import rhino3dm as rh
from collections import Counter

def save(p,x):
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def xyz(p):
    return [p.X,p.Y,p.Z]
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--source',type=Path,default=Path('outputs/stage3'))
    ap.add_argument('--out',type=Path,default=Path('outputs/final_design/blender'))
    args=ap.parse_args()
    R,B=args.source,args.out
    for d in ('.cache','qa','qa/comparison','config','model','renders','renders/white','renders/overlays'):
        (B/d).mkdir(exist_ok=True,parents=True)
    paths={'B3':'B3_V007_船体舱室及总布置.3dm','02B':'02B_艏尖舱与锚链舱方案比较_V007.3dm','02C':'02C_五舱折叠与起重机分层_V007.3dm'}
    hashes={r['包内路径'].replace(chr(92),'/'):r['SHA256'].lower() for r in csv.DictReader((R/'文件清单_SHA256.csv').open(encoding='utf-8-sig'))}
    src={'目录':R.as_posix(),'坐标':'米，AP/CL/BL 原点，+X 艏，+Y 左舷，+Z 上','矩阵':np.eye(4).tolist(),'python':platform.python_version(),'解释器':sys.executable,'rhino3dm':rh.__version__,'基准':'47a83a518949a981dd189240b7d00ced73bec76b','HEAD':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'模型':{}}
    opening={r['代码']:r for r in csv.DictReader((R/'02_林森崎复核资料/开口与稳性对照_V008.csv').open(encoding='utf-8-sig'))}
    inv=[]; arr={}; sets=Counter()
    for idx,filename in paths.items():
        path,=R.rglob(filename)
        rel=path.relative_to(R).as_posix()
        sha=hashlib.sha256(path.read_bytes()).hexdigest()
        assert sha==hashes[rel],rel
        if idx=='B3':
            assert sha=='56617ca2df683f86692bdd0415a25407c21e849e76fed8ebf53f0285cf468613'
        d=rh.File3dm.Read(str(path)); layers=list(d.Layers)
        assert d.Settings.ModelUnitSystem==rh.UnitSystem.Meters
        assert len(d.Objects)=={'B3':931,'02B':16,'02C':1517}[idx]
        src['模型'][idx]={'路径':rel,'SHA256':sha,'字节':path.stat().st_size,'对象':len(d.Objects),'图层':len(layers),'单位':'m'}
        print(idx,sha,flush=True)
        for i,o in enumerate(d.Objects):
            a,g=o.Attributes,o.Geometry
            l=layers[a.LayerIndex]
            n=a.Name or '未命名'
            k=idx+'_'+str(i).zfill(4)
            b=g.GetBoundingBox(True)
            dest='仅存档'
            if idx=='B3':
                dest=l.Name
                if n=='BEAM' or n.endswith(('_COVER','_WIRE','_BOOM')): dest='原件_02C已替换'
                if l.Name.startswith('13_'): dest='货舱原段_'+n[:3]
            elif idx=='02B':
                if n in ('B_P','B_S'):dest='链舱B'
                elif n.startswith(('B_CHAIN','AXIS_')):dest='链舱核查'
            elif idx=='02C':
                num=int(l.Name[:2])
                if num>=10:
                    dest=['','SEA_CLOSED','DIAG_CH1','AFT_45','OPEN_89','DIAG_STOW','LIFT_PAIR'][num//10]
                    if num%10==1: dest='轴线_'+dest
            row=dict(key=k,source=idx,guid=str(a.ObjectId),name=n,layer=l.Name,layer_visible=l.IsVisible,object_visible=a.Visible,geometry=type(g).__name__,bbox_min=xyz(b.Min),bbox_max=xyz(b.Max),groups=a.GetGroupList() or [],destination=dest,color=list(l.Color),closure=opening[n]['海况关闭条件'] if l.Name=='11_OPENINGS' else '')
            inv.append(row);sets[(idx,l.Name,dest)]+=1
            if isinstance(g,rh.Mesh):
                arr[k+'_v']=np.array([xyz(p) for p in g.Vertices.ToPoint3dArray()],dtype='f8')
                arr[k+'_f']=np.array(g.Faces.ToIntArray(False),dtype='i4').reshape(-1,4)
            elif isinstance(g,rh.PolylineCurve):
                arr[k+'_v']=np.array([xyz(g.Point(j)) for j in range(g.PointCount)],dtype='f8')
            elif isinstance(g,rh.Point):
                arr[k+'_v']=np.array([xyz(g.Location)],dtype='f8')
            elif isinstance(g,rh.NurbsSurface):
                arr[k+'_nurbs']=np.array(json.dumps(g.Encode()))
    assert len(set((o['source'],o['guid']) for o in inv))==len(inv)
    np.savez(B/'.cache/geometry.npz',**arr)
    with (B/'qa/inventory.csv').open('w',encoding='utf-8-sig',newline='') as out:
        w=csv.DictWriter(out,fieldnames=list(inv[0]));w.writeheader();w.writerows(inv)
    save(B/'config/sources.json',src)
    save(B/'config/layer_map.json',{'layers':[dict(source=i,layer=l,destination=t,count=c) for (i,l,t),c in sets.items()],'objects':inv})
    print(len(inv),'个对象，来源映射完整')
if __name__=='__main__':main()

