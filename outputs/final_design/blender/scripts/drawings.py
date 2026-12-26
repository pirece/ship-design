"""从原模、V008 图纸及 V007 计算表建立正投影校对图。以仓库根目录作为工作目录。"""
import argparse
import csv
import math
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

import ezdxf
import numpy as np
import pymupdf
import rhino3dm as rh
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import ConvexHull
from shapely import Polygon, union_all

parser = argparse.ArgumentParser()
parser.add_argument('--root', type=Path, required=True)
root = parser.parse_args().root
qa = root / 'qa'
out = qa / 'comparison'
out.mkdir(parents=True, exist_ok=True)
r = root.parent.parent / 'stage3'
l8 = r / '02_林森崎复核资料'
four = r / '03_V007四人原档' / 'outputs' / 'stage3'
w, m, l, d = [four / s for s in ['wang-hongyi', 'meng-yeran', 'lin-senqi', 'dong-yutong']]
data = '11_数据与核算依据'
paper = '03-05_设计图纸'

def readcsv(folder, name):
    with (folder / name).open('r', encoding='utf-8-sig', newline='') as fd:
        return list(csv.DictReader(fd))

def writecsv(path, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as fd:
        writer = csv.DictWriter(fd, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def xyz(p):
    return np.array([p.X, p.Y, p.Z])

def box(o):
    b = o.Geometry.GetBoundingBox(True)
    return np.array([xyz(b.Min), xyz(b.Max)])

def center(o):
    return box(o).mean(0)

def vertices(o):
    return np.array([xyz(p) for p in o.Geometry.Vertices.ToPoint3dArray()])

def mesh(o):
    f = np.array([[t.A, t.B, t.C, t.D] for t in o.Geometry.Faces])
    return vertices(o), np.vstack([f[:, :3], f[f[:, 2] != f[:, 3]][:, [0, 2, 3]]])

def poly(o):
    ok, curve = o.Geometry.TryGetPolyline()
    assert ok
    return np.array([xyz(p) for p in curve])

def cut(v, f, axis, dist):
    """返回与指定平面真实相交的三角形线段，沿升序返回余下两维。"""
    u = v[:, axis] - dist
    s = (u >= 0)[f]
    ids = f[s.any(axis=1) & ~s.all(axis=1)]
    a, b = ids, np.roll(ids, -1, axis=1)
    take = (u[a] >= 0) != (u[b] >= 0)
    a, b = a[take], b[take]
    hit = v[a] + (v[b] - v[a]) * (u[a] / (u[a] - u[b]))[:, None]
    return np.delete(hit, axis, 1).reshape(-1, 2, 2)

def rbox(coord):
    (x, y), (X, Y) = coord
    return np.array([[x, y], [X, y], [X, Y], [x, Y], [x, y]])

def load3dm(fn):
    model = rh.File3dm.Read(str(fn))
    assert model.Settings.ModelUnitSystem == rh.UnitSystem.Meters
    groups = defaultdict(list)
    layers = defaultdict(list)
    for o in model.Objects:
        groups[o.Attributes.Name].append(o)
        layers[model.Layers[o.Attributes.LayerIndex].Name[:2]].append(o)
    return model, groups, layers

ma, g, layers = load3dm(next(w.rglob('B3_V007_船体舱室及总布置.3dm')))
mb, bgrp, bl = load3dm(next(l.rglob('02B_艏尖舱与锚链舱方案比较_V007.3dm')))
mc, cgrp, cl = load3dm(next(l.rglob('02C_五舱折叠与起重机分层_V007.3dm')))
assert [len(mm.Objects) for mm in (ma, mb, mc)] == [931, 16, 1517]

def obj(name):
    assert len(g[name]) == 1, name
    return g[name][0]

def bounds(name, axes):
    return box(obj(name))[:, axes]

def points(name, axes):
    return rbox(bounds(name, axes))

def convex_projection(name, cols):
    v = vertices(obj(name))[:, cols]
    k = ConvexHull(v).vertices
    return v[np.r_[k, k[0]]]

xy, xz, yz = [0,1], [0,2], [1,2]
with np.load(root / '.cache/hull.npz') as a:
    v, f = a['v'], a['f']

# DXF 的原点为图纸左下角，PDF 为左上角。所有拟合点先保持 DXF 原单位。
docs, pdf, cad = {}, {}, {}
for tag in ['03A','03B','03C','04','05A','05B']:
    source = l8 if tag.startswith('03') else (w if tag == '04' else m) / paper
    path = next(source.glob(tag + '_*.pdf'))
    docs[tag] = pymupdf.open(path)
    pdf[tag] = docs[tag][0]
    if tag.startswith('03'):
        cd = ezdxf.readfile(path.with_suffix('.dxf'))
        assert cd.units == 4
        cad[tag] = list(cd.modelspace())

def entity(tag, i):
    return np.array(cad[tag][i].get_points('xy'), dtype=float)

def ext(tag, i):
    p = entity(tag, i)
    return np.array([p.min(0), p.max(0)])

nominal = {'03A':200, '03B':100, '03C':50}
regs, transform, differences = [], [], []
def delta(topic, name, measured, source, expected, unit='m', note=''):
    differences.append({'专题':topic,'复核量':name,'原模或派生值':round(float(measured),9),
                        '对照来源':source,'对照值':round(float(expected),9),'单位':unit,
                        '原模或派生值减对照值':round(float(measured-expected),9),'口径':note})

class View:
    def __init__(self, tag, name, controls):
        self.tag, self.name = tag, name
        self.ctrl = controls
        x, y = np.array([item[1] for item in controls]), np.array([item[2] for item in controls])
        assert np.linalg.matrix_rank(np.c_[x, np.ones(len(x))]) == 3
        # 物理轴保持正交，分别估计图框平移与两个绘图比例。没有三维变换。
        self.k, self.t = np.array([np.linalg.lstsq(np.c_[x[:, j], np.ones(len(x))], y[:, j], rcond=None)[0] for j in range(2)]).T
        transform.append({'图号':tag,'图名':name,'原坐标':self.units,'一轴比例':self.k[0],'二轴比例':self.k[1],
                          '一轴平移':self.t[0],'二轴平移':self.t[1],'图框比例':nominal.get(tag,1)})
        for a,b,c in controls:
            self.test(a,b,c,'配准')
    @property
    def units(self):
        return 'DXF mm，左下原点' if self.tag in nominal else 'PDF mm，左上原点'
    def test(self, label, m, drawing, rule='独立点'):
        diff = (np.array(drawing)-self.t)/self.k-np.array(m)
        regs.append({'图号':self.tag,'图名':self.name,'用途':rule,'位置或实体序号':label,
                     '实船一轴m':m[0],'实船二轴m':m[1],'图中一轴mm':drawing[0],'图中二轴mm':drawing[1],
                     '图减模一轴mm':round(diff[0]*1000,5),'图减模二轴mm':round(diff[1]*1000,5),
                     '平面差mm':round(np.linalg.norm(diff)*1000,5)})
    def sheet(self, p):
        p = np.asarray(p)*self.k + self.t
        if self.tag in nominal:
            p = p / nominal[self.tag] * [1,-1] + [0,841]
        return p
    def model(self, e):
        return (np.asarray(e)-self.t)/self.k

# 开口为原点位。海况关闭条件保留原表全文，不把点当作穿孔。
opening = readcsv(l8, '开口与稳性对照_V008.csv')
assert len(opening) == 66 and {row['代码'] for row in opening} == {o.Attributes.Name for o in layers['11']}
for row in opening:
    o = obj(row['代码'])
    p = xyz(o.Geometry.Location)
    err = (p-[float(row[key]) for key in ['x AP m','y 左正m','z BL m']])*1000
    row.update({'GUID':str(o.Id),'模型x_m':p[0],'模型y_m':p[1],'模型z_m':p[2],
                'dx_mm':err[0],'dy_mm':err[1],'dz_mm':err[2],'点距_mm':np.linalg.norm(err),
                '同ID立管': '有' if row['代码']+'_RISER' in g else '无同名立管，保留复核点'})
writecsv(qa / 'opening_check.csv', opening)
risers = []
for name in sorted(n for n in g if n.endswith('_RISER')):
    a1, a2 = obj(name), cgrp[name]
    location = xyz(obj(name[:-6]).Geometry.Location)
    err = np.linalg.norm(center(a1)[:2]-location[:2])
    risers.append({'原名':name,'主模GUID':str(a1.Id),'02C同名件数':len(a2),
                 '包围盒最大差mm':round(np.max(np.abs(box(a1)-box(a2[0])))*1000,5) if a2 else '',
                 '开口平面位置差mm':round(err*1000,5),'管顶高出开口m':round(box(a1)[1,2]-location[2],6),
                 '处理':'沿用主模，移除重复副本' if a2 else '仅主模'})
writecsv(out/'risers.csv',risers)
# 规格书正文由 Word 原件读出，PDF 复查页码。
with zipfile.ZipFile(r/'01_十项课程主件'/'02_技术规格书_V008.docx') as z:
    xml = ET.fromstring(z.read('word/document.xml'))
    words = ''.join(''.join(t.text or '' for t in xml.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t')).split())
spec = pymupdf.open(next(l8.glob('02_技术规格书*.pdf')))
specrows = []
for key in ['6,950kW','5G45ME-C9.7','10.919m','0.149m','外径2.40m','0.10m','5.2298m','32m']:
    i = words.find(key)
    refs = [str(p.number+1) for p in spec if key in ''.join(p.get_text().split())]
    specrows.append({'检查词':key,'原始规格书含该词':i>=0,'同版PDF页':','.join(refs),
                     '正文定位':words[max(0,i-16):i+len(key)+18] if i>=0 else '检查原图表中单位和小数位'})
writecsv(out/'spec.csv',specrows)
for row in readcsv(l/'11_数据与核算依据','02_机电设备外包络及重量.csv'):
    bb = box(obj(row['编号']))
    for key, val in zip(['x艉','x艏','y右','y左','z低','z高'],bb.T.flatten()):
        delta('设备外包络', row['编号']+' '+key, val, '02 机电设备表',float(row[key]))
delta('机座','机座前缘至锅炉',box(obj('BOILER'))[0,0]-box(obj('ME'))[1,0],'02 p6',0.1)
delta('机座','机座底至 MS',box(obj('ME'))[0,2]-box(obj('MS'))[1,2],'02 p6',0.149, note='规格书毫米舍入')
for name, z in zip(['HOUSE_A','HOUSE_B','HOUSE_C','HOUSE_D','NAV_LOWER','COMPASS'],[18,20.8,23.6,26.4,29.4,32.4]):
    delta('甲板',name,box(obj(name))[int(name=='COMPASS'),2],'02 / 03B',z)
for o in layers['21']:
    n=o.Attributes.Name
    level={'U':14.4065511185,'A':18,'B':20.8,'C':23.6,'D':26.4}[n[0]]
    delta('房间边界',n+' 标高',box(o)[0,2],'03B 对应甲板高',level,note='原始示意折线高出楼面 20 mm，保留原值')
# 从桨盘径向最大值量直径，不用四叶外包框高度。
orig = [x for x in readcsv(d/data,'09B_两桨净空对照.csv') if x['design']=='Original']
axis = center(obj('HUB'))
blades = ['MAU_BLADE_'+str(j) for j in range(1,5)]
for name in blades:
    rad = np.linalg.norm(vertices(obj(name))[:,yz]-axis[yz],axis=1).max()
    delta('桨舵',name+' 半径',rad,'09B Original',float(orig[0]['D'])/2)
delta('桨舵','桨心 x',axis[0],'09B 轴向外包中点',(float(orig[0]['x_aft'])+float(orig[0]['x_fore']))/2)
delta('桨舵','桨心 z',axis[2],'03C #277',float(cad['03C'][277].dxf.text))
delta('桨舵','轴线 y',axis[1],'03C 中线',0)
delta('桨舵','旋转盘下缘',axis[2]-rad,'03C #280',float(cad['03C'][280].dxf.text))
delta('桨舵','桨至中舵轴向',float(orig[0]['x_aft'])-box(obj('RUDDER'))[1,0],'任务书显示值',1.366,note='09B 轴向包络的艉边减零舵角舵叶最艏端')
for item in orig:
    for key, num in [('c_plane',283),('c_radial',286),('a',289)]:
        delta('桨舵',f'09B Original / {item["grid"]} / {key}',float(item[key]),'03C #'+str(num),float(cad['03C'][num].dxf.text),note='表值比对，未重算转舵运动')
# 02C 收臂、抬臂与互斥组
coverage = readcsv(l/data,'02_起重机覆盖核算.csv')
boom = readcsv(l/data,'02C_起重机几何回读.csv')
collision = readcsv(l8,'开盖干涉与净空_V008.csv')
hatch_path = next(l.rglob('02C_五舱折叠与起重机分层_V007.3dm'))
html = (l/'02C_舱盖折叠与吊臂净空_V007.html').read_text(encoding='utf-8-sig')
readme = hatch_path.with_name('README.md').read_text(encoding='utf-8-sig')
assert all(k in html for k in ('CH1','CH3','20°','89°')) and 'CR2 和 CR3' in readme
poses = []
for j,pose in enumerate(['SEA_CLOSED','DIAG_CH1','AFT_45','OPEN_89','DIAG_STOW','LIFT_PAIR'],1):
    ps = [o for o in cl[str(j*10)] if isinstance(o.Geometry,rh.Mesh)]
    group = {o.Attributes.Name:o for o in cl[str(j*10+2)]}
    pl = [o for o in ps if '_rib' not in o.Attributes.Name]
    for row,ref in zip(coverage,boom):
        name = row['name']
        assert name == ref['name']
        raw = vertices(group[name+'_boom'])
        a, end = raw[:4].mean(0), raw[4:].mean(0)
        vector = end-a
        length = np.linalg.norm(vector)
        angle = np.degrees(np.arcsin(vector[2]/length))
        pos = [p for p in pl if p.Attributes.Name.startswith('CH3_')]
        corners = vertices(pos[0])
        tilt = np.degrees(np.arctan2(abs(corners[1,2]-corners[0,2]),abs(corners[1,0]-corners[0,0])))
        poses.append({'姿态':pose,'板':len(pl),'加强材':len(ps)-len(pl),'吊机':name,
                      '收放臂长m':round(length,7),'水平投影m':round(np.linalg.norm(vector[:2]),7),
                      '仰角度':round(angle,5),'CH3第一块板倾角度':round(tilt,5),
                      '顶端x':end[0],'顶端y':end[1],'顶端z':end[2],'缆索':name+'_cable' in group})
        delta('吊臂',pose+' '+name+' 臂长',length,'02C 刚体长度',float(ref['rigid_length']))
        if j==1:
            for key,num in zip(['x','y'],center(obj(name+'_SLEW'))[:2]):
                delta('吊机回转中心',name+' '+key,num,'02 起重机覆盖核算',float(row[key]))
            for k,num in zip(['end_x','end_y','tip_z'],end):
                delta('收臂端点',name+' '+k,num,'02 起重机覆盖核算',float(row[k]))
        if j==4:
            delta('开盖',name+' 抬臂',angle,'02C 开盖',20,'°')
writecsv(out/'poses.csv',poses)
writecsv(out/'clearance.csv',collision)

# 以图中实测控制点求投影，其他点单列，不把同一拟合点当成独立证据。
A,B,C='03A','03B','03C'
cargo = readcsv(m/data,'07_五舱与结构余量.csv')
lpp = float(next(row['剖切面'] for row in readcsv(w/data,'04_三向型线有序坐标_m.csv') if row['族']=='stations' and row['剖切面'].startswith('169.721')))
side = View(A,'侧视 XZ',[('AP/BL #33',(0,0),ext(A,33)[0]),('FP/BL #34',(lpp,0),ext(A,34)[0]),
                      ('舵叶艏上 #140',(1.2,6.2),ext(A,140)[1])])
top = View(A,'上甲板 XY',[
    ('CR1 #462',(float(coverage[0]['x']),0),ext(A,462).mean(0)),
    ('CR4 #486',(float(coverage[-1]['x']),0),ext(A,486).mean(0)),
    ('CH5 舱口左艏 #405',xyz(obj('CH5-F-P').Geometry.Location)[:2],ext(A,405)[1])])
houses=['HOUSE_A','HOUSE_B','HOUSE_C','HOUSE_D','NAV_LOWER']
for name, k in zip(houses,[149,158,164,169,174]):
    for j in range(2):
        bb=bounds(name,xz)[j].copy()
        if name=='NAV_LOWER' and j==1:
            bb[1]=box(obj('COMPASS'))[1,2]
        side.test(name+' #'+str(k),bb,ext(A,k)[j])
for i in range(5):
    for j,suffix in enumerate(['-A-S','-F-P']):
        n='CH'+str(i+1)+suffix
        p=xyz(obj(n).Geometry.Location)[:2]
        top.test(n+' #'+str(329+19*i),p,ext(A,329+19*i)[j])
    for key,j in [('艉界',0),('艏界',1)]:
        tag='CH'+str(i+1)
        xlim = [box(o)[j,0] for o in layers['13'] if o.Attributes.Name.startswith(tag+'_')]
        x=sorted(xlim)[-j]
        delta('货舱边界',tag+' '+key,x,'03A #'+str(77+i*9),side.model(ext(A,77+9*i))[j,0])
        delta('货舱边界',tag+' '+key,x,'07 五舱与结构余量',float(cargo[i][key]))
for i,row in enumerate(coverage):
    n=row['name']
    top.test(n+' 回转座 #'+str(462+i*8),center(obj(n+'_SLEW'))[:2],ext(A,462+i*8).mean(0))
    boomline=entity(A,467+i*8)
    aftpair=boomline[np.argsort(abs(boomline[:,0]-top.t[0]-top.k[0]*float(row['x'])))[2:]]
    top.test(n+' 收臂端 #'+str(467+i*8),[float(row['end_x']),float(row['end_y'])],aftpair.mean(0))
for name,k in [('B_P',1152),('B_S',1151)]:
    o=bgrp[name][0]
    top.test(name+' 链舱 #'+str(k),center(o)[:2],ext(A,k).mean(0))
    delta('链舱',name+' 外径',np.ptp(box(o)[:,0]),'03A #'+str(k),np.ptp(top.model(ext(A,k))[:,0]))
    delta('链舱',name+' 底高',box(o)[0,2],'主模 FPT 顶部',box(obj('FPT'))[1,2])
    delta('链舱',name+' 顶高',box(o)[1,2],'主模艏楼甲板',max(box(oo)[1,2] for oo in layers['02']))
    assert not any(np.allclose(box(t),box(o),atol=1e-4) for t in ma.Objects if isinstance(t.Geometry,rh.Mesh))
dep=next(row for row in readcsv(m/data,'08_四况浮态及网格收敛.csv') if row['分段参数']=='128' and row['工况']=='满载出港')
wl=side.model(entity(A,145))
water=np.array([[0,float(dep['艉吃水 m'])],[lpp,float(dep['艏吃水 m'])]])
for label,(x,z) in zip(['AP','FP'],water):
    delta('水线',label+' 满载出港',z,'03A #145',np.interp(x,wl[:,0],wl[:,1]))
engine = View(B,'机舱 XZ',[
  ('AP/BL #702/703',(0,0),(ext(B,703)[0,0],ext(B,702)[0,1])),
  ('桨轴中心 #714',axis[xz],entity(B,714)[0]),
  ('机舱前壁/BL #701',(25.458,0),ext(B,701)[0])])
stern= View(C,'艉部 XZ',[
  ('AP/BL #31/32',(0,0),(ext(C,32)[0,0],ext(C,31)[0,1])),
  ('桨盘中心 #93',axis[xz],ext(C,93).mean(0)),
  ('机舱前壁/BL #30',(25.458,0),ext(C,30)[0])])
prop= View(C,'艉视桨 YZ',[
  ('盘心 #253/254',axis[yz],(ext(C,254)[0,0],ext(C,253)[0,1])),
  ('左缘投至基线 #256/255',(2.6149,0),(ext(C,256)[0,0],ext(C,255)[0,1])),
  ('右缘投至基线 #257/255',(-2.6149,0),(ext(C,257)[0,0],ext(C,255)[0,1]))])
for j,name in enumerate(blades):
    raw=vertices(obj(name))[:,yz]
    drawn=np.vstack([entity(C,199+j*16+i) for i in range(3)])
    for i in range(2):
        prop.test(name+[' 左',' 右'][i]+'边界框', (raw.max(0)[0] if not i else raw.min(0)[0],np.sort(raw[:,1])[i*-1]),np.array([drawn.min(0),drawn.max(0)])[i])
sight=View(C,'视线 XZ',[
 ('AP/BL #334/357',(0,0),(ext(C,357)[0,0],ext(C,334)[0,1])),
 ('x=300/BL #334/381',(300,0),(ext(C,381)[0,0],ext(C,334)[0,1])),
 ('AP/40 #355/357',(0,40),(ext(C,357)[0,0],ext(C,355)[0,1]))])
sight.test('眼位 #443',[22,31],entity(C,443)[0])
sight_rows=readcsv(l8,'浮态视线与设备核对_V008.csv')
dist=float(next(i['复核结果'] for i in sight_rows if i['检查项目']=='压载抵港 纵向'))
delta('驾驶视线','压载抵港纵向',sight.model(entity(C,443))[1,0]-v[:,0].max(),'V008 浮态视线与设备核对',dist)
for vp,idx in [(side,[122,124,126,128,130,132,140]),(engine,[716,718,720,722,724,726,711]),(stern,[147,149,151,153,157,155,88])]:
    for name,k in zip(['ME','DG1','DG3','BOILER','SS','MS','RUDDER'],idx):
        mbox=bounds(name,xz)
        dbox=ext(vp.tag,k)
        for j in range(2):
            vp.test(name+' #'+str(k)+[' 艉下',' 艏上'][j],mbox[j],dbox[j])
        for coord,val,ref in zip(['x艉','z低','x艏','z高'],mbox.flatten(),vp.model(dbox).flatten()):
            delta('设备详图',name+' '+coord,val,vp.tag+' #'+str(k),ref,note='03A 示意，取原模及 03B/C' if vp is side and name in ('ME','DG1','DG3') else '')
# 03B 分层平面。平面比例与纵剖不相同，驾驶甲板局部 1:125。
plans=[]
for prefix,name,k in zip('UABCDN',['上甲板','A 甲板','B 甲板','C 甲板','D 甲板','驾驶甲板'],[27,124,322,439,544,625]):
    base = np.array([[5.4,-8.1],[23.45,8.1]]) if prefix=='U' else bounds(houses['ABCDN'.index(prefix)],xy)
    lo,hi=ext(B,k)
    vp=View(B,name+' XY',[('艉右外框 #'+str(k),base[0],lo),('艏右外框 #'+str(k),(base[1,0],base[0,1]),(hi[0],lo[1])),('艏左外框 #'+str(k),base[1],hi)])
    plans.append((prefix,vp))
    if prefix=='A':
        for j in range(2):
            vp.test('应急机组 #125',bounds('EDG',xy)[j],ext(B,125)[j])
    if prefix=='N':
        for j in range(2):
            vp.test('左翼 #626',box(g['BR_WING'][1])[j,:2],ext(B,626)[j])
    # 房间图元与原模边界同向，记录门洞之外其余外角到最近真实多段线的差距。
    if prefix!='N':
        edges=[]
        for e in cad[B]:
            if e.dxftype()=='LWPOLYLINE' and e.dxf.layer in ('01_OUTLINE','20_CABINS'):
                points2=np.array(e.get_points('xy'))
                if e.closed:
                    points2=np.vstack([points2,points2[0]])
                edges.extend(zip(points2[:-1],points2[1:]))
        ends=np.array(edges)
        a=ends[:,0]
        dv=ends[:,1]-a
        for room in layers['21']:
            if room.Attributes.Name.startswith(prefix):
                for j,p in enumerate(poly(room)[:-1,:2]):
                    q=p*vp.k+vp.t
                    hit=a+np.clip(np.sum((q-a)*dv,axis=1)/np.maximum(1e-18,np.sum(dv*dv,axis=1)),0,1)[:,None]*dv
                    vp.test(room.Attributes.Name+' 角点 '+str(j),p,hit[np.argmin(np.linalg.norm(hit-q,axis=1))],'图示边界最近点')
# 04 和 05 直接从矢量 PDF 反读毫米坐标。
rects = {tag:[np.array(rec['rect']).reshape(2,2)*25.4/72 for rec in pdf[tag].get_drawings()] for tag in ['04','05A','05B']}
r4=rects['04']
body = View('04','横剖型线图幅',[
 ('中心/BL #289/304',(0,0),(r4[289][0,0],r4[304][0,1])),
 ('左幅14/BL #275/304',(-14,0),(r4[275][0,0],r4[304][0,1])),
 ('中心/15 #289/319',(0,15),(r4[289][0,0],r4[319][0,1]))])
body.test('右幅14/10 #303/314',(14,10),(r4[303][0,0],r4[314][0,1]))
body.test('正浮水线 #354',(0,10.21808),(r4[289][0,0],r4[354][0,1]))
r5=rects['05A']
holds=[]
for q,x,k,h in zip(reversed(cargo),[39,67,96,124,149],[574,703,832,953,1074],[702,831,952,1073,1193]):
    yc=r5[k+1][0,0]
    zz=r5[k][0,1]
    topz=float(q['围板顶'])
    boundary=pdf['05A'].get_drawings()[h-2]['items']
    path=np.array([list(seg[t]) for seg in boundary for t in [1,2]])*25.4/72
    cap=path[np.isclose(path[:,1],path[:,1].min())]
    width=float(q['宽'])
    vp=View('05A',q['舱名']+' 横剖 YZ',[
       ('中心/BL #'+str(k),(0,0),(yc,zz)),
       ('围板左上 #'+str(h-2),(width/2,topz),cap[cap[:,0].argmin()]),
       ('围板右上 #'+str(h-2),(-width/2,topz),cap[cap[:,0].argmax()])])
    assert abs(vp.k[0]+1000/140)<.005
    vp.test('货面 #'+str(h),(0,float(q['装满高度'])),(yc,r5[h][0,1]))
    vp.test('双层底 #'+str(h-2),(0,box(layers['13'][0])[0,2]),(yc,r5[h-2][1,1]))
    holds.append((q,x,vp))
rs=rects['05B']
service=View('05B','主机横剖 YZ',[
   ('MS 左上 #124',(1.2,1.84),rs[124][0]),('MS 右下 #124',(-1.2,.68),rs[124][1]),
   ('基线中心 #128',(0,0),rs[128].mean(0))])
for n,k in zip(['HFO3P','HFO3S','HFO4P','HFO4S','MLP','MLS','SLP','SLS','ME'],[118,119,120,121,122,123,125,126,127]):
    for j in range(2):
        service.test(n+' #'+str(k),bounds(n,yz)[1-j],rs[k][j])

for i,row in enumerate(cargo):
    name=row['舱名']
    old=[o for o in g[name+'_COVER']]
    new=[o for o in cl['10'] if o.Attributes.Name.startswith(name+'_') and '_rib' not in o.Attributes.Name]
    for j,s in enumerate(('艉端','艏端')):
        xold=sorted(box(o)[j,0] for o in old)[-j]
        xnew=sorted(box(o)[j,0] for o in new)[-j]
        xdwg=side.model(ext(A,82+9*i))[j,0]
        delta('舱盖取舍',name+' '+s,xnew,'原模 CHn_COVER',xold,note='新版 02C 板组替换原件')
        delta('舱盖取舍',name+' '+s,xnew,'03A #'+str(82+9*i),xdwg,note='板端与图示边界差，不改变围板')
for n,i in [('HUB',96),('SHAFT',94),('STOCK',89)]:
    for label,val,ref in zip(['x艉','z低','x艏','z高'],bounds(n,xz).ravel(),stern.model(ext(C,i)).ravel()):
        delta('轴系详图',n+' '+label,val,'03C #'+str(i),ref,note='按 3DM 保留毂内搭接和实体外形')
for vp,idx in [(side,141),(engine,712)]:
    delta('轴系详图','舵杆示意顶高',box(obj('STOCK'))[1,2],vp.tag+' #'+str(idx),vp.model(ext(vp.tag,idx))[1,1],note='总图及剖面示意线，按 3DM 保留')
delta('轴系详图','轴投影半径',np.ptp(bounds('SHAFT',yz)[:,0])/2,'05B #129 示意圆',abs(np.ptp(service.model(rs[129])[:,0]))/2,note='05B 所示 x=21 m 超过轴系艏端，按投影识别，不用于定径')
for j,s in enumerate(('P','S')):
    n='WBT5'+s+'_B3_CANDIDATE'
    extents=box(obj(n))
    for z,key in enumerate(['艉界','艏界']):
        delta('WBT5',n+' '+key,extents[z,0],'07 CH5 '+key,float(cargo[-1][key]))
    assert (extents[:,1]>0).all() if s=='P' else (extents[:,1]<0).all()
# 归档各类口径，供组内横向核对。
for vp,desc in [(side,'艉甲板'),(engine,'机舱'),(stern,'艉部')]:
    idx=[140,711,88][[side,engine,stern].index(vp)]
    assert np.max(np.abs(bounds('RUDDER',xz)-vp.model(ext(vp.tag,idx))))<1e-5, desc
writecsv(out/'registration.csv',regs)
writecsv(out/'transforms.csv',transform)
writecsv(out/'dimensions.csv',differences)


# 在 PDF 实际裁片上叠加工程截线。透明抗锯齿图层经 2 倍采样后缩放。
blue = '#0161ba'
rose = '#bd275c'
teal = '#00867d'
amber = '#df7700'
navy = '#0d3450'
def font(size, thick=False):
    return ImageFont.truetype('C:/Windows/Fonts/'+('msyhbd.ttc' if thick else 'msyh.ttc'),size)

class Plate:
    def __init__(self, tag, region, width):
        self.width=width
        self.factor=width/(region[2]-region[0])
        rect=pymupdf.Rect(*(np.asarray(region)*72/25.4))
        pix=pdf[tag].get_pixmap(matrix=pymupdf.Matrix(self.factor*25.4/72,self.factor*25.4/72),clip=rect,alpha=False)
        self.origin=np.array([pix.x,pix.y])
        src=Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
        self.img=Image.blend(src.convert('L').convert('RGB'),Image.new('RGB',src.size,'white'),0.19)
        self.paint=Image.new('RGBA',(pix.width*2,pix.height*2))
        self.draw=ImageDraw.Draw(self.paint)
    def line(self,vp,arr,color=blue,weight=2.4):
        p=(vp.sheet(arr)*self.factor-self.origin)*2
        if p.ndim==2:
            p=p[None,:,:]
        for q in np.rint(p).astype(int):
            if len(q)>1:
                self.draw.line(q.ravel().tolist(),fill=color,width=round(weight*2),joint='curve')
    def mark(self,vp,p,color=teal,radius=6):
        x,y=((vp.sheet(p)*self.factor-self.origin)*2).astype(int)
        radius*=2
        self.draw.ellipse([x-radius,y-radius,x+radius,y+radius],outline=color,width=5)
        self.draw.line([x-radius-5,y,x+radius+5,y],fill=color,width=2)
        self.draw.line([x,y-radius-5,x,y+radius+5],fill=color,width=2)
    def save(self,fn,title,legend,note):
        img=self.img
        img.paste(self.paint.resize(img.size,Image.Resampling.LANCZOS),mask=self.paint.getchannel('A').resize(img.size,Image.Resampling.LANCZOS))
        w,h=img.size
        sheet=Image.new('RGB',(w+80,h+206),'white')
        dr=ImageDraw.Draw(sheet)
        dr.rectangle((0,0,w+80,76),fill=navy)
        dr.text((40,37),title,font=font(32,True),fill='white',anchor='lm')
        dr.text((w+40,37),'B3    /    图模对照',font=font(23),fill='#c3e5f7',anchor='rm')
        x=43
        for color,label in [('#757575','原图 PDF')]+legend:
            dr.line([x,109,x+42,109],fill=color,width=5)
            dr.text((x+54,109),label,font=font(22, True),fill=navy,anchor='lm')
            x+=104+dr.textlength(label,font=font(22,True))
        assert x<w+110
        sheet.paste(img,(40,136))
        dr.line([40,h+144,w+40,h+144],fill='#b6ccd8',width=2)
        assert dr.textlength(note,font=font(22))<w
        dr.text((40,h+171),note,font=font(22),fill=navy,anchor='lm')
        sheet.save(out/(fn+'.png'),optimize=True)
        print(fn,flush=True)
        del self.paint, self.draw

# 略偏中线 0.01 mm 可避免双面共边退化。甲板边以网格裸边提取。
profile=cut(v,f,1,.00001)
edges=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
edge,count=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
perimeter=v[edge[count==1]]
perimeter=perimeter[perimeter[:,:,2].min(axis=1)>14]
def machinery(plate,vp):
    for name in ['ME','DG1','DG3','BOILER','MS','SS','SHAFT','HUB','RUDDER','STOCK']:
        plate.line(vp,points(name,xz),rose if name in ['ME','DG1','DG3','BOILER'] else teal)
    for name in blades:
        plate.line(vp,convex_projection(name,xz),amber,1.8)
def upper(plate,vp):
    for name in houses+['NAV_GLASS','COMPASS']:
        plate.line(vp,points(name,xz),teal,1.9)
    for row in coverage:
        name=row['name']
        for key in ['_SLEW','_HOUSE','_BOOM']:
            plate.line(vp,convex_projection(name+key,xz),teal,2.1)
    for q in cargo:
        for o in g[q['舱名']+'_RIM']:
            plate.line(vp,rbox(box(o)[:,xz]),teal,1.9)
    for o in cl['10']:
        if isinstance(o.Geometry,rh.Mesh) and '_rib' not in o.Attributes.Name:
            plate.line(vp,rbox(box(o)[:,xz]),teal,1.9)
def hull(plate,vp,limit=180):
    plate.line(vp,profile[profile[:,:,0].min(axis=1)<limit],blue)
    p=perimeter[(perimeter[:,:,1].mean(axis=1)>0)&(perimeter[:,:,0].min(axis=1)<limit)]
    plate.line(vp,p[:,:,xz],blue)
    if len(p):
        pp=p.reshape(-1,3)
        aft=pp[pp[:,0].argmin()][xz]
        plate.line(vp,[profile.reshape(-1,2)[profile.reshape(-1,2)[:,0].argmin()],aft],blue)
        
a=Plate(A,(31,83,960,356),2900)
hull(a,side)
upper(a,side)
machinery(a,side)
a.line(side,water,amber,2.6)
a.save('03A_profile','03A    右舷侧视与满载出港水线',[(blue,'船壳截线与甲板边'),(teal,'上建、吊机和舱盖'),(rose,'机电设备包络'),(amber,'出港水线与桨叶投影')],
       '03A 中主机和发电机框简化。主机上缘比原模低 1.169 m，DG3 艉缘比原模靠前 1.325 m。主案保留 3DM 及 03B、03C 详图的设备外包络。')
a=Plate(A,(31,380,960,585),2900)
a.line(top,perimeter[:,:,xy],blue)
for q in cargo:
    tag=q['舱名']
    p1=xyz(obj(tag+'-A-S').Geometry.Location)[:2]
    p2=xyz(obj(tag+'-F-P').Geometry.Location)[:2]
    a.line(top,rbox([p1,p2]),teal)
for row in coverage:
    name=row['name']
    a.line(top,convex_projection(name+'_BOOM',xy),rose)
    a.line(top,convex_projection(name+'_SLEW',xy),rose)
    a.mark(top,center(obj(name+'_SLEW'))[:2],rose)
for name in ('B_P','B_S'):
    raw=vertices(bgrp[name][0])[:,:2]
    ix=ConvexHull(raw).vertices
    a.line(top,raw[np.r_[ix,ix[0]]],amber,3)
for name in ['NAV_LOWER','HOUSE_B']:
    a.line(top,points(name,xy),teal)
a.save('03A_deck','03A    上甲板、五舱口与四台吊机',[(blue,'船壳甲板边'),(teal,'舱口与上建'),(rose,'吊机座与收存臂'),(amber,'B 案双锚链舱')],
       '图上方为左舷，艏向右。舱口用围板中心线核对，臂长按 02C 收存几何。链舱投影与 03A 图元 1151、1152 对照。')
a=Plate(B,(30,59,1160,572),2700)
for prefix,vp in plans:
    for o in layers['21']:
        if o.Attributes.Name.startswith(prefix):
            a.line(vp,poly(o)[:,:2],blue,2.3)
    if prefix=='A':
        a.line(vp,points('EDG',xy),rose,3.0)
    elif prefix=='N':
        a.line(vp,points('NAV_LOWER',xy),teal,2.3)
        for o in g['BR_WING']:
            a.line(vp,rbox(box(o)[:,xy]),teal,2.3)
        a.mark(vp,[22,0],rose)
a.save('03B_decks','03B    房间边界、应急机组与驾驶甲板',[(blue,'42 条房间边界'),(teal,'驾驶室与翼区'),(rose,'EDG 与驾驶眼位')],
       '房间折线未扣门洞，原示意线高出各层楼面 20 mm。驾驶甲板局部按 1∶125，模型侧翼含前缘 0.12 m 围壁。')
for vp,region,limit,fn,title,note in [
    (engine,(36,605,399,783),25.458,'03B_engine','03B    机舱纵剖与轴系','DG1、DG2 投影重合。主机座与锅炉沿 X 相隔 0.100 m，与循环油舱 MS 顶沿 Z 相隔 0.1486 m。设备方框只表示外包络。'),
    (stern,(38,84,645,439),25.458,'03C_stern','03C    艉部纵剖与轴桨舵','桨叶为实际叶片的侧向凸包投影。虚线框是图纸的轴向扫掠包络，中心静舵轴向间距据包络为 1.366 m。')]:
    a=Plate(vp.tag,region,1720)
    hull(a,vp,limit)
    machinery(a,vp)
    a.mark(vp,axis[xz],rose)
    a.save(fn,title,[(blue,'原壳截线'),(teal,'轴、舵及油舱'),(rose,'设备外包络'),(amber,'桨叶')],note)
a=Plate(C,(663,90,939,432),1270)
for name in blades:
    v0,f0=mesh(obj(name))
    tri=v0[:,yz][f0]
    p=union_all([Polygon(t) for t in tri if Polygon(t).area>1e-12])
    parts=[p] if p.geom_type=='Polygon' else p.geoms
    for item in parts:
        if item.area>1e-6:
            a.line(prop,np.asarray(item.exterior.coords),rose,3)
a.line(prop,convex_projection('HUB',yz),teal)
theta=np.linspace(0,2*math.pi,361)
a.line(prop,axis[yz]+rad*np.stack([np.cos(theta),np.sin(theta)],axis=1),blue)
a.save('03C_prop','03C    原四叶桨艉视',[(rose,'叶片投影外缘'),(teal,'桨毂'),(blue,'旋转盘')],
       '左舷在左。模型旋转直径 5.2298 m，轴高 3.1576 m。图中桨根与 0.95R 外为示意收口。')
a=Plate(C,(41,477,1143,778),2600)
hull(a,sight)
upper(a,sight)
a.mark(sight,[22,31],rose)
a.save('03C_sight','03C    驾驶眼位与艏向视线',[(blue,'壳体中线剖切'),(teal,'上建、吊机和舱盖'),(rose,'驾驶眼位')],
       '横、纵比例分别按 DXF 100 与 250 mm/m 配准，图纸纵向高度放大 2.5 倍。眼位为 (22, 0, 31) m，视线与遮挡按原图，不由截图重算。')

a=Plate('04',(41,486,455,751),2130)
stations=sorted({float(o.Attributes.Name.split('_')[1]) for o in layers['22']})
for x in stations:
    section=cut(v,f,0,x)
    section=section[section[:,:,0].mean(axis=1)<0] if x<lpp/2 else section[section[:,:,0].mean(axis=1)>0]
    a.line(body,section,blue if x<lpp/2 else rose,2)
a.save('04_stations','04    船壳网格与横剖型线',[(blue,'艉半部'),(rose,'艏半部')],
       '取三维船壳网格实切，按原图分列艉、艏两半幅。控制点为 CL 与 BL、14 m 偏距及 15 m 高度。三向型线至最近面偏差见 hull_error.csv。')

a=Plate('05A',(28,466,1158,630),3260)
for q,x,vp in holds:
    tag=q['舱名']
    a.line(vp,cut(v,f,0,x),blue,2.3)
    for o in layers['13']+layers['14']:
        name=o.Attributes.Name
        if name.startswith((tag+'_','WBT'+tag[-1])) and box(o)[0,0]<=x<box(o)[1,0]:
            section=cut(*mesh(o),0,x)
            a.line(vp,section,teal if name.startswith('WBT') else rose,2)
            if name.startswith('CH'):
                height=float(q['装满高度'])
                hits=section[(section[:,:,1].min(axis=1)<=height)&(section[:,:,1].max(axis=1)>height)]
                z=hits[:,:,1]
                xx=hits[:,0,0]+(height-z[:,0])/(z[:,1]-z[:,0])*(hits[:,1,0]-hits[:,0,0])
                a.line(vp,[[xx.min(),height],[xx.max(),height]],amber,3)
a.save('05A_sections','05A    五舱横剖与等效货面',[(blue,'实切船壳'),(teal,'边压载舱'),(rose,'货舱界面'),(amber,'07 表列货面')],
       '依次为距 AP 39、67、96、124、149 m 的实切截面。货面按各自绝对标高与原舱界求交，包含高于型深的围板内空间。')
a=Plate('05B',(469,340,687,473),1720)
a.line(service,cut(v,f,0,21),blue)
for key in ['12','17','18','19','20']:
    for o in layers[key]:
        if box(o)[0,0] <=21<box(o)[1,0]:
            a.line(service,cut(*mesh(o),0,21),rose if key=='12' else teal,3)
a.line(service,cut(*mesh(obj('SHAFT')),0,16.39),amber,2)
a.save('05B_engine_section','05B    主机横剖与服务舱',[(blue,'实切船壳'),(teal,'服务舱'),(rose,'主机包络'),(amber,'轴系投影')],
       '距 AP 21 m，左舷在左。轴的艏端止于 16.4 m，金色圆仅表示沿 X 的轴系投影。MS 舱顶与主机座分开。')

stats=[]
for vp in transform:
    rows=[row for row in regs if row['图号']==vp['图号'] and row['图名']==vp['图名']]
    ctrl=[row for row in rows if row['用途']=='配准']
    other=[row for row in rows if row['用途']!='配准']
    biggest=max(other,key=lambda row:row['平面差mm'])
    stats.append({'图号':vp['图号'],'图名':vp['图名'],'拟合点':len(ctrl),'拟合最大残差mm':max(i['平面差mm'] for i in ctrl),
                  '复核点数':len(other),'复核最大差mm':biggest['平面差mm'],'对应点':biggest['位置或实体序号']})
writecsv(out/'summary.csv',stats)
summary=f"""# 工程图与原模对照

本目录的校对底图来自 03A、03B、03C 的 V008 同版 PDF 和 04、05A、05B 的 V007 原图。灰色保留原图布局，彩线叠加原 3DM 网格、船壳离散面及按计算表生成的货面。图片用于观察形状，数值按原始坐标核对。全套图不改变原件、单位和船体位置。

## 核对方法

- 共 {len(stats)} 个投影视图，每个视图由三个非共线点配准。按图纸的横纵坐标轴分别求比例和平移，保持轴向正交。03A 至 03C 的控制点从 DXF 毫米坐标取得，按图框比例转为 PDF 页面毫米，Y 轴反向。04 与 05A/B 直接使用 PDF 矢量点，页面左上为原点。
- 03A 的侧视原点为 (13600, 105400) mm，俯视原点为 (13600, 71000) mm。03B 机舱与 03C 艉部的原点分别为 (8900, 8500) 和 (6150, 22700) mm。驾驶甲板按局部 1∶125，03C 桨艉视按 1∶25 且左舷在左，视线图的横纵比例分别为 100 和 250 mm/m。变换仅用于图纸叠合。
- [控制点与残差](registration.csv) 的误差方向为图减模，房间转角另计最近图示边界距离。[投影参数](transforms.csv) 列出各视图的比例与偏移。[分图统计](summary.csv) 区分拟合点和留作对照的点。图元号从零开始，分别对应 DXF 模型空间与 PyMuPDF 的矢量图元顺序。图框配准残差不代表制造公差。
- [尺寸对照](dimensions.csv) 取模型或派生值减图纸、规格书或计算表，列名和单位均单独注明。[技术规格](spec.csv) 由 Word 正文与同版 PDF 对照定位。未受模型支持的细节不作补画。侧向桨叶用凸包示意，艉视是三角面投影并集。中心剖取 Y=+0.00001 m 以避开共边退化，甲板边由船壳裸边取得，艉封板中线连接至甲板边。
- 04 按名义站位切船壳展示网格，艉、艏分列左右半幅。05A 分别取距 AP 39、67、96、124、149 m 的五个截面，货面以 07 的绝对高度与实切舱界求交。05B 在距 AP 21 m 处切船壳、服务舱和设备。04 正浮线在图面反算约高 0.14 mm，正浮基准仍取 10.21808 m。05A 的货面与双层底复核点相差小于 0.02 mm，05B 设备及服务舱复核点相差小于 0.05 mm。微小图面差异不用于改动模型。

## 保留的差异及设计口径

1. **机电设备**。03A 主机上缘为 11.7386 m，原模、02 设备表、03B 和 03C 一致为 12.9076 m。03A 的 DG1 与 DG3 均画成 3.90 m × 2.18 m 的侧视框，原模为 4.75 m × 2.60 m。DG3 的 03A 艉缘比模型靠前 1.325 m。以 3DM 加 02、03B、03C 详图为准。主机仍为 6,950 kW，沿 X 距锅炉 0.10 m，底面距 MS 顶 0.1486 m。上述数值保留设备包络口径。
2. **上建与开口**。03B 驾驶甲板侧翼框止于 x=22.80 m，3DM 侧翼连同前缘围壁止于 22.92 m。42 条原始房间边界为楼面上方 20 mm 的示意折线。66 个开口 ID 与 V008 一一对应，最大坐标差 {max(i['点距_mm'] for i in opening):.6g} mm。[开口记录](../opening_check.csv) 保留海况关闭条件。34 根主模立管中，30 根与 02C 同名同包络，FPV、APV 各两根只取主模，详见 [立管对照](risers.csv)。立管顶部高于对应开口 0.30 m，未把标志点画成通孔。03D 的 96 点方案仅作备选。
3. **舱口与起重机**。舱界以原 3DM 和 07 的坐标为准。02C 收存板的每侧端部比原模 CHn_COVER 向外延伸 120 mm，比 03A 侧视框内缩 26 mm。保留原围板，只用 02C 成套姿态。每组 20 块板、60 根加强材和 4 套吊臂缆索。臂长 32.2653 m，工作幅度 32 m，仰角 20° 时水平投影 30.3195 m。CH3 开盖时须避让的收存吊臂为 CR2、CR3，按 02C 需要抬臂。CH1 采用错序候选。见 [六状态实测](poses.csv) 和 [V008 干涉记录](clearance.csv)。离散姿态不代表已验证全行程联锁。
4. **桨舵与轴系**。四叶桨最大半径 {rad:.6f} m。03C 注明桨根与 0.95R 以外为示意收口，叶片投影边界框局部相差 4.08 mm。03C 轴的艉端从桨毂前端 x=3.96 m 画起，原模从 x=3.82 m 起，保留毂内搭接。03C 侧视毂高 0.860 m，原件 0.8833 m。舵杆上缘在 03A、03B 示意线及 03C 示意框分别为 11.30、11.55、11.05 m，原模 10.95 m。缺少舵机接口结构图，保持原舵杆长度。05B 在主机横剖另画轴系示意圆，圆半径约 0.37 m，03C 轴半径和原件均为 0.22 m。21 m 处已经越过轴的艏端，圆仅作同轴投影。
5. **净空**。03C 中桨盘面至壳 1.5433 m、轴向扫掠包络至壳 1.2371 m、转舵包络间距下界 1.3012 m 与 09B 原桨 136 分段的舍入值一致。09B 的 192 和 256 分段亦保留在尺寸对照中。按 09B 原桨外包艉侧与中舵最前端相减为 1.36614 m。未由截图推算运动净空。压载抵港驾驶眼位为 (22, 0, 31) m，纵向 307.895 m 与 V008 一致，左右扫角最远值另列在原表。
6. **锚链舱**。B_P 与 B_S 直径均为 2.4 m，x=164.5406 m，y=±2.8122 m，底部齐主模 FPT 顶，顶部齐艏楼甲板。主模未找到同包围盒的重复物体。02B 原案扣除体与备用 FPT 未叠加。两舷 WBT5 对应 CH5 纵向范围，P 在 +Y，S 在 −Y。

## 图像索引

| 图样 | 叠图 |
|---|---|
| 03A | [侧视](03A_profile.png) · [上甲板](03A_deck.png) |
| 03B | [分层平面](03B_decks.png) · [机舱轴系](03B_engine.png) |
| 03C | [艉部](03C_stern.png) · [四叶桨](03C_prop.png) · [视线](03C_sight.png) |
| 04 | [实切站位](04_stations.png) |
| 05A、05B | [五舱剖面](05A_sections.png) · [机舱横剖](05B_engine_section.png) |
"""
(out/'README.md').write_text(summary,encoding='utf-8')

