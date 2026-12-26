from 共同 import *
import openpyxl,fitz
from lxml import etree as et
def require(cond,title,actual,desc):
 assert cond,(title,actual)
 checks.append([title,actual,desc,'通过'])
checks=[]
docs=q/'六册';wbq=q/'工作簿'
orig=rd(q/'输入清单.csv')
bad=[r['仓库内路径'] for r in orig if sha(root/r['仓库内路径'])!=r['SHA256']]
require(not bad,'输入保护',len(orig),'成品落盘后重算所有已登记输入件 SHA-256')
require(len(rd(q/'修改前后对照.csv'))==13,'主件',13,'已追溯原输入和同号阅读件')
for r in rd(docs/'母本与同版阅读件核验.csv'):
 require(sha(c/r['定稿'])==r['DOCX SHA256'] and sha(d/r['阅读件'])==r['PDF SHA256'],r['定稿'],r['页']+' 页','导出后摘要与文档核验时一致')
for r in rd(wbq/'工作簿核查汇总.csv'):
 require(sha(k/r['成品'])==r['SHA256'],r['成品'],r['成品表数']+' 页签','正式簿与实机核验版本一致')
for f,n,tag in [('独立复算明细.csv',1489,'判定'),('Excel扰动重开记录.csv',13,'结论'),('原版算法现算445项.csv',445,'status')]:
 r=rd(wbq/f);require(len(r)==n and all(x[tag]=='通过' for x in r),f,len(r),'独立记录原项判定')
for f,n in [('关键数值回查.csv',1218),('逐页回读.csv',68),('图表逐项对照.csv',119)]:
 r=rd(docs/f);require(len(r)==n and all(x.get('结论','通过')=='通过' for x in r),f,len(r),'文档核对')
require(len(rd(q/'图纸/七图核验.csv'))==7 and all(sha(next(c.rglob(r['图号']+'_*.dwg')))==r['原 DWG SHA256'] and sha(next((d/'交换图').glob(r['图号']+'_*')))==r['原 DXF SHA256'] for r in rd(q/'图纸/七图核验.csv')),'原图及交换件',7,'按图号逐对校验')
for f0,dest,key,sha0 in [(q/'图纸/工程配图核查.csv','工程','文件名','PNG SHA256'),(q/'计算图重绘.csv','计算','图号','PNG摘要')]:
 items=rd(f0)
 require(all(sha(g/'公共素材'/dest/(i[key] if key=='文件名' else i[key]+'.png'))==i[sha0] for i in items),dest+'图',len(items),'重新核对纸面、投影两套文件')
indx=rd(g/'05_资产索引.csv')
require(len(indx)==51 and len(set(v['ID'] for v in indx))==51 and len(set(v['SHA256']for v in indx))==51,'投影与沿用图',len(indx),'唯一 ID 和图像摘要，无重复选择')
require(len(rd(g/'公共素材/船模状态.csv'))==12,'船模视图',12,'B01～B10，含 B05、B08 的两组视图')
require(sum(int(x['秒数'])for x in rd(g/'01_逐页定稿.csv'))==540 and len(rd(g/'01_逐页定稿.csv'))==22,'逐页定稿','14 + 8','独立答疑不计时，主讲合计 540 秒')
speech=(g/'02_主讲稿.md').read_text(encoding='utf8')
faq=(g/'03_答辩问答.md').read_text(encoding='utf8')
require(speech.count('## P')==14 and faq.count('**短答**')==13,'话术','14 段，13 问','8 主题及 5 个追问')
hits=[];obsolete=[]
old=re.compile(r'(?<![\d.])(?:9\.700|490\.39|8,?310\.70|41,?810\.70|14\.28|14\.30|0\.992)(?!\d)')
def scan(tag,txt):
 match=re.search('待组员|待交稿|下轮补图|请重新求解|待集体确认|待交付|代签字',txt)
 if match:obsolete.append([tag,match[0]])
 for m0 in old.finditer(txt):
  x=m0[0]
  if x=='0.992' and 'F03_displacement.csv' in tag:kind='cm 列为无量纲中横剖面系数，分别在 4.75、5.00、5.25 m 正浮点出现'
  else:kind={'9.700':'早期回算吃水','490.39':'早期吃水的阻力','8,310.70':'等比缩尺参考空船','41,810.70':'等比缩尺起点排水量','14.30':'早期图谱速度','14.28':'历史比较值'}.get(x,'逐条查上下文')
  hits.append([tag,x,kind,txt[max(0,m0.start()-22):m0.end()+26]])
for doc in c.rglob('*.docx'):
 with zipfile.ZipFile(doc) as z:
  for xml in filter(lambda n:re.search(r'word/(?:document|footnotes|header\d+|footer\d+)\.xml',n),z.namelist()):
   doc0=et.fromstring(z.read(xml))
   for j,p in enumerate(doc0.xpath('//*[local-name()="p"]')):
    scan(doc.name+' '+xml+' p'+str(j+1),''.join(p.xpath('.//*[local-name()="t"]/text()')))
for f in k.glob('*.xlsx'):
 book=openpyxl.load_workbook(f,data_only=True,read_only=True)
 for ws in book:
  for row in ws.iter_rows():
   for cell in row:
    if cell.value is not None:scan(f.name+' '+ws.title+'!'+cell.coordinate,str(cell.value))
 book.close()
for f in [*g.rglob('*.md'),*g.rglob('*.html'),*g.rglob('*.csv'),k/'引用与条件.csv']:
 for j,row in enumerate(f.read_text(encoding='utf-8-sig').splitlines()):scan(rel(f,b)+' 第'+str(j+1)+'行',row)
for row in rd(docs/'图表逐项对照.csv'):
 scan(row['图表代码']+' 成稿题注',row['成稿题注'])
 if '待集体确认' in row['原题注']:
  assert row['图表代码']=='T01_16' and '成员贡献依据与互评记录' in row['成稿题注']
  hits.append(['T01_16 原题注','待集体确认','仅是对照记录中母本的旧标题。成稿标题已修正',row['成稿题注']])
wr(q/'旧值与流程全检.csv',hits,['文件或单元格','命中','保留条件','上下文'])
print('流程文字',obsolete[:5],'历史',collections.Counter(r[1]for r in hits))
require(not obsolete,'流程文字',0,'六册正文、图题、两簿缓存及汇报映射检查')
checkpoints=[]
def test(id,x,ref,tol,source):
 assert abs(float(x)-ref)<=tol,(id,x,ref,tol)
 checkpoints.append([id,x,ref,abs(float(x)-ref),tol,source,'通过'])
figdir=g/'公共素材/计算'
data=lambda v:rd(figdir/(v+'.csv'))
x=data('F07_trim')
for name,end,n in [('loaded',.154108,22),('loaded_no_adjust',-1.023110,21)]:
 vals=[z for z in x if z['case']==name]
 assert len(vals)==n and all(float(u['nm'])<float(v['nm']) for u,v in zip(vals,vals[1:]))
 test('F07_'+name,vals[-1]['trim'],end,5e-7,'08 两组末点 / m')
z=data('F08_liquid')
test('F08_GM最低里程',min(z,key=lambda v:float(v['GM_inertia']))['nominal_nm'],520,0,'08C / 海里')
test('F08_FSM最高里程',max(z,key=lambda v:float(v['FSM_total']))['nominal_nm'],7760,0,'08C / 海里')
test('F10_合计变化',sum(float(t['货重变化 t'])for t in data('F10_delta')),-680,1e-7,'08D / t')
test('F06_净容',sum(float(t['估计使用容积']) for t in data('F06_capacity')),40778.41,.005,'07 / m³')
for v,sid in zip(rd(g/'主讲/P10/F11_服务点小表.csv'),['eq','dep','arr']):
 rawv=next(x for x in rd(raw('09_服务点与空泡初筛')) if x['工况']==sid and x['状态']=='at90')
 test('F11_'+sid,v['服务航速 kn'],float(rawv['speed_kn']),1e-10,'09 at90 / kn')
for i,(v0,goal)in enumerate(zip(data('F12_range'),[16077.85,15540.90,16081.80])):test('F12_'+str(i+1),v0['航程 海里'],goal,.005,'09 表 11～13 / 海里')
for i,(v0,goal)in enumerate(zip(data('F13_eedi'),[6.4726,4.6745,5.6861,4.3851])):test('F13_'+str(i+1),v0['EEDI'],goal,.00005,'01 表 11 / g CO₂/(t·n mile)')
test('F14',sum(float(z['估算金额元']) for z in data('F14_cost')),184150575.96,.005,'01 表 13 / 元')
wr(q/'定稿图值抽核.csv',checkpoints,'图及项目 数据读数 参考 绝对差 允许差 依据及单位 结论'.split())
wr(q/'整体验收.csv',checks,['项目','数量','方法','结果'])
print('整合检查',len(checks),len(checkpoints))
