from 共同 import *
import fitz
from urllib.parse import quote
e=html.escape
def href(f,t):
 return '<a href="'+e(str(f))+'">'+e(t)+'</a>'
def layout(name,sub,top,body,tools=''):
 return '''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>'''+e(name)+'''</title>
<style>
*{box-sizing:border-box}body{font:16px/1.7 "Microsoft YaHei","PingFang SC",sans-serif;margin:0;color:#17344b;background:#f3f6f7}header{background:#10344c;color:white;border-bottom:5px solid #168687}main,.pad{max-width:1300px;padding:26px 4%;margin:auto}h1{margin:.32em 0 .15em;font-size:clamp(23px,3.1vw,41px);line-height:1.32}header p{margin:.4em 0;color:#d8e8ed}small,b{font-weight:700;letter-spacing:.04em}small,header a{color:#8fdbd8}h2{font-size:22px;margin:0 0 .35em}h3{font-size:17px;margin:0}a{text-decoration:none;color:#00696c;font-weight:600;margin-right:.85em}a:hover{text-decoration:underline}section{scroll-margin-top:95px;padding:25px 0;border-bottom:1px solid #cad9df}section p{margin:.45em 0}nav{position:sticky;top:0;background:white;z-index:2;box-shadow:0 1px 6px #1232}nav div.pad{display:flex;align-items:center;gap:13px;padding-top:13px;padding-bottom:13px;flex-wrap:wrap}input,select{font:inherit;padding:6px 10px;min-width:150px;max-width:100%;border:1px solid #a9bcc4;border-radius:5px;background:white;color:#163752}input{flex:1}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,310px),1fr));gap:18px;align-items:stretch;margin-top:18px}.card{background:white;border:1px solid #d5e2e7;border-radius:7px;overflow:hidden;padding:16px;max-width:570px}.card img{display:block;width:100%;height:205px;object-fit:contain;border-bottom:1px solid #e0e9ec;margin-bottom:12px}.card p,.muted{color:#496579;font-size:14px}.card a{font-size:14px}.role{font-size:13px;color:#a34224;font-weight:700}.id{font-weight:800;color:#007577;margin-right:12px}.item{display:grid;grid-template-columns:62px minmax(0,1fr) auto;gap:14px;align-items:center;background:white;margin:10px 0;padding:18px 20px;border-left:4px solid #168687}.item.alt{border-color:#ba5c2c}.item>strong{font-size:22px}.item .muted{margin:3px 0}.pref{font-size:15px;padding:15px 22px;border-left:4px solid #c55c30;background:#fff}.stamp{font:700 15px/1.6 Consolas,monospace;letter-spacing:.08em}details{margin:12px 0 0}summary{color:#00696c;cursor:pointer;font-weight:600}footer{margin:34px auto;color:#546e7d;font-size:14px}.note{font-size:15px;color:#456173}#count{font-size:14px}@media(max-width:770px){.item{grid-template-columns:54px 1fr}.item div:last-child{grid-column:2}nav{position:static}.card img{height:auto}}
</style><header><div class="pad"><small>船舶设计Ⅱ　 /　 B 组　 /　 V009</small><h1>'''+e(name)+'</h1><p>'+e(sub)+'</p>'+top+'</div></header>'+tools+'<main>'+body+'<footer>董昱彤　林森崎　王弘毅　孟也然　 ·　 船舶设计Ⅱ　 ·　 33,500 DWT 双舷侧散货船</footer></main></html>'
def preview():
 rows=rd(g/'01_逐页定稿.csv');idx={r['ID']:r for r in rd(g/'05_资产索引.csv')}
 top=''.join(href(i,t)for i,t in [('00_先读我.md','使用说明'),('01_逐页定稿.csv','逐页表'),('02_主讲稿.md','主讲稿'),('03_答辩问答.md','答辩问答'),('候场/绕视_9秒.mp4','候场视频'),('候场/静帧备份.png','静帧备份'),('05_资产索引.csv','资产索引'),('06_原ID与定稿对应.csv','新旧编号')])
 tools='<nav><div class="pad"><input id="txt" type="search" placeholder="搜索页码、图号、工况或关键词" aria-label="搜索"><select id="sel" aria-label="分类"><option value="">全部资料</option><option value="P">14 页主讲</option><option value="A">8 组答疑</option></select><span id="count">22 个主题</span></div></nav>'
 body='<p class="note">点缩略图查看原尺寸。默认组合按主图、辅图排列。备查图单独列出，数表可直接编辑。P07 与 P08 共用同一张逐舱移液图。</p>'
 for r in rows:
  pg=r['页码'];s0=r['秒数']+' 秒' if r['秒数']!='0' else '答疑'
  body+=f'<section id="{pg}"><h2><span class="id">{pg}</span>{e(r["标题"])}　<span class="muted">{s0}</span></h2><p>{e(r["唯一核心结论"])}</p><p class="muted">{e(r["适用条件"])}</p>'
  body+=href(r['本页索引'],'本页图题与出处')+href(r['可编辑数表'].split('|')[0],'屏显数表')
  if pg=='P10':body+=href('主讲/P10/F11_服务点小表.csv','服务点小表')
  if pg=='P11':body+=href('公共素材/计算/F12_integration.csv','21 点积分表')+href('主讲/P11/F12_budget.csv','备料表')
  body+='<div class="grid">'
  for role,col in [('主图','主图ID'),('辅图','辅图ID'),('备查','备用ID')]:
   for ii in r[col].split():
    z=idx[ii];links=''.join(href(z[key],tx) for key,tx in [('首选图','插图'),('无标注原图','净图'),('数据','数据'),('矢量','矢量件')] if z[key])
    body+=f'''<article class="card"><a href="{z['首选图']}"><img src="{z['缩略图']}" alt="{e(z['题名'])}"></a>
<span class="role">{role}　</span><b class="stamp">{ii}</b><h3>{e(z["题名"])}</h3><p>{e(z["状态"])}</p><p>{z["像素"]}　·　{z["建议占宽"]}</p>{links}</article>'''
  body+='</div><p class="muted">'+e(r['定版PDF定位'])+'</p></section>'
 body+='''<script>
const field=document.getElementById('txt'),kind=document.getElementById('sel'),num=document.getElementById('count');
function filterCards(){let n=0;for(let s of document.querySelectorAll('section')){s.hidden=!(s.id.startsWith(kind.value)&&s.textContent.toLowerCase().includes(field.value.trim().toLowerCase()));if(!s.hidden)n++}num.textContent=n+' 个主题'}
field.addEventListener('input',filterCards);kind.addEventListener('change',filterCards)
</script>'''
 put(g/'04_取材预览.html',layout('汇报取材目录','14 页主讲　 /　 9 分钟　 /　 8 组答疑　 /　 '+str(len(idx))+' 项图像素材',top,body,tools))
def reader():
 for f in files(q/'图纸/同版DXF'):cp(f,d/'交换图'/f.name)
 changes={'01':'由 V007 修订。明确重量闭合、围板有效空间、调水、能效和成本，保留成员贡献与互评记录。','02':'由 V008 修订。分列设备外包络、静态负荷、起重覆盖及机舱说明。','03A':'原图保留。机舱侧视为位置示意，尺寸请读同号说明、03B、03C 和 02 表 5。','03B':'主机及辅机按外包络读图。图上相对间隙不代表检修空间。','03C':'原桨与舵的投影间距、转动包络、静态浸深分别查 09 表 7。','03D':'备选。主舱盖关闭，常开风筒按 96 点检查。主案仍取 66 点。','04':'原三向型线。艏部接缝法向角与艉部水线点距为两种检查。','05A':'原图。CH1 横剖在 AP 前 149 m，五舱配货见 07 表 3。','05B':'原图。服务舱编号与 07 对应，轴系投影圆仅示同轴。','06':'由 V007 修订。列明正浮插值、三角面解及艉部水线偏差。','07':'由 V007 修订。列明五舱货面、舱容限制、46 液舱及调水条件。','08':'由 V007 修订。区分端点、航程网格、逐舱移液、开口和谷物情景。','09':'由 V007 修订。分列指定航速与指定功率、桨舵净空及两类航程算法。'}
 body='<div class="pref"><strong>图纸读法</strong>　七张 DWG 原样保留。本机 AutoCAD 2026 未能回读这些原件，七份同版 DXF 均已打开核对。阅读采用 A0 PDF。'+href('03A_机舱设备布置说明_V009.pdf','03A 机舱设备布置说明')+'</div>'
 refs=[];guide=[];nm='';orig=s/'01_十项课程主件'
 for code,why in changes.items():
  src=next(orig.glob(code+'_*'));f=next(c.rglob(code+'_*'+src.suffix));pdf=d/(f.stem+'.pdf');isbook=f.suffix=='.docx';label=f.stem.split('_')[1]
  group='报告与规格' if code in ('01','02') else '计算书' if isbook else '图纸与说明'
  if group!=nm:body+='<h2 style="margin-top:28px">'+group+'</h2>';nm=group
  with fitz.open(pdf) as doc:n=len(doc)
  links=href(pdf.name,'阅读 PDF')+href('../'+rel(f,b),f.suffix[1:].upper())
  if not isbook:
   x=next((d/'交换图').glob(code+'_*'));links+=href(rel(x,d),'交换 DXF')
  if code=='03A':links+=href('03A_机舱设备布置说明_V009.pdf','配套说明')
  body+='<div class="item'+(' alt' if code=='03D' else '')+'"><strong>'+code+'</strong><div><b>'+label+'</b>　<span class="muted">'+f.stem[-4:]+'　·　'+str(n)+' 页</span><p class="muted">'+why+'</p></div><div>'+links+'</div></div>'
  refs.append([code,rel(src),sha(src),rel(f,b),sha(f),rel(pdf,b),sha(pdf),why])
  guide.append('| '+code+' | ['+f.stem+']('+rel(f,b)+') | [阅读件]('+rel(pdf,b)+') | '+why+' |')
 body+='<p>01B、02B/C、08B～G、09B～E、11 与 11B～F 见《B组_总体核算与专项依据.zip》。组员互评无原始排名，表内仅列有材料支持的贡献。</p>'
 put(d/'index.html',layout('33,500 DWT 双舷侧散货船','课程成果阅读入口　 /　 六册 68 页　 /　 七张 A0 图纸　 /　 一份机舱说明',href('01_设计报告_V009.pdf','打开设计报告')+href('09_快速性计算书_V009.pdf','打开快速性计算书')+href('03A_机舱设备布置说明_V009.pdf','打开机舱说明'),body))
 wr(q/'修改前后对照.csv',refs,'编号 原件标识 原SHA256 唯一主件 主件SHA256 阅读件 阅读件SHA256 处理说明'.split())
 put(d/'阅读说明.md',"""# 船舶设计Ⅱ B 组课程主件

[打开六册及图纸目录](index.html)

01、02、06～09 为 V009 可编辑正文与同名 PDF。03 系列为 V008，04 和 05 系列为 V007。03D 仅为备选。七份原始 DWG 按原图签保留，在本机 AutoCAD 内打开时报错。同版 DXF 已逐张验证，目录同时列出原 DWG、交换图和阅读件。

03A 侧视只示意设备位置。请结合[同号说明](03A_机舱设备布置说明_V009.pdf)及 03B、03C、02 表 5 阅读。两册核算簿和各编号专项见《B组_总体核算与专项依据.zip》。""")
 put(b/'定版清单.md',"""# 船舶设计Ⅱ B 组　｜　第二阶段 V009

**适用主案**　B3 v002、原配货、原桨、左右对称补水。主案 66 个开口，03D 为 96 点备选。材料以 fdcaa2f 为输入。

[课程阅读首页](02_阅读版/index.html)　·　[03A 机舱说明](02_阅读版/03A_机舱设备布置说明_V009.pdf)　·　[离线取材目录](05_汇报取材/04_取材预览.html)　·　[核查摘要](06_核查记录/核查摘要.md)

## 三个独立压缩包

1. [课程主件和阅读件](07_独立发布/B组_01-09_课程主件.zip)　解压后打开 02_阅读版/index.html。
2. [总体核算与专项依据](07_独立发布/B组_总体核算与专项依据.zip)　解压后先读核算包首页。
3. [最终 PPT 取材](07_独立发布/B组_最终PPT取材.zip)　解压后打开 04_取材预览.html。第 10 项演示文稿不在本轮范围内。

## 课程主件与阅读件

| 编号 | 唯一主件 | 对应版本 | 适用说明 |
|---|---|---|---|
"""+'\n'.join(guide)+"""

原件的 7 张 DWG 未通过本机 AutoCAD 回读。各图同时提供打开核对过的[交换图](02_阅读版/交换图/)和原版 PDF。03A 与同号说明合读。全部图签沿用原样。六册共 68 页，01、09 分别为 13 页和 10 页。

## 核算与取材

- [11 综合核算簿](03_总体核算/11_综合核算与四工况逐舱表_V009.xlsx)内含引用与条件、配载比选、续航与净空三张附表。[设计数据簿](03_总体核算/design_values.xlsx)用于查数。[原表索引](03_总体核算/计算原表索引.csv)列原始位置与摘要。
- [专项附件](04_专项附件/专项索引.md)按 01B、02B/C、08B～G、09B～E、11B～F 排列。主件和备选分别按册号查阅。
- [逐页定稿](05_汇报取材/01_逐页定稿.csv)　·　[主讲稿](05_汇报取材/02_主讲稿.md)　·　[答辩问答](05_汇报取材/03_答辩问答.md)　·　[12 张船模图](05_汇报取材/公共素材/船模状态.csv)
- [主件改动与摘要](06_核查记录/修改前后对照.csv)　·　[原模型存档](06_核查记录/模型存档索引.csv)　·　[压缩包校验](06_核查记录/发布验收.csv)
""")
preview();reader()
