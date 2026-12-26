"""后台生成可编辑主件。视图使用链接的集合，切换场景不依赖驱动或插件。"""
import bpy,bmesh,sys,json,math,argparse
from pathlib import Path
from mathutils import Vector,Quaternion
import numpy as np
args=argparse.ArgumentParser()
args.add_argument('--root',type=Path,required=True)
args.add_argument('--check',action='store_true')
opt=args.parse_args(sys.argv[sys.argv.index('--')+1:])
B=opt.root.resolve();C=B/'.cache'
def read(p):return json.loads((B/p).read_text('utf8'))
def save(p,v):(B/p).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
main=bpy.context.scene
main.name='B01_full_bow'
src=read('config/sources.json')
src['Blender']=bpy.app.version_string
src['Blender路径']=bpy.app.binary_path
src['内置Python']=sys.version
save('config/sources.json',src)
geo=np.load(C/'geometry.npz');lay=read('config/layer_map.json')['objects']
h=np.load(C/'hull.npz')
ld=read('config/loads.json');liquid=np.load(C/'loads.npz')
sc=np.load(C/'sections.npz')
# 检查阶段采用基础色。终版在同一套几何上处理材质与灯光。
palette={
'干舷':'183C58','水下':'A74134','甲板':'547F7B','楼甲板':'365A6A','围板':'345D60','舱盖':'488F8B','加强材':'275B61',
'上建':'F1EEE1','玻璃':'134462','甲板边':'9BBDB9','吊机':'E8AD49','主臂':'F4BC50','桅杆':'364E5B','缆索':'283740','桨':'D09441','轴':'919FA4','舵':'A64431',
'救生艇':'F07128','烟囱':'233A50','色带':'EF7937','系泊':'536574','链舱':'BA8C52','机组':'45879A','锅炉':'C88254','主机':'E6AC4E','应急':'DB6948',
'舱界':'BCC7CD','压载':'0C9EDB','燃油':'9B7455','滑油':'9B926A','淡水':'4BB4A2','服务':'A88394','散货':'DAA14F','扣除':'E04436','空舱':'BED4DE',
'水线':'45DEEB','液面':'5CF4FF','剖壳':'9BAEB8','剖缘':'1C3F55','型线':'F1CB69','接缝':'F7D28B','型深':'226885'}
mats={}; specs={}
def linear(c):
    t=int(c,16)/255
    return t/12.92 if t<=.04045 else ((t+.055)/1.055)**2.4
for name,s in palette.items():
    c=tuple(linear(s[i:i+2]) for i in (0,2,4))+(1.,)
    m=bpy.data.materials.new(name);m.diffuse_color=c;m.use_nodes=True;mats[name]=m
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=c
    metal=0.;rough=.52
    if not opt.check:
        metal,rough={'桨':(.68,.29),'轴':(.67,.3),'玻璃':(.32,.18),'干舷':(.14,.36),'水下':(.12,.45),'舵':(.13,.45),'主臂':(.15,.37),'吊机':(.12,.39),'散货':(0,.88),'压载':(.09,.29)}.get(name,(.08,.47))
    bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
    glow={'水线':.7,'液面':.5,'型线':.38,'接缝':.3,'型深':.12}.get(name,0)
    if glow:
        bs.inputs['Emission Color'].default_value=c;bs.inputs['Emission Strength'].default_value=glow
    if name=='散货' and not opt.check:
        nodes=m.node_tree.nodes;links=m.node_tree.links
        noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=7;noise.inputs['Detail'].default_value=3
        tc=nodes.new('ShaderNodeTexCoord');links.new(tc.outputs['Object'],noise.inputs['Vector'])
        mix=nodes.new('ShaderNodeMixRGB');mix.inputs[1].default_value=tuple(q*.67 for q in c[:3])+(1,);mix.inputs[2].default_value=tuple(q*1.2 for q in c[:3])+(1,)
        links.new(noise.outputs[0],mix.inputs[0]);links.new(mix.outputs[0],bs.inputs['Base Color'])
        noise.location=(-540,400);tc.location=(-780,400);mix.location=(-260,400)
    specs[name]=dict(sRGB='#'+s,roughness=rough,metallic=metal,emission=glow)
save('config/materials.json',specs)
cols={}
def col(n):
    if n not in cols:
        c=bpy.data.collections.new(n);cols[n]=c
        c.color_tag='COLOR_04' if n.startswith(('水线','实装')) else ('COLOR_02' if n.startswith('DIAG') else 'COLOR_05')
    return cols[n]
def newob(group,n,d,ref):
    ob=bpy.data.objects.new(n,d);col(group).objects.link(ob);ob['来源']=ref
    return ob
def curve(group,n,v,mat,ref,r=0):
    cu=bpy.data.curves.new(n,'CURVE');cu.dimensions='3D';cu.resolution_u=1
    cu.bevel_depth=r;cu.bevel_resolution=2;cu.use_fill_caps=True
    sp=cu.splines.new('POLY');sp.points.add(len(v)-1)
    sp.points.foreach_set('co',np.column_stack((v,np.ones(len(v)))).astype('f').ravel())
    cu.materials.append(mats[mat])
    return newob(group,n,cu,ref)
def make(group,n,v,f,mat,ref,smooth=False,bevel=0):
    m=bpy.data.meshes.new(n);ctr=(v.min(0)+v.max(0))/2
    m.vertices.add(len(v));m.vertices.foreach_set('co',np.asarray(v-ctr,dtype='f',order='C').ravel())
    if f.shape[1]==4:
        lens=np.where(f[:,3]==f[:,2],3,4).astype('i')
        idx=f[np.arange(4)<lens[:,None]]
    else:
        lens=np.full(len(f),3,dtype='i');idx=f.ravel()
    m.loops.add(len(idx));m.loops.foreach_set('vertex_index',np.asarray(idx,dtype='i'))
    m.polygons.add(len(f));m.polygons.foreach_set('loop_start',np.cumsum(lens,dtype='i')-lens)
    m.update(calc_edges=True);m.shade_flat()
    m.materials.append(mats[mat])
    ob=newob(group,n,m,ref);ob.location=ctr.tolist()
    if smooth:
        m.shade_smooth();m.set_sharp_from_angle(angle=math.radians(38))
    if bevel and not opt.check:
        md=ob.modifiers.new('边缘高光','BEVEL');md.width=bevel;md.segments=3;md.limit_method='ANGLE';md.angle_limit=.6;md.harden_normals=True
        md=ob.modifiers.new('面法线','WEIGHTED_NORMAL');md.keep_sharp=True
    return ob
def mat_for(n,d):
    if n.startswith(('PORTLIGHT','NAV_GLASS')) or n.endswith('_GLASS'):return '玻璃'
    if n in ('PAFT','PFORE'):return '楼甲板'
    if n.startswith('DECK_'): return '甲板边'
    if n in ('STACK','STACK_STRIPE'):return '烟囱' if n=='STACK' else '色带'
    if n.endswith('_RIM'):return '围板'
    if n.startswith(('MAU','HUB')):return '桨'
    if n.startswith(('SHAFT','STOCK')):return '轴'
    if n in ('BOILER','ME','EDG'):return {'ME':'主机','EDG':'应急','BOILER':'锅炉'}[n]
    if n.startswith('DG'):return '机组'
    if n.endswith(('_boom','_BOOM')):return '主臂'
    if n.endswith(('_cable','_WIRE')):return '缆索'
    if n.startswith('CR'):return '吊机'
    if '_rib' in n or n=='BEAM':return '加强材'
    if d.startswith(('链舱',)):return '链舱'
    if d in states or n.endswith('_COVER'):return '舱盖'
    return {'02':'甲板','03':'上建','26':'上建','07':'桅杆','09':'舵','10':'系泊','25':'救生艇','14':'空舱','15':'空舱','16':'扣除','17':'燃油','18':'淡水','19':'滑油','20':'服务'}.get(d[:2],'舱界')
states=['SEA_CLOSED','AFT_45','OPEN_89','LIFT_PAIR','DIAG_CH1','DIAG_STOW']
print('导入原船壳和分层部件',flush=True)
shell=make('01_HULL','B3 · 14 片外板',h['v'],h['f'],'干舷','B3_0000 至 B3_0013')
m=shell.data;m.materials.append(mats['水下'])
attr=m.attributes.new(name='3DM片号',type='INT',domain='FACE');attr.data.foreach_set('value',np.array(h['patch'],dtype='i'))
bm=bmesh.new();bm.from_mesh(m)
z=8.15-shell.location.z
bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=1e-6,plane_co=(0,0,z),plane_no=(0,0,1))
for f in bm.faces:f.material_index=int(f.calc_center_median().z<z)
bm.to_mesh(m);bm.free();m.update()
m.shade_smooth();m.set_sharp_from_angle(angle=math.radians(32))
for j,row in enumerate([o for o in lay if o['destination']=='01_HULL']):
    shell['片%02d'%j]=row['name']+' / '+row['guid']
for a in lay:
    d=a['destination'];k=a['key'];n=a['name']
    if d in ('仅存档','01_HULL'):continue
    v=geo[k+'_v'];typ=a['geometry']
    if typ=='Point':
        ob=newob(d,n,None,k);ob.empty_display_type='SPHERE';ob.empty_display_size=.28;ob.location=v[0];ob['海况关闭条件']=a['closure']
    elif typ=='PolylineCurve':
        ob=curve(d,n,v,'型线',k)
    else:
        mat=mat_for(n,d)
        bev={'舱盖':.036,'主臂':.045,'吊机':.036,'上建':.036,'机组':.052,'主机':.068,'锅炉':.05,'应急':.042,'系泊':.017,'围板':.008,'玻璃':.01}.get(mat,0)
        smooth=mat in ['轴','舵','桨','桅杆','系泊','楼甲板','甲板','链舱'] or n.endswith('SLEW')
        ob=make(d,n if d not in states else n+' · '+d,v,geo[k+'_f'],mat,k,smooth,bev)
    ob['3DM GUID']=a['guid'];ob['源层']=a['layer'];ob['原名']=n
print('装配舱界、实装体和剖图',flush=True)
for tank in ('CH1','CH2','CH3','CH4','CH5','FPT'):
    k=tank+'_boundary'
    make('合并舱界',tank+' · 净舱界',liquid[k+'_v'],liquid[k+'_f'],'舱界',tank+' / volume_check.csv')
    if tank!='FPT':
        v=liquid[k+'_v'];f=liquid[k+'_f']
        inner=f[v[f,2].max(axis=1)<ld['depth']+.001,::-1]
        make('舱口内侧',tank+' · 货舱内表面',v,inner,'楼甲板',tank+' / 合并舱界去顶面')
for a in ld['meshes']:
    k=a['key'];t=a['group']
    mat={'压载水':'压载','柴油':'燃油','重油':'燃油','残液':'服务'}.get(t,t)
    ob=make('实装_'+a['condition']+'_'+t,k,liquid[k+'_v'],liquid[k+'_f'],mat,k)
    ob['重量t']=a['mass'];ob['面高m']=a['z'];ob['舱号']=a['tank']
for a in read('.cache/sections.json'):
    k=a['key'];v=sc[k+'_v']
    if 'r' in a:curve(a['group'],a['name'],v,a['mat'],a['src'],a['r'])
    else:make(a['group'],a['name'],v,sc[k+'_f'],a['mat'],a['src'],a['smooth'])
print('装配相机与场景',flush=True)
sys.path.insert(0,str(B/'scripts'))
exec((B/'scripts/views.py').read_text('utf8'))
bpy.context.window.scene=main
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            s=area.spaces.active
            s.shading.type='SOLID';s.shading.color_type='MATERIAL';s.shading.light='STUDIO'
            s.shading.show_cavity=True;s.shading.cavity_type='WORLD'
            s.overlay.show_overlays=False;s.clip_end=2500
            reg=s.region_3d;reg.view_distance=115;reg.view_location=(85,0,17)
            reg.view_rotation=main.camera.rotation_euler.to_quaternion()
            reg.view_perspective='CAMERA';reg.view_camera_zoom=9
note=bpy.data.texts.new('00 · 查阅说明')
note.write('右上角场景列表可选择 B01 至 B10、四种载况或其他姿态。小键盘 0 进出相机。主件为米制，+X 向艏，+Y 左舷。设备为外包络，液位与货面为计算表静态示意。DIAG 只用于干涉核对。\n源图层和 GUID 见物体自定义属性，外板按面属性 3DM片号 回查。详见包内 README.md 和 qa/review.md。')
out=C/'check.blend' if opt.check else B/'model/B3_33500_Final.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
print('保存',out,len(bpy.data.objects),'个对象',flush=True)
