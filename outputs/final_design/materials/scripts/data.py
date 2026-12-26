"""从整合目录抽取设计读数，按原始精度交叉复算，输出机器表和工作簿。"""
import csv, hashlib, io, math, os, sys, zipfile, json, subprocess, shutil, re
from pathlib import Path
from xml.etree import ElementTree as ET
from collections import defaultdict
from functools import lru_cache

M=Path(__file__).resolve().parents[1]
ROOT=M.parents[2]
R=ROOT/'outputs/stage3'
OUT=M/'01_data'
QA=M/'06_qa'
TMP=ROOT/'tmp/final_data'
for sub in [OUT/'machine',TMP,QA]: sub.mkdir(parents=True,exist_ok=True)
CAT={i["包内路径"]:i["SHA256"] for i in csv.DictReader((R/'文件清单_SHA256.csv').open(encoding='utf-8-sig'))}
used=set()
def one(seq):
    vals=list(seq)
    if len(vals)!=1: raise ValueError(f'找到 {len(vals)} 项，应当唯一。{vals[:2]}')
    return vals[0]

def raw(path):
    b=path.read_bytes()
    if hashlib.sha256(b).hexdigest()!=CAT[path.relative_to(R).as_posix()]:
        raise ValueError(f'清单与输入不符，请先检查版本。{path.name}')
    used.add(path)
    return b

def src(*paths):
    return '|'.join(dict.fromkeys(p.relative_to(ROOT).as_posix() for p in paths))

def save(path,headers,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(headers)
        w.writerows(rows)

def typed(x):
    if x is None or x=='':return None
    if isinstance(x,str) and re.fullmatch(r'[+-]?(?:\d+\.?\d*|\.\d+)(?:[Ee][+-]?\d+)?',x):
        return float(x)
    return x

class Record(dict):
    def __init__(self,d,p,line):
        self.p,self.line,self.d=p,line,d
        super().__init__((k,typed(v)) for k,v in d.items())

allfiles=[*R.glob('02_*/*.csv'),*R.glob('03_*/outputs/stage3/*/11_*/*.csv')]
@lru_cache(None)
def read(stem):
    p=one(f for f in allfiles if f.stem==stem)
    reader=csv.DictReader(io.StringIO(raw(p).decode('utf-8-sig')))
    data=[Record({k.strip():v.strip() for k,v in row.items()},p,reader.line_num) for row in reader]
    return data

def pick(rows,**keys):
    return [r for r in rows if all(r[k]==v for k,v in keys.items())]
def row(rows,**keys):return one(pick(rows,**keys))
def tbl(doc,num):
    with zipfile.ZipFile(io.BytesIO(raw(doc))) as z:
        t=ET.fromstring(z.read('word/document.xml')).findall('./{*}body/{*}tbl')[num-1]
        return [[''.join(a.text or '' for a in c.iterfind('.//{*}t')) for c in line.findall('{*}tc')] for line in t.findall('{*}tr')]

# 只读综合工作簿的原有缓存，不触发任何源件重算或保存。
book=one(R.glob('03_*/outputs/stage3/dong-yutong/11_*.xlsx'))
def readbook(file):
    with zipfile.ZipFile(io.BytesIO(raw(file))) as z:
        ws=ET.fromstring(z.read('xl/workbook.xml')).findall('.//{*}sheet')
        rel={e.get('Id'):e.get('Target') for e in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
        ss=[''.join(s.itertext()) for s in ET.fromstring(z.read('xl/sharedStrings.xml'))] if 'xl/sharedStrings.xml' in z.namelist() else []
        ret={}
        for sh in ws:
            name=sh.get('name')
            if name not in ['总览','工况平衡','核对','逐项载荷','造价估算','推进能效','五舱配货']:continue
            ref=rel[sh.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')]
            page=ET.fromstring(z.read(ref[1:] if ref.startswith('/') else 'xl/'+ref))
            ret[name]={c.get('r'):ss[int(c.findtext('{*}v'))] if c.get('t')=='s' else typed(c.findtext('{*}v') or c.findtext('{*}is/{*}t')) for c in page.findall('.//{*}c')}
        return ret

bx=readbook(book)
doc={k:one(R.glob(f'01_*/{k}_*.docx')) for k in ('01','02','06','07','08','09')}
scenarios=['满载出港','满载抵港','压载出港','压载抵港']
tabs={}
records=defaultdict(list)
checks=[]
def tab(name,title,note,header,formats='',widths=None):
    h=header.split('|')
    fs=formats.split() if formats else ['-']*len(h)
    assert len(h)==len(fs),(name,h,fs)
    t=dict(name=name,title=title,note=note,headers=h,formats=fs,rows=[],widths=widths,formulas={})
    tabs[name]=t
    return t['rows']

def log(tabname,key,case,method,val,unit,path,loc,where,formula='原值',digits=3,kind='主案',field=''):
    paths=path if isinstance(path,list) else [path]
    ver='/'.join(dict.fromkeys('V008' if 'V008' in p.name else 'V007' for p in paths))
    display=(f'{float(val):,.{digits}f}' if isinstance(typed(val),(float,int)) else val) if val is not None else '无有效区间'
    records[tabname].append([key,case,method,val,display,unit,src(*paths),loc,where,formula,ver,kind,field,tabname])

def trace(t,r,case,spec,kind='主案',how='原表',where=None):
    for part in spec.split('|'):
        k,u,n=part.split(':')
        log(t,k,case,how,r.d[k],u,r.p,'CSV 第%d行'%r.line,where or case,'原值',int(n),kind,k)

def check(name,case,x,y,tol,path,note=''):
    diff=x-y
    checks.append([name,case,x,y,diff,tol,'通过' if abs(diff)<=tol else '差异',src(*(path if isinstance(path,list) else [path])),note])

def table(t,title,note,rows,scenario,cols,kind='主案',how='原表',where=None):
    col=[c.split(':') for c in cols.split('|')]
    head='|'.join(f'{a} ({u})' if u!='—' else a for k,a,u,n in col)+'|源行'
    data=tab(t,title,note,head,' '.join([n for k,a,u,n in col]+['0']))
    for r in rows:
        case=scenario(r)
        data.append([r[k] for k,a,u,n in col]+[r.line])
        for k,a,u,n in col:
            log(t,a,case,how,r.d[k],u,r.p,'CSV 第%d行'%r.line,where(r) if where else case,'原值',int(n) if n.isdigit() else 0,kind(r) if callable(kind) else kind,k)
    return data

# 四况，按工况和项目编号交叉检查，避免按行号配对。
loads=read('08_四工况重量矩与自由液面')
light=read('01_空船分组与重量矩')
floats=pick(read('08_四况浮态及网格收敛'),分段参数=128)
holds=read('07_五舱与结构余量')
tanks=read('07_46个液舱汇总与四况重量')
st=read('08_一般衡准与开口情景')
gz=read('08_两舷逐角复原力臂')
co=read('01_成本分项估算')
pwr=read('09_服务点与空泡初筛')
aft=read('02B_三种配载六个端点')
eedi=read('01_能效计算')
e={r['输入输出']:r['数值'] for r in eedi}
dwt=e['cap']
eps=bx['核对']['C19']
def total(records,k):return math.fsum(r[k] for r in records)
def interp(x,a,b,c,d):return c+(x-a)*(d-c)/(b-a)
def val(points,x):
    a,b=next((a,b) for a,b in zip(points,points[1:]) if a[0]<=x<=b[0])
    return interp(x,a[0],b[0],a[1],b[1])
def integral(points,l,h):
    pairs=[(l,val(points,l)),*[(x,y) for x,y in points if l<x<h],(h,val(points,h))]
    return math.fsum((x2-x1)*(y1+y2)/2 for (x1,y1),(x2,y2) in zip(pairs,pairs[1:]))

overview=tab('主案总览','33,500 DWT 双舷侧散货船设计数据','船壳 B3 v002，原桨、原配货。主案按指定开口可靠关闭计算。','项目|读数|单位|适用工况或计算条件|数据表','- 3 - - -',[27,21,25,52,20])
def summary(label,v,u,case,tabname,cell,n=3):
    overview.append([label,v,u,case,tabname])
    tabs['主案总览']['formulas'][f'C{6+len(overview)}']=[f"='{tabname}'!{cell}",n]
    matches=[r for r in records[tabname] if isinstance(typed(r[3]),(int,float)) and abs(typed(r[3])-v)<1e-8]
    assert matches,(label,v)
    rec=matches[0].copy()
    rec[0:5]=[label,case,'引用原值或复算结果',v,f'{v:,.{n}f}']
    rec[5],rec[9],rec[-1]=u,tabname+'!'+cell,'主案总览'
    records['主案总览'].append(rec)

cases=tab('四况主表','四个端点的浮态和完整稳性','08 主册采用 128 分段。艉倾为艉减艏，GM 已修正自由液面。下浸角和面积分别取两舷较小值。','工况|排水量 (t)|艏吃水 (m)|艉吃水 (m)|艉倾 (m)|GM (m)|下浸角 (°)|30° 后面积 (m·rad)|浮态源行|稳性源行','- 2 3 3 3 3 2 4 0 -')
weights=tab('重量矩','四况逐项载荷的合计与重心','08 逐项重量乘各自坐标，纵向以 AP 为原点、横向左正、竖向以 BL 为原点。','工况|重量 (t)|纵矩 (t·m)|横矩 (t·m)|垂矩 (t·m)|液面矩 (t·m)|LCG (m)|TCG (m)|KG (m)|货物 (t)|其他载荷 (t)|压载 (t)|在船 DWT (t)|源行','- 2 3 3 3 3 5 6 5 2 2 2 2 -')
areas=tab('两舷积分','逐舷积分和条件开口','角度取绝对值后排序。面积按弧度积分至 40° 和该舷下浸角中较小者。','工况|舷别|情景|下浸角 (°)|上限 (°)|0 至 30° (m·rad)|0 至上限 (m·rad)|30° 后 (m·rad)|原表 30° 后 (m·rad)|源行','- - - 4 4 6 6 6 6 0')
lx=bx['逐项载荷']
idx={(lx[f'B{i}'],lx[f'D{i}']):i for i in range(7,193)}
check('F02 载荷条数','四况',len(loads),186,0,loads[0].p)
check('F02 逐项载荷唯一键数','11 工作簿',len(idx),186,0,book)
check('F02 逐项载荷键差异','CSV 与 11 工作簿',len(set(idx)^{(r['工况'],r['舱或项目']) for r in loads}),0,0,[loads[0].p,book])
check('F06 液舱编号数','含空舱',len(set(r['name'] for r in tanks)),46,0,tanks[0].p)
check('F09 主况 GZ 点数','排除过渡',sum(r['工况'] in scenarios for r in gz),600,0,gz[0].p)
for case,col in zip(scenarios,'CDEF'):
    group=pick(loads,工况=case)
    fp=row(floats,工况=case)
    ss=pick(st,工况=case,设置='normal')
    path=[group[0].p,book]
    source=f'CSV 第{group[0].line}至{group[-1].line}行'
    m=total(group,'重量t')
    moments=[math.fsum(r['重量t']*r[k] for r in group) for k in ['x AP m','y 左正m','z BL m']]
    fsm=total(group,'自由液面矩tm')
    sums=[m,*moments,fsm,*[v/m for v in moments]]
    for r in group:r['11行']=idx[(case,r['舱或项目'])]
    for k,c in zip(['重量t','x AP m','y 左正m','z BL m','自由液面矩tm','x矩tm','y矩tm','z矩tm'],'FGHIJMNO'):
        err=max(abs(r[k]-lx[c+str(r['11行'])]) for r in group)
        check('F02 逐行最大绝对差 '+k,case,err,0,eps,path,f'11 逐项载荷 {c} 列。按工况和舱号联结')
    byid={r['舱或项目']:r['重量t'] for r in group}
    check('F06 46 舱逐项质量最大绝对差 t',case,max(abs(byid.get(r['name'],0)-r[case]) for r in tanks),0,eps,[group[0].p,tanks[0].p])
    bycat=[total(pick(group,组别=k),'重量t') for k in ['空船','散货','压载水','重油','柴油','淡水','滑油','残液','人员物料']]
    for i,x in enumerate(bycat,8):
        check('F02 '+bx['工况平衡'][f'B{i}']+' t',case,x,bx['工况平衡'][col+str(i)],eps,path,'11 工况平衡 '+col+str(i))
    other=math.fsum(bycat[3:])
    vals=sums+[bycat[1],other,bycat[2],m-bycat[0]]
    weights.append([case,*vals,source[4:]])
    for n,x,u,ref,rule in zip('排水量 纵矩 横矩 垂矩 液面矩 LCG TCG KG 货物 其他载荷 压载水 DWT'.split(),vals,['t']+['t·m']*4+['m']*3+['t']*4,[18,23,24,25,26,27,28,29,9,None,10,17],['Σw','Σwx','Σwy','Σwz','ΣFSM','Σwx/Σw','Σwy/Σw','Σwz/Σw','Σ散货','除空船、货物及压载外各项之和','Σ压载水','Σw−空船']):
        log('重量矩',n,case,'逐项复算',x,u,group[0].p,source,case,rule,6 if u=='m' else 3)
        if ref:check('F02 '+n+' '+u,case,x,bx['工况平衡'][col+str(ref)],eps,path,'11 工况平衡 '+col+str(ref))
    check('F08 源工作簿核对页八项最大差',case,max(abs(bx['核对'][col+str(i)]) for i in range(8,16)),0,eps,book,'核对 '+col+'8 至 '+col+'15')
    for k,x in zip(['排水量 t','LCG m','TCG左正 m','KG m','FSM tm'],[m,*sums[5:8],fsm]):
        check('F08 浮态输入 '+k,case,x,fp[k],eps,[fp.p,group[0].p])
    vals=[fp[k] for k in ['排水量 t','艏吃水 m','艉吃水 m','纵倾 m']]+[min(r[k] for r in ss) for k in ['GM0','下进水角 deg','area_30_limit']]
    cases.append([case,*vals,fp.line,'、'.join(str(r.line) for r in ss)])
    trace('四况主表',fp,case,'排水量 t:t:2|艏吃水 m:m:3|艉吃水 m:m:3|纵倾 m:m:3',how='独立自由纵倾',where=case+'，分段参数=128')
    for k,u,n in [('GM0','m',3),('下进水角 deg','°',2),('area_30_limit','m·rad',4)]:
        r=min(ss,key=lambda x:x[k])
        log('四况主表',k,case,'两舷较小值',r.d[k],u,r.p,'CSV 第%d行'%r.line,case+'，normal，'+r['倾向'],'min(左,右)',n,field=k)
    for i,(k,v) in enumerate(zip(['排水量','艏吃水','艉吃水','艉倾','修正 GM','条件下浸角'],vals),11):
        check('F08 '+k,case,v,bx['总览'][col+str(i)],eps,[fp.p,ss[0].p,book],'11 总览 '+col+str(i))
    check('F08 纵倾 m',case,vals[2]-vals[1],vals[3],1e-10,fp.p,'AP−FP，各列分别舍入')
    check('F08 两舷六项达到比较值',case,sum(r['六项明确达到']=='True' for r in ss),2,0,ss[0].p,'normal，指定开口关闭')
    for side in ['右','左']:
        seq=pick(gz,工况=case,倾向=side)
        pts=sorted((abs(r['右倾正 deg']),r['朝该舷的复原臂 m']) for r in seq)
        check('F09 单舷角度点数',case+side,len(set(p[0] for p in pts)),75,0,seq[0].p)
        for mode in ['normal','CH2']:
            s=row(st,工况=case,倾向=side,设置=mode)
            h=min(40,s['下进水角 deg'])
            sub=case+side+' '+mode
            aa=[math.radians(integral(pts,a,b)) for a,b in [(0,30),(0,h),(30,h)]]
            pp=[s.p,seq[0].p]
            lo=f'开口 CSV 第{s.line}行，GZ 第{seq[0].line}至{seq[-1].line}行'
            areas.append([case,side,mode,s['下进水角 deg'],h,*aa,s['area_30_limit'],s.line])
            for k,x in zip(['area_0_30','area_0_limit','area_30_limit'],aa):
                check('F09 '+k+' m·rad',sub,x,s[k],1e-8,pp,lo)
                log('两舷积分',k,sub,'线性插值和弧度梯形积分',x,'m·rad',pp,lo,sub,'α=min(40°,该舷下浸角)，按字段规定积分区间',6,'主案' if mode=='normal' else '同船对照',k)


cargo=tab('五舱配货','五舱货量、可用容积及货面','07 控制面毛容积已预留围板顶下净空。计算用扣除率和积载因数取自 11 五舱配货。','舱号|货物 (t)|需求 (m³)|预算净容 (m³)|余量 (m³)|货面 BL (m)|控制面毛容 (m³)|结构扣除率|积载因数 (m³/t)|源行','- 2 2 2 2 4 2 % 2 0')
sf=bx['五舱配货']['C17']
for i,r in enumerate(holds,7):
    k=r['舱名']
    rate=bx['五舱配货'][f'D{i+1}']
    cap=r['控制面毛容']*(1-rate)
    need=r['货量']*sf
    cargo.append([k,r['货量'],need,cap,cap-need,r['装满高度'],r['控制面毛容'],rate,sf,r.line])
    for c,f in zip('DEF',[f'=C{i}*J{i}',f'=H{i}*(1-I{i})',f'=E{i}-D{i}']):tabs['五舱配货']['formulas'][c+str(i)]=[f,2]
    trace('五舱配货',r,k,'货量:t:2|需求:m³:2|估计使用容积:m³:2|余量:m³:2|装满高度:m:4|控制面毛容:m³:2|顶距:m:3')
    for name,c,x in [('需求','G',need),('估计使用容积','E',cap),('余量','H',cap-need)]:
        check('F06 '+name+' m³',k,x,r[name],1e-8,r.p)
        check('F06 对照 11 '+name+' m³',k,x,bx['五舱配货'][c+str(i+1)],1e-8,[r.p,book],'五舱配货 '+c+str(i+1))
    for n,a,x,u in [('扣除率',f'D{i+1}',rate,'比例'),('积载因数','C17',sf,'m³/t')]:
        log('五舱配货',n,k,'预算条件',x,u,book,'五舱配货 '+a,k,digits=2)
    check('F06 围板顶下预留 m',k,r['围板顶']-r['控制面'],0.5,1e-8,r.p)
    for case in scenarios[:2]:
        check('F06 货物 t',case+k,r['货量'],row(loads,工况=case,舱或项目=k)['重量t'],1e-8,[r.p,loads[0].p])
cg=[math.fsum(r[j] for r in cargo) for j in range(1,5)]
cargo.append(['合计',*cg,None,total(holds,'控制面毛容'),None,None,None])
for c,k,x,u in zip('CDEFH',['货量','需求','预算净容','余量','控制面毛容'],[*cg,cargo[-1][6]],['t']+['m³']*4):
    tabs['五舱配货']['formulas'][c+'12']=[f'=SUM({c}7:{c}11)',2]
    log('五舱配货',k,'五舱合计','逐舱复算',x,u,[holds[0].p,book],'CSV 第2至6行，五舱配货 C16:C17','CH1～CH5','净容=毛容×(1−扣除率)，需求=货量×积载因数，余量=净容−需求',2)

base=tab('船型参数','从母型参考载重吨到正浮设计点','主尺度取 06 表 1。正浮采用历史静水力表，独立三角面积分沿用原册结果。','参数|读数|单位|原件|位置|取值依据','- 5 - - - -',[24,22,16,34,24,47])
def scalar(t,k,x,u,p,loc,expr,n=3,case='原配货',kind='主案'):
    tabs[t]['rows'].append([k,x,u,p.name,loc,expr])
    log(t,k,case,'原件或复算',x,u,p,loc,case,expr,n,kind)
params=tbl(doc['06'],1)
target=float(params[5][2].split()[0].replace(',',''))
ref=tbl(doc['01'],2)
parent_dwt=float(ref[6][1].replace(',',''))-float(ref[5][1].replace(',',''))
scale=(target/parent_dwt)**(1/3)
scalar('船型参数','母型参考载重量',parent_dwt,'t',doc['01'],'表 2','参考排水量减母型空船重量',1,'母型参考','历史参考')
scalar('船型参数','任务载重量',target,'t',doc['06'],'表 1','包括油水物料与货物',0)
scalar('船型参数','缩尺比',scale,'比例',doc['01'],'第 2 节','目标与参考载重量之比的立方根',8)
for i in range(1,4):
    n,s,x,desc=params[i]
    v=float(x.split()[0])
    scalar('船型参数',n,v,'m',doc['06'],'表 1',desc,4)
    check('F01 缩尺 '+s+' m','B3 v002',float(ref[i][1])*scale,v,0.00005,[doc['01'],doc['06']],'01 表 2 母型乘缩尺比，对照 06 表 1')
lw=total(light,'重量 t')
disp=lw+target
hy=sorted(read('06_正浮静水力55点及派生量'),key=lambda x:x['T'])
inte=read('06_原生与三角面复核')
p,q=next((a,b) for a,b in zip(hy,hy[1:]) if a['delta']<=disp<=b['delta'])
T=interp(disp,p['delta'],q['delta'],p['T'],q['T'])
tpc=interp(T,p['T'],q['T'],p['tpc'],q['tpc'])
scalar('船型参数','等比起点吃水',float(ref[4][2]),'m',doc['01'],'表 2','尚未按实际重量调整')
scalar('船型参数','空船重量',lw,'t',light[0].p,'CSV 第2至32行','按 WH、WM、WO、margin 合计',2)
scalar('船型参数','设计排水量',disp,'t',light[0].p,'CSV 第2至32行','空船加任务载重量',2)
for k,v,u,n in [('正浮吃水',T,'m',5),('TPC',tpc,'t/cm',3)]:scalar('船型参数',k,v,u,p.p,f'CSV 第{p.line}、{q.line}行','按排水量线性插值',n)
with zipfile.ZipFile(io.BytesIO(raw(doc['01']))) as zz:
    corpus=''.join(x.text or '' for x in ET.fromstring(zz.read('word/document.xml')).iterfind('.//{*}t'))
native_check=float(re.search(r'船壳三角面积分给出\s*([\d.]+)',corpus)[1])
scalar('船型参数','三角面求解吃水',native_check,'m',doc['01'],'第 2 节','沿用原册独立解，未重跑几何积分',5)
check('F03 静水力点数','历史 Maxsurf 表',len(hy),55,0,p.p)
check('F03 独立检查吃水数','三角面',len(inte),11,0,inte[0].p)
check('F03 插值吃水 m','设计正浮',T,min(inte,key=lambda r:abs(r['native_t']-disp))['T'],1e-9,[p.p,inte[0].p])
check('F03 TPC t/cm','设计正浮',tpc,46.063,.0005,p.p,'规划显示值')
check('F03 原表与三角面差值最大偏差 t','11 点',max(abs(r['int_t']-r['native_t']-r['delta_t']) for r in inte),0,1e-8,inte[0].p)
for k,y in zip(['WH','WM','WO','margin'],[5730.28,826.27,1917.15,169.47]):
    x=total(pick(light,分组=k),'重量 t')
    check('F02 分组重量 t',k,x,y,.005,light[0].p,'01 表 3')
    scalar('船型参数',{'WH':'钢料','WM':'机电','WO':'舾装','margin':'空船余量'}[k],x,'t',light[0].p,'CSV 第2至32行','分组 '+k,2)
for n,key in [('空船纵向重心','纵矩 tm'),('空船重心高度','垂矩 tm')]:
    scalar('船型参数',n,total(light,key)/lw,'m',light[0].p,'CSV 第2至32行',key+' 合计除以空船重量',3)

seams=read('04_艏部接缝光顺对照')
for r in seams:
    check('F01 有效样点',r['version']+r['seam'],r['valid_samples'],1999,0,r.p)
    targetangle={('B2','球'):67.86,('B2','柱'):61.46,('B3 v002','球'):.029,('B3 v002','柱'):.063}[(r['version'],'球' if '球' in r['seam'] else '柱')]
    check('F01 法向最大夹角 °',r['version']+r['seam'],r['max_angle_deg'],targetangle,.005 if r['version']=='B2' else .0005,r.p,'06 表 2')
table('艏部光顺','两道接缝的法向夹角','04 艏部接缝光顺对照。B2 仅作历史比较。',seams,lambda r:r['version']+' '+r['seam'],'version:船壳:—:-|seam:接缝:—:-|valid_samples:有效样点:个:0|max_angle_deg:最大夹角:°:4|max_positional_difference_m:最大位置差:m:10',lambda r:'历史参考' if r['version']=='B2' else '主案')
table('静水力','历史正浮静水力表的 55 个吃水','06 正浮静水力。按非等距吃水排列，纵向中心距 AP，KMt 未扣重心高度及自由液面。',hy,lambda r:f"T={r['T']} m",'T:吃水:m:3|delta:排水量:t:2|lcb:LCB:m:3|lcf:LCF:m:3|kb:KB:m:3|kmt:KMt:m:3|tpc:TPC:t/cm:3|mct:MCT:t·m/cm:3|aw:水线面面积:m²:3')
table('三角面复核','原生正浮表与三角面积分同吃水比较','06 原生与三角面复核。差值为独立积分减原表或其插值。',inte,lambda r:f"T={r['T']} m",'T:吃水:m:6|native_t:原表:t:5|int_t:三角面:t:5|delta_t:差值:t:6|LCB_n:原表 LCB:m:5|LCB_i:积分 LCB:m:5|KB_n:原表 KB:m:5|KB_i:积分 KB:m:5','同船对照')
table('逐项载荷','四个工况的原始载荷与重量矩','08 四工况重量矩与自由液面。空舱查液舱分配，源行按 CSV 首行为表头计。',loads,lambda r:r['工况']+' '+r['舱或项目'],'工况:工况:—:-|组别:组别:—:-|舱或项目:编号:—:-|中文名称:名称:—:-|重量t:重量:t:5|x AP m:x AP:m:5|y 左正m:y 左正:m:5|z BL m:z BL:m:5|x矩tm:纵矩:t·m:5|y矩tm:横矩:t·m:5|z矩tm:垂矩:t·m:5|自由液面矩tm:FSM:t·m:5')
tabs['逐项载荷']['headers'].append('11 表行')
tabs['逐项载荷']['formats'].append('0')
for a,r in zip(tabs['逐项载荷']['rows'],loads):a.append(r['11行'])
table('液舱分配','46 个液舱的容积和四况重量','07 液舱汇总。列出各工况零存量舱，满、空舱液面修正查逐项载荷。',tanks,lambda r:r['name'],'name:舱号:—:-|cn:名称:—:-|group:介质:—:-|gross:毛容:m³:3|net:净容:m³:3|满载出港:满载出港:t:4|满载抵港:满载抵港:t:4|压载出港:压载出港:t:4|压载抵港:压载抵港:t:4|rho:密度:t/m³:3|fsm_max:最大 FSM:t·m:3|x:x AP:m:4|y:y 左正:m:4|z:z BL:m:4')
grid=read('08_航程浮态与调载对照')
table('调水网格','同船同货的航程调水对照','08 航程浮态。loaded 为按计划调水，loaded_no_adjust 为不补水，ballast 为压载航次。',sorted(grid,key=lambda r:(r['case']=='ballast',r['case'],r['nm'])),lambda r:r['case']+' '+str(r['nm'])+' 海里','case:航次:—:-|nm:已航:海里:1|trim:艉倾:m:5|ballast_t:压载水:t:2|DWT_t:在船 DWT:t:2|AP:艉吃水:m:5|FP:艏吃水:m:5|GM:修正 GM:m:5|HFO_t:重油:t:2',lambda r:'同船对照' if r['case']=='loaded_no_adjust' else '主案','航程网格')
ends={}
for case,n,v in [('loaded',22,.15411),('loaded_no_adjust',21,-1.02311)]:
    seq=sorted(pick(grid,case=case),key=lambda r:r['nm'])
    ends[case]=seq[-1]['trim']
    check('F07 独立里程数',case,len(set(r['nm'] for r in seq)),n,0,seq[0].p)
    check('F07 网格端点 m',case,seq[-1]['trim'],v,5e-6,seq[0].p,'与规划五位小数对照，保留网格原值')
    check('F07 全程纵倾最大绝对差 m',case,max(abs(r['AP']-r['FP']-r['trim']) for r in seq),0,1e-9,seq[0].p)
cross=val(sorted((r['trim'],r['nm']) for r in seq),0)
log('调水网格','不补水转艏倾里程','loaded_no_adjust','相邻点插值',cross,'海里',seq[0].p,'08 航程浮态与调载对照','loaded_no_adjust','4000 与 4800 海里间线性插值',1,'同船对照')
for label,n in [('满载',270),('压载',219)]:
    seq=read(f'08C_{label}航程加密复算')
    table('移液'+label,'08C '+label+'航程逐舱移液独立复核','08C 加密复算。GM 取惯性矩修正项，保留高密度取样和原始行号。',seq,lambda r:label+' '+str(r['nominal_nm'])+' 海里','nominal_nm:已航:海里:2|phase:航程比例:—:6|trim:艉倾:m:5|GM_inertia:修正 GM:m:6|rigid_GM:刚体 GM:m:6|FSM_total:总 FSM:t·m:3|displacement:排水量:t:3|WBT5:第五对边舱:t:3|AP:艉吃水:m:5|FP:艏吃水:m:5','同船对照','08C 逐舱移液')
    check('F07 08C 样本数',label,len(seq),n,0,seq[0].p)
    check('F07 08C 修正 GM 最大绝对差 m',label,max(abs(r['rigid_GM']-r['FSM_total']/r['displacement']-r['GM_inertia']) for r in seq),0,1e-8,seq[0].p)
    if label=='满载':
        lowest=min(seq,key=lambda r:r['GM_inertia'])
        check('F08 08C 最低 GM m',label,lowest['GM_inertia'],3.444,.0005,lowest.p,'逐舱移液加密样本，不替换端点主表')


# 完整开口矩阵与谷物试算保持各自的上限。
openings=read('开口与稳性对照_V008')
vents=read('08_常开风筒加高备选汇总')
vpoints=read('08_常开风筒加高备选开口')
check('F16 主案开口点数','V008',len(set(r['代码'] for r in openings)),66,0,openings[0].p)
check('F16 常开备选开口点数','03D',len(set(r['code'] for r in vpoints)),96,0,vpoints[0].p)
table('开口与稳性','指定开口的关闭条件及失效情景','08 一般衡准与开口情景。空白表示该角度区间无可用结果。满载过渡单列，不计入四况最小值。',st,lambda r:r['工况']+r['倾向']+' '+r['设置'],'工况:工况:—:-|倾向:舷别:—:-|设置:情景:—:-|控制开口:控制开口:—:-|下进水角 deg:下浸角:°:4|GM0:修正 GM:m:4|area_0_30:至 30°:m·rad:5|area_0_limit:至上限:m·rad:5|area_30_limit:30° 后:m·rad:5|六项明确达到:六项均达到:—:-',lambda r:'主案' if r['设置']=='normal' else '同船对照')
table('开口坐标','V008 主案 66 个开口位置和关闭条件','02 开口与稳性对照。03D 所列变化供常开备选查阅。',openings,lambda r:r['代码'],'代码:代码:—:-|名称:开口名称:—:-|x AP m:x AP:m:3|y 左正m:y 左正:m:3|z BL m:z BL:m:3|海况关闭条件:海况关闭条件:—:-|03D常开备选:03D 备选:—:-')
table('常开风筒','03D 常开风筒独立改型','08 常开备选。风口接水角与全船首个开口接水角分列，主案开口条件不变。',vents,lambda r:r['name']+' '+r.d['side'],'name:状态:—:-|side:方向:—:0|control:控制开口:—:-|flood:全船首浸:°:4|vent_id:风口:—:-|vent_flood:风口接水:°:4|GM0:修正 GM:m:4|area_30_limit:30° 后:m·rad:5','改型备选')
for name,a,b in [('高风筒满载出港',40.78,38.58),('高风筒满载抵港',40.70,38.99)]:
    for k,y in [('vent_flood',a),('flood',b)]:check('F16 '+k+' °',name,min(r[k] for r in pick(vents,name=name)),y,.005,vents[0].p,'08 表 10，两舷小值')
grain=row(read('08_谷物移位衡准及边界'),phase=.05,direction=-1,mode='逐剖面积守恒')
gp=pick(read('08_谷物工况逐点稳性'),航程比例=.05,方向=-1)
table('谷物左倾','已航 800 海里的谷物移位试算','08 谷物工况逐点稳性。已航比例 0.05，方向 −1，按逐剖面积守恒计算。',gp,lambda r:'800 海里左倾 '+r.d['横倾角']+'°','横倾角:横倾角:°:2|GZ m:GZ:m:6|谷物倾侧臂 m:倾侧臂:m:6|剩余臂 m:剩余臂:m:6|AP截距 m:AP 截距:m:4|FP截距 m:FP 截距:m:4','同船对照')
trace('谷物左倾',grain,'800 海里左倾','heel:°:4|area_limit:°:4|area:m·rad:6','同船对照','逐剖面积守恒','phase=0.05，direction=−1')
gpairs=sorted((r['横倾角'],r['剩余臂 m']) for r in gp)
u,v=next((a,b) for a,b in zip(gpairs,gpairs[1:]) if a[1]<0<=b[1])
xheel=interp(0,u[1],v[1],u[0],v[0])
area=math.radians(integral(gpairs,xheel,grain['area_limit']))
check('F16 剩余臂过零 °','800 海里左倾',xheel,grain['heel'],.005,[gp[0].p,grain.p],'1° 网格线性插值，按 0.01° 显示允差比较')
check('F16 谷物面积 m·rad','800 海里左倾',area,grain['area'],.0005,[gp[0].p,grain.p],'按原表极限角截断，逐点表积分与细化结果按 0.001 显示允差比较')
# 吊臂工作幅度和收存的水平投影分列。
cr=read('02_起重机覆盖核算')
arm=read('02C_起重机几何回读')
hatch=read('开盖干涉与净空_V008')
equip=read('浮态视线与设备核对_V008')
el=read('02_电力负荷概算')
derrick=tab('起重覆盖','甲板起重机的工作半径和收存投影','02 起重机覆盖与 02C 几何回读。20° 仅验证几何覆盖，额载仍待厂家曲线。','吊机|相邻舱|x AP (m)|y (m)|名义 (m)|收臂 (m)|抬臂 20° (m)|舱口最远 (m)|舱界最远 (m)|名义余量 (m)|源行','- - 4 4 2 4 4 4 4 4 -')
for r in cr:
    a=row(arm,name=r['name'])
    rad=a['rigid_length']*math.cos(math.radians(20))
    rem=r['radius']-r['required_hold']
    nm=r['name']
    derrick.append([nm,'、'.join(re.findall('CH[0-9]',r['holds'])),r['x'],r['y'],r['radius'],a['stowed_proj_m'],rad,r['required_rim'],r['required_hold'],rem,f'{r.line}、{a.line}'])
    trace('起重覆盖',r,nm,'x:m:4|y:m:4|radius:m:3|required_rim:m:3|required_hold:m:3|swl:t:0|holds:—:0')
    trace('起重覆盖',a,nm,'rigid_length:m:4|stowed_proj_m:m:4')
    log('起重覆盖','抬臂水平幅度',nm,'独立计算',rad,'m',a.p,f'CSV 第{a.line}行',nm,'rigid_length×cos(20°)',3)
    log('起重覆盖','名义余量',nm,'独立计算',rem,'m',r.p,f'CSV 第{r.line}行',nm,'radius−required_hold',3)
    check('F04 中心 x m',nm,r['x'],a['x'],1e-8,[r.p,a.p])
    check('F04 收存投影 m',nm,math.hypot(r['end_x']-r['x'],r['end_y']-r['y']),a['stowed_proj_m'],1e-8,[r.p,a.p])
    check('F04 抬臂 20° 水平幅度 m',nm,rad,30.319,.0005,a.p,'与 02 规格书显示位比较')
    check('F04 相邻舱对应数',nm,sum(nm in c['服务吊机'] and c['舱号'] in r['holds'] for c in hatch),2,0,[r.p,hatch[0].p])
table('开盖净空','V008 舱盖收存干涉与净空','02 开盖干涉与净空。负值为几何重叠，CH1 采用错序候选，CH3 联查两臂。',hatch,lambda r:r['舱号'],'舱号:舱号:—:-|服务吊机:服务吊机:—:-|干涉吊机:收存干涉:—:-|同步中缝最小mm:同步净距:mm:3|错序中缝最小mm:错序净距:mm:3|抬臂20度净距下界m:20° 净距下界:m:4|结论:复核意见:—:-')
table('电力负荷','各作业状态的静态电力负荷','02 负荷概算。各行独立，三台并车失一台按两台剩余容量核算，未计瞬态启动。',el,lambda r:r['状态'],'状态:状态:—:-|基负荷kW:基负荷:kW:0|吊机kW:起货:kW:0|泵与处理kW:泵及处理:kW:0|合计kW:合计:kW:0|运行台数:运行:台:0|额定kW:容量:kW:0|负载率:负载率:—:4')
for r in el:
    ref=row(equip,检查项目=r['状态'])
    check('F05 同时负荷 kW',r['状态'],r['基负荷kW']+r['吊机kW']+r['泵与处理kW'],ref['复核结果'],1e-8,[r.p,ref.p],'分项合计与 V008 对照')
r=max(el,key=lambda r:r['合计kW'])
left=r['额定kW']*(r['运行台数']-1)/r['运行台数']-r['合计kW']
check('F05 失一台余量 kW',r['状态'],left,row(equip,检查项目='最大负荷失一台余量')['复核结果'],1e-8,[r.p,equip[0].p])
table('设备与视线','V008 浮态、视线和设备复核','02 浮态视线与设备核对。桅杆遮挡另计。',equip,lambda r:r['检查项目'],'检查项目:检查项目:—:-|复核结果:复核结果:见单位:5|单位:单位:—:-|来源及取值口径:取值条件:—:-')
# 08D 同法的三个配载，含原案同法重算值。
spaces=read('02B_三种配载货舱可用空间')
table('配载比选','08D 原配货与固定艏水方案的六个端点','孟也然 02B 三种配载。FR220 剪力仅与母型对照，不能判定目标船强度。',aft,lambda r:r['plan']+r['point'],'plan:方案:—:-|point:时点:—:-|cargo:货物:t:2|FPT:艏水:t:1|WBT5:第五对边舱:t:1|DWT:在船 DWT:t:2|AP:艉吃水:m:4|FP:艏吃水:m:4|trim:艉倾:m:5|Q220:FR220:kN:2|trim_moved:锚链移矩艉倾:m:5','同船对照','08D 同法复核')
table('型深限制','同一型深限制下的逐舱余量','孟也然 02B 三种配载。D 以下与可用围板空间时的余量分列。',spaces,lambda r:r['plan']+r['hold'],'plan:方案:—:-|hold:舱号:—:-|mass:货重:t:2|need:需求:m³:2|D_margin:型深下余量:m³:2|top_spare:围板内余量:m³:2|Dmargin6:扣 6% 余量:m³:2|Dmargin7:扣 7% 余量:m³:2','同船对照','08D 同法复核')
for r in aft:
    case=r['plan']+r['point']
    check('F10 五舱合计 t',case,total(pick(spaces,plan=r['plan']),'mass'),r['cargo'],eps,[spaces[0].p,r.p])
    check('F10 货物加艏水 t',case,r['cargo']+r['FPT'],cg[0],eps,[holds[0].p,r.p])
    check('F10 在船载重量 t',case,r['DWT'],dwt if r['point']=='出港' else weights[1][12],eps,[r.p,loads[0].p])
check('F10 逐舱最小余量 m³','艏水680',min(r['D_margin'] for r in pick(spaces,plan='艏水680')),73.77,.005,spaces[0].p,'08D 两位小数')
speeds=['eq','dep','arr','bdep','barr']
prop=read('09_各吃水阻力推进曲线')
csr=e['mcr']*bx['推进能效']['C17']
pm=tab('推进服务点','原桨五种浮态的功率与服务航速','09 服务点与空泡初筛。14 kn 按 PB 比较服务功率，90% 负荷取服务航速，75% 负荷用于能效。','工况|14 kn 阻力 (kN)|有效功率 (kW)|主机功率 (kW)|总效率|服务功率 (kW)|功率余量 (kW)|服务航速 (kn)|75% 航速 (kn)|源行','- 2 2 2 5 1 2 5 5 -')
for i,(code,sc) in enumerate(zip(speeds,['设计正浮']+scenarios),8):
    group=sorted(pick(prop,工况=code),key=lambda r:r['speed_kn'])
    p14,p90,p75=[row(pwr,工况=code,状态=c) for c in ['at14','at90','at75']]
    check('F11 速度网格点数',sc,len(set(r['speed_kn'] for r in group)),25,0,prop[0].p)
    check('F11 速度网格最大偏差 kn',sc,max(abs(r['speed_kn']-(10+.25*j)) for j,r in enumerate(group)),0,1e-9,prop[0].p)
    check('F11 总阻力合计最大偏差 kN',sc,max(abs(sum(r[k] for k in 'Rvisc_kN RAPP_kN RW_kN RB_kN RTR_kN RA_kN'.split())-r['RT_kN']) for r in group),0,eps,prop[0].p,'RF 已进入黏性项')
    check('F11 有效功率最大偏差 kW',sc,max(abs(r['RT_kN']*r['speed_kn']*1852/3600-r['PE_kW']) for r in group),0,eps,prop[0].p)
    check('F11 主机功率最大偏差 kW',sc,max(abs(r['PE_kW']/r['eta_total']-r['PB_kW']) for r in group),0,eps,prop[0].p)
    check('F11 服务点功率 kW',sc,p90['PB_kW'],csr,1e-5,p90.p,'允许原始求交迭代的微小残差')
    check('F11 服务点航速 kn',sc,p90['speed_kn'],bx['推进能效'][f'G{i}'],eps,[p90.p,book])
    check('F11 14 kn 主机功率 kW',sc,p14['PB_kW'],row(group,speed_kn=14)['PB_kW'],eps,[p14.p,prop[0].p])
    pm.append([sc,p14['RT_kN'],p14['PE_kW'],p14['PB_kW'],p14['eta_total'],csr,csr-p14['PB_kW'],p90['speed_kn'],p75['speed_kn'],f'{p14.line}、{p90.line}、{p75.line}'])
    for r in [p14,p90,p75]:trace('推进服务点',r,sc+' '+r['状态'],'speed_kn:kn:5|RT_kN:kN:2|PE_kW:kW:2|PB_kW:kW:2|eta_total:比例:5|rpm:r/min:3',where=code+' '+r['状态'])
    log('推进服务点','功率余量',sc,'服务点差值',csr-p14['PB_kW'],'kW',[p14.p,book],f'CSV 第{p14.line}行，推进能效 C18',code+' at14','CSR−PB_kW',2)
table('原桨曲线','五种浮态的原桨推进曲线','09 各吃水阻力推进曲线。eq 正浮，dep、arr 满载出抵港，bdep、barr 压载出抵港。',prop,lambda r:r['工况']+' '+r.d['speed_kn']+' kn','工况:工况:—:-|speed_kn:航速:kn:2|RT_kN:总阻力:kN:3|PE_kW:有效功率:kW:3|PB_kW:主机功率:kW:3|PD_kW:桨收到功率:kW:3|rpm:转速:r/min:3|eta_total:总效率:—:5')
propellers=read('09B_两桨净空对照')
table('两桨净空','原桨与 09B 备选桨的净空','09B 两桨净空对照。Original 为原桨。转舵下界与中舵轴向投影 1.366 m 分开。',propellers,lambda r:r['design']+' 网格 '+r.d['grid'],'design:桨型:—:-|grid:网格:—:0|D:直径:m:4|a:转舵包络下界:m:6|c_radial:桨壳径向:m:6|BL:距基线:m:4',lambda r:'主案' if r['design']=='Original' else '改型备选')
for k,y in [('D',5.2298),('a',1.301),('c_radial',1.237)]:check('F11 原桨 '+k+' m','256 网格',row(propellers,design='Original',grid=256)[k],y,.0005,propellers[0].p)


# 航程预算与沿程积分分离。09 第 6 节给定燃料热值和辅助用油假设。
fuel=read('09_续航与燃油边界')
alternative=read('09_增阻10%配载备选供给预算')
route=sorted(read('09_增阻10%配载备选航程'),key=lambda r:r['phase'])
altload=pick(read('09_增阻10%配载备选载荷清单'),状态='增阻备选出港')
move=sorted(pick(altload,组别='solid_cargo'),key=lambda r:r['编号'])
basefuel=row(fuel,mode='设计预算')
dist=route[-1]['budget_nm']
altspd=row(alternative,分项='speed')['增阻10%备选']
base_hours=dist/basefuel['speed']
hfo=csr*base_hours*166.7*(42700/40200)*1.05/1e6
mdo_sea=300/.94*220*base_hours/1e6+.20*base_hours/24+2
mdo_harbor=600/.94*220*72/1e6+.5*72/24
mdo_reserve=.1*max(basefuel['mdo_cap'],mdo_sea+mdo_harbor)
for k,x in [('hours',base_hours),('hfo_sea',hfo),('hfo_reserve',hfo*.10),('hfo_dep',hfo*1.10+basefuel['hfo_cap']*.01),('mdo_sea',mdo_sea),('mdo_port',mdo_harbor),('mdo_reserve',mdo_reserve),('mdo_dep',mdo_sea+mdo_harbor+mdo_reserve+.01*basefuel['mdo_cap'])]:
    check('F12 预算 '+k,'13.90 kn',x,basefuel[k],eps,[basefuel.p,doc['09']],'按 09 第 6 节的热值、港用及留存规则')
for r in fuel:
    x=(basefuel['hfo_dep']-basefuel['hfo_unusable'])*dist/(1.1*r['hfo_sea'])
    check('F12 重油折算 海里',r['mode'],x,r['loaded_hfo_range_nm'],eps,r.p,'沿用原装油量、不可用量和 10% 海耗留存')
check('F12 积分节点','增阻备选',len(set(r['phase'] for r in route)),21,0,route[0].p)
r10=integral([(r['phase'],r['R10_kn']) for r in route],0,1)*dist/altspd
check('F12 积分航程 海里','增阻备选',r10,16081.80,.005,[route[0].p,alternative[0].p],'对照规划两位小数')
diffcargo=cg[0]-total(move,'重量t')
check('F12 货量变化 t','增阻备选',diffcargo,59.18,.005,[altload[0].p,holds[0].p],'09 表 12')
check('F12 其他四舱货量变化 t','增阻备选',max(abs(r['重量t']-row(holds,舱名=r['编号'])['货量']) for r in move if r['编号']!='CH3'),0,eps,[altload[0].p,holds[0].p])
check('F12 总载重量 t','增阻备选',total(altload,'重量t')-lw,dwt,eps,[altload[0].p,light[0].p])
ranges=tab('航程比较','原装油量折算与增供后的沿程积分','09 原桨续航。前两行按出港点折算，第三行沿程积分。预算航速与实际估算航速分列。','计算情景|航程 (海里)|相对目标 (海里)|预算 (kn)|航时 (d)|货量 (t)|计算条件','- 2 2 2 2 2 -',[30,20,22,17,15,17,46])
for sc in ['出港CSR','出港阻力增加10%']:
    r=row(fuel,mode=sc)
    ranges.append([sc,r['loaded_hfo_range_nm'],r['loaded_hfo_range_nm']-dist,basefuel['speed'],base_hours/24,cg[0],'原案重油按出港速度持续航行'])
    log('航程比较','重油折算里程',sc,'固定出港状态',r.d['loaded_hfo_range_nm'],'海里',r.p,f'CSV 第{r.line}行','mode='+sc,'原装油量扣不可用量，以海耗及 10% 留存折算',2,'主案' if sc=='出港CSR' else '同船对照','loaded_hfo_range_nm')
ranges.append(['增阻 10% 调整供给',r10,r10-dist,altspd,dist/altspd/24,total(move,'重量t'),'从 CH3 减货，等重增供，21 点积分'])
log('航程比较','增供积分航程','增阻 10% 调整供给','沿程积分',r10,'海里',[route[0].p,alternative[0].p],'航程 CSV 第2至22行，预算第2行','phase 由 0 至 1','R10_kn 对 phase 梯形积分×16000/13.45',2,'同船对照','R10_kn')
log('航程比较','减货','增阻 10% 调整供给','配载比较',diffcargo,'t',[altload[0].p,holds[0].p],'原案 CH3 和备选出港 CH3','状态=增阻备选出港','原配货减新增供给案配货',2,'同船对照')
table('燃料预算','出港装油、航次消耗和留存','09 续航与燃油边界。源表各行的出港量为该情景需求，重油续航一律按原装油量折算。',fuel,lambda r:r['mode'],'mode:状态:—:-|speed:航速:kn:4|days:航时:d:3|hfo_dep:重油出港:t:3|hfo_sea:重油海耗:t:3|hfo_reserve:重油留存:t:3|hfo_unusable:重油不可用:t:3|mdo_dep:柴油出港:t:3|mdo_sea:柴油海耗:t:3|mdo_port:柴油港用:t:3|mdo_reserve:柴油留存:t:3|mdo_unusable:柴油不可用:t:3|loaded_hfo_range_nm:原装油折算:海里:2',lambda r:'主案' if r['mode'] in ['设计预算','出港CSR'] else '同船对照')
table('增阻航程','增阻 10% 调整供给后的航程节点','09 备选按 13.45 kn 备料。budget_nm 是计划航程，实际积分取 R10_kn 和 phase。',route,lambda r:'增供 '+r.d['phase'],'phase:航程比例:—:3|budget_nm:计划已航:海里:0|R10_kn:增阻速度:kn:6|clean_kn:静水速度:kn:6|DWT:在船 DWT:t:3|trim:艉倾:m:5|ballast:补水:t:2|GM:修正 GM:m:5','同船对照','逐点增阻复核')
for r in alternative:
    for k in ['原方案','增阻10%备选']:
        log('增阻航程',r['分项'],k,'备料原表',r.d[k],{'speed':'kn','hours':'h','days':'d'}.get(r['分项'],'t'),r.p,f'CSV 第{r.line}行',k,'原值',4,'同船对照',k)

# 能效估算只在正浮的 75% MCR 参考点进行。
pe=bx['推进能效']
vref=row(pwr,工况='eq',状态='at75')['speed_kn']
eme=e['mcr']*pe['C19']*e['SFCme']*e['CFme']
eae=e['mcr']*pe['C21']*e['SFCae']*e['CFae']
attained=(eme+eae)/(target*vref)
req=pe['C31']*target**pe['C32']*(1-pe['C33'])
red=1-req/attained
for k,x in [('Vref',vref),('required',req),('me_gph',eme),('ae_gph',eae),('attained',attained),('needed_reduction',red)]:
    check('F13 '+k,'原桨常规燃油',x,e[k],1e-8,[eedi[0].p,book,pwr[0].p],'按额定功率、比油耗、碳系数及正浮 75% 参考航速复算')
energy=tab('能效计算','主案 EEDI 及参考线','01 能效计算与 11 推进能效。EEDI 单位为 g CO₂/(t·n mile)，比例均按小数记录。','参数|数值|单位|原件定位|计算依据','- 6 - - -',[32,22,25,27,56])
for i,(k,name,u,formula) in enumerate([
('mcr','额定功率','kW','主机目录'),('C19','主机计算功率比例','比例','参考点'),('C21','辅机计算功率比例','比例','常规辅机估算'),('SFCme','主机耗油率','g/kWh','主机目录'),('SFCae','辅机耗油率','g/kWh','暂估柴油工况'),('CFme','主机碳系数','g/g','重油'),('CFae','辅机碳系数','g/g','柴油'),('cap','设计载重量','t','按课程任务书'),('Vref','参考航速','kn','正浮，75% MCR'),('C31','参考线系数','—','散货船'),('C32','参考线指数','—','载重吨幂次'),('C33','参考线削减率','比例','第三阶段'),('me_gph','主机每小时排放','g/h','=C7*C8*C10*C12'),('ae_gph','辅机每小时排放','g/h','=C7*C9*C11*C13'),('attained','能效估算','g CO₂/(t·n mile)','=SUM(C19:C20)/(C14*C15)'),('required','比较值','g CO₂/(t·n mile)','=C16*C14^C17*(1-C18)'),('needed_reduction','总排放所需降幅','比例','=1-C22/C21')],7):
    if k in e:
        rec=row(eedi,输入输出=k)
        value=e[k];path=rec.p;loc='能效计算 第%d行'%rec.line
    else:value=pe[k];path=book;loc='推进能效 '+k
    rule=formula[1:] if formula.startswith('=') else formula
    energy.append([name,value,u,loc,rule])
    if formula.startswith('='):tabs['能效计算']['formulas']['C'+str(i)]=[formula,6]
    log('能效计算',name,'主案','原表和复核公式',value,u,path,loc,k,rule,6,field=k)
ec=read('01_能效与航速取舍')
chosen=[one(r for r in ec if r['csr']=='False' and abs(r['power']-pw)<.05 and r['resistance_factor']==rf and r['main_CO2_factor']==cf) for pw,rf,cf in [(6950,1,1),(4355.9,1,1),(6119.6,.9,1),(6119.6,.9,.75)]]
table('能效方案','主案及三项动力改型试算','01 能效与航速取舍。均未计共同结构规范修正。最低功率筛查与 EEDI 比较相互独立。',chosen,lambda r:'功率 '+r.d['power']+'，阻力系数 '+r.d['resistance_factor']+'，排放系数 '+r.d['main_CO2_factor'],'power:额定功率:kW:2|resistance_factor:阻力倍率:—:2|main_CO2_factor:主机排放倍率:—:2|Vservice:出港服务航速:kn:4|Vref:参考航速:kn:4|EEDI:EEDI:g CO₂/(t·n mile):5|meets_line:最低功率初筛:—:-',lambda r:'主案' if r is chosen[0] else '改型备选')
for r in chosen:
    x=(eme*r['main_CO2_factor']+eae)*r['power']/e['mcr']/(target*r['Vref'])
    check('F13 方案能效','源行 '+str(r.line),x,r['EEDI'],1e-8,[r.p,eedi[0].p])
gas=read('01_低温罐几何敏感性')
table('燃气罐试算','既有舱口两侧空间与罐径','01 低温罐几何敏感性。裸罐和主机干重变化仅用于初筛，尚未包括围护、支座与管路。',gas,lambda r:r.d['dia']+' m、'+r.d['mm']+' mm','dia:罐径:m:2|B_strip:舱口单侧余宽:m:3|overall:总长:m:2|mm:假定厚度:mm:0|bare_t:裸罐质量:t:2|added_t:增加重量:t:2|available_t:余量:t:2','改型备选')
cost=tab('造价估算','原桨基准船型的建造成本','01 成本分项估算。金额以元为底数，间接费与预备费依次计入。不含融资、税费、利润或改型。','类别|内容|单位|数量或费率|单价或基数 (元)|计算金额 (元)|原表金额 (元)|源行','- - - 4 2 2 2 0')
for j,r in enumerate(co,7):
    cost.append([r[k] for k in ['类别','内容','单位','数量','单价元','估算金额元','估算金额元']]+[r.line])
    trace('造价估算',r,r['类别']+' '+r['内容'],'数量:原单位:5|单位:—:0|单价元:元:2|估算金额元:元:2',how='课程概算')
    if r['类别'] in ['间接','预备']:tabs['造价估算']['formulas']['F'+str(j)]=[f'=SUM(G7:G{j-1})',2]
    tabs['造价估算']['formulas']['G'+str(j)]=[f'=E{j}*F{j}' if r['类别']!='总计' else f'=SUM(G7:G{j-1})',2]
direct=math.fsum(r['数量']*r['单价元'] for r in co if r['类别'] not in ['间接','预备','总计'])
full=direct*(1+row(co,类别='间接')['数量'])*(1+row(co,类别='预备')['数量'])
check('F14 分项加总 元','排除总计行',total(co[:-1],'估算金额元'),full,eps,co[0].p)
for k,i,v in [('直接成本',22,direct),('建造成本',25,full),('单位造价',26,full/dwt)]:
    check('F14 '+k+' 元','原案',v,bx['造价估算'][f'I{i}'],eps,[book,co[0].p],'11 造价估算 I'+str(i))
for n,k,u,v,f in [(24,'建造成本','万元',full/10000,'=G23/10000'),(25,'单位造价','元/DWT',full/dwt,"=G23/'船型参数'!C8")]:
    cost.append(['折算',k,u,None,None,v,None,None])
    tabs['造价估算']['formulas'][f'G{n}']=[f,2]
    log('造价估算',k,'主案','原始金额复算',v,u,co[0].p,'CSV 第2至17行','排除总计',f[1:],2)
# 季节与港口是两种不同边界。07 只列各项出抵港端点。
seasons=read('01_分季干舷比较')
dens=pick(read('01_不同水密度下的两端吃水及附体'),方案='主方案')
winter=read('01_冬季减载与浮态校核')
lim=[r for r in read('07_不计型深以上空间的配货及航程对照') if r['phase'] in [0,1]]
table('分季干舷','船中载重线余量与上层建筑折减','01 分季干舷。both 两楼计入，foc 只计艏楼，none 均不计。负值提示需要减载。',seasons,lambda r:r['case']+' '+r['credit'],'case:工况:—:-|credit:计入部分:—:-|amidships:船中吃水:m:6|deep_end:深端吃水:m:6|summer_margin:夏季余量:m:6|winter_margin:冬季余量:m:6|tropical_margin:热带余量:m:6',lambda r:'主案' if r['credit']=='both' else '同船对照')
table('港口吃水','同一重量在不同水密度下的吃水','01 两端吃水及附体。仅取主方案。港方水深、富余水深及附体限值仍需核实。',dens,lambda r:r['状态']+' '+r.d['外水密度 t每立方米'],'状态:工况:—:-|外水密度 t每立方米:密度:t/m³:3|艏垂线吃水 m:艏吃水:m:5|艉垂线吃水 m:艉吃水:m:5|艉倾 m:艉倾:m:5|载重线船中吃水 m:船中吃水:m:5|静态筛查基数 m:静态筛查:m:5','同船对照')
table('冬减主册','01 设计报告的冬季减载','01 冬季减载与浮态校核。1050 t 档抵港压载 1530 t，与 07 甲板下配货分列。',winter,lambda r:r['stage']+' 减 '+r.d['remove']+' t','stage:状态:—:-|remove:减货:t:0|cargo:货物:t:2|DWT:在船 DWT:t:2|AP:艉吃水:m:4|FP:艏吃水:m:4|trim:艉倾:m:4|winter_margin:冬季余量:m:4','同船对照')
table('甲板下配货','07 不用围板上部空间的分季配货','07 不计型深以上空间。冬季减载配水案抵港压载 820 t，另有不补水对照。',lim,lambda r:r['option']+' '+r.d['phase'],'option:方案:—:-|phase:航程比例:—:0|cargo:货物:t:2|WBT5_t:第五对边舱:t:2|AP:艉吃水:m:4|FP:艏吃水:m:4|trim:艉倾:m:4|summer_margin:夏季余量:m:4|winter_margin:冬季余量:m:4','同船对照')
summer=row(seasons,case='满载出港',credit='both')
check('F15 夏季余量 mm','满载出港两楼计入',summer['summer_margin']*1000,44.75,.005,summer.p,'取原始余量转换')
for rho,val_ref in [(1,10.564),(1.025,10.386)]:check('F15 艉吃水 m','主方案满载出港 '+str(rho),row(dens,状态='满载出港',**{'外水密度 t每立方米':rho})['艉垂线吃水 m'],val_ref,.0005,dens[0].p,'01 表 8')
rw=row(winter,stage='满载抵港',remove=1050)
check('F15 冬减后压载 t','01 表 7 减载 1050 t',rw['DWT']-rw['cargo']-weights[1][10],1530,eps,[rw.p,loads[0].p],'在船载重量减货量和主案其他载荷')
check('F15 冬减后压载 t','07 表 7 减载 1050 t',row(lim,option='冬季减载配水',phase=1)['WBT5_t'],820,eps,lim[0].p)
summary('出港载重量',target,'t','含货物与其他载荷','船型参数','C8',0)
summary('出港其他载荷',weights[0][10],'t','油水、滑油、残液、人员及物料','重量矩','L7',2)
summary('五舱货量',cg[0],'t','至抵港不改配货','五舱配货','C12',2)
summary('1 号舱余量',cargo[0][4],'m³','允许部分货物进入围板内','五舱配货','F7',2)
summary('满载排水量',disp,'t','统计空船加出港载重量','船型参数','C15',2)
summary('设计正浮吃水',T,'m','历史静水力表相邻两点插值','船型参数','C16',5)
summary('出港艉倾',cases[0][4],'m','满载出港自由纵倾','四况主表','F7')
summary('抵港压载水',weights[1][11],'t','WBT5 左右舱沿途同步补水','重量矩','M8',0)
summary('抵港艉倾',cases[1][4],'m','满载抵港自由纵倾','四况主表','F8')
summary('四况最低修正 GM',cases[0][5],'m','满载出港。沿程最低值查移液满载','四况主表','G7')
summary('正浮服务航速',pm[0][7],'kn','清洁静水，90% MCR','推进服务点','I7')
summary('出港服务航速',pm[1][7],'kn','满载出港，90% MCR','推进服务点','I8')
summary('原案重油折算航程',ranges[0][1],'海里','按出港服务点持续航行','航程比较','C7',0)
summary('持续增阻 10%',ranges[1][1],'海里','保持原装油量，航程不足','航程比较','C8',0)
summary('增供备选航程',r10,'海里','减货后增供，沿程积分','航程比较','C9',0)
summary('常规燃油 EEDI',attained,'g CO₂/(t·n mile)','按正浮 75% MCR 参考航速','能效计算','C21',4)
summary('EEDI 比较值',req,'g CO₂/(t·n mile)','第三阶段，未计特殊修正','能效计算','C22',4)
summary('建造成本',full/10000,'万元','原桨主案，不含动力改型','造价估算','G24',2)
summary('单位造价',full/dwt,'元/DWT','按任务载重量折算','造价估算','G25',0)


# 作为复算输入的完整复原臂、舱面和敞水样本保留源行。
primary_gz=[r for r in gz if r['工况'] in scenarios]
history=read('08_相同旧载况196点独立法与原生对照')
wet=read('06_湿表面积方法同船对照')
ow=[r for r in read('09_四叶桨敞水特性') if r['KT']>0]
levels=read('07_液舱分级与自由液面')
table('两舷复原臂','四个典型工况的两舷复原臂','08 两舷逐角复原力臂。原表右倾为正，每舷 75 点。积分用朝该舷的复原臂。',primary_gz,lambda r:r['工况']+r['倾向']+r.d['右倾正 deg']+'°','工况:工况:—:-|倾向:舷别:—:-|右倾正 deg:右倾为正:°:2|带符号GZ m:带符号 GZ:m:6|朝该舷的复原臂 m:朝该舷 GZ:m:6|重量误差 t:重量误差:t:7|水平BG误差 m:水平 BG 误差:m:9')
table('液舱分级','46 个液舱的液位与自由液面矩','07 液舱分级与自由液面。各舱按原始分级列出，首尾尖舱不补齐缺失的分级。',levels,lambda r:r['舱号']+' 体积分数 '+r.d['体积分数'],'舱号:舱号:—:-|名称:舱名:—:-|体积分数:体积分数:—:3|水平液位BL m:液位 BL:m:5|估计净容积m³:净容积:m³:4|质量t:质量:t:4|自由液面矩tm:自由液面矩:t·m:5|x AP:x AP:m:4|y 左正:y 左正:m:4|z BL:z BL:m:4')
table('历史载况','相同旧载况的独立法与原生复原臂对照','08 同一旧载况 196 点。V006、V005 仅用于方法核对，不能替换 V007 四况读数。',history,lambda r:r['旧载况']+' '+r.d['右倾为正deg']+'°','旧载况:旧载况:—:-|右倾为正deg:右倾为正:°:1|原生GZ m:原生 GZ:m:6|独立GZ m:独立 GZ:m:6|GZ差m:差值:m:6|AP差m:艉截距差:m:6|FP差m:艏截距差:m:6','历史参考','同旧载况方法比较')
table('湿表面积','历史参考吃水下的湿表面积方法对照','06 湿表面积方法同船对照。两处参考吃水均不同于本轮设计水线。',wet,lambda r:r['model']+' '+r.d['draft_m']+' m','model:参考模型:—:-|draft_m:吃水:m:6|independent_triangles_m2:三角面积:m²:4|Modeler_High_native_m2:Modeler:m²:4|Stability_Highest510_native_m2:Stability:m²:4|independent_station_girth_projection_m2:湿周积分:m²:4|projection_minus_native_Stability_m2:湿周减原生:m²:5','历史参考')
table('原桨敞水','四叶原桨的敞水特性','09 四叶桨敞水特性。按原册保留 KT 大于零的正推力区域。',ow,lambda r:'J='+r.d['J'],'J:进速系数 J:—:2|KT:推力系数 KT:—:5|KQ:转矩系数 KQ:—:5|η0:敞水效率:—:5')
check('F09 同历史载况点数','V005 与 V006',len(history),196,0,history[0].p)
check('F09 历史 GZ 差最大偏差 m','V005 与 V006',max(abs(r['独立GZ m']-r['原生GZ m']-r['GZ差m']) for r in history),0,1e-8,history[0].p)
check('F06 分级液舱编号差异','舱名匹配',len(set(r['舱号'] for r in levels)^set(r['name'] for r in tanks)),0,0,[levels[0].p,tanks[0].p])
fuelref=tbl(doc['09'],10)
for j,k,u in [(1,'hfo_dep','重油'),(2,'mdo_dep','柴油')]:
    check('F12 原册出港'+u+' t','设计预算',basefuel[k],float(fuelref[7][j].replace(',','')),.005,[basefuel.p,doc['09']],'09 表 10')
# 暂行方案和历史比较不得替代主案曲线。
for r in records['主案总览']:
    if r[0] in ['持续增阻 10%','增供备选航程']:r[11]='同船对照'
for r in records['增阻航程']:
    if r[1]=='原方案':r[11]='主案'
for r in records['设备与视线']:
    if r[12]=='复核结果':r[5]=equip[int(r[7][5:-1])-2]['单位']
quality=tab('数值复核','独立复算与原件读数的差异','差额为复算减原表或比较值。容差按各项精度设置，原件路径见同名 CSV。','核算项目|工况|复算值|比较值|差额|容差|结果|复核依据','- - 8 8 e e - -',[43,32,24,24,19,17,14,62])
for name,case,x,y,diff,tol,status,path,note in checks:
    quality.append([name,case,x,y,diff,tol,status,note])
    records['数值复核'].append([name,case,'独立复算或交叉对照',x,f'{x:.12g}','见核算项目',path,note or '原表对应字段',case,f'比较值 {y}，差额 {diff}，容差 {tol}，{status}','V008' if 'V008' in path else 'V007','校核',name,'数值复核'])

tabs['船型参数']['formulas'].update({'C9':['=(C8/C7)^(1/3)',8],'C14':['=SUM(C19:C22)',2],'C15':['=C14+C8',2]})
for c in range(7,12):
    tabs['推进服务点']['formulas'][f'H{c}']=[f'=G{c}-E{c}',2]
for i in range(7,11):
    tabs['重量矩']['formulas'].update({f'{c}{i}':[f'={s}{i}/C{i}',6] for c,s in zip('HIJ','DEF')})
    tabs['重量矩']['formulas'][f'N{i}']=[f'=SUM(K{i}:M{i})',2]
for i in range(7,12):tabs['电力负荷']['formulas'][f'F{i}']=[f'=SUM(C{i}:E{i})',0]
for i in range(7,11):tabs['起重覆盖']['formulas'][f'K{i}']=[f'=F{i}-J{i}',4]
for i in range(7,11):tabs['四况主表']['formulas'][f'F{i}']=[f'=E{i}-D{i}',3]

# 基础表保留原栏目、原值和文件定位，CSV 显示值统一按字段舍入。
headers='key scenario method value_raw value_display unit source_path sheet_or_table filter formula revision category source_field sheet'.split()
qc_header='check scenario actual reference difference tolerance status source_path note'.split()
for name,rs in records.items():
    save(OUT/'machine'/(name+'.csv'),headers,rs)
save(OUT/'machine/design_values.csv',headers,[r for name in tabs for r in records[name]])
save(QA/'data_checks.csv',qc_header,checks)
(OUT/'machine/scenarios').mkdir(exist_ok=True)
for category in ('主案','同船对照','改型备选','历史参考'):
    save(OUT/'machine/scenarios'/(category+'.csv'),headers,[r for name in tabs for r in records[name] if r[11]==category])
order=['主案总览','四况主表','五舱配货','重量矩','船型参数','调水网格','推进服务点','航程比较','能效计算','造价估算','配载比选','型深限制','艏部光顺','静水力','三角面复核','逐项载荷','液舱分配','移液满载','移液压载','两舷积分','开口与稳性','开口坐标','常开风筒','谷物左倾','起重覆盖','开盖净空','电力负荷','设备与视线','原桨曲线','两桨净空','燃料预算','增阻航程','能效方案','燃气罐试算','分季干舷','港口吃水','冬减主册','甲板下配货','两舷复原臂','液舱分级','原桨敞水','历史载况','湿表面积','数值复核']
assert set(order)==set(tabs)==set(records)
pkg=[tabs[name] for name in order]
(TMP/'sheets.json').write_text(json.dumps(pkg,ensure_ascii=False,allow_nan=False),encoding='utf-8')
(TMP/'used.txt').write_text('\n'.join(sorted(src(p) for p in used)),encoding='utf-8')
fails=[r for r in checks if r[6]=='差异']
bycase=[r for r in checks if r[0].startswith('F09 area_')]
errmax=max(abs(r[4]) for r in bycase)
s_text=f"""# 主案数据和工况选择

[工作簿](design_values.xlsx)　[全量字段表](machine/design_values.csv)　[分表目录](machine/)　[按工况分类](machine/scenarios/)　[数值复核](../06_qa/data_verification.md)

设计船采用 B3 v002 船壳、原四叶桨、原配货和 66 个开口点。主案满载出港装货 **{cg[0]:,.2f} t**。抵港前五舱货物不动。其他载荷净消耗 {weights[0][10]-weights[1][10]:,.2f} t，WBT5 左右各补入 765 t，抵港在船载重量为 {weights[1][12]:,.2f} t。

## 查表规则

- 同名 CSV 是工作表的逐字段记录，另附原始字段名、源表行号、工况、单位、方法和公式。行号自表头第 1 行起算。组合来源以竖线分隔，路径相对仓库根目录。取数使用 value_raw，展示采用 value_display。含有原表缩写的列沿用原始精度。
- 原始表中有 28 个未定义值。12 个开口情景因浸水角不足 30°，至 30° 和 30° 后的两项面积均留空。谷物试算在 41°、42° 未给出倾侧臂和剩余臂。上述单元格保留空白，不能按零值积分。
- 工作簿的五舱容积、部分重量平衡、能效、造价等保留可追溯的公式。其余数列是源件快照。源件发生变化后使用脚本重新生成，不能靠修改工作簿更新船体计算。Excel 的有效数字上限可能使末位与 CSV 不同。
- 船长方向从艉垂线 AP 指向艏，横向左舷为正，高度以基线 BL 为零。艉倾为 AP 吃水减 FP 吃水。横倾角的原表符号为右正，分舷积分用绝对角度和该舷复原臂。各显示列单独舍入，显示值相减可能差 0.001 m。

| 使用场景 | 选取依据 | 不宜混用的结果 |
|---|---|---|
| 正浮设计点 | 设计排水量，在历史正浮表 10.21 m 与 10.22 m 之间插值 | 实际出港为自由纵倾状态，另查四况主表 |
| 四况主表 | 08 浮态取 128 分段，开口 normal，两舷按各项取小值 | 排除满载过渡。压载气象适用性另核 |
| 同货调水 | 计划补水 22 点，不补水 21 点，独立按里程排序 | 抵港网格 {ends['loaded']:+.5f} m，主表 {cases[1][4]:+.6f} m，沿用各自的求解精度 |
| 独立移液 | 08C 满载 270 点和压载 219 点，按刚体 GM 扣除总液面矩与排水量之比 | 满载最低 {lowest['GM_inertia']:.6f} m 出现在 {lowest['nominal_nm']:.0f} 海里。四端点最小值为 {cases[0][5]:.6f} m |
| 型深限制 | 08D 同法三组配载，源件在孟也然 02B 名下。先比 D_margin，再查 top_spare | 案间比较不混入 08 主表。FR220 为母型参照，目标船纵强度仍待核 |
| 冬季减载 | 01 表 7 保留 1,530 t 抵港压载，07 表 7 用 820 t | 两者同减 1,050 t，配货不同。港口限值须另查 |
| 续航 | 原案固定出港点按装船重油折算，增阻增供案按航程比例积分 | 1,488.30 t 为出港重油预算。舱容上限、计划航程和沿程积分分列 |
| 能效 | 正浮 75% MCR，常规燃油主案 EEDI 高于比较值 | 服务点采用 90% MCR。csr 指共同结构规范修正，meets_line 仅为功率初筛 |
| 改型 | 常开风筒 96 点、新桨、双燃料、减阻降碳均按独立条件查阅 | 造价仅覆盖基准船，不含改型、融资、税费或利润 |
| 历史 | B2 接缝用于光顺前后比较，旧载况只用于原生与独立方法的同载荷对照 | 不采用旧设计的吃水和航速 |
"""
(OUT/'scenario_notes.md').write_text(s_text,encoding='utf-8')
v_text=f"""# 数值复核记录

[逐项差异和容差](data_checks.csv)　[工况选取](../01_data/scenario_notes.md)　[工作簿](../01_data/design_values.xlsx)

共 {len(checks)} 项检查，{len(checks)-len(fails)} 项在各自容差内，{len(fails)} 项需复核。实际读取的 {len(used)} 个输入文件与第三阶段清单 SHA256 一致。原值和复算值同列保留，差额取复算减比较值。条数和编号精确比对，汇总量以 11 工作簿的 {eps:g} 为一般容差，显示值取最后一位的半个单位。

| 项目 | 本轮复算与对照 | 结论适用范围 |
|---|---|---|
| 船型与正浮 | 缩尺 {scale:.8f}，插值吃水 {T:.8f} m，TPC {tpc:.6f} t/cm。11 个三角面检查点最大排水量绝对差 {max(abs(r['delta_t']) for r in inte):.6f} t | 原册三角面积分吃水 {native_check:.5f} m，差 {(native_check-T)*1000:.3f} mm。本轮未重做船壳积分 |
| 空船及装载 | {lw:,.5f} t 空船加 {target:,.0f} t。43、45、49、49 条载荷按工况和编号与 11 逐项载荷匹配，逐行复核质量、三方向坐标、矩和自由液面矩，另按四况汇总并与 46 舱存量比对 | 使用原 XLSX 存储的缓存和独立 CSV 计算，不写入原工作簿 |
| 舱容 | 五舱需求 {cg[1]:,.5f} m³，预算净容 {cg[2]:,.5f} m³，余量 {cg[3]:,.5f} m³。CH1 余 {cargo[0][4]:.5f} m³ | 控制面以下毛容扣 5% 一次，积载因数 1.19 m³/t。前三舱须核实围板空间 |
| 航程纵倾 | 不调水曲线在 {cross:,.1f} 海里附近过零。网格抵港差 {ends['loaded']-ends['loaded_no_adjust']:.6f} m | 两条折线单独排序，计划补水末点 {ends['loaded']:+.6f} m，未补水 {ends['loaded_no_adjust']:+.6f} m |
| 完整稳性 | 600 个主况 GZ 点。正常关闭与 CH2 失效合计 {len(bycase)} 个分舷区间积分，最大绝对差 {errmax:.3g} m·rad | 按各舷下浸角与 40° 取小值。四况 30° 后面积依次为 {'、'.join(format(r[7],'.4f') for r in cases)} m·rad |
| 谷物 | 800 海里左倾交点 {xheel:.5f}°，插值梯形面积 {area:.8f} m·rad，原表 {grain['area']:.8f} m·rad | 差 {area-grain['area']:+.3g} m·rad。按逐点表网格算到原表细化上限 {grain['area_limit']:.5f}°，两者在 3 位小数相同 |
| 起重与电力 | 四吊回转中心和相邻舱按 02C 与 V008 比对，最大负荷失一台余 {left:.0f} kW | 静态与几何核查，尚需厂家曲线及启动核验 |
| 推进 | 125 点分别核总阻力、有效功率和主机功率。正浮及满出 14 kn 余量为 {pm[0][6]:+.2f}、{pm[1][6]:+.2f} kW | 阻力中黏性项已含摩擦项。服务航速沿用原表求交点，核对相应 PB 与 CSR 残差 |
| 航程 | 原存重油折算 {ranges[0][1]:,.2f} 海里，增阻 10% 折算 {ranges[1][1]:,.2f} 海里。减货 {diffcargo:.5f} t 后按 21 点速度对航程比例积分，得 {r10:,.5f} 海里 | 重油留存 {hfo*.10:.3f} t，柴油留存 {mdo_reserve:.3f} t。港用 {mdo_harbor:.3f} t 列柴油，锅炉实际用油另核 |
| 能效 | 主辅机排放之和除以载重量和参考航速，得 {attained:.7f}，参考线折减后为 {req:.7f}，需减排 {red:.4%} | 单位为 g CO₂/(t·n mile)。固定载重吨和参考航速，改型试算另列 |
| 成本 | 工程量乘单价得直接成本 {direct/10000:,.5f} 万元，先乘 1.075 再乘 1.05，合计 {full/10000:,.5f} 万元，单位 {full/dwt:,.4f} 元/DWT | 排除原总计行，间接费、预备费各一次 |

## 尚待确认

本轮核对现有文件的数值与条件。没有对变化后的几何或配货重新求解，没有新的 Maxsurf 原生结果、实船试验、厂家确认或船级审查凭证。工作簿的原生 Excel 打开、实际 A0 出图及字体复核仍应在交课环境完成。
"""
if fails:v_text+='\n## 超差项目\n\n'+'\n'.join(f'- {r[0]}，{r[1]}，差额 {r[4]}，容差 {r[5]}。' for r in fails)
(QA/'data_verification.md').write_text(v_text,encoding='utf-8')
print(f'字段总数 {sum(map(len,records.values()))}，核对 {len(checks)}，差异 {len(fails)}',flush=True)

def build_workbook():
    node_dir=Path(os.environ['CODEX_NODE_DIR']) if 'CODEX_NODE_DIR' in os.environ else one(set(Path(s).parent for s in os.get_exec_path() if 'CodexPrimaryRuntime' in s and s.lower().endswith(r'\node\bin')))
    nm=TMP/'node_modules'
    if not nm.exists():
        subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',"New-Item -ItemType Junction -Path $env:SHIP_NODE_LINK -Target $env:SHIP_NODE_MODULES | Out-Null"],env=dict(os.environ,SHIP_NODE_LINK=str(nm),SHIP_NODE_MODULES=str(node_dir/'node_modules')),check=True)
    if nm.resolve()!=(node_dir/'node_modules').resolve():raise ValueError('临时目录已有其他模块，请先核对 tmp/final_data/node_modules。')
    program=TMP/'data_book.mjs'
    shutil.copyfile(Path(__file__).with_name(program.name),program)
    subprocess.run([str(node_dir/'bin/node.exe'),'--max-old-space-size=4096',str(program)],cwd=TMP,check=True)
    final=TMP/'design_values.xlsx'
    with zipfile.ZipFile(final) as z:
        assert z.testzip() is None
        sheets=ET.fromstring(z.read('xl/workbook.xml')).findall('.//{*}sheet')
        assert [s.get('name') for s in sheets]==order
        for i,t in enumerate(pkg,1):
            ws=ET.fromstring(z.read(f'xl/worksheets/sheet{i}.xml'))
            assert len(ws.findall('.//{*}pane'))<=1
            children=[a.tag.split('}')[-1] for a in ws]
            seq=['hyperlinks','printOptions','pageMargins','pageSetup','drawing']
            positions=[children.index(a) for a in seq if a in children]
            assert sorted(positions)==positions and all(children.count(a)<=1 for a in seq)
            assert not ws.findall('.//{*}c[@t="e"]'),t['name']
            cells={c.get('r'):c for c in ws.findall('.//{*}c')}
            for addr,formula in t['formulas'].items():
                expected=t['rows'][int(addr[1:])-7][ord(addr[0])-66]
                cell=cells[addr]
                assert cell.find('{*}f') is not None and math.isclose(float(cell.findtext('{*}v')),expected,abs_tol=1e-8,rel_tol=1e-12),(t['name'],addr,expected,cell.findtext('{*}v'))
    shutil.copyfile(final,OUT/final.name)
if __name__=='__main__' and '--csv' not in sys.argv:build_workbook()

