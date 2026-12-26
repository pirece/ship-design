"""从七张正式阅读本取矢量局部，按原图坐标叠绘可关闭的中文引线层。"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import os
from pathlib import Path

import pymupdf as pdf
from PIL import Image
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor

MAT = Path(__file__).resolve().parents[1]
ROOT = MAT.parents[2]
OUT = MAT / '02_drawings'
SRC = ROOT / 'outputs/stage3'
RAW = SRC / '03_V007四人原档/outputs/stage3'
L8 = SRC / '02_林森崎复核资料'
FONTDIR = Path(os.environ['WINDIR']) / 'Fonts'
for ident, file in [('B','Dengb.ttf'), ('R','Deng.ttf')]:
    pdfmetrics.registerFont(TTFont(ident, str(FONTDIR / file)))
INK, RED, BLUE, OCH, TEAL = '#11334D','#AB202C','#006FA6','#A85507','#00736E'
GREY, PAPER = '#425F74','#FFFFFF'
# 坐标按原图宽 1600 等比归一化，左上为原点。每项仅取一张原图。
Y = 1600 * 841 / 1189
SCALE = 8 / 1189 * 1000
SH = {'G01':'03A','G02':'03B','G03':'03C','G04':'04','G05':'05A','G06':'05A','G07':'05B','G08':'03D'}
CFG = []
def region(id, box, title, pages, section, note, qualifiers=''):
    code = SH[id[:3]]
    rev = 'V008' if code.startswith('03') else 'V007'
    condition = qualifiers or ('常开通风备选' if code=='03D' else 'B3 主案')
    CFG.append(dict(asset_id=id, source=code, rect=box, caption=title, ppt_page=pages,
        report_section=section, condition=condition, revision=rev, note=note))
region('G04_body',(30,619,628,1033),'横剖型线','P02','01 图2、06 图2','左半图为艉部，右半图为艏部。艏部 20.45 站仅在水下出现。')
region('G01_deck',(29,490,1289,784),'上甲板与四台甲板吊','P04','02 图2、附表 A1','收臂位置见原线图。CH3 开盖时须同时核查 CR2 与 CR3。','主案，收臂关盖')
region('G01_CR3',(612,503,1035,783),'CR3 与相邻两舱的工作幅度','P04 A02','02 表3、附表 A1','名义幅度 32 m。抬臂 20° 后仅能确认舱口覆盖。','收臂底图叠加几何核对，额载待厂商确认')
region('G01_profile',(29,76,1289,477),'总布置侧视与中心纵剖','P04 P14','01 §1、02 图1','左艉右艏。实线与点划线按原图读取，水线取满载出港自由纵倾。','主案，满载出港，关盖收臂')
region('G04_profile',(29,78,1290,334),'纵剖型线','P02 A01','01 图2、06 图2','艉垂线 AP 为纵向原点，向艏为正。图中水线取等排水量正浮。')
region('G04_water',(29,352,1290,598),'半宽水线','P02 A01','01 图2、06 图2','中心线 CL 以上为左舷半宽，各曲线按原始水线高度读取。')
region('G04_lines',(29,75,1570,1049),'三向型线、图例与半宽型值表','P02 A01','01 图2、06 图2','保留原张三视图与型值表。原张横剖和纵剖比例不同，数值读表。')
region('G02_engine',(31,784,524,1048),'艉机舱与轴线','P05 A03','02 图3、07 图4','设备按外形框表示。主机座距锅炉约 0.10 m，距循环油舱顶约 0.149 m。')
region('G02_A',(548,78,1045,420),'A 甲板与应急发电机','A03','02 表8','左舷 7 铺、右舷 7 铺。应急发电机单独布置。')
region('G02_bridge',(1060,428,1557,769),'驾驶甲板与眼位','A03','02 表9','艏向向右。驾驶眼位与前方海面视线联查 03C。')
region('G02_floors',(29,77,1570,773),'上层建筑各层甲板','A03','02 表8','A、B、C 三层合计 25 个铺位。舱室按功能分区，通道与逃生路线仍需细化。')
region('G03_stern',(29,74,868,591),'原桨、舵与单轴推进布置','P10 A07','09 图4、02 图4','中舵轴向投影 1.366 m。转舵包络与桨壳径向净距分别核对。','原四叶定距桨')
region('G03_prop',(880,74,1260,583),'四叶定距桨艉视','P10 A07','09 图4、02 图4','原桨。虚线为直径参考圆，桨型按组内 MAU 方案。','原四叶定距桨')
region('G03_sight',(30,604,1525,1031),'驾驶眼位与前方可见海面','A03','02 表9','纵横比例不同。距离直接读表，桅杆遮挡另计。','压载抵港，不含桅杆遮挡')
region('G05_profile',(30,76,1289,274),'五舱纵剖、型深与装货面','P06 P09','01 §3、07 图1～3','原案利用 CH1 至 CH3 的围板内空间，货面须可平整并保证舱盖闭合。','满载主案，结构暂扣 5%')
region('G05_sections',(29,597,1568,850),'五舱横剖与货面','P06 P09','07 图1～3','从艉向艏看。橙色为实装货面，蓝色为型深线。','满载主案，结构暂扣 5%')
region('G05_CH1',(1258,641,1561,848),'1 号货舱横剖','P06 P09','07 图1～3','货面高于型深，须核实围板内可用空间。','满载主案，结构暂扣 5%')
region('G05_CH5',(35,641,340,848),'5 号货舱横剖','P06 P09','07 图1～3','货面低于型深。两侧可见顶边燃油舱和压载舱。','满载主案，结构暂扣 5%')
region('G06_plan',(30,277,1287,570),'第五对边压载舱与艏尖舱位置','P07 P09','01 图3、08 表1～2','蓝色定位第五对边压载舱。艏尖舱配水另属备选试算。','BL +8.000 m 水平剖面，舱位示意')
for ident, label in [('dep','出港'),('arr','抵港')]:
    region('G06_'+ident,(30,277,1287,570),'满载'+label+'的 WBT5 左右舱','P07','01 图3、08 表1～2','着色只标识舱位，不表示水面高度。','满载'+label+'，主案，舱位示意')
region('G07_section',(637,425,930,709),'主机与循环油舱横剖','P05 A03','07 图4、02 图3','主机底面与循环油舱顶暂留约 0.149 m，设备外形与净空需再核。')
region('G07_plan',(635,110,929,412),'滑油与重油舱平面','P05 A03','07 图4、02 图3','俯视。虚线为主机与机组投影，实线为服务舱边界。')
region('G07_slices',(30,77,930,727),'机舱五层水平剖面与主机横剖','P05 A03','07 图4、02 图3','五层水平切片从上向下看，右下图为主机横剖。')
region('G07_top',(30,737,581,1038),'顶边燃油舱与舱口投影','A03','07 图4、02 图3','左右舷分别布置。FOT2 位于 CH5 顶边，FOT1 位于 CH4 顶边。')
region('G08_plan',(30,73,1503,388),'常开通风备选 · 五舱风筒布置','A05','08 表8～12、02 附表 A2','每座风筒按开口下缘四角核查，备选合计 96 个开口点。')
region('G08_elevation',(30,402,520,911),'常开通风备选 · CH2 左舷风筒立面','A05','08 表8～12、02 附表 A2','按开口下缘控制，支撑、振动与风量另核。')
region('G08_CH2',(536,402,1015,911),'常开通风备选 · CH2 左舷风筒平面','A05','08 表8～12、02 附表 A2','红色虚线为原轴位，移位后仍需复核甲板通行与开盖动作。')

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def read(p):
    with p.open(encoding='utf-8-sig',newline='') as stream:
        return list(csv.DictReader(stream))
def write(file, rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    save(file, stream.getvalue().encode('utf-8-sig'))

def save(file,data):
    if not file.is_file() or file.read_bytes()!=data:
        file.write_bytes(data)

manifest = {r['包内路径']:r['SHA256'] for r in read(SRC/'文件清单_SHA256.csv')}
def checked(p):
    digest=sha(p)
    if manifest[p.relative_to(SRC).as_posix()].lower()!=digest:
        raise ValueError(f'与交接清单不符，暂停取图，需核对原件 {p}')
    return digest

def source_index():
    files, originals = {},[]
    for code in dict.fromkeys(SH.values()):
        dwg, = (SRC/'01_十项课程主件').glob(code+'_*.dwg')
        if code.startswith('03'):
            path = L8 / dwg.with_suffix('.pdf').name
            dxf = path.with_suffix('.dxf')
        else:
            author=RAW/('wang-hongyi' if code=='04' else 'meng-yeran')
            path=author/'03-05_设计图纸'/dwg.with_suffix('.pdf').name
            dxf=author/'12_计算模型与原生记录/04_图纸交换DXF'/dwg.with_suffix('.dxf').name
        row=dict(sheet=code, name=dwg.stem,condition='常开通风备选' if code=='03D' else '主案')
        for file in [path,dwg,dxf]:
            ext=file.suffix[1:]
            row[ext]=file.relative_to(ROOT).as_posix()
            row[ext+'_sha256']=checked(file)
        with pdf.open(path) as doc:
            page=doc[0]
            if len(doc)!=1 or abs(page.rect.width/1600*Y-page.rect.height)>0.01 or page.get_images():
                raise ValueError(f'{path} 张数、版幅或矢量特征已变化，需重新检查')
            row['A0_mm']='1189 × 841'
            row['vectors']=len(page.get_drawings())
            row['fonts']=len(page.get_fonts())
            row['relative_pdf']=os.path.relpath(path, OUT).replace('\\','/')
        originals.append(row)
        files[code]=row
    write(OUT/'originals.csv',originals)
    return files

def table(name):
    path,=SRC.rglob(name+'.csv')
    checked(path)
    return read(path)
hold={r['舱名']:r for r in table('07_五舱与结构余量')}
tank={r['name']:r for r in table('07_46个液舱汇总与四况重量')}
cr={r['name']:r for r in table('02_起重机覆盖核算')}
arm={r['name']:r for r in table('02C_起重机几何回读')}
prop=next(r for r in table('09B_两桨净空对照') if r['design']=='Original' and r['grid']=='136')
look={r['检查项目']:float(r['复核结果']) for r in table('浮态视线与设备核对_V008')}


class Layer:
    """中文说明在独立 PDF 图层中绘制，横、纵方向等比变换。"""
    def __init__(self, item, screen):
        self.id, self.i=item['asset_id'],item
        self.left,self.top,self.right,self.bottom=item['rect']
        self.w=self.right-self.left
        self.h=self.bottom-self.top
        self.f=self.w*(.0235 if screen else .0198)
        self.s=self.w/1000
        self.pad=.025*self.w
        self.foot=.091*self.w
        self.width=self.w+2*self.pad
        self.height=self.h+2*self.pad+self.foot
        self.origin=(self.left-self.pad,self.top-self.pad)
        self.stream=io.BytesIO()
        self.c=canvas.Canvas(self.stream,pagesize=(self.width,self.height),invariant=1)
        self.c.setLineJoin(1)
        self.c.setLineCap(1)
    def xy(self,x,y):
        return (x-self.origin[0],self.height-y+self.origin[1])
    def path(self,points,colour=INK,width=1.45,dash=None,fill=None,opacity=1):
        c=self.c
        c.saveState()
        c.setStrokeColor(HexColor(colour))
        c.setLineWidth(width*self.s)
        if dash: c.setDash([z*self.s for z in dash])
        if fill:
            c.setFillColor(HexColor(fill))
            c.setFillAlpha(opacity)
        shape=c.beginPath()
        shape.moveTo(*self.xy(*points[0]))
        for p in points[1:]: shape.lineTo(*self.xy(*p))
        if fill: shape.close()
        c.drawPath(shape,fill=int(fill is not None),stroke=int(bool(width)))
        c.restoreState()
    def box(self,x,y,r,b,colour,alpha=.08):
        self.path([(x,y),(r,y),(r,b),(x,b)],colour,1.25,fill=colour,opacity=alpha)
    def dot(self,x,y,colour=RED,r=4.0):
        c=self.c
        c.setFillColor(HexColor(colour))
        c.setStrokeColor(HexColor(PAPER))
        c.setLineWidth(1.7*self.s)
        c.circle(*self.xy(x,y),r*self.s,stroke=1,fill=1)
    def txt(self,x,y,label,sz=1.0,colour=INK,anchor='c',bg=False,maxw=None,font='B'):
        c=self.c
        fs=self.f*sz
        tw=pdfmetrics.stringWidth(label,font,fs)
        if maxw and tw>maxw:
            fs*=maxw/tw
            tw=maxw
        xx,yy=self.xy(x,y)
        xx-=dict(c=.5,l=0,r=1)[anchor]*tw
        if xx<-0.01 or xx+tw>self.width+.01 or yy-fs*.65<0 or yy+fs*.65>self.height:
            raise ValueError(f'标注越界 {self.id} {label} {xx},{yy}, {self.width}, {self.height}')
        if bg:
            c.setFillColor(HexColor(PAPER))
            c.rect(xx-fs*.2,yy-fs*.59,tw+.4*fs,fs*1.19,fill=1,stroke=0)
        c.setFont(font,fs)
        c.setFillColor(HexColor(colour))
        c.drawString(xx,yy-fs*.34,label)
    def leader(self,target,end,label,colour=INK,scale=.94,a='l',via=None):
        self.path([target]+(via or [])+[end],colour,1.65)
        self.dot(*target,colour)
        x,y=end
        self.txt(x+(1 if a=='l' else -1)*self.f*.35,y,label,scale,colour,a,True)
    def footer(self,left,right='',colour=RED):
        l,r=self.left,self.right
        y=self.bottom+self.pad*.64
        self.path([(l,y),(r,y)],'#9BADBB',1.2)
        self.path([(l,y),(l+self.w*.068,y)],RED,3.6)
        self.txt(l,y+self.w*.032,left,1.08,colour,'l',maxw=self.w*(.55 if right else 1))
        if right: self.txt(r,y+self.w*.032,right,1.02,INK,'r',maxw=self.w*.425)
        item=self.i
        foot=f"SJ-B-{item['source']}   /   {item['revision']}"
        self.txt(l,y+self.w*.071,item['note'],.84,GREY,'l',maxw=self.w*.80,font='R')
        self.txt(r,y+self.w*.071,foot,.72,GREY,'r',maxw=self.w*.18,font='R')
    def finish(self):
        self.annotate()
        self.c.showPage()
        self.c.save()
        return self.stream.getvalue()
    def annotate(self):
        k=self.id
        t,d,p,l,ft=self.txt,self.dot,self.path,self.leader,self.footer
        if k=='G04_body':
            p([(81.41,797),(586,797)],BLUE,1.65,[11,4,1.7,4])
            t(195,664,'艉部  0～10 站',1.12,INK,bg=True)
            t(471,664,'艏部  10～20.45 站',1.12,INK,bg=True)
            l((340.823,868.775),(469,999),'球鼻艏',RED,.93,via=[(454,989)])
            ft('等排水量正浮水线  10.218 m','型宽  28.418 m',BLUE)
        elif k in ('G01_deck','G01_CR3'):
            z=cr['CR3']
            cx=91.505+float(z['x'])*SCALE
            cy=653.995
            hh=hold['CH2']
            x=91.505+float(hh['舱口艏界'])*SCALE
            y=cy+float(hh['宽'])*.5*SCALE
            xb=91.505+float(hh['艏界'])*SCALE
            rim,wall=float(z['required_rim']),float(z['required_hold'])
            yb=cy-math.sqrt((wall*SCALE)**2-(xb-cx)**2)
            assert abs(math.hypot(x-cx,y-cy)/SCALE-rim)<1e-6
            assert abs(yb-(cy-12.926426*SCALE))<.005
            if k=='G01_deck':
                for j,r in cr.items():
                    xx=91.505+float(r['x'])*SCALE
                    d(xx,cy,RED if j=='CR3' else INK,5)
                    t(xx,680,j,.68,RED if j=='CR3' else INK,bg=True)
                ft('四台甲板吊   ·   单台 30 t','名义工作幅度  32 m')
            else:
                p([(cx,cy),(xb,yb)],RED,3)
                p([(cx,cy),(x,y)],BLUE,3,[9,5])
                for q in [(x,y,BLUE),(xb,yb,RED),(cx,cy,INK)]: d(*q,r=6.1)
                t(828,630,'CR3',1.0,INK,bg=True)
                t(716,644,'CH3',1.13,INK,bg=True)
                t(906,644,'CH2',1.13,INK,bg=True)
                t(931,569,f'舱界  {wall:.2f} m',1.0,RED,bg=True)
                t(937,736,f'舱口  {rim:.2f} m',1.0,BLUE,bg=True)
                reach=float(arm['CR3']['rigid_length'])*math.cos(math.radians(20))
                ft(f"名义余量  {float(z['radius'])-wall:.2f} m",f'抬臂 20° 时  {reach:.3f} m')
        elif k=='G01_profile':
            p([(64.592,352.608),(1262.237,355.026)],BLUE,1.45,[10,4,2,4])
            d(91.505,352.662,BLUE,3.5)
            d(1233.447,354.97,BLUE,3.5)
            ft(f"满载出港   ·   艉吃水  {look['满载出港艉吃水']:.3f} m",f"艏吃水  {look['满载出港艏吃水']:.3f} m",BLUE)
        elif k=='G04_profile':
            t(91.5,179,'AP',.82,INK,bg=True)
            t(1233.45,179,'FP',.82,INK,bg=True)
            l((1198,224.9),(1109,174),'等排水量正浮',BLUE,.72,'r')
            ft('垂线间长  169.721 m','型深  14.407 m')
        elif k=='G04_water':
            t(91.5,441,'艉',.8,INK,bg=True)
            t(1233.45,441,'艏',.8,INK,bg=True)
            l((1066,560),(1010,534),'中心线 CL',BLUE,.73,'r')
            ft('最大半宽  14.209 m','相邻理论站距  8.486 m')
        elif k=='G04_lines':
            ft('三向型线共用 AP、CL 和 BL 基准','半宽表单位  mm')
        elif k=='G02_engine':
            for box in [(340.5,843.5,410,990.3),(411.6,826.8,444,882.3)]: self.box(*box,RED)
            l((373,854),(333,833),'主机',RED,.96,'r')
            l((444,843),(468,841),'锅炉',RED,.92)
            p([(200,900),(200,893),(334,893),(334,900)],INK,1.8)
            t(267,882,'3 台发电机组',.92,INK,bg=True)
            l((424,1000),(463,977),'循环油舱',TEAL,.78)
            ft('单轴推进   ·   艉机型','3 × 600 kWe')
        elif k=='G02_A':
            self.box(690,244,738,269,RED)
            l((700,260),(645,279),'应急发电机',RED,.93,'r')
            ft('A 甲板  14 铺','距基线  18.000 m')
        elif k=='G02_bridge':
            l((1372,605.5),(1425,628),'驾驶眼位',RED,.99)
            ft('驾驶眼高  31.00 m','甲板高  29.40 m')
        elif k=='G02_floors':
            for x,y,title in [(822,98,'A 甲板  14 铺'),(1337,98,'B 甲板  5 铺'),(313,452,'C 甲板  6 铺')]:
                t(x,y,title,.77,RED,bg=True)
            ft('总铺位  25 个','上方为左舷')
        elif k=='G03_stern':
            self.box(234.6,365.6,279.6,506.3,OCH,.065)
            l((181,499),(150,467),'舵叶',INK,.75,'r')
            l((277,455),(309,497),'原桨',OCH,.8)
            l((518,435.7),(548,390),'轴线',TEAL,.78)
            ft(f"转舵包络下界  {float(prop['a']):.3f} m",f"桨壳径向净距  {float(prop['c_radial']):.3f} m")
        elif k=='G03_prop':
            l((1076.9,159.3),(1119,130),'叶梢轨迹',BLUE,.91)
            ft(f"桨径  {float(prop['D']):.4f} m",'四叶定距桨')
        elif k=='G03_sight':
            d(146.7,729.4,RED,4.0)
            d(1384.7,939.3,RED,4.0)
            l((458,780),(503,642),'控制点 CR4',RED,.72)
            ft(f"压载抵港   ·   纵向  {look['压载抵港 纵向']:.2f} m",f"扫角最远  {look['压载抵港 最远']:.2f} m")
        elif k.startswith('G05_'):
            self.cargo()
        elif k.startswith('G06_'):
            self.water()
        elif k=='G07_section':
            self.box(764.3,493.6,794.1,591.3,RED)
            l((786,594.5),(819,603),'循环油舱 MS',TEAL,.97)
            l((769,505),(748,472),'主机',RED,.99,'r')
            ft('主机底部净距  0.149 m','剖面 x = 21.00 m')
        elif k=='G07_plan':
            self.box(830.6,248.9,877.5,278.5,RED)
            l((831,251),(811,216),'主机投影',RED,.97,'r')
            ft('滑油与重油层','距基线  7.55 m')
        elif k=='G07_slices':
            ft('机舱服务舱   ·   5 个高度','主机横剖  x = 21.00 m')
        elif k=='G07_top':
            l((245,792),(223,833),'CH5 顶边',OCH,.92,'r')
            l((484,792),(452,833),'CH4 顶边',OCH,.92,'r')
            ft('FOT2   ·   单舱净容  207.91 m³','FOT1   ·   240.07 m³',OCH)
        elif k=='G08_plan':
            for x,y in [(207,142.6),(462.5,142.6),(717.0,142.6),(971.5,142.6),(1219.3,163.6)]:
                d(x,y,RED,4.2)
                d(x,481.5-y,RED,4.2)
            ft('常开通风备选   ·   10 座风筒','开口下缘  BL +21.550 m')
        elif k=='G08_elevation':
            l((291.8,475.1),(329,499),'开口下缘',RED,.92)
            ft('常开通风备选   ·   CH2 立面','距甲板  7.014 m')
        elif k=='G08_CH2':
            l((740.4,639.9),(785,602),'外移后轴位',RED,.96)
            ft('常开通风备选   ·   CH2 平面','向舷外移  0.56 m')
        else:
            raise KeyError(k)


    def cargo(self):
        ident=self.id
        profile=ident=='G05_profile'
        allholds=ident in ('G05_profile','G05_sections')
        names=list(reversed(hold)) if allholds else [ident[-3:]]
        base,ratio=(243.566,SCALE) if profile else (820.858,SCALE*200/140)
        d=base-14.407*ratio
        for name in names:
            row=hold[name]
            z=float(row['装满高度'])
            y=base-z*ratio
            if profile:
                a,b=[91.505+float(row[m])*ratio for m in ['艉界','艏界']]
                x,r=[91.505+float(row[m])*ratio for m in ['舱口艉界','舱口艏界']] if z>14.407 else [a,b-5.311]
                center=(a+b)/2
            else:
                center=187.048+305.46675*(5-int(name[-1]))
                a,b=center-126,center+126
                mid=float(row['宽'])*.5*ratio if name!='CH5' else 100.77
                x,r=center-mid,center+mid
            self.path([(a,d),(b,d)],BLUE,1.52,[8,3,2,3])
            self.path([(x,y),(r,y)],OCH,1.65)
            if allholds:
                if profile:
                    self.txt(center,186.7,f"{name}    {float(row['货量']):,.2f} t",.65,INK,bg=True,maxw=(b-a)*.84)
                else:
                    self.txt(center,633,name,.78,INK,bg=True)
            else:
                self.leader((x+12,y),(x+30,y+24),'货面',OCH,1.02)
                self.leader((b-47,d),(b-63,d+34),'型深',BLUE,1.0,'r')
        if allholds:
            self.footer('型深  14.407 m    ·    蓝色点划线','实装货面    ·    赭色实线',BLUE)
        else:
            self.footer(f'{name}   ·   货面  {z:.4f} m',f"余量  {float(row['余量']):,.2f} m³",OCH)

    def water(self):
        k=self.id
        # 沿 05A 原图边舱路径取点，关于 CL 对称。色块只表示舱位。
        outline=[(262.797,338.673),(276.453,336.918),(280.807,336.453),(284.45,336.15),
            (288.149,335.949),(291.641,335.878),(294.068,335.928),(299.247,336.165),
            (301.836,336.161),(304.426,335.991),(308.865,335.502),(311.454,335.272),
            (314.044,335.09),(315.893,335.013),(448.694,335.009),(448.694,343.641),
            (293.199,343.641),(262.797,353.152)]
        for x,edge in [(outline[0][0],'xa'),(outline[14][0],'xf')]:
            assert abs(x-91.505-float(tank['WBT5P'][edge])*SCALE)<.002
        for side,sign in [('P',1),('S',-1)]:
            points=[(x,430.614+sign*(y-430.614)) for x,y in outline]
            self.path(points,BLUE,1.5,fill=BLUE,opacity={'G06_plan':.3,'G06_dep':0,'G06_arr':.63}[k])
            self.leader((391,430.614-sign*90),(387,430.614-sign*60),'WBT5'+side,BLUE,.8,'r')
        self.txt(357,427,'CH5',.77,INK,bg=True)
        self.leader((195,419),(150,365),'机舱',INK,.75,'r')
        self.leader((1214,430),(1167,372),'艏尖舱',INK,.75,'r')
        if k=='G06_plan':
            self.footer('第五对边压载舱   ·   左右舷对称','艏尖舱  FPT',BLUE)
        else:
            state={'G06_dep':'满载出港','G06_arr':'满载抵港'}[k]
            weights=[float(tank['WBT5'+side][state]) for side in ('P','S')]
            assert weights[0]==weights[1]
            self.footer(f'{state}   ·   每舷  {weights[0]:,.0f} t',f'合计  {sum(weights):,.0f} t',BLUE)

def render(src, item, variant, outpath):
    ref=item['rect']
    unit=src[0].rect.width/1600
    clip=pdf.Rect([v*unit for v in ref])
    extra=19 if variant=='plain' and item['source']=='03D' else 0
    if variant=='plain':
        width,height=clip.width/unit,clip.height/unit+extra
        left=0
    else:
        layer=Layer(item,variant=='project')
        overlay=layer.finish()
        width,height=layer.width,layer.height
        left=layer.pad
    with pdf.open() as out:
        page=out.new_page(width=width,height=height)
        if extra:
            # 无标版仍须指明备选，保留同张原图左上角的原始题名。
            label=pdf.Rect([v*unit for v in (34,32,193,51)])
            page.show_pdf_page(pdf.Rect(0,0,159,extra),src,0,clip=label)
        page.show_pdf_page(pdf.Rect(left,left+extra,left+clip.width/unit,left+clip.height/unit+extra),src,0,clip=clip)
        if variant!='plain':
            oc=out.add_ocg('中文引线及工况说明',on=True)
            with pdf.open(stream=overlay,filetype='pdf') as doc:
                page.show_pdf_page(page.rect,doc,0,oc=oc)
        out.set_metadata(dict(title=item['caption'],subject=item['condition']+' / 取自 '+Path(src.name).name,
                                author='船舶设计Ⅱ B 组'))
        raw=out.tobytes(garbage=4,deflate=True,no_new_id=True)
    if variant!='project': save(outpath.with_suffix('.pdf'),raw)
    with pdf.open(stream=raw,filetype='pdf') as result:
        page=result[0]
        if variant!='plain' and 'SJ-B-' not in page.get_text():
            raise ValueError('标注层缺失')
        long=3900 if width/height>2.25 or item['asset_id'] in ('G04_lines','G02_floors') else 2850
        z=(long-.01)/max(page.rect.width,page.rect.height)
        pix=page.get_pixmap(matrix=pdf.Matrix(z,z),alpha=False)
        save(outpath,pix.tobytes('png'))
    with Image.open(outpath) as im:
        if max(im.size)<2400 or im.convert('L').getextrema()[0]>130: raise ValueError(str(outpath))
        return f'{im.width} × {im.height}'

def prep():
    for item in CFG:
        for mode in [False, True]:
            layer=Layer(item,mode)
            layer.finish()

def main():
    ap=argparse.ArgumentParser(description='按原图坐标生成矢量局部与 PNG 素材')
    ap.add_argument('--group',nargs='+',choices=list(SH),help='只刷新选定组')
    args=ap.parse_args()
    OUT.mkdir(exist_ok=True,parents=True)
    prep()
    sources=source_index()
    index,checks,config=[],[],[]
    oldpath = OUT/'checks.csv'
    old={(r['asset_id'],r['variant']):r for r in read(oldpath)} if oldpath.exists() else {}
    run_digest=sha(Path(__file__))
    for item in CFG:
        k=item['asset_id']
        group=k[:3]
        parts=OUT/group
        parts.mkdir(exist_ok=True)
        src=sources[item['source']]
        x,y,b,c=item['rect']
        rect=[round(v/m*100,6) for v,m in zip((x,y,b,c),(1600,Y,1600,Y))]
        cfg={**item,'crop_pct':rect,'page':1}
        config.append(cfg)
        paths={key:parts/(k+'_'+key+'.png') for key in ('plain','report','project')}
        run=not args.group or group in args.group
        old_data={mode:old.get((k,mode),{}) for mode in paths}
        need=False
        for mode,path in paths.items():
            rec=old_data[mode]
            for file,key in [(path,'sha256'),(path.with_suffix('.pdf'),'pdf_sha256')]:
                if mode=='project' and key=='pdf_sha256': continue
                if file.is_file() and rec.get(key) and sha(file)!=rec[key]:
                    raise RuntimeError(f'检测到组员变更，保留该文件。本次跳过覆盖，请另存个人版本后更新 {file}')
                if not file.is_file(): need=True
            if rec.get('script_sha256')!=run_digest or rec.get('source_sha256')!=src['pdf_sha256']:
                need=True
        if run and need:
            print(k,item['caption'],flush=True)
            with pdf.open(ROOT/src['pdf']) as pdfsource:
                for mode,path in paths.items(): render(pdfsource,item,mode,path)
        if not all(p.is_file() for p in paths.values()): continue
        def rel(p): return p.relative_to(MAT).as_posix()
        idx=dict(asset_id=k,file=rel(paths['report']),source_path=src['pdf'],source_hash=src['pdf_sha256'],
                 source_locator='SJ-B-'+item['source']+' / 第1张 / '+item['caption'],
                 crop_or_camera='左上起，左上右下 %  '+', '.join(map(str,rect)),condition=item['condition'],
                 caption=item['caption'],ppt_page=item['ppt_page'],report_section=item['report_section'],
                 status='已生成',plain=rel(paths['plain']),vector=rel(paths['report'].with_suffix('.pdf')),
                 plain_vector=rel(paths['plain'].with_suffix('.pdf')),projection=rel(paths['project']),note=item['note'])
        index.append(idx)
        for mode,path in paths.items():
            with Image.open(path) as im:
                assert max(im.size)>=2400
                row=dict(asset_id=k,variant=mode,file=rel(path),width=im.width,height=im.height,sha256=sha(path))
            if mode!='project':
                row['pdf_sha256']=sha(path.with_suffix('.pdf'))
                with pdf.open(path.with_suffix('.pdf')) as q:
                    assert not q[0].get_images()
                    assert bool(q.get_ocgs())==(mode=='report')
                    assert len(q[0].get_fonts())>0
                    row['vector']='原线图和字形，含独立引线图层' if mode=='report' else '原线图和字形'
            else: row['vector']='同源大字投影导出'
            row['script_sha256']=run_digest if run else old_data[mode].get('script_sha256','')
            row['source_sha256']=src['pdf_sha256'] if run else old_data[mode].get('source_sha256','')
            checks.append(row)
    save(OUT/'crops.json', json.dumps(config,ensure_ascii=False,indent=2).encode('utf-8'))
    write(OUT/'index.csv',index)
    write(OUT/'checks.csv',checks)
    guide(sources,index)
    print(f'已登记 {len(index)} 个局部，{len(checks)} 份 PNG，{len(index)*2} 份 PDF。')




def guide(sources,index):
    def link(label, item):
        return '['+label+']('+os.path.relpath(item,OUT).replace('\\','/')+')'
    text=['# 工程图取图与复核记录','',
        f'7 张 A0 原图，共 {len(index)} 个局部。每个局部有两份矢量 PDF 和三份 PNG。原图保留工程字、图例和原始标注。另加的中文引线与工况说明可在支持图层的 PDF 阅读器内关闭。','',
        '使用时按原标注读尺寸。裁切后不要按图上距离换算实船尺寸。所有原图入口均指向仓库，不在素材库复制源件。','',
        '## 七张整图','',
        '| 图号 | 图名及版本 | 工况 | 阅读本 | 课程原件 | 交换图 |',
        '|---|---|---|---|---|---|']
    for code,row in sources.items():
        links=' | '.join(link(t.upper(),ROOT/row[t]) for t in ['pdf','dwg','dxf'])
        text.append(f"| {code} | {row['name']} | {row['condition']} | {links} |")
    text.extend(['','## 局部选用','',
        '报告版为白底。投影版增大引线字和结论读数，保留原图宽高关系。G08 无附加标注版也保留同一张原图的备选题名。','',
        '| 编号 | 局部 | 用途 | 无附加标注 | 中文标注 | 投影 |',
        '|---|---|---|---|---|---|'])
    for row in sorted(index,key=lambda r:r['asset_id']):
        media=[link(label,MAT/row[col]) for col,label in [('plain_vector','PDF'),('plain','PNG'),
          ('vector','PDF'),('file','PNG'),('projection','大字 PNG')]]
        text.append(f"| {row['asset_id']} | {row['caption']} | {row['ppt_page']} | {media[0]} / {media[1]} | {media[2]} / {media[3]} | {media[4]} |")
    text.extend(['','## 图面与工况核对','',
        '- G01 以 AP 和中心线为基准定位 CR3。由起重机覆盖表及 07 五舱表反算舱口、舱界两个端点。图中收臂轮廓与作业幅度分开读取，抬臂后覆盖舱口不代表仍覆盖最远舱界。',
        '- G02 标出主机、锅炉、发电机组和循环油舱。设备框表示拟用外形，吊装检修还需厂家资料。',
        '- G03 取原桨。03C 与 09B 原桨 136 网格交叉核对转舵包络下界 1.301 m 和桨壳径向净距 1.237 m。1.366 m 是中舵轴向投影。视线图的纵向和高度比例不同。',
        '- G04 保留纵剖、半宽及横剖三向型线，组合图含半宽表、图例和原图站号。图上的 10.218 m 为正浮水线。满载出港的实际自由纵倾见 03A。',
        '- G05 货面取 07 五舱表“装满高度”，高度从 BL 起算。蓝色点划线取型深 14.407 m。两张单舱图同为从艉向艏观看。',
        '- G06 按 05A 水平剖面的原始边界标识 WBT5P 和 WBT5S。出港与抵港同一取景，质量读取 07 液舱表，色块只表示舱位，不推断该高度的液面。',
        '- G07 主机横剖按距 AP 21 m 读取，五层切片为俯视，服务舱和设备外形投影需分开读。',
        '- G08 为独立常开通风试算，原图和加注图均保留备选标识。不能用该图的开口数取代主案。',
        '','## 复核范围','',
        '脚本逐个核对 7 份 PDF、7 份 DWG、7 份 DXF 和使用的 CSV 与交接清单的 SHA256，检查 PDF 页幅、矢量内容、字体资源、可关闭标注层、输出图像长边。本次另查七张原件的 100% 局部及各输出缩图，以 Poppler 复看 G04 横剖与 G01 的 CR3 几何引线。A0 纸图、CAD 字体替换和打印线宽须在交课设备上实机复核。','',
        '[整图摘要](originals.csv)　[局部坐标](crops.json)　[资产表](index.csv)　[生成检查](checks.csv)　[取图脚本](../scripts/drawings.py)','',
        '坐标以整图左上为原点。[左、上、右、下] 顺序用于两种记录。crop_pct 为全页百分数，rect 为按原图宽 1600 等比换算的绘图坐标。','',
        '## 增量更新','',
        '在仓库根目录用 Python 3.13 运行。依赖 PyMuPDF、ReportLab、Pillow 和 Windows 等线。已登记局部若被外部编辑，脚本将保留该文件并报告冲突。','',
        '全量检查并生成缺失或变更的素材','',
        '~~~cmd','python -B -X utf8 outputs/final_design/materials/scripts/drawings.py','~~~','',
        '只更新指定图组','',
        '~~~cmd','python -B -X utf8 outputs/final_design/materials/scripts/drawings.py --group G04 G01','~~~',''])
    save(OUT/'README.md','\n'.join(text).encode('utf-8'))

if __name__=='__main__':
    main()

