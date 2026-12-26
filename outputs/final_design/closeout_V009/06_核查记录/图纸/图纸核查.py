# -*- coding: utf-8 -*-
"""从仓库根目录执行。核验三种同号原件、工程图示及配套数据，输出审查台账。"""
from pathlib import Path
import csv,hashlib,shutil,subprocess
import pymupdf as pdf
from PIL import Image,ImageDraw
root=Path("outputs/final_design")
m=root/"materials"
b=root/"blender"
src=m/"02_drawings"
base=root/"closeout_V009"
dest=base/"05_汇报取材/公共素材/工程"
q=base/"06_核查记录/图纸"
t=Path("tmp/v9cad")
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rows(p):
 with Path(p).open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
def write(p,records):
 with p.open('w',encoding='utf-8-sig',newline='') as fh:csv.writer(fh).writerows(records)
def raw(k):return next(Path("outputs/stage3").rglob(k+".csv"))
def db(k):return {(i["scenario"],i["key"]):i["value_raw"] for i in rows(m/"01_data/machine"/(k+".csv"))}
table=[["图号","DWG 头","DWG 字节","Git 版本原件对象","原 DWG SHA256","原 DXF SHA256","原 PDF SHA256","同号复制一致","A0 宽 mm","A0 高 mm","矢量组数","字体数","最细正线宽 pt","最粗线宽 pt"]]
preview=Image.new("RGB",(1600,4*586),"white")
texts={}
inputs=[src/"originals.csv",b/"config/cameras.json",b/"config/conditions.csv",b/"qa/hull_error.csv",b/"qa/hull_outliers.csv",b/"qa/comparison/poses.csv",b/"qa/comparison/registration.csv",b/"qa/comparison/dimensions.csv",src/"G02/G02_engine_plain.pdf",q/"工程制图.py",q/"图纸核查.py"]
for idx,r in enumerate(sorted(rows(src/"originals.csv"),key=lambda i:i["sheet"])):
 code=r["sheet"]
 for key,out in [("dwg","01_课程主件"),("pdf","02_阅读版"),("dxf","06_核查记录/图纸/同版DXF")]:
  p=Path(r[key]);new=base/out/p.name
  if key=="dwg" and code=="03D":
   new=base/out/"03D_备选"/p.name
   new.parent.mkdir(exist_ok=True)
  inputs.append(p)
  assert sha(p)==r[key+"_sha256"]
  if not new.exists():shutil.copy2(p,new)
  assert p.read_bytes()==new.read_bytes()
 p=Path(r["dwg"])
 rev=subprocess.check_output(["git","rev-parse","fdcaa2fec1b3048a1601e35c08530fc69307d4d4:"+p.as_posix()]).decode().strip()
 assert rev==subprocess.check_output(["git","hash-object",p.as_posix()]).decode().strip()
 header=p.read_bytes()[:6].decode("ascii")
 assert header=="AC1015"
 with pdf.open(r["pdf"]) as doc:
  page=doc[0]
  assert len(doc)==1
  w,h=page.rect.width/72*25.4,page.rect.height/72*25.4
  assert abs(w-1189)<0.01 and abs(h-841)<0.01
  draw=page.get_drawings()
  widths=[x["width"] for x in draw if x.get("width") and x["width"]>0]
  assert len(draw)==int(r["vectors"]) and len(page.get_fonts())==int(r["fonts"])
  table.append([code,header,p.stat().st_size,rev,r["dwg_sha256"],r["dxf_sha256"],r["pdf_sha256"],"是",round(w,3),round(h,3),len(draw),len(page.get_fonts()),min(widths),max(widths)])
  im=page.get_pixmap(matrix=pdf.Matrix(.23,.23))
  preview.paste(Image.frombytes("RGB",(im.width,im.height),im.samples),((idx%2)*800+8,(idx//2)*586+28))
  texts[code]=page.get_text()
write(q/"七图核验.csv",table)
with pdf.open(base/"02_阅读版/03A_机舱设备布置说明_V009.pdf") as add:
 im=add[0].get_pixmap(matrix=pdf.Matrix(.65,.65))
 preview.paste(Image.frombytes("RGB",(im.width,im.height),im.samples),(1000,3*586+28))
preview.save(t/"全图.png")
preview.resize((1400,2051)).save(q/"七图预览.jpg",quality=94)
assert all(s in texts["03C"] for s in ("1 366","1.5433","1.2371","1.3012"))
assert "96 点" in texts["03D"] and "66 点" in texts["03A"]
assert all(s in texts["05A"] for s in ("CH1","CH2","CH3","CH4","CH5","X = 149.000 m","FPT","WBT5P","WBT5S","765 t"))
# 以 07 的 34 个服务舱净容、两港存量对照 05B 图中逐舱明细，合计保留原表精度。
tank=raw("07_46个液舱汇总与四况重量")
inputs.append(tank)
st=[r for r in rows(tank) if not r["name"].startswith("WBT") and r["name"] not in ("APT","FPT")]
assert len(st)==34
dt=texts["05B"].split("服务舱明细")[-1].split("介质合计")[0].splitlines()
serv=[["编号","介质","07净容 m³","05B净容 m³","07满载出港 t","05B出港 t","07满载抵港 t","05B抵港 t","判断"]]
for r in st:
 i=dt.index(r["name"])
 rec=[r["name"],r["group"]]
 for fld,off in [("net",3),("满载出港",7),("满载抵港",8)]:
  shown=float(dt[i+off].replace(",",""))
  assert abs(float(r[fld])-shown)<=.005001,(r["name"],fld,shown,r[fld])
  rec.extend([r[fld],shown])
 serv.append(rec+["显示精度一致"])
serv.append(["合计","",sum(float(r["net"]) for r in st),"",sum(float(r["满载出港"]) for r in st),"",sum(float(r["满载抵港"]) for r in st),"","按原精度合计"])
write(q/"05B_服务舱核对.csv",serv)
# 将 66 点主案与 96 点备选按完整代码比对。后者同一代码按状态及倾侧重复出现。
orig=raw("开口与稳性对照_V008");alt=raw("08_常开风筒加高备选开口")
inputs.extend([orig,alt])
ids={r["代码"] for r in rows(orig)}
alts={r["code"] for r in rows(alt)}
assert (len(ids),len(alts),len(ids-alts),len(alts-ids))==(66,96,10,40)
write(q/"03D_开口追查.csv",[["开口代码","主案66点","备选96点","处理"]]+[[k,int(k in ids),int(k in alts),"保留" if k in ids and k in alts else "替换原风筒单点" if k in ids else "计入下缘角点"] for k in sorted(ids|alts)])
rr=rows(b/"qa/comparison/registration.csv")
regs=[r for r in rr if (r["图号"] in ("03A","03B","03C") and ("XZ" in r["图名"] and any(v in r["位置或实体序号"] for v in ("ME ","DG1 ","DG3 ","舵叶艏上","HOUSE_A","AP/BL","FP/BL")))) or (r["图号"]=="05A" and "CH1 " in r["图名"])]
write(q/"设备与横剖配准.csv",[list(regs[0].keys())]+[list(r.values()) for r in regs])
dim=rows(b/"qa/comparison/dimensions.csv")
picked=[r for r in dim if r["专题"]=="设备外包络" or "Original / 136" in r["复核量"] or r["复核量"]=="桨至中舵轴向"]
write(q/"设备与净距.csv",[list(picked[0].keys())]+[list(r.values()) for r in picked])
shutil.copy2(b/"qa/hull_outliers.csv",q/"04_艉部水线超差.csv")
for x in ["五舱配货","型深限制","艏部光顺","起重覆盖","配载比选","两桨净空","四况主表"]:
 inputs.append(m/"01_data/machine"/(x+".csv"))
# 每组图的关键数值从 PDF 文本层回查。图例字高按 16:9 宽 960 pt 换算。
vals={"CH1_section":["14.4066","15.6254","16.1267","16.6267"],"G02_engine":["DG × 3","锅炉","主机","循环油舱"],"G03_stern":["1.5433","1.2371","1.366","1.3012"],"G05_profile":["+1.219","+1.108","+0.596","−0.102","−2.313"],"G06_plan":["WBT5P","WBT5S","765","FPT","680","1,530","7.048"],"G01_CR3":["109.529","32.000","31.580"],"G08_plan":["96","CH2","66"],"G08_CH2":["0.560","0.580"],"G08_elevation":["21.550","7.014"],"B02":["0.0627","0.0293"],"B05a":["CR2","CR3"],"B05b":["CR2","CR3","89°","20°"],"B06":["DG × 3","锅炉","主机","循环油舱"],"B10":["10.386","10.043","0.343","0.155"]}
report=[["文件名","采用源图","回查关键标签","像素宽","像素高","PNG SHA256","PDF SHA256","最小建议投影占宽","主标注折算字号 pt"]]
for name,values in vals.items():
 k="G05_CH1" if name=="CH1_section" else name
 srcpath=(src/k[:3]/(k+"_plain.png")) if k[0]=="G" else next((b/"renders/white").glob(k+"_*.png"))
 inputs.append(srcpath)
 for suffix in ["","_report"]:
  name2=name+suffix
  img=dest/(name2+".png")
  page=dest/(name2+".pdf")
  with pdf.open(page) as d:
   tx=d[0].get_text()
   assert all(v in tx for v in values),(name2,values,tx)
  with Image.open(img) as im:
   assert im.width==(2500 if suffix else 1920)
   im.verify()
  size={"G05_profile":32,"G01_CR3":33,"G06_plan":28,"G02_engine":27,"B02":28,"B05a":31,"B05b":31,"B06":29,"B10":29,"G03_stern":26,"CH1_section":26,"G08_plan":23,"G08_CH2":25,"G08_elevation":25}[name]
  share=round((16/(.96*size)+.0049)*100)
  report.append([img.name,srcpath.as_posix()," / ".join(values),im.width,im.height,sha(img),sha(page),"报告版心 160 mm" if suffix else str(share)+"%",round(size*(.45354 if suffix else .0096*share),1)])
write(q/"工程配图核查.csv",report)
inputs+=[q/"probe.py",q/"roundtrip.py",q/"readback.csv",q/"plots.txt",q/"roundtrip.txt",q/"控制台记录.txt",src/"index.csv",b/"renders/manifest.csv"]
write(q/"生成输入摘要.csv",[["输入文件","字节","SHA256"]]+[[p.as_posix(),p.stat().st_size,sha(p)] for p in inputs])
print("七张 A0、七组同号源件、34 个服务舱、66/96 点、28 套 PDF 与 PNG 均已核对。")

