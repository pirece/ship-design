"""在仓库根执行本脚本。只读锁定原值，产物另存，所有中间表均在隔离区。"""
from pathlib import Path
import csv, hashlib, math, sys, shutil, zipfile, json, collections, re
import openpyxl as ox
from openpyxl.utils import get_column_letter as col
from lxml import etree as ET
QA=Path(__file__).resolve().parent
OUT=QA.parents[1]/'03_总体核算'
ROOT=QA.parents[4]
TMP=ROOT/'tmp/v9books'
M=ROOT/'outputs/final_design/materials'
for p in (OUT,TMP):p.mkdir(exist_ok=True,parents=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,h,rs):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(h)
        w.writerows(rs)
def csvrows(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
# 原提取器每次读取均核对第三阶段清单。仅替换三处输出目录，不调用原脚本制表程序。
prog=M/'scripts/data.py'
src=prog.read_text(encoding='utf8')
for s,sub in [("OUT=M/'01_data'",'data'),("QA=M/'06_qa'",'qa'),("TMP=ROOT/'tmp/final_data'",'calc')]:
    assert src.count(s)==1
    src=src.replace(s,s.split('=')[0]+'=Path('+repr(str(TMP/sub))+')')
ns={'__file__':str(prog),'__name__':'复算'}
exec(compile(src,prog,'exec'),ns)
assert len(ns['checks'])==445 and not ns['fails']
oldq=M/'06_qa/data_checks.csv'
newq=TMP/'qa/data_checks.csv'
assert csvrows(oldq)==csvrows(newq)
shutil.copyfile(newq,QA/'原版算法现算445项.csv')
for k in ['book','doc','tbl','read','loads','floats','holds','tanks','st','gz','co','pwr','aft','eedi','grid','spaces','prop','propellers','fuel','alternative','route','winter','lim','scenarios','cases','ranges','r10','T','bycase','records','tabs','hy','grain','used','one']:
    globals()[k]=ns[k]
X=book
Y=M/'01_data/design_values.xlsx'
A=OUT/'11_综合核算与四工况逐舱表_V009.xlsx'
B=OUT/'design_values.xlsx'
Xv=ox.load_workbook(X,data_only=True)
Yv=ox.load_workbook(Y,data_only=True)
def x(s,c):return Xv[s][c].value
def y(s,c):return Yv[s][c].value

# 本轮独立复算。以下每行都保留输入和比较基准，由绝对差判定。
audit=[]
def verify(what,case,source,inputs,formula,actual,target,unit,eps=1e-6):
    delta=abs(actual-target)
    audit.append([what,case,source,str(inputs),formula,actual,target,delta,eps,unit,'通过' if delta<=eps else '超差'])
def loc(r):return f'{r.p.name} 第{r.line}行'
def match(seq,**kw):return one(i for i in seq if all(i[k]==v for k,v in kw.items()))
def writechecks():
    save(QA/'独立复算明细.csv',['量名','条件','源表及行号','计算输入','计算式','输出值','参考值','绝对差','允许差','单位','判定'],audit)
    bad=[i for i in audit if i[-1]!='通过']
    print('独立核查',len(audit),'超差',len(bad),bad[:2])
    assert not bad
a,b=[match(hy,T=t) for t in [10.21,10.22]]
D=x('总览','C11')
for i in [a,b]:
    v=one(r for r in tbl(doc['06'],7) if r[0]==str(i['T']))
    verify('正浮表相邻点',i['T'],loc(i),i['delta'],'按 06 表 7 精度对照排水量',i['delta'],float(v[1].replace(',','')),'t',.5)
verify('正浮吃水','06 表7全精度',loc(a)+'、'+str(b.line),[D,a['T'],a['delta'],b['T'],b['delta']],'T₁+(Δ−Δ₁)×(T₂−T₁)/(Δ₂−Δ₁)',a['T']+(D-a['delta'])*(b['T']-a['T'])/(b['delta']-a['delta']),y('主案总览','C12'),'m',1e-9)
keyed={(x('逐项载荷','B'+str(j)),x('逐项载荷','D'+str(j))):j for j in range(7,193)}
assert len(keyed)==186
statep=ROOT/'outputs/final_design/blender/qa/state_check.csv'
states=csvrows(statep)
assert len(states)==len(set((s['工况名'],s['舱名']) for s in states))==204
recon=[]; found=set()
for j,r in enumerate(states,2):
    key=(r['工况名'],r['舱名'])
    row=keyed.get(key)
    if row:found.add(key)
    wt=x('逐项载荷','F'+str(row)) if row else 0
    assert bool(row)==bool(float(r['表列重量t']))
    verify('按工况和舱号关联重量',' '.join(key),'state_check.csv 第%d行'%j,[row,wt],'有载读取 11 的 F 列，空舱查液舱分配或空货舱',wt,float(r['表列重量t']),'t')
    recon.append([*key,j,row,wt,r['表列重量t'],r['名录重量t'],'非空舱' if row else '空舱'])
for key,row in keyed.items():
    if key not in found:recon.append([*key,None,row,x('逐项载荷','F'+str(row)),None,None,'非舱体'])
assert len(found)==170 and len(recon)==220
save(QA/'舱号与载荷关联.csv',['工况','舱号','模型原行','逐项载荷行','核算重量 t','模型表列 t','模型名录 t','分类'],recon)
assert sum(t['group']=='压载水' for t in tanks)==12
for i,t in enumerate(tanks,7):
    assert t['name']==x('液舱分配','B'+str(i))
    verify('液舱可用容积',t['name'],loc(t),[t['gross'],t['deduction']],'原毛容×(1−扣除率)，艏尖舱不重复扣凹入体',t['gross']*(1-t['deduction']),x('液舱分配','H'+str(i)),'m³')
    for j,cc in enumerate(scenarios,13):
        z=keyed.get((cc,t['name']))
        wt=x('逐项载荷',f'F{z}') if z else 0.
        verify('逐舱存量',cc+t['name'],loc(t),[z,wt],'按同一工况和舱号查重归集',wt,x('液舱分配',col(j)+str(i)),'t')
vtab={y('四况主表','B'+str(i)):i for i in range(7,11)}
for cc,n in zip(scenarios,[43,45,49,49]):
    rows=[i for (c,k),i in keyed.items() if c==cc]
    assert len(rows)==n
    u=one(s for s in 'CDEF' if x('总览',s+'7')==cc)
    z=vtab[cc]
    xy=lambda n:x('工况平衡',u+str(n))
    get=lambda i,c:x('逐项载荷',c+str(i))
    for r in [k for k in loads if k['工况']==cc]:
        row=keyed[cc,r['舱或项目']]
        assert get(row,'P')==1 and get(row,'Q')==0
        for c,k in zip('KL',['水平面高m','装载率']):
            if r[k] is None:assert get(row,c) is None
            else:verify(k,cc+r['舱或项目'],loc(r),r[k],'按复合键与 11 行号 '+str(row)+' 对照',r[k],get(row,c),'m' if c=='K' else '比例')
    src='11 逐项载荷 '+str(rows[0])+'至'+str(rows[-1])+'行'
    wt=sum(get(i,'F') for i in rows)
    for j in range(8,17):
        group=x('工况平衡','B'+str(j))
        parts=[get(i,'F') for i in rows if get(i,'C')==group]
        verify('分组重量',cc+group,src,parts,'按工况、组别求和',sum(parts),xy(j),'t')
    verify('排水量',cc,src,[get(i,'F') for i in rows],'ΣW',wt,xy(18),'t')
    verify('载重量',cc,src,[wt,xy(8)],'排水量−空船重量',wt-xy(8),xy(17),'t')
    for j,c in enumerate('GHIJ'):
        terms=[get(i,'F')*get(i,c) if c!='J' else get(i,c) for i in rows]
        moment=sum(terms)
        verify('一阶矩和液面矩 '+c,cc,src,terms,'Σ(W×坐标)' if j<3 else 'ΣFSM',moment,xy(23+j),'t·m')
        verify('重心或修正 '+c,cc,src,[moment,wt],'合计矩/Δ',moment/wt,xy(27+j),'m')
    verify('虚拟重心',cc,src,[xy(29),xy(30)],'KG+FSM/Δ',xy(29)+xy(30),xy(31),'m')
    verify('艉倾',cc,src,[xy(38),xy(37)],'AP−FP',xy(38)-xy(37),xy(39),'m')
    for j,c in enumerate('CDEFGH',11):
        verify('四况同名对照',cc+str(j),'总览 '+u+str(j)+' 与四况主表 '+c+str(z),x('总览',u+str(j)),'工况名匹配',x('总览',u+str(j)),y('四况主表',c+str(z)),'t' if j==11 else '°' if j==16 else 'm')
    for j in range(8,16):
        verify('原解适用性',cc,'核对!'+u+str(j),x('核对',u+str(j)),'原簿计算差额或计数',x('核对',u+str(j)),0,['t','m','m','m','t·m','项','条','t'][j-8])
    assert x('核对',u+'16')=='一致'
for j in range(24,31):
    verify('跨表核对',x('核对','B'+str(j)),'核对!C%d:F%d'%(j,j),[x('核对',f'C{j}'),x('核对',f'D{j}')],'计算值−原始值',x('核对',f'C{j}')-x('核对',f'D{j}'),0,'同项目')
    assert x('核对','F'+str(j))=='一致'
for r in spaces:
    h=match(holds,舱名=r['hold'])
    need=r['mass']*x('五舱配货','C17')
    verify('货舱需求',r['plan']+r['hold'],loc(r),[r['mass'],1.19],'货重×积载因数',need,r['need'],'m³')
    for rate,field,key in [(.05,'top_spare','控制面毛容'),(.05,'D_margin','甲板下毛容'),(.06,'Dmargin6','甲板下毛容'),(.07,'Dmargin7','甲板下毛容')]:
        verify(key+'余量',r['plan']+r['hold'],loc(h)+'、'+loc(r),[h[key],rate,need],'毛容×(1−扣除率)−需求',h[key]*(1-rate)-need,r[field],'m³')
verify('五舱总需求','原配货',loc(holds[0])+'至6行',[r['货量'] for r in holds],'合计质量×1.19',sum(r['货量'] for r in holds)*1.19,x('五舱配货','G13'),'m³')
verify('五舱总余量','原配货',loc(holds[0])+'至6行',[r['控制面毛容'] for r in holds],'合计毛容×0.95−需求',sum(r['控制面毛容'] for r in holds)*.95-x('五舱配货','G13'),x('五舱配货','H13'),'m³')
dense=read('08C_满载航程加密复算')
ends=[match(grid,case=c,phase=1) for c in ['loaded','loaded_no_adjust']]
verify('F07 调水改善','满抵',loc(ends[0])+'、'+loc(ends[1]),[r['trim'] for r in ends],'同网格补水−不补水',ends[0]['trim']-ends[1]['trim'],1.177218,'m',.0000005)
for label,out,ref in [('08 主表',x('总览','D14'),.154625),('08C 逐舱移液',dense[-1]['trim'],.154872),('08D 端点',aft[1]['trim'],.154872),('F07 补水',ends[0]['trim'],.154108),('F07 不补水',ends[1]['trim'],-1.023110)]:
    verify('抵港艉倾',label,label,out,'各自端点与六位小数核对',out,ref,'m',.0000005)
for label,vals,ref in [('08 主表',[x('总览',s+'15') for s in 'CDEF'],3.478639),('22 点调水',[x('航程调水','P'+str(i)) for i in range(8,30)],3.438832),('270 点移液',[r['GM_inertia'] for r in dense],3.443568)]:
    verify('最低修正 GM',label,label,vals,'同组样本取最小值',min(vals),ref,'m',.0000005)

# 自建分段插值与分区累积，不沿用旧脚本的积分函数。
segs=[]
for cc in scenarios:
    for mode in ['normal','CH2']:
        sidearea=[]
        for side in ['左','右']:
            case=cc+side+mode
            seq=sorted((abs(r['右倾正 deg']),r['朝该舷的复原臂 m'],r.line) for r in gz if r['工况']==cc and r['倾向']==side)
            assert len(seq)==75 and len(set(r[0] for r in seq))==75
            s=match(st,工况=cc,倾向=side,设置=mode)
            limit=min(40,s['下进水角 deg'])
            def gzval(v):
                for (a0,b0,_),(a1,b1,_) in zip(seq,seq[1:]):
                    if a0<=v<=a1:return b0+(v-a0)/(a1-a0)*(b1-b0)
                raise ValueError(v)
            areas=[]
            for start,end,k in [(0,30,'area_0_30'),(0,limit,'area_0_limit'),(30,limit,'area_30_limit')]:
                xs=[start]+[t for t,v,i in seq if start<t<end]+[end]
                total=0
                for l,h in zip(xs,xs[1:]):
                    area=math.radians(h-l)*(gzval(l)+gzval(h))/2
                    total+=area
                    segs.append([cc,side,mode,k,s.line,l,h,gzval(l),gzval(h),area,total])
                verify('两舷分区 '+k,case,loc(s)+f'，复原力臂第{seq[0][2]}～{seq[-1][2]}行',[(t,gzval(t)) for t in xs],'边界插值，Σ[(GZ₁+GZ₂)×π×(θ₂−θ₁)/360]',total,s[k],'m·rad',1e-8)
                areas.append(total)
            sidearea.append(areas)
        if mode=='normal':
            verify('两舷取小',cc,'四况主表 I'+str(vtab[cc]),[r[2] for r in sidearea],'30° 后两舷面积取小',min(r[2] for r in sidearea),y('四况主表','I'+str(vtab[cc])),'m·rad',1e-8)
save(QA/'复原臂分段积分.csv',['工况','舷','开口','分区','开口表行号','起角 °','止角 °','起点 GZ m','终点 GZ m','分段 m·rad','累计 m·rad'],segs)
for r in prop:
    case=r['工况']+' '+str(r['speed_kn'])+' kn'
    pe=r['RT_kN']*r['speed_kn']*1852/3600
    for label,ins,form,val,key in [('有效功率',[r['RT_kN'],r['speed_kn']],'RT×kn×1852/3600',pe,'PE_kW'),('制动功率',[pe,r['eta_total']],'PE/η总',pe/r['eta_total'],'PB_kW'),('轴系传递',[r['PD_kW'],.99],'PD/0.99',r['PD_kW']/.99,'PB_kW')]:
        verify(label,case,loc(r),ins,form,val,r[key],'kW')
a,b=[match(prop,工况='dep',speed_kn=v) for v in (13.75,14)]
csr=x('推进能效','C18')
vlin=13.75+.25*(csr-a['PB_kW'])/(b['PB_kW']-a['PB_kW'])
verify('服务点网格近似','满载出港',loc(a)+'、'+loc(b),[13.75,14,a['PB_kW'],b['PB_kW'],csr],'相邻 PB 线性插值，服务点另取 at90',vlin,13.966605,'kn',.0000005)
for i,cc in enumerate(['eq','dep','arr','bdep','barr'],8):
    for state,keys,cols in [('at14',['RT_kN','PE_kW','PB_kW'],'CDE'),('at90',['speed_kn','rpm'],'GH')]:
        r=match(pwr,工况=cc,状态=state)
        for k,u in zip(keys,cols):
            verify('服务点 '+k,cc+' '+state,loc(r),r[k],'与 11 推进能效 '+u+str(i)+' 交叉核对',r[k],x('推进能效',u+str(i)),{'G':'kn','H':'r/min','C':'kN'}.get(u,'kW'))
verify('固定航速功率余量','满载出港 14 kn','11 推进能效 C18、E9',[csr,b['PB_kW']],'CSR−PB',csr-b['PB_kW'],-54.31,'kW',.005)
fu=fuel[0]
dist=route[-1]['budget_nm']
alts=match(alternative,分项='speed')['增阻10%备选']
H=dist/alts
nm=0
points=[]
for j,r in enumerate(route):
    h=(r['phase']-route[j-1]['phase'])*H if j else 0
    inc=h*(r['R10_kn']+route[j-1]['R10_kn'])/2
    nm+=inc
    points.append([r.line,r['phase'],r['budget_nm'],r['R10_kn'],h,inc,nm,nm-r['budget_nm']])
save(QA/'持续增阻积分21点.csv',['原行','时间比例 phase','计划里程 海里','R10_kn','分段 h','分段 海里','积分累计 海里','累计减计划 海里'],points)
for i,r,ref in [(7,fuel[1],77.85),(8,fuel[4],-459.10)]:
    use=r['hfo_sea']/r['hours']
    hrs=(fu['hfo_dep']-fu['hfo_unusable'])/(1.1*use)
    length=hrs*r['speed']
    verify('重油续航',r['mode'],loc(r),[fu['hfo_dep'],fu['hfo_unusable'],use,r['speed']],'(原装油−不可用量)/(1.1×小时海耗)×服务航速',length,y('航程比较','C'+str(i)),'海里')
    verify('续航余量',r['mode'],loc(r),[length,dist],'折算−计划',length-dist,ref,'海里',.005)
verify('沿程积分','增阻增供',loc(route[0])+'至22行',[(r['phase'],r['R10_kn']) for r in route],'Σ相邻平均速度×时间比例差×16000/13.45',nm,r10,'海里',1e-8)
verify('续航余量','增阻增供',loc(route[0])+'至22行',[nm,dist],'积分−计划',nm-dist,81.80,'海里',.005)
e=lambda i:x('推进能效','C'+str(i))
m=e(20)*e(23)*e(25)
aux=e(22)*e(24)*e(26)
index=(m+aux)/(e(29)*e(30))
maincut=(m+aux-e(34)*e(29)*e(30))/m
for label,ins,formula,val,ref,u,tol in [('能效指数',[m,aux,e(29),e(30)],'(主机+辅机)/(DWT×Vref)',index,e(35),'g CO₂/(t·n mile)',1e-8),('总排放降幅',[e(34),index],'1−比较值/估算值',1-e(34)/index,e(37),'比例',1e-9),('主机降幅',[m,aux,e(34),e(29),e(30)],'(主辅机排放−目标总量)/主机排放',maincut,.3036,'比例',.00005)]:
    verify(label,'固定参考航速','11 推进能效 C16:C37',ins,formula,val,ref,u,tol)
amounts=[]
for i in range(8,22):
    qty,price=[x('造价估算',c+str(i)) for c in 'EH']
    amounts.append(qty*price)
    verify('分项造价',x('造价估算','C'+str(i)),f'11 造价估算 第{i}行',[qty,price],'数量×采用单价',amounts[-1],x('造价估算','I'+str(i)),'元')
total=sum(amounts)*1.075*1.05
for factor,ref,u in [(1,'I25','元'),(e(29),'I26','元/DWT')]:
    verify('造价','原案','11 造价估算 I8:I21',amounts+[factor],'Σ直接分项×1.075×1.05/换算系数',total/factor,x('造价估算',ref),u)
writechecks()
