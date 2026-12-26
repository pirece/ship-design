# -*- coding: utf-8 -*-
"""从仓库根目录执行。只使用图纸原件、现有渲染和原表。每次完整重建，不复用历史缓存。"""
from pathlib import Path
import csv,hashlib,shutil,subprocess,io,sys
from PIL import Image
import pymupdf as pdf
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.lib.pagesizes import A4
root=Path("outputs/final_design")
m=root/"materials"
b=root/"blender"
src=m/"02_drawings"
base=root/"closeout_V009"
dest=base/"05_汇报取材/公共素材/工程"
q=base/"06_核查记录/图纸"
t=Path("tmp/v9cad")
for p in [dest,q,t,base/"01_课程主件",base/"02_阅读版",q/"同版DXF"]:p.mkdir(exist_ok=True,parents=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rows(p):
 with Path(p).open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
def write(p,records):
 with p.open('w',encoding='utf-8-sig',newline='') as fh:csv.writer(fh).writerows(records)
def raw(k):return next(Path("outputs/stage3").rglob(k+".csv"))
def db(k):return {(i["scenario"],i["key"]):i["value_raw"] for i in rows(m/"01_data/machine"/(k+".csv"))}
for n,file in [("R","msyh.ttc"),("B","msyhbd.ttc")]:pdfmetrics.registerFont(TTFont(n,"C:/Windows/Fonts/"+file))
navy="#122F46";teal="#006D70";rust="#A6421E";grey="#475F70";line="#ADC2CB";lite="#EAF4F4";white="#FFFFFF";blue="#195D9B"
def gsrc(k):return src/k[:3]/(k+"_plain.png")
def bsrc(k):return next((b/"renders/white").glob(k+"_*.png"))
class Art:
 def __init__(self,k,h,rep,title,right="",file=None):
  self.rep=rep
  self.h=h
  self.path=file or dest/(k+("_report" if rep else "")+".pdf")
  self.c=Canvas(str(self.path),pagesize=(1000,h),invariant=True,pageCompression=1)
  self.c.setTitle(title)
  self.c.setAuthor("船舶设计Ⅱ B组")
  if title:
   self.tx(13,28,title,29,navy,"l",1)
   self.tx(988,28,right,22 if rep else 24,teal,"r",1)
   self.ln([(13,55),(987,55)],teal,2)
 def tx(self,x,y,s,size=25,c=navy,align="l",bold=0):
  a=self.c
  f="B" if bold else "R"
  w=pdfmetrics.stringWidth(s,f,size)
  x-=w*{"c":.5,"l":0,"r":1}[align]
  if x < -1 or x+w>1001:raise ValueError((self.path.name,s,x,w))
  a.setFont(f,size)
  a.setFillColor(HexColor(c))
  a.drawString(x,self.h-y-size*.36,s)
 def ln(self,pts,c=grey,w=2,dash=()):
  a=self.c
  a.setStrokeColor(HexColor(c));a.setLineWidth(w);a.setDash(dash)
  p=a.beginPath();p.moveTo(pts[0][0],self.h-pts[0][1])
  for x,y in pts[1:]:p.lineTo(x,self.h-y)
  a.drawPath(p);a.setDash()
 def rect(self,x,y,w,h,c=lite):
  a=self.c;a.setFillColor(HexColor(c));a.rect(x,self.h-y-h,w,h,fill=1,stroke=0)
 def ring(self,x,y,r,c=teal,w=2.5):
  a=self.c;a.setStrokeColor(HexColor(c));a.setLineWidth(w);a.circle(x,self.h-y,r,fill=0,stroke=1)
 def img(self,source,x,y,w,crop=None,grid=None):
  im=Image.open(source)
  if crop:
   sx,sy=[a/b for a,b in zip(im.size,grid)]
   im=im.crop([round(a*(sx if i%2==0 else sy)) for i,a in enumerate(crop)])
  h=w*im.height/im.width
  self.c.drawImage(ImageReader(im),x,self.h-y-h,w,h)
  return h
 def done(self,print_a4=False):
  self.c.showPage();self.c.save()
  doc=pdf.open(stream=self.path.read_bytes(),filetype="pdf")
  if print_a4:
   page=pdf.open();p=page.new_page(width=A4[0],height=A4[1]);p.show_pdf_page(p.rect,doc,0)
   doc.close();page.save(self.path,garbage=4,deflate=True);doc=page
  p=doc[0]
  p.get_pixmap(matrix=pdf.Matrix(0.85,0.85) if not print_a4 else pdf.Matrix(1.3,1.3)).save(t/(self.path.stem+".png"))
  if not print_a4:
   scale=2.5 if self.rep else 1.92
   p.get_pixmap(matrix=pdf.Matrix(scale,scale)).save(self.path.with_suffix('.png'))
  doc.close()
cargo=db("五舱配货");limit=db("型深限制");D=14.4065504
holds=["CH"+str(i) for i in range(1,6)]
tbl=[["舱号","原货量 t","货面距 BL m","货面减型深 m","允许使用围板时余量 m³","如限在型深内，原配货余量 m³"]]
for k in holds:
 z=float(cargo[k,"装满高度"])
 tbl.append([k,f'{float(cargo[k,"货量"]):.2f}',f"{z:.4f}",f"{z-D:+.3f}",f'{float(cargo[k,"余量"]):+.2f}',f'{float(limit["原配货"+k,"型深下余量"]):+.2f}'])
write(dest/"CH1_section.csv",tbl)
note="货面高度取自 07 的配载计算。为显示围板内的装载状态，B07 省略围板外梁拱下的部分货体。装货容积按计算控制面和结构扣除率核算。"
(dest/"CH1_section_图注.txt").write_text(note+"\nCH1～3 展示省略毛容依次为 64.500、58.408、57.798 m³，合计 180.706 m³，不能直接抵减 CH1 的净余量 97.13 m³。",encoding="utf-8-sig")
def section(rep):
 a=Art("CH1_section",718 if rep else 512,rep,"CH1 横剖与货面高程","05A   /   AP 前 149.000 m")
 a.img(gsrc("G05_CH1"),2,99,527)
 a.tx(263,81,"原剖面  ·  橙色虚线为货面",21,grey,"c",1)
 a.tx(760,81,"围板局部高程  /  距 BL，m",21,grey,"c",1)
 # 原剖图不补绘结构。高程尺按同一垂向基准线性放大。
 Z=lambda v:366-(v-14.4065504)*108
 a.ln([(574,112),(574,381)],navy,2.3)
 for i in range(144,169):
  h=Z(i/10)
  a.ln([(574,h),(555 if i%5==0 else 565,h)],grey,1.4)
 for val,nm,color in [(16.62673879086481,"围板顶",navy),(16.12673879086481,"控制面",teal),(float(cargo["CH1","装满高度"]),"货面",rust),(D,"型深 D",navy)]:
  y=Z(val)
  a.ln([(574,y),(645,y)],color,3,[7,3] if nm=="货面" else [])
  a.tx(659,y,nm,26,color,"l",1);a.tx(975,y,f"{val:.4f}",32,color,"r",1)
 a.ln([(619,Z(15.625381)+5),(619,Z(D)-5)],rust,1.6)
 a.tx(660,301,"高出型深  +1.219 m",26,rust,"l",1)
 a.tx(760,422,"高度按表值，横向轮廓示意",19,grey,"c")
 if rep:
  a.rect(10,469,980,37,navy)
  xs=[73,213,380,546,718,895]
  for x,n in zip(xs,["舱号","原货量 t","货面 z / m","z − D / m","含围板余量 m³","限型深余量 m³"]):a.tx(x,487,n,18,white,"c",1)
  for idx,row in enumerate(tbl[1:]):
   y=525+idx*34
   if not idx%2:a.rect(10,y-17,980,34,lite)
   for j,(x,n) in enumerate(zip(xs,row)):a.tx(x,y,n.replace("-","−"),21,rust if j==5 and idx<3 else navy,"c",j==0)
  a.tx(500,696,"原配货按控制面以下毛容暂扣 5% 核算。限至型深时，CH1～CH3 均有缺口。",18,grey,"c")
 else:a.tx(500,484,"计入围板空间余 97.13 m³，限至型深则缺 295.13 m³。",28,teal,"c",1)
 a.done()
def machines(rep):
 a=Art("G02_engine",725,rep,"03B  机舱设备纵向投影","外包络  /  02 表 5")
 a.img(gsrc("G02_engine"),10,64,980,(173,48,804,433),(900,482))
 a.ln([(310,332),(310,246),(508,246),(508,332)],teal,2.7)
 a.tx(409,152,"DG × 3",32,teal,"c",1)
 a.tx(301,411,"DG3",25,navy,"c",1)
 a.tx(511,411,"DG1 / 2",25,navy,"c",1)
 a.tx(716,292,"主机",31,navy,"c",1);a.tx(716,337,"ME",29,navy,"c",1)
 a.tx(865,134,"锅炉",27,rust,"c",1)
 a.tx(739,696,"MS  循环油舱",28,teal,"c",1)
 a.ln([(739,626),(739,674)],teal,2.7)
 a.done()
for rep in [False,True]:
 section(rep)
 machines(rep)
import json
seam=db("艏部光顺")
cond={x["code"]:x for x in rows(b/"config/conditions.csv")}
cam=json.loads((b/"config/cameras.json").read_text(encoding="utf-8-sig"))
def renders(rep):
 a=Art("B02",511,rep,"艏部两条共边","B3 v002   /   最大法向夹角")
 a.img(bsrc("B02"),3,60,620)
 for x,y,name,rx,ry,col in [(410,135,"主体—艏柱上片",640,180,teal),(416,290,"主体—球艏上片",640,345,rust)]:
  X,Y=3+x*620/700,60+y*620/700
  pts=[(X+7,Y),(546,Y),(585,ry),(rx-12,ry)]
  a.ln(pts,white,5);a.ln(pts,col,2.3)
  a.ring(X,Y,7,white,5);a.ring(X,Y,7,col,2)
  a.tx(rx,ry-9,name,28,navy,"l",1)
  v=float(seam["B3 v002 艏"+name,"最大夹角"])
  a.tx(rx,ry+44,f"{v:.4f}°",42,col,"l",1)
 a.tx(638,456,"各取 1,999 个有效样点",21,grey)
 a.done()
 for state,tt in [("B05a","关盖  /  收臂"),("B05b","开盖 89°  /  抬臂 20°")]:
  a=Art(state,680,rep,"CH3   第三货舱","同机位   ·   "+tt)
  a.img(bsrc(state),0,60,1000)
  for x,y,n in [(244,421,"CR2"),(757,386,"CR3")]:
   a.ring(x,y,7,white,3.5)
   a.ln([(x,y+8),(x,605)],white,4)
   a.tx(x,649,n,31,white,"c",1)
  a.tx(500,649,"CH3",32,white,"c",1)
  a.done()
 a=Art("B06",708,rep,"机舱与轴系","设备外包络  /  03B、05B")
 a.img(bsrc("B06"),40,65,820)
 for x,y,pts,lab,co,al in [(349,619,[(349,591),(349,474),(392,447)],"DG × 3",teal,"c"),(841,211,[(829,230),(790,280),(725,299)],"锅炉",rust,"l"),(832,432,[(819,432),(731,432),(670,442)],"主机 ME",navy,"l"),(649,619,[(649,590),(649,574),(633,558)],"MS 循环油舱",teal,"c")]:
  a.ln(pts,white,5);a.ln(pts,co,2.8);a.ring(*pts[-1],5,white,3)
  a.tx(x,y,lab,29,co,al,1)
 a.tx(500,677,"主机与锅炉纵向相隔约 0.10 m，主机底面高于 MS 顶约 0.149 m。",23,grey,"c")
 a.done()
 a=Art("B10",448,rep,"满载出港  ·  右舷","中线水线   /   08 四况浮态")
 a.img(bsrc("B10"),0,63,1000)
 cfg=cam["B10_profile_dep"];sc=1000/cfg["ortho_scale"]
 for end,key,name,xtext in [(0,"aft","艉吃水 AP",198),(float(cond["DEP"]["lpp"]),"fore","艏吃水 FP",788)]:
  z=float(cond["DEP"][key])
  x=500+(end-cfg["matrix"][0][3])*sc
  y=63+cfg["height"]/cfg["width"]*500-(z-cfg["matrix"][2][3])*sc
  a.ring(x,y,8,white,4);a.ring(x,y,8,teal,1.7)
  a.ln([(x,y+8),(x,326),(xtext,326)],white,5)
  a.ln([(x,y+8),(x,326),(xtext,326)],teal,2.3)
  a.tx(xtext,363,name+"  "+f"{z:.3f} m",29,navy,"c",1)
 a.tx(500,411,"出港艉倾 0.343 m     /     满载抵港补水后艉倾 0.155 m",25,teal,"c",1)
 a.done()
def profile(rep):
 a=Art("G05_profile",354,rep,"五舱货面相对型深的高差","Δz = 货面高程 − 型深  /  m")
 a.img(gsrc("G05_profile"),10,63,980)
 for i,x in enumerate([245,394,543,692,835]):
  d=tbl[5-i][3].replace("-","−")
  c=rust if d.startswith("+") else teal
  a.ln([(x,214),(x,226)],c,2)
  a.tx(x,241,tbl[5-i][0],22,grey,"c",1)
  a.tx(x,279,d,32,c,"c",1)
 a.tx(18,260,"艉 → 艏",24,grey,"l",1)
 a.tx(500,328,"CH1 剖位在 AP 前 149.000 m，CH1～CH3 的货面进入围板内。",23,navy,"c",1)
 a.done()
 a=Art("G06_plan",442,rep,"艉部补水与固定艏水","05A  /  BL +8.000 m 舱位图")
 a.img(gsrc("G06_plan"),6,118,988,(0,20,900,207),(900,210))
 for y,ly,x,n in [(145,93,250,"WBT5P  左舷  765 t"),(289,354,250,"WBT5S  右舷  765 t")]:
  a.ring(x,y,13,teal,2.3)
  a.ln([(x,ly+(22 if y>ly else -22)),(x,y+(-13 if y>ly else 13))],teal,2)
  a.tx(x,ly,n,28,teal,"c",1)
 a.tx(746,93,"受限方案  ·  FPT 固定 680 t",28,rust,"c",1)
 a.ln([(881,115),(936,156),(936,199)],rust,2.3)
 a.ring(936,217,18,rust,2.4)
 a.tx(726,355,"原案无固定艏水",27,navy,"c",1)
 a.tx(500,410,"艉部逐程补水共 1,530 t，抵港液面为 BL +7.048 m。剖面仅示舱位。",22,grey,"c")
 a.done()
 a=Art("G01_CR3",635,rep,"CR3  回转中心","03A  /  CH3 与 CH2 之间")
 a.img(gsrc("G01_CR3"),8,62,643,(125,68,648,458),(755,500))
 a.ring(329,310,36,teal,3)
 a.ln([(365,310),(683,310)],teal,2.3)
 a.tx(696,310,"CR3",34,teal,"l",1)
 for y,name,val in [(120,"距 AP","109.529 m"),(403,"额定工作幅度","32.000 m"),(529,"覆盖两舱所需幅度","31.580 m")]:
  a.tx(695,y,name,21,grey)
  a.tx(695,y+44,val,33,navy,"l",1)
 a.tx(330,587,"CH3             艉 → 艏             CH2",26,teal,"c",1)
 a.done()
 a=Art("G03_stern",661,rep,"艉部桨舵间距","03C   /   09B 原桨 136 分段")
 a.img(gsrc("G03_stern"),3,72,501,(6,30,403,467),(810,500))
 for ic,(nm,val,note) in enumerate([("桨盘截面至壳","1.5433","桨盘所在截面，沿径向"),("扫掠包络至壳","1.2371","考虑桨叶轴向范围，沿径向"),("桨至中舵","1.366","零舵角，轴向投影间距"),("桨至转舵包络","1.3012","转舵包络间距下界")]):
  y=113+ic*112
  a.tx(522,y,nm,26,navy,"l",1)
  a.tx(984,y,val+" m",31,teal if ic<2 else rust,"r",1)
  a.tx(522,y+44,note,21,grey)
  a.ln([(522,y+72),(983,y+72)],line,1.3)
 a.tx(748,559,"轴心距 AP 3.400 m，距 BL 3.1576 m",21,navy,"c")
 a.tx(500,628,"原四叶桨半径 2.6149 m。未转舵尺寸按图取值，转舵间距按表取下界。",21,grey,"c")
 a.done()
def openplans(rep):
 a=Art("G08_plan",409,rep,"03D  常开货舱风筒加高备选","主舱盖有效关闭  /  96 点")
 a.img(gsrc("G08_plan"),3,102,994,(0,26,900,200),(900,204))
 # 外圈留足原图双绿圈、红十字和引线。CH2 左右舷按原图像素定位。
 for x,y,off in [(638.6,132,-1),(638.6,264,1)]:
  a.ring(x,y,13,blue,2)
  a.ln([(x,y+off*13),(x+16,y+off*42),(671,y+off*42)],blue,2)
  a.tx(683,y+off*42,"CH2  "+("左舷" if off<0 else "右舷"),26,blue,"l",1)
 a.tx(25,343,"绿圈为备选位置，红十字为原位。两舷风筒均外移 0.560 m。",24,navy,"l",1)
 a.tx(25,381,"主案 66 点，备选以 40 个下缘角点替换 10 个原风筒单点，共 96 点。",23,grey)
 a.done()
 for name,title,info,info2 in [("G08_CH2","CH2 左舷平面","风筒中心向舷外移 0.560 m","盖板侧向余量 0.580 m"),("G08_elevation","CH2 左舷横剖","开口下缘 BL +21.550 m","距当地甲板 7.014 m")]:
  a=Art(name,693,rep,title,"03D  /  常开风筒加高备选")
  a.img(gsrc(name),5,63,550)
  a.tx(560,178,info,26,teal,"l",1)
  a.tx(560,242,info2,25,navy,"l",1)
  a.ln([(560,293),(978,293)],line,1.3)
  a.tx(560,339,"主舱盖有效关闭",26,navy,"l",1)
  a.tx(560,410,"每座风筒按下缘四角计入。",23,grey)
  a.tx(560,468,"备选共 96 点，主案为 66 点。",23,grey)
  a.tx(560,552,"仅用于连续通风试算",23,rust,"l",1)
  a.done()
for rep in [False,True]:
 profile(rep);openplans(rep);renders(rep)
from reportlab.lib.pagesizes import A4
def detail():
 path=base/"02_阅读版/03A_机舱设备布置说明_V009.pdf"
 a=Art("03A",1414,True,"","",t/"03Anote.pdf")
 a.tx(60,61,"船舶设计Ⅱ  /  B 组      33,500 DWT 双舷侧散货船",20,teal,"l",1)
 a.tx(940,61,"SJ-B-03A   ·   V009",21,teal,"r",1)
 a.ln([(60,91),(940,91)],teal,2.4)
 a.tx(60,145,"03A  机舱设备布置说明",42,navy,"l",1)
 a.tx(60,209,"03A 机舱侧视为设备布置示意。外包络与安装位置参见 03B、03C 及",24)
 a.tx(60,246,"技术规格书表 5。纵向坐标 x 从 AP 向艏为正，高程 z 从 BL 向上为正。",24)
 a.tx(60,304,"主要设备的纵向外包络",26,teal,"l",1)
 a.tx(939,304,"单位  m",19,grey,"r")
 a.rect(60,335,880,48,navy)
 for x,lab in zip([77,179,414,654],["设备","x   艉缘～艏缘","z   下缘～上缘","与 03A 简图的差别"]):
  a.tx(x,359,lab,21,white,"l",1)
 specs=[("ME","16.400～21.600","1.9886～12.9076","上缘高 1.1690 m"),("DG1","11.225～15.975","5.700～8.300","外框 4.75 × 2.60 m"),("DG3","6.025～10.775","5.700～8.300","艉缘向艉移 1.325 m")]
 for i,row in enumerate(specs):
  y=410+54*i
  if i%2==0:a.rect(60,y-27,880,54,lite)
  for x,n in zip([77,179,414,654],row):a.tx(x,y,n,22,navy,"l",x==77)
 a.tx(60,577,"03A 的 ME 上缘为 11.7386 m。DG1、DG3 简框均为 3.90 × 2.18 m。",21,grey)
 a.tx(60,611,"表列 DG3 已按详图定位，无需再次平移。DG1 与 DG2 在纵向投影中重合。",21,grey)
 a.tx(60,677,"03B  机舱与轴线",26,teal,"l",1)
 a.tx(940,677,"原图局部  /  按标注读数",20,grey,"r")
 a.ln([(60,701),(940,701)],line,1.4)
 a.tx(60,1159,"主机与锅炉的纵向间隔约 0.10 m，主机底面高于循环油舱 MS 顶约 0.149 m。",21,navy)
 a.tx(60,1194,"两项均为外包络之间的相对位置。安装、拆装及检修空间须另核。",21,navy)
 a.ln([(60,1240),(940,1240)],line,1.4)
 a.tx(60,1280,"图号索引",21,teal,"l",1)
 a.tx(188,1280,"03A 总布置    /    03B 机舱纵剖    /    03C 艉部布置与轴系",20)
 a.tx(188,1316,"05B 服务舱及主机横剖    /    02 表 5 设备外形与安装位置",20)
 a.tx(60,1360,"配套 03A、03B、03C 原图 V008 及 05B 原图 V007。原图及图签保持不变。",18,grey)
 a.done(True)
 with pdf.open(a.path) as page,pdf.open(gsrc("G02_engine").with_suffix(".pdf")) as srcp:
  k=A4[0]/1000
  page[0].show_pdf_page(pdf.Rect(83*k,711*k,917*k,1133*k),srcp,0)
  page.set_metadata({"title":"03A 机舱设备布置说明 V009","author":"船舶设计Ⅱ B组"})
  page.save(path,deflate=True,garbage=4)
 with pdf.open(path) as result:
  assert all(x in result[0].get_text() for x in ["03A","DG3","12.9076","BOILER","5.700","1.325"])
  result[0].get_pixmap(matrix=pdf.Matrix(1.45,1.45)).save(t/"03A_final.png")
detail()

