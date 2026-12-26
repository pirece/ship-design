"""从交换网格派生剖视副本。对封闭体保留截面，外板只留真实交线。"""
from pathlib import Path
import argparse,json
import numpy as np
import trimesh as tm
import manifold3d as md

parser=argparse.ArgumentParser()
parser.add_argument('--root',type=Path,required=True)
B=parser.parse_args().root
C=B/'.cache'
objs=json.loads((B/'config/layer_map.json').read_text('utf8'))['objects']
loads=json.loads((B/'config/loads.json').read_text('utf8'))
raw=np.load(C/'geometry.npz')
liquid=np.load(C/'loads.npz')
h=np.load(C/'hull.npz')
hull=tm.Trimesh(h['v'],h['f'],process=False)
X,Y,Z=np.eye(3)
records=[];data={}
def mesh(cache,k):
    v=cache[k+'_v'];f=cache[k+'_f']
    if f.shape[1]==4:
        f=np.vstack((f[:,:3],f[f[:,2]!=f[:,3]][:,[0,2,3]]))
    return tm.Trimesh(v,f,process=False)
def solid(coll,n,m,mat,src,smooth=False):
    if not len(m.faces):return
    key='S%03d'%len(records)
    m.remove_unreferenced_vertices()
    records.append(dict(group=coll,key=key,name=n,mat=mat,src=src,smooth=smooth))
    data[key+'_v']=m.vertices;data[key+'_f']=m.faces.astype('i4')
def line(coll,n,pts,mat,r,src):
    if len(pts)<2:return
    key='L%03d'%len(records)
    records.append(dict(group=coll,key=key,name=n,mat=mat,src=src,r=r))
    data[key+'_v']=np.asarray(pts)
def trace(coll,n,m,pt,normal,mat,r,src,shift=0):
    q=m.section(normal,pt)
    if q is None:return
    for p in q.discrete:
        line(coll,n,p+shift*normal,mat,r,src)
def clip(m,pt,normal,cap=False):
    if cap:
        assert m.is_watertight
        f=m.faces if m.volume>0 else m.faces[:,::-1]
        body=md.Manifold(md.Mesh64(np.array(m.vertices),np.array(f,dtype='u8',order='C')))
        assert body.status()==md.Error.NoError
        out=body.trim_by_plane(tuple(normal),float(normal@pt)).to_mesh64()
        clipped=tm.Trimesh(out.vert_properties[:,:3],out.tri_verts,process=False)
        assert clipped.is_watertight and clipped.is_winding_consistent
        return clipped
    return m.slice_plane(pt,normal,cap=False)
def slab(m,cap=False):
    return clip(clip(m,34.2*X,X,cap),44.8*X,-X,cap)
def split_colors(m,coll,n):
    for s,mat in ((1,'干舷'),(-1,'水下')):
        solid(coll,n+mat,clip(m,8.15*Z,s*Z),mat,'01_HULL',True)
for k,c in loads['conditions'].items():
    normal=Z-c['slope']*X
    trace('水线_'+k,'WL_'+k,hull,Z*c['aft'],normal,'水线',.094,'01_HULL / '+c['source'])
for j,p in enumerate(json.loads((C/'hull_seams.json').read_text('utf8'))):
    line('艏部接缝','曲面共边_%02d'%j,p,'接缝',.028,'01_HULL')
for o in objs:
    if o['source']!='B3':continue
    k=o['key'];n=o['name'];d=o['destination']
    if d[:2] in ('22','23','24') and o['bbox_max'][0]>144 and o['bbox_min'][1]<=0:
        v=raw[k+'_v']
        line('艏部型线',n,v,'型线' if d[:2]!='23' else '水线',.018,k)
    if d[:2] in ('02','05'):
        m=mesh(raw,k)
        if m.bounds[1,1]>.035:
            a=clip(m,.035*Y,Y,True)
            solid('07_甲板剖面',n,a,'围板' if d[:2]=='05' else ('甲板' if n=='MAIN_DECK_SKIN' else '楼甲板'),k)
            if m.bounds[0,0]<26:
                solid('06_机舱剖面',n,clip(a,26*X,-X,True),'甲板',k)
        if m.bounds[1,0]>34.2 and m.bounds[0,0]<44.8:
            solid('08_横剖',n,slab(m,True),'围板' if d[:2]=='05' else '甲板',k)
    if d in ('17_FUEL','18_WATER','19_LUBE','20_SERVICE') and o['bbox_min'][0]<26 and o['bbox_max'][1]>0:
        mat={'17':'燃油','18':'淡水','19':'滑油','20':'服务'}[d[:2]]
        solid('06_机舱剖面',n,mesh(raw,k),mat,k)
    if n.startswith('WBT5') and d=='14_BAL_WING':
        m=mesh(raw,k)
        trace('08_横剖',n+'轮廓',m,34.2*X,X,'剖缘',.047,k,-.02)
        a=slab(m,True)
        solid('08_空舱',n+'空舱截体',a,'空舱',k)
        lev=next(t['z'] for t in loads['meshes'] if t['condition']=='ARR' and t['tank']==n[:5])
        b=clip(a,lev*Z,Z,True)
        solid('08_抵港',n+'液面上方',b,'空舱',k)
        key=next(t['key'] for t in loads['meshes'] if t['condition']=='ARR' and t['tank']==n[:5])
        water=slab(mesh(liquid,key),True)
        solid('08_抵港',n+'压载水',water,'压载',key)
        t=next(t for t in loads['meshes'] if t['key']==key)
        line('08_抵港',n+'液面',[v for v in sorted(water.vertices[(abs(water.vertices[:,0]-34.2)<1e-5)&(abs(water.vertices[:,2]-t['z'])<1e-5)],key=lambda a:a[1])],'液面',.05,key)
print('生成船壳剖面',flush=True)
half=clip(hull,.035*Y,Y)
split_colors(half,'07_外板','纵剖')
trace('07_外板','切口',hull,.035*Y,Y,'剖缘',.075,'01_HULL')
eng=clip(half,26*X,-X)
solid('06_机舱剖面','外板内侧',eng,'剖壳','01_HULL',True)
trace('06_机舱剖面','纵切口',clip(hull,26*X,-X),.035*Y,Y,'剖缘',.06,'01_HULL')
trace('06_机舱剖面','横切口',half,26*X,X,'剖缘',.06,'01_HULL')
# 下段外边界由 WBT5 自身提供，去除与之共面的壳体，保留中间和上段。
cross=slab(hull)
solid('08_横剖','双舷外板',clip(cross,10.46*Z,Z),'剖壳','01_HULL',True)
solid('08_横剖','中间外板',clip(clip(cross,-1.184*Y,Y),1.184*Y,-Y),'剖壳','01_HULL',True)
trace('08_横剖','双舷切口',hull,34.2*X,X,'剖缘',.065,'01_HULL')
for i in range(1,6):
    tank='CH'+str(i);k='CARGO_'+tank
    m=mesh(liquid,k)
    b=mesh(liquid,tank+'_boundary')
    trace('07_货物',tank+'舱界',b,.035*Y,Y,'剖缘',.052,tank)
    a=clip(m,.035*Y,Y,True)
    solid('07_货物',tank+'等效货面',a,'散货',k)
    if i==5:
        solid('08_横剖','第五货舱',slab(m,True),'散货',k)
        trace('08_横剖','第五舱边线',b,34.2*X,X,'剖缘',.043,tank,-.02)
line('07_型深','型深 D',[[0,-.21,loads['depth']],[loads['conditions']['DEP']['lpp'],-.21,loads['depth']]],'型深',.081,'04 / D')
for n,z in (('围板顶',loads['coaming']),('控制面',loads['control'])):
    line('07_辅助',n,[[26,-.22,z],[156,-.22,z]],'型线' if n=='围板顶' else '水线',.045,'05_HATCH')
np.savez(C/'sections.npz',**data)
(C/'sections.json').write_text(json.dumps(records,ensure_ascii=False),encoding='utf8')
print('派生剖体与几何交线',len(records))
