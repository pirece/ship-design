"""由 build.py 装配。所有相机均为正交，使用同一个全局照明集合。"""
import math
look=Vector((85,0,8))
for i,(pos,power,rgb,size) in enumerate([
    ((130,-90,145),292000,(1,.94,.85),77),
    ((-28,-65,60),112000,(.79,.9,1),95),
    ((65,88,106),285000,(.79,.9,1),90),
    ((212,-22,32),78000,(1,.92,.8),68),
    ((-40,-48,-18),35500,(.9,.94,1),55)]):
    l=bpy.data.lights.new('柔光 %d'%i,'AREA');l.energy=power;l.color=rgb;l.shape='DISK';l.size=size
    ob=newob('摄影灯',l.name,l,'展示灯光');ob.location=pos;ob.rotation_euler=(look-Vector(pos)).to_track_quat('-Z','Y').to_euler()
world=bpy.data.worlds.new('摄影棚');world.use_nodes=True;bg=world.node_tree.nodes.get('Background')
bg.inputs[0].default_value=(.78,.86,1,1);bg.inputs[1].default_value=.38
prop=['08_PROP','09_RUDDER']
upper=['03_HOUSES','04_BRIDGE','07_MASTS','25_LIFE','26_DETAIL']
crane=['06_CRANES','27_GEAR','28_WINDOWS']
outside=['01_HULL','02_DECK','05_HATCH','10_MOOR']+upper+crane+prop
sea=outside+['SEA_CLOSED']
cut7=['07_外板','07_甲板剖面','07_货物','07_型深','12_MACHINERY','链舱B']+prop+upper+crane
camcfg={};byid={}
def setup(s,n,w,ht):
    s.unit_settings.system='METRIC';s.unit_settings.scale_length=1
    s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.seed=33500;s.cycles.max_bounces=4;s.cycles.use_denoising=True
    s.render.film_transparent=True;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
    s.render.resolution_x=w;s.render.resolution_y=ht;s.render.resolution_percentage=100
    s.render.pixel_aspect_x=s.render.pixel_aspect_y=1
    s.render.use_single_layer=True;s.world=world;s.view_settings.exposure=-.28;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
    s.view_layers[0].name=n
def view(name,short,groups,az,el,w,ht,target=None,span=None,section='全船',condition='',state='',share=None,margin=.055):
    s=main if name==main.name else bpy.data.scenes.new(name)
    setup(s,short,w,ht)
    for g in groups+['摄影灯']:s.collection.children.link(cols[g])
    if share:
        co=byid[share].camera
    else:
        ca=bpy.data.cameras.new(name);ca.type='ORTHO';ca.clip_start=.1;ca.clip_end=2000
        co=bpy.data.objects.new('镜位 · '+name,ca)
        a=math.radians(az);e=math.radians(el)
        eye=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
        rot=(-eye).to_track_quat('-Z','Y') if el!=90 else Quaternion()
        co.rotation_euler=rot.to_euler()
        if target is None:
            local=[]
            for g in groups:
                for ob in cols[g].objects:
                    if ob.type=='MESH':
                        d=ob.data;v=np.empty(len(d.vertices)*3,dtype='f');d.vertices.foreach_get('co',v)
                        local.append((v.reshape(-1,3)+np.array(ob.location))@np.array(rot.to_matrix()))
            pts=np.vstack(local);mx=pts.max(0);mn=pts.min(0)
            target=rot@Vector((mx+mn)*.5);span=max(mx[0]-mn[0],(mx[1]-mn[1])*w/ht)/(1-2*margin)
        ca.ortho_scale=float(span);co.location=Vector(target)+eye*360
    s.collection.objects.link(co);s.camera=co
    byid[name]=s
    mat=co.rotation_euler.to_matrix().to_4x4();mat.translation=co.location
    camcfg[name]=dict(camera=co.name,view_layer=short,width=w,height=ht,ortho_scale=co.data.ortho_scale,matrix=[list(r) for r in mat],direction=list(co.rotation_euler.to_matrix()@Vector((0,0,-1))),visible_sets=groups,section=section,condition=condition,hatch_state=state)
    return s
v1='B01_full_bow'
view(v1,'全船 · 艏侧',sea,30,21,4096,1856,state='SEA_CLOSED')
view('B02_bow_lines','球鼻艏 · 共边',['01_HULL','艏部接缝'],27,4,2688,1920,(165.5,0,7.75),27.5,section='艏部局部')
view('B03_hull_dwl','正浮 · 裸壳',['01_HULL','水线_EQ'],0,0,4096,640,condition='EQ',margin=.047)
view('B04_deck_top','上甲板',sea,0,90,4096,880,state='SEA_CLOSED',margin=.045)
view('B05a_closed','CH3 · 收臂',sea+['舱口内侧'],-11,23,3000,1840,(95.3,0,22.9),54.5,section='CH3、CR2 与 CR3',state='SEA_CLOSED')
view('B05b_open','CH3 · 起盖',outside+['OPEN_89','舱口内侧'],-11,23,3000,1840,section='CH3、CR2 与 CR3',state='OPEN_89',share='B05a_closed')
view('B06_engine_cut','艉机 · 设备外包络',['06_机舱剖面','12_MACHINERY']+prop,-19,14,3000,2100,section='外板及甲板 y≥0.035，x≤26。设备完整，保留中线和左舷服务舱')
view('B07_cargo_cut','纵剖 · 等效货面',cut7,0,6,4096,1176,section='外板、甲板与货物 y≥0.035。移除板系及吊臂，保留围板和机座',condition='DEP / ARR',state='移除')
view('B08a_wbt5_dep','WBT5 · 空舱',['08_横剖','08_空舱'],-80,17,2688,1920,section='34.2≤x≤44.8，从艉看向艏',condition='DEP')
view('B08b_wbt5_arr','WBT5 · 抵港',['08_横剖','08_抵港'],-80,17,2688,1920,section='34.2≤x≤44.8，从艉看向艏',condition='ARR',share='B08a_wbt5_dep')
rim=bpy.data.lights.new('桨叶反光板','AREA');rim.energy=860;rim.size=6;rim.shape='DISK'
rf=newob('艉部补光',rim.name,rim,'局部柔光');rf.location=(-3,-6,4.6)
rf.rotation_euler=(Vector((3.4,0,3.16))-rf.location).to_track_quat('-Z','Y').to_euler()
view('B09_prop_stern','艉部 · 轴桨舵',['01_HULL','艉部补光']+prop,-36,-12,2688,1920,(1.6,0,4.1),14.7,section='桨舵局部')
view('B10_profile_dep','右舷 · 出港',sea+['水线_DEP'],0,0,4096,1120,condition='DEP',state='SEA_CLOSED',margin=.04)
view('参考_B02','艏部型线',['01_HULL','艏部接缝','艏部型线'],27,4,2688,1920,share='B02_bow_lines')
view('参考_B07','三线对照',cut7+['07_辅助'],0,6,4096,1176,share='B07_cargo_cut')
for k in ('DEP','ARR','BDEP','BARR'):
    sets=sea+['水线_'+k]+[g for g in cols if g.startswith('实装_'+k+'_')]+(['实装_CARGO_散货'] if k in ['DEP','ARR'] else [])
    view('载况_'+k,ld['conditions'][k]['name'],sets,0,0,4096,1120,share='B10_profile_dep',condition=k,state='SEA_CLOSED')
for k in states[1:]:
    view('姿态_'+k,'干涉示例' if k.startswith('DIAG') else k,outside+[k,'舱口内侧'],30,21,4096,1856,share=v1,state=k)
# 主场景的隐藏库供逐项查阅，其余命名场景仅链接指定的展示集合。
for g,c in cols.items():
    if g not in sea+['摄影灯']:
        main.collection.children.link(c)
        main.view_layers[0].layer_collection.children[g].exclude=True
save('config/cameras.json',camcfg)
save('config/sets.json',{g:len(c.objects) for g,c in cols.items()})


