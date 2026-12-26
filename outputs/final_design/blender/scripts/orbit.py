"""无声外观短片。仅绕动相机，不插值设备姿态。"""
import argparse,sys,bpy,math
from mathutils import Vector
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True)
p.add_argument('--test',action='store_true')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);B=a.root.resolve()
s=bpy.context.scene;assert s.name=='B01_full_bow'
s.view_layers[0].layer_collection.children['舱口内侧'].exclude=False
s.render.engine='BLENDER_WORKBENCH'
s.render.film_transparent=False
s.render.resolution_x=1920;s.render.resolution_y=1080
s.render.fps=24;s.frame_start=1;s.frame_end=216
s.view_settings.view_transform='Standard';s.view_settings.look='None';s.view_settings.exposure=0
d=s.display.shading;d.light='STUDIO';d.studio_light='paint.sl';d.color_type='MATERIAL'
d.show_cavity=True;d.cavity_type='WORLD';d.cavity_ridge_factor=.8;d.cavity_valley_factor=1.1
d.background_type='WORLD';s.world.color=(.93,.956,.978)
s.display.render_aa='8'
cam=s.camera
for f in range(1,217):
    t=(f-1)/215
    u=.5-.5*math.cos(math.pi*t)
    theta=math.radians(47-82*u);elev=math.radians(21+4*math.sin(math.pi*t))
    v=Vector((math.sin(theta)*math.cos(elev),-math.cos(theta)*math.cos(elev),math.sin(elev)))
    cam.location=Vector((85.2,0,16.2))+350*v;cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=199-34*math.sin(theta)**2
    cam.keyframe_insert(data_path='location',frame=f);cam.keyframe_insert(data_path='rotation_euler',frame=f)
    cam.data.keyframe_insert(data_path='ortho_scale',frame=f)
if a.test:
    for f in (1,112,216):
        s.frame_set(f);s.render.filepath=str(B/'.cache'/('orbit%d.png'%f))
        bpy.ops.render.render(write_still=True)
else:
    s.render.image_settings.file_format='FFMPEG';s.render.ffmpeg.format='MPEG4'
    s.render.ffmpeg.codec='H264';s.render.ffmpeg.audio_codec='NONE'
    s.render.ffmpeg.constant_rate_factor='HIGH';s.render.ffmpeg.ffmpeg_preset='GOOD'
    s.render.filepath=str(B/'renders/B3_33500_Orbit.mp4')
    bpy.ops.render.render(animation=True)
