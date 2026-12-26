from 共同 import *
import fitz
from lxml import etree as et
purpose={
'01B':'动力和能效方案、燃料舱空间。双燃料为布置边界试算。',
'02B':'锚泊与艏部。锚链舱 B 与原配货分列。',
'02C':'折叠舱盖和吊臂相对位置。尺寸同时参照 02 表 3、4 及附表 A1。',
'08B':'装卸和起重过程，港内作业点与航行端点分开。',
'08C':'逐舱移液。满载加密 270 点，独立于 08 四况和调水网格。',
'08D':'装载限高与 FR220 剪力。220、680 t 均为固定艏水备选。',
'08E':'两港配水与装卸顺序，保留分批假定。',
'08F':'压载横摇与开口。实测栏无记录，按试验计划和参数敏感性理解。',
'08G':'空船重量、重心及艉倾变化。采用统计估值。',
'09B':'5.34 m 新桨备选，常规装货与原桨另列。',
'09C':'新桨、重配货与增供联合比较。联合 B 在 CH5 减货。',
'09D':'两港补给与往返，油品分配按本册。',
'09E':'阻力与自航试验准备。模型尺度和空表为试验设计。',
'11B':'配载与艏部比选，联系 08D。',
'11C':'综合备选与港内工时，联系 08B、08E 和 09C。',
'11D':'横摇与气象，联系 08F。无实测周期。',
'11E':'阻力、自航和敞水试验记录表。空白为无实测记录。',
'11F':'空船重量、重心和艉倾，联系 08G。'}
items=[];overview=[];allrefs=[]
for code,why in purpose.items():
 fs=sorted([i for i in arc.glob('*/'+code+'_*.???*') if i.suffix in ['.xlsx','.docx','.pdf']])
 page=[]
 for name in sorted(set(f.name for f in fs)):
  entries=[f for f in fs if f.name==name];src=entries[-1]
  assert len(set(map(sha,entries)))==1
  dst=a/code/name;cp(src,dst)
  if dst.suffix=='.pdf':
   with fitz.open(dst) as pf:status=f'{len(pf)} 页'
  else:
   with zipfile.ZipFile(dst) as pack:
    assert not pack.testzip()
    assert not any('externalLinks' in fn for fn in pack.namelist())
    if dst.suffix=='.xlsx':
     sheets=[i for i in pack.namelist() if re.fullmatch(r'xl/worksheets/sheet\d+.xml',i)]
     status=f'{len(sheets)} 表，'+str(sum(len(et.fromstring(pack.read(i)).xpath('//*[local-name()="f"]')) for i in sheets))+' 个公式'
    else:status='原生文档，'+str(len(et.fromstring(pack.read('word/document.xml')).xpath('//*[local-name()="tbl"]')))+' 张表'
  items.append([code,rel(dst,a),'V007 原件',why,' | '.join(rel(p) for p in entries),sha(dst),status]);page.append('['+dst.suffix[1:].upper()+']('+rel(dst,a)+')')
 assert len(page)==(1 if code.startswith('11') else 2)
 overview.append('| '+code+' | '+src.stem[4:-5]+' | '+' · '.join(page)+' | '+why+' |')
wr(a/'专项来源.csv',items,['编号','相对路径','版本','用途与使用条件','仓库来源标识','SHA256','结构'])
put(a/'专项索引.md',"""# 专项依据与使用范围

按原册号引用。设备尺寸取主件 02 V009 表 5 及 03B、03C V008。专项中的早期图示用于相应方案的几何比较。09B 为新桨，09C 为联合 B。11B～F 保留原有公式和录入栏，汇总以 11 V009 为准。

| 编号 | 内容 | 原件 | 适用条件 |
|---|---|---|---|
"""+'\n'.join(overview)+"""

两份 08B 阅读件同摘要，只保留一份。各册中的 11 目录对应核算包的“计算原表”，12 目录中用到的图纸、桨表、试验尺度和装载记录在“计算原表/原生对照”。三维模型留在来源库。旧交互页面和分工说明由本索引替代。来源栏为原始档号。""")
def take(src,to,kind):
 dst=k/'计算原表'/to
 cp(src,dst);h=sha(dst);assert h==sha(src)
 allrefs.append([rel(dst,k),kind,rel(src),dst.stat().st_size,h])
for org,zh in {'dong-yutong':'总体与推进','wang-hongyi':'型线与静水力','meng-yeran':'舱容与稳性','lin-senqi':'布置与设备'}.items():
 for f in sorted((arc/org/'11_数据与核算依据').glob('*.csv')):take(f,P(zh)/f.name,'V007 已提交原表，按册号调用')
for f in (s/'02_林森崎复核资料').glob('*.csv'):take(f,P('V008布置复核')/f.name,'V008 设备、开口和开盖复核优先')
for f in arc.glob('*/12_*/*'):
 for src in files(f):
  if (f.name.startswith('05_DMAU') and src.suffix!='.md') or (f.name.startswith('06_新桨') and src.suffix in ['.pdf','.dxf']) or (src.suffix in ['.csv','.tsv','.json'] and '图纸' not in f.name):
   take(src,P('原生对照')/f.name/src.relative_to(f),'历史导出及输入。新桨图仅属 09B，旧正浮计算只作对照')
for f in [*bl.glob('qa/comparison/*.csv'),*(bl/'qa'/name for name in 'draft_check hull_error hull_outliers hull_seams liquid_levels load_topology opening_check state_check volume_check'.split() for name in [name+'.csv'])]:
 take(f,P('几何既有检查')/f.name,'沿用已有的几何、载况或标注记录，未重新建模或求解')
wr(k/'计算原表索引.csv',allrefs,['包内路径（相对本目录）','来源条件','原档标识','字节','SHA256'])
print(len(items),len(allrefs))
