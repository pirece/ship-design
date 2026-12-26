"""完整读取成品与原件，逐单元格验证静态值、引用、公式、元数据和来源摘要。"""
from pathlib import Path
import openpyxl as ox
import csv,zipfile,hashlib,collections,math
from lxml import etree as ET
QA=Path(__file__).resolve().parent
OUT=QA.parents[1]/'03_总体核算'
ROOT=QA.parents[4]
X=next((ROOT/'outputs/stage3').glob('03_*/outputs/stage3/dong-yutong/11_综合核算*.xlsx'))
Y=ROOT/'outputs/final_design/materials/01_data/design_values.xlsx'
A=OUT/'11_综合核算与四工况逐舱表_V009.xlsx';B=OUT/'design_values.xlsx'
def rows(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def same(v,w):return math.isclose(v,w,abs_tol=1e-7)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
sources=rows(OUT/'来源摘要.csv')
assert all(sha(ROOT/r['仓库内原相对路径'])==r['SHA256'] for r in sources)
def norm(node):
    return (node.tag,dict(node.attrib),node.text,[norm(n) for n in node])
checks=[]
for a,b in [(X,A),(Y,B)]:
    with zipfile.ZipFile(a) as x,zipfile.ZipFile(b) as y:
        assert set(x.namelist())<=set(y.namelist())
        for typ in ['definedName']:
            left=[norm(e) for e in ET.fromstring(x.read('xl/workbook.xml')).findall('.//{*}'+typ)]
            right=[norm(e) for e in ET.fromstring(y.read('xl/workbook.xml')).findall('.//{*}'+typ)]
            assert all(c in right for c in left)
        for i,tab in enumerate(ET.fromstring(x.read('xl/workbook.xml')).findall('.//{*}sheet'),1):
            n=f'xl/worksheets/sheet{i}.xml'
            raw=ET.fromstring(x.read(n));fin=ET.fromstring(y.read(n))
            count=[]
            for typ in ['conditionalFormatting','dataValidation','pane','tablePart']:
                left=[norm(e) for e in raw.findall('.//{*}'+typ)]
                right=[norm(e) for e in fin.findall('.//{*}'+typ)]
                assert left==right,(n,typ)
                count.append(len(left))
            checks.append([b.name,tab.get('name'),*count,'结构相同'])
with (QA/'原表结构回读.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow(['文件','工作表','条件格式组','数据验证','冻结窗格','结构化表','校验结果']);w.writerows(checks)
a=ox.load_workbook(A,data_only=True);b=ox.load_workbook(B,data_only=True)
links=rows(OUT/'引用与条件.csv')
assert len(links)==a['引用与条件'].max_row-4
for i,r in enumerate(links,5):
    assert r['单位'] and r['图表 ID'] and r['输入来源'] and r['原行或表号'],r
    assert list(r.values())==[c.value for c in a['引用与条件'][i]],(i,r)
    t,c=r['11 单元格'].split('!')
    assert t in a.sheetnames
    assert a[t][c.split(':')[0]].value is not None,(i,t,c,r)
assert len(a.sheetnames)==18 and len(b.sheetnames)==44
assert b['航程比较']['I9'].value=='13.492～13.539'
assert [b['增阻航程'][u+'6'].value for u in 'BC']==['时间比例','计划里程 (海里)']
assert [b['航程比较'][u+'6'].value for u in 'EF']==['备料航速 (kn)','预算时长 (d)']
assert [a['配载比选']['G'+str(i)].value for i in range(5,10)]==[-310,-470,-310,-35,445]
assert [a['配载比选'][u+'57'].value for u in 'DF']==[1530,820]
for i in range(8,12):
    assert a['组员互评'][f'D{i}'].value and all(a['组员互评'][c+str(i)].value is None for c in 'EF')
    assert all(a['组员互评'][c+str(i)].value=='未记录' for c in 'GH')
assert a['组员互评']['C13'].value=='未记录'
for i in range(17,38):
    for source,dest in [('B','A'),('C','B'),('D','C')]:
        assert same(a['续航与净空'][dest+str(i)].value,b['增阻航程'][source+str(i-10)].value)
for j,k in [(7,'HFO'),(8,'MDO')]:
    assert same(a['续航与净空'][f'G{j}'].value,a['工况平衡']['C'+str(j+4)].value)
    assert same(a['续航与净空'][f'H{j}'].value,a['工况平衡']['D'+str(j+4)].value)
for i,v in [('G37',16081.79838191),('C43',1.366),('G51',96),('D51',66),('D12',16077.852306767),('D13',15540.896956708),('B54',.3035533031276032),('F54',18415.057595743)]:
    assert same(a['续航与净空'][i].value,v),(i,v)
for j in range(45,49):assert abs(a['续航与净空']['H'+str(j)].value)<1e-6
cache=rows(QA/'全量缓存回读.csv')
assert len(cache)==2191 and sum(r['核对']=='公式返回空值' for r in cache)==32 and all(r['核对']!='差异' for r in cache)
assert all(r['页名']=='港口吃水' for r in cache if r['核对']=='公式返回空值')
assert all(r['结论']=='通过' for r in rows(QA/'Excel扰动重开记录.csv'))
print('来源',len(sources),'引用',len(links),'原表',len(checks),'缓存',collections.Counter(r['核对'] for r in cache))

# 以原始额定功率与 EEDI 两列独立判定，比较过程不用显示位。
criterion=.0763*33500+3374.3
requirement=b['能效计算']['C22'].value
with (QA/'功率与能效分别判定.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['情景','原 CSV 行','功率 kW','最低功率 kW','功率初筛 meets_line','EEDI','比较值','差额','EEDI 关系'])
    for i,label in enumerate(['原案','只降功率','减阻后降功率','联合减排'],7):
        v=lambda c:b['能效方案'][c+str(i)].value
        power=v('B');idx=v('G')
        assert (power>=criterion)==(v('H')=='是')
        w.writerow([label,v('I'),power,criterion,v('H'),idx,requirement,idx-requirement,'高于' if idx>requirement else ('临界' if abs(idx-requirement)<1e-10 else '低于')])
# 汇总两本成品及过程记录。地址与原始表摘要文件共同支持离线核对。
with (QA/'工作簿核查汇总.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['成品','SHA256','原表数','成品表数','修订前公式','修订后公式','修改','新增','删除','返回空白','数值或文本一致','重开环境'])
    for path,oldn,oldf in [(A,15,1770),(B,44,102)]:
        formulas=[r for r in cache if r['工作簿']==path.name]
        change=[r for r in rows(QA/'公式地址及差异.csv') if r['工作簿']==path.name]
        blank=sum(r['核对']=='公式返回空值' for r in formulas)
        w.writerow([path.name,sha(path),oldn,len((a if path==A else b).sheetnames),oldf,len(formulas),sum(r['类型']=='修改' for r in change),sum(r['类型']=='新增' for r in change),0,blank,len(formulas)-blank,'Excel 16.0 Build 20625'])
print('低功率边界',criterion,'EEDI 比较值',requirement)
