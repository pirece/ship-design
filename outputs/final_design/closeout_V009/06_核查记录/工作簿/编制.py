"""仅局部替换 OOXML，原表缓存、验证、条件格式和公式原样保留。"""
from 复算 import *
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.worksheet.page import PageMargins
from copy import deepcopy
xml='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
docrel='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
def enc(tree):return ET.tostring(tree,encoding='UTF-8',xml_declaration=True)
def zipedit(old,new,items):
    with zipfile.ZipFile(old) as src,zipfile.ZipFile(new,'w',zipfile.ZIP_DEFLATED) as dst:
        for k in src.namelist():
            dst.writestr(k,enc(items[k]) if k in items else src.read(k))
        for k,v in items.items():
            if k not in src.namelist():dst.writestr(k,enc(v))
def extract(z,names):return {k:ET.fromstring(z.read(k)) for k in names}
def page(i):return 'xl/worksheets/sheet%d.xml'%i
def cell(tree,a):return tree.find('.//'+xml+'c[@r="'+a+'"]')
def patch(tree,addr,val,formula=None,style=None):
    c=cell(tree,addr)
    if c is None:
        row=tree.find('.//'+xml+'row[@r="'+addr[1:]+'"]')
        c=ET.SubElement(row,xml+'c',r=addr)
    for kid in list(c):c.remove(kid)
    if style is not None:c.set('s',str(style))
    c.set('t','str' if isinstance(val,str) else 'n')
    if formula is not None:ET.SubElement(c,xml+'f').text=formula
    ET.SubElement(c,xml+'v').text=str(val)
def width(tree,c,w):
    cols=tree.find(xml+'cols')
    k=cols.find(xml+'col[@min="'+str(c)+'"]')
    if k is None:k=ET.SubElement(cols,xml+'col',min=str(c),max=str(c),customWidth='1')
    k.set('width',str(w))
def styleclone(styles,idx,fmt=None,wrap=False):
    xfs=styles.find(xml+'cellXfs')
    xf=deepcopy(xfs[int(idx)])
    if fmt:
        fmts=styles.find(xml+'numFmts')
        k=max(int(v.get('numFmtId')) for v in fmts)+1
        ET.SubElement(fmts,xml+'numFmt',numFmtId=str(k),formatCode=fmt)
        fmts.set('count',str(len(fmts)))
        xf.set('numFmtId',str(k));xf.set('applyNumberFormat','1')
    if wrap:
        align=xf.find(xml+'alignment')
        if align is None:align=ET.SubElement(xf,xml+'alignment')
        align.set('wrapText','1');align.set('vertical','center')
    xfs.append(xf);xfs.set('count',str(len(xfs)))
    return len(xfs)-1
sty='xl/styles.xml'
with zipfile.ZipFile(Y) as sy:
    it=extract(sy,[page(1),page(8),page(32),sty])
    gms=[y('四况主表',f'G{i}') for i in range(7,11)]
    assert len(gms)==4 and all(isinstance(v,(float,int)) and math.isfinite(v) for v in gms)
    idx=[j for j,v in enumerate(gms,7) if v==min(gms)]
    minrow=idx[0]
    mincase=y('四况主表','B'+str(minrow))
    gmexpr="MIN('四况主表'!G7:G10)"
    gmname="""INDEX('四况主表'!B7:B10,MATCH(C16,'四况主表'!G7:G10,0))&"。沿程最低值查移液满载" """
    patch(it[page(1)],'B2','33,500 DWT 双舷侧散货船设计数据 V009')
    patch(it[page(1)],'C16',min(gms),gmexpr)
    patch(it[page(1)],'E16',mincase+'。沿程最低值查移液满载',gmname.strip())
    ss=[s for s in st if s['工况']==mincase and s['设置']=='normal' and s['GM0']==min(gms)]
    gt=records['主案总览'][9]
    gt[1]=mincase+'。沿程最低值查移液满载';gt[3]=min(gms);gt[4]=f'{min(gms):.6f}'
    gt[7]='四况主表!G'+str(minrow)+'，CSV 第'+'、'.join(str(r.line) for r in ss)+'行'
    gt[8]=mincase+' normal';gt[9]=gmexpr
    save(QA/'四况最小值来源.csv',['工况','四况主表地址','修正 GM m','全部并列最小值','稳性 CSV 原行'],[[y('四况主表','B'+str(i)),f'G{i}',v,i in idx,y('四况主表',f'K{i}')] for i,v in enumerate(gms,7)])
    t=it[page(8)]
    for j,w0 in [(5,21),(6,21),(8,48),(9,29),(10,31)]:width(t,j,w0)
    for i in range(2,6):
        for c in 'IJ':
            a0=deepcopy(cell(t,'H'+str(i)))
            a0.set('r',c+str(i));cell(t,'H'+str(i)).getparent().append(a0)
    for c,v in [('E','备料航速 (kn)'),('F','预算时长 (d)'),('I','采用航速或范围 (kn)'),('J','方法')]:
        patch(t,c+'6',v,style=cell(t,'H6').get('s'))
    for j,r in [(7,fuel[1]),(8,fuel[4])]:
        patch(t,'I'+str(j),r['speed'],style=styleclone(it[sty],cell(t,'E'+str(j)).get('s'),'0.000000'))
        patch(t,'J'+str(j),'原装重油按出港点折算',style=cell(t,'H'+str(j)).get('s'))
    speeds=[r['R10_kn'] for r in route]
    sp=f'{min(speeds):.3f}～{max(speeds):.3f}'
    patch(t,'I9',sp,"""TEXT(MIN('增阻航程'!D7:D27),"0.000")&"～"&TEXT(MAX('增阻航程'!D7:D27),"0.000")""",cell(t,'H9').get('s'))
    patch(t,'J9','21 点按时间梯形积分',style=cell(t,'H9').get('s'))
    t=it[page(32)]
    patch(t,'B6','时间比例');patch(t,'C6','计划里程 (海里)')
    patch(t,'B5','09 增阻备选按 13.45 kn 备料。phase 为时间比例，budget_nm 为计划里程，按 R10_kn 对时间积分。')
    for r in records['增阻航程']:
        if r[0] in ['航程比例','计划已航']:r[0]={'航程比例':'时间比例','计划已航':'计划里程'}[r[0]]
    tabpath='xl/tables/table11.xml'
    it[tabpath]=ET.fromstring(sy.read(tabpath))
    assert it[tabpath].get('name')=='ShipRecords32'
    for field,title in zip(it[tabpath].find(xml+'tableColumns'),['时间比例','计划里程 (海里)']):field.set('name',title)
    zipedit(Y,TMP/B.name,it)
# 附表的字体、底纹与数值格式独立追加。
wb=ox.Workbook();wb.remove(wb.active)
def sheet(title,widths,heading,subtitle,freeze='B5'):
    sh=wb.create_sheet(title)
    sh.sheet_view.showGridLines=False
    sh.sheet_view.zoomScale=85
    sh.freeze_panes=freeze
    sh.sheet_properties.pageSetUpPr.fitToPage=True
    sh.sheet_properties.tabColor='147A80'
    sh.page_setup.orientation='landscape';sh.page_setup.paperSize=sh.PAPERSIZE_A3
    sh.page_setup.fitToWidth=1;sh.page_setup.fitToHeight=0
    sh.page_margins=PageMargins(left=.32,right=.32,top=.43,bottom=.45,header=.2,footer=.22)
    sh.oddFooter.right.text='B 组  |  V009     &P / &N'
    for i,v in enumerate(widths,1):sh.column_dimensions[col(i)].width=v
    line(sh,1,[heading],'title',len(widths))
    line(sh,2,[subtitle],'note',len(widths))
    return sh
def line(sh,i,values,kind='',merge=0,ht=0):
    bg,fg,sz,h={'title':('163A55','FFFFFF',16,34),'head':('1B6C76','FFFFFF',10,29),'note':('DDEFF0','214D59',10,29),'sub':('285370','FFFFFF',11,25),'sum':('CDE8E5','0D484A',10,24)}.get(kind,('F0F6FA' if i%2==0 else 'FFFFFF','193951',10,23))
    if merge:sh.merge_cells(start_row=i,start_column=1,end_row=i,end_column=merge)
    sh.row_dimensions[i].height=ht or h
    for j,v in enumerate(values,1):
        c=sh.cell(i,j,v)
        if sh.title=='引用与条件' and isinstance(v,str):c.data_type='s'
        numeric=c.data_type=='f' or isinstance(v,(int,float))
        c.font=Font(name='微软雅黑',size=sz,bold=kind in ['title','head','sub','sum'],color=fg if kind or not numeric else ('13614A' if c.data_type=='f' else '155795'))
        c.fill=PatternFill('solid',fgColor=bg)
        c.alignment=Alignment(horizontal='left' if merge or not numeric else 'right',vertical='center',wrap_text=not numeric,indent=1 if merge else 0)
        if numeric:c.number_format='#,##0.0000;[Red]-#,##0.0000;0.0000'
def head(s,i,msg):line(s,i,msg.split('|'),'head')
def band(s,i,msg):line(s,i,[msg],'sub',s.max_column)
ref=sheet('引用与条件',[26,17,21,35,45,31,27,20,13,13,29,24,20,24],'01   结论数字与来源   |   设计核算 V009','按方案、工况和量名筛选。原精度按源件文本保存，显示值仅供引用。文件名对应《来源摘要》，标为引录的结果保留原计算边界。','C5')
cmp=sheet('配载比选',[23,16,18,18,18,18,18,18,18],'02   五舱配载与边界   |   08D 同法端点','左三列为各案货量或余量，右侧列相对原案差和分舱毛容。控制面在围板顶下 0.50 m，型深线单列。负数表示不足。','C5')
plans=['原配货','艏水220','艏水680']
band(cmp,3,'一   货量与需求   |   货量取自 02B 三种配载货舱可用空间，毛容取自 07 五舱与结构余量')
head(cmp,4,'指标|舱号|原案|艏水 220 t|艏水 680 t|220 案增减|680 案增减|控制毛容 m³|型深毛容 m³')
for i,r in enumerate(holds,5):
    line(cmp,i,['货量 t',r['舱名']]+[match(spaces,plan=v,hold=r['舱名'])['mass'] for v in plans]+[f'=D{i}-C{i}',f'=E{i}-C{i}',r['控制面毛容'],r['甲板下毛容']])
line(cmp,10,['货量合计 t','全船']+[f'=SUM({c}5:{c}9)' for c in 'CDEFGHI'],'sum')
line(cmp,11,['艏尖舱水 t','FPT']+[match(aft,plan=p,point='出港')['FPT'] for p in plans]+['=D11-C11','=E11-C11'])
line(cmp,12,['积载因数 m³/t','统一值',x('五舱配货','C17'),'结构扣除率',.05,.06,.07])
for u in 'EFG':cmp[u+'12'].number_format='0%'
head(cmp,13,'需求 m³|舱号|原案|艏水 220 t|艏水 680 t|220 案增减|680 案增减|07 原行|比选原行')
for i,r in enumerate(holds,14):
    line(cmp,i,['货物需求',r['舱名']]+[f'={c}{i-9}*$C$12' for c in 'CDEFG']+[str(r.line),' / '.join(str(match(spaces,plan=p,hold=r['舱名']).line) for p in plans)])
line(cmp,19,['需求合计 m³','全船']+[f'=SUM({c}14:{c}18)' for c in 'CDEFG'],'sum')
band(cmp,20,'二   单舱可用余量   |   毛容 × (1 − 结构扣除率) − 货物需求，各列按同一基准分别计算，舱间余量不可互抵')
head(cmp,21,'口径|舱号|原案 5%|220 t  5%|680 t  5%|原案 6%|220 t  6%|680 t  6%|单位')
for n in range(2):
    for k in range(5):
        line(cmp,22+n*5+k,[['控制面以下','型深以下'][n],f'CH{k+1}']+['=$%s%d*(1-$%s$12)-%s%d'%('HI'[n],5+k,rate,p,14+k) for rate in 'EF' for p in 'CDE']+['m³'])
head(cmp,32,'口径|舱号|原案 7%|220 t  7%|680 t  7%|型深原案 7%|型深 220 t|型深 680 t|单位')
for k in range(5):
    line(cmp,33+k,['控制面 / 型深',f'CH{k+1}']+['=$%s%d*(1-$G$12)-%s%d'%(g,5+k,p,14+k) for g in 'HI' for p in 'CDE']+['m³'])
band(cmp,38,'三   08D 六个端点   |   来源为 02B 三种配载六个端点。FR220 剪力仅与母型比较，不能据此确认目标船纵强度。')
head(cmp,39,'指标|单位|原案出港|220 t 出港|680 t 出港|原案抵港|220 t 抵港|680 t 抵港|原表字段')
for i,(k,label,u) in enumerate([('cargo','货物','t'),('FPT','艏尖舱','t'),('WBT5','第五对边舱','t'),('DWT','载重量','t'),('FP','艏吃水','m'),('AP','艉吃水','m'),('trim','艉倾','m'),('GM','修正 GM','m'),('Q220','FR220 剪力','kN')],40):
    line(cmp,i,[label,u]+[match(aft,plan=p,point=t)[k] for t in ['出港','抵港'] for p in plans]+[k])
band(cmp,49,'四   冬季减载 1,050 t   |   01 沿用原调水，07 为冬季减载配水。两者配货不同，余量均以各自试算为准。')
head(cmp,50,'指标|单位|01 出港|01 抵港|07 出港|07 抵港|01 原行|07 原行|对应表')
win=[r for r in winter if r['remove']==1050]+[r for r in lim if r['option']=='冬季减载配水']
for i,k in enumerate(['CH1','CH2','CH3','CH4','CH5','cargo','WBT5_t','AP','FP','trim','winter_margin'],51):
    vals=[r[k] if k in r else (x('工况平衡','CD'[j]+'10') if k=='WBT5_t' else match(holds,舱名=k)['货量']) for j,r in enumerate(win)]
    line(cmp,i,[{'cargo':'货量合计','WBT5_t':'WBT5 补水','AP':'艉吃水','FP':'艏吃水','trim':'艉倾','winter_margin':'冬季余量'}.get(k,k),'t' if i<58 else 'm']+vals+[('/'.join(str(r.line) for r in win[:2]) if k in win[0] else ('原配货' if k.startswith('CH') else '工况平衡')),'/'.join(str(r.line) for r in win[2:]),'各表 7'])

rr=sheet('续航与净空',[23,18,18,18,19,19,19,19,20],'03   航次供给、时间积分与桨舵净空','原桨。供给预算按 13.90 kn，增阻增供按 13.45 kn。装油上限受舱容约束，保持载重量时须等重减载。')
band(rr,3,'一   09 原案燃油   |   海上辅机按柴油计，港内 72 h。主机按 6,255 kW、166.7 g/(kW·h)，热值比 42,700 / 40,200。')
head(rr,4,'项目|计划 海里|备料 kn|预算 h|天数 d|海上辅机 kW|港用 kW|港用 h|发电效率')
line(rr,5,['航次边界',dist,fu['speed'],'=B5/C5','=D5/24',300,600,72,.94])
head(rr,6,'燃料|净舱质量 t|海耗 t|港用 t|留存 t|不可用 t|出港 t|抵港 t|98% 上限 t')
line(rr,7,['重油',fu['hfo_cap'],"='推进能效'!C18*D5*166.7*42700/40200*1.05/10^6",0,'=C7*10%','=B7*1%','=SUM(C7:F7)','=G7-C7','=B7*98%'])
line(rr,8,['柴油',fu['mdo_cap'],'=F5/I5*220*D5/10^6+0.2*E5+2','=G5/I5*220*H5/10^6+0.5*H5/24','=MAX(B8,C8+D8)*10%','=B8*1%','=SUM(C8:F8)','=G8-C8','=B8*98%'])
line(rr,9,['可增装 t','重油','=I7-G7','柴油','=I8-G8','小时油耗 t/h','=C7/D5','抵港含港用','柴油'],'sum')
band(rr,10,'二   原装重油折算   |   航时 = (出港量 − 不可用量) / (小时海耗 × 1.10)。仅表示重油可支持航程。')
head(rr,11,'出港状态|航速 kn|可航 h|折算 海里|余量 海里|98% 航程|原表 海里|绝对差|原行')
for i,r in [(12,fuel[1]),(13,fuel[4])]:
    line(rr,i,[r['mode'],r['speed'],'=($G$7-$F$7)/($G$9*1.1)',f'=B{i}*C{i}',f'=D{i}-$B$5',f'=B{i}*($I$7-$F$7)/($G$9*1.1)',r['loaded_hfo_range_nm'],f'=ABS(G{i}-D{i})',str(r.line)])
band(rr,14,'三   持续增阻 10% 的增供备选   |   09 增阻航程 CSV。相邻航速均值乘分段时长。速度和时间均保留原始精度。')
line(rr,15,['预算总时长 h','=B5/D15','备料 kn',alts,'天数 d','=B15/24','计划 海里','=B5'])
head(rr,16,'phase 时间比例|计划 海里|R10_kn|间隔 h|累计 h|分段 海里|积分 海里|积分减计划|服务舱最高率')
for i,r in enumerate(route,17):
    line(rr,i,[r['phase'],r['budget_nm'],r['R10_kn'],f'=(A{i}-A{i-1})*$B$15' if i>17 else 0,f'=A{i}*$B$15',f'=AVERAGE(C{i-1}:C{i})*D{i}' if i>17 else 0,f'=SUM(F$17:F{i})',f'=G{i}-B{i}',r['largest_service_fraction']])
    rr[f'I{i}'].number_format='0.00%'
line(rr,38,['航速范围 kn','=MIN(C17:C37)','=MAX(C17:C37)','积分 海里','=G37','余量 海里','=H37','最高率','=MAX(I17:I37)'],'sum')
rr['I38'].number_format='0.00%'
band(rr,39,'四   09B 原桨 136 分段与 03C 图示   |   四个距离的方向和基准不同。浸深按两垂线直线插值，不含波浪影响。')
head(rr,40,'桨位 x AP m|轴心 BL m|直径 m|半径 m|下尖 BL m|垂线间长 m|扩展艉界 m|扩展艏界 m|原行')
prop0=match(propellers,design='Original',grid=136)
line(rr,41,[3.4,3.1576,prop0['D'],'=C41/2','=B41-D41',match(read('09_阻力参数'),工况='eq')['Lpp'],prop0['x_aft'],prop0['x_fore'],str(prop0.line)])
head(rr,42,'桨盘面径向 m|扫掠径向 m|中舵轴向 m|转舵下界 m|桨盘字段|扫掠字段|中舵图号|转舵字段|分段')
line(rr,43,[prop0['c_plane'],prop0['c_radial'],'=1366/1000',prop0['a'],'c_plane','c_radial','03C','a','136'])
head(rr,44,'工况|AP m|FP m|桨位吃水 m|轴心浸深 m|上尖浸深 m|原轴心 m|轴心差绝对值|源行')
for i,cc in enumerate(scenarios,45):
    s=match(pwr,工况=['dep','arr','bdep','barr'][i-45],状态='at14')
    c=one(c for c in 'CDEF' if x('总览',c+'7')==cc)
    line(rr,i,[cc,"='总览'!"+c+'13',"='总览'!"+c+'12',f'=B{i}+(C{i}-B{i})*$A$41/$F$41',f'=D{i}-$B$41',f'=E{i}-$D$41',s['immersion'],f'=ABS(E{i}-G{i})',str(s.line)])
band(rr,49,'五   三类最低 GM 和开口条件   |   主表、调水网格、逐舱加密各自取小。主案可靠关闭，常开风筒另属备选。')
head(rr,50,'主表 4 点 m|调水 22 点 m|移液 270 点 m|主案开口数|替换点|新增点|备选开口数|增重 t|CH3 变化 t')
line(rr,51,["=MIN('总览'!C15:F15)","=MIN('航程调水'!P8:P29)",min(r['GM_inertia'] for r in dense),len(Yv['开口坐标']['B'])-6,10,40,'=D51-E51+F51',10,-10])
band(rr,52,'六   能效和基准造价   |   排放降幅分母分别为主辅机合计和主机。基准报价不含改型。')
head(rr,53,'总排放降幅|仅主机降幅|直接 万元|间接 万元|预备 万元|合计 万元|元/DWT|满出裕量 kW|正浮裕量 kW')
line(rr,54,["='推进能效'!C37","=A54*SUM('推进能效'!C27:C28)/'推进能效'!C27"]+["='造价估算'!I"+str(j)+'/10000' for j in range(22,26)]+["='造价估算'!I26","='推进能效'!C18-'推进能效'!E9","='推进能效'!C18-'推进能效'!E8"])
for c in 'AB':rr[c+'54'].number_format='0.00%'
for c in 'DEFGHI':rr[c+'51'].number_format='0'
for a in ['A51','B51','C51','B12','B13','F41']+[f'C{i}' for i in range(17,38)]:rr[a].number_format='0.000000'
for i in range(44,48):
    for c in 'CDEFGH':cmp[c+str(i)].number_format='0.000000'

mapping={
'主案总览':['1','—','总览','T01_1'],'船型参数':['2、3','1','总览','F03_interp'],'重量矩':['3、5','—','工况平衡','F02_balance'],
'四况主表':['1、5','1、7','总览','F08_states'],'五舱配货':['1、4','—','五舱配货','F06_capacity'],'两舷积分':['5','—','稳性与开口','F09_ch2'],
'调水网格':['5','—','航程调水','F07_trim'],'移液满载':['5','—','续航与净空!C51','F07_trim'],'开口与稳性':['5','—','稳性与开口','F09_openings'],
'常开风筒':['5','—','续航与净空!G51','F09_openings'],'型深限制':['4','—','配载比选','F10_plan'],'配载比选':['4','—','配载比选','F10_fr220'],
'推进服务点':['1、9','1、5、6','推进能效','F11_power'],'两桨净空':['9','7','续航与净空','G03_stern'],'航程比较':['1、9','11、13','续航与净空','F12_range'],
'燃料预算':['1、9','10、11','续航与净空','F12_budget'],'增阻航程':['9','13','续航与净空','F12_integration'],'能效计算':['1、10','—','推进能效','F13_eedi'],
'能效方案':['11','—','引用与条件','F13_eedi'],'燃气罐试算':['12','—','引用与条件','F13_tank'],'造价估算':['1、13、14','—','造价估算','T01_13'],
'分季干舷':['6','—','总览','T01_6'],'港口吃水':['8','—','密度试算','T01_8'],'冬减主册':['7','—','配载比选','T01_7'],
'甲板下配货':['4、7','—','配载比选','T07_7'],'原桨敞水':['9','4','引用与条件','F11_openwater'],'起重覆盖':['3','—','引用与条件','F04_radius']}
bound={'总览':'C8:F29','工况平衡':'C8:F45','五舱配货':'B8:K23','稳性与开口':'B9:M43','航程调水':'B8:P71','配载比选':'A5:I61','推进能效':'C8:I37','续航与净空':'A5:I54','造价估算':'E8:I26','密度试算':'B8:L31'}
band(ref,3,'指标可按 01 或 09 表号筛选。源行含表头，引用与条件页为核准快照，改变原始载荷后按“核对”判断是否仍适用。')
head(ref,4,'量名|单位|方案|工况或里程|输入来源|原行或表号|原精度|显示值|01 表号|09 表号|11 单元格|图表 ID|复核状态|数据簿页或字段')
refs=[]
def entry(k,u,plan,cond,source,row,v,d,na,nb,addr,fig,sheet,status='源值引录'):
    a=addr+'!'+bound[addr] if addr in bound else addr
    if addr=='引用与条件':a+='!G'+str(len(refs)+5)
    refs.append([k,u,plan,cond,source,row,str(v),str(d),na,nb,a,fig,status,sheet])
for t,(na,nb,addr,fig) in mapping.items():
    for j,r in enumerate(records[t]):
        k,cond,method,v,d,u,p,row,fil,form,rev,category,field,tab=r
        if t=='调水网格' and not (k in ['已航','艉倾','修正 GM','压载水','不补水转艏倾里程'] and ('16000' in cond or '不补水' in k or '0.0 海里' in cond)):continue
        if t=='调水网格' and '不补水' not in k and not cond.endswith(' 0.0 海里') and not cond.endswith(' 16000.0 海里'):continue
        if t=='移液满载' and (k!='修正 GM' or float(v)!=ns['lowest']['GM_inertia']):continue
        if t=='开口与稳性' and ('CH2' not in cond or '满载出港' not in cond):continue
        if t=='常开风筒' and j>=8:continue
        if t=='甲板下配货' and '冬季减载配水' not in cond:continue
        if t=='港口吃水' and '满载出港' not in cond:continue
        if t=='增阻航程' and k not in ['时间比例','计划里程','增阻速度','补水']:continue
        if t=='两桨净空' and 'Original' not in cond:continue
        if t=='起重覆盖' and j>10:continue
        if not u or v in [None,'']:continue
        scenario={'配载比选':'08D 同法','型深限制':'08D 指定限高','常开风筒':'03D 常开风筒','开口与稳性':'CH2 失效','分季干舷':'载重线试算','港口吃水':'密度试算','能效方案':'能效取舍','燃气罐试算':'双燃料改型','冬减主册':'01 冬季','甲板下配货':'07 冬季','增阻航程':'增阻备料','移液满载':'08C 移液','调水网格':'航程网格'}.get(t,'原案')
        if t=='主案总览' and '增供' in k or t=='航程比较' and '调整供给' in cond:scenario='增阻备料'
        if '增阻' in cond or '增加' in cond or '增阻' in k:
            if scenario=='原案':scenario='原油量增阻'
        if t=='燃料预算' and '回归' in cond:scenario='回归尾长'
        if t in ['燃料预算','调水网格','港口吃水','冬减主册','甲板下配货','两桨净空','常开风筒','配载比选','型深限制','开口与稳性','移液满载','两舷积分','分季干舷']:addr='引用与条件'
        if t=='两舷积分' and 'CH2' in cond:scenario='CH2 失效'
        slot=addr
        if t=='四况主表':
            slot='总览!'+'CDEF'[scenarios.index(cond)]+str(11+j%7) if j%7<6 else '稳性与开口!H9:H16'
        if t=='增阻航程' and k=='补水':slot='引用与条件'
        if t=='五舱配货' and cond.startswith('CH'):
            c={'货量':'F','需求':'G','估计使用容积':'E','余量':'H','装满高度':'I','控制面毛容':'C','顶距':'J','扣除率':'D','积载因数':'C'}.get(k)
            if c:slot='五舱配货!'+c+str(17 if k=='积载因数' else (18 if k in ['装满高度','顶距'] else 7)+int(cond[-1]))
        if t=='主案总览':slot=['总览!C10','工况平衡!C11:C16','总览!C8','总览!C25','总览!C11','引用与条件','总览!C14','总览!D9','总览!D14','续航与净空!A51','总览!F26','总览!C26','续航与净空!D12','续航与净空!D13','续航与净空!G37','总览!C27','总览!F27','续航与净空!F54','总览!F28'][j]
        if t=='推进服务点':
            srcCol={1:'C',2:'D',3:'E',6:'G',11:'H'}.get(j%19)
            slot='推进能效!'+srcCol+str(8+j//19) if srcCol else '引用与条件'
        if t=='主案总览' and j in [10,11,12,13,14]:na,nb,fig='1、9',('1、6' if j<=11 else '11、13'),('F11_power' if j<=11 else 'F12_range')
        if t=='主案总览' and j in [15,16]:na,nb,fig='1、10','—','F13_eedi'
        if t=='主案总览' and j in [17,18]:na,nb,fig='1、13','—','T01_13'
        if t=='能效计算':slot='推进能效!C'+str([16,19,21,23,24,25,26,29,30,31,32,33,27,28,35,34,37][j])
        if t=='增阻航程' and k in ['时间比例','计划里程','增阻速度']:
            slot='续航与净空!'+'ABC'[['时间比例','计划里程','增阻速度'].index(k)]+str(int(re.search(r'第(\d+)',row)[1])+15)
        entry(k,u,scenario,cond,'、'.join(Path(q).name for q in p.split('|')),row,v,d,na,nb,slot,fig,t,'本轮复算' if t=='主案总览' else '源值引录')
def extra(k,u,plan,cond,r,key,na,nb,addr,fig,digits=4):
    v=r[key];entry(k,u,plan,cond,r.p.name,'第%d行'%r.line,r.d[key],f'{v:,.{digits}f}',na,nb,addr,fig,key)
for r in [match(read('09B_DMAU同船方案比较'),label='MCR_dep_53400'),match(read('09C_推进负荷与功率上限'),code='B',phase=0,factor=1)]:
    a='09B' in r.p.name
    extra('满出服务航速','kn','09B 新桨' if a else '09C 联合 B','5.34 m 原配载' if a else 'B 案减货配水与新桨',r,'departure_kn' if a else 'vCSR','9','6','引用与条件','F11_props',3)
for key,label in [('a','转舵包络下界'),('c_plane','桨盘径向净距'),('c_radial','扫掠最小径向净距'),('x_aft','扩展艉界'),('x_fore','扩展艏界')]:
    extra(label,'m','原案','原桨 136 分段',prop0,key,'9','7','续航与净空!A41:I43','G03_stern')
for i,r in enumerate([fuel[1],fuel[4]]):
    extra('采用航速','kn',['原案','原油量增阻'][i],r['mode'],r,'speed','9','11','续航与净空!B'+str(12+i),'F12_range',6)
for i,r in enumerate(aft):
    extra('修正 GM','m','08D 同法',r['plan']+r['point'],r,'GM','4','—','配载比选!'+['C','F','D','G','E','H'][i]+'47','F10_plan',6)
for i,r in enumerate(floats):
    tip=r['艉吃水 m']+(r['艏吃水 m']-r['艉吃水 m'])*3.4/match(read('09_阻力参数'),工况='eq')['Lpp']-3.1576-prop0['D']/2
    entry('上尖浸深','m','原案',r['工况'],r.p.name,'第%d行'%r.line,tip,f'{tip:.3f}','9','7','续航与净空!F'+str(45+i),'G03_stern','四况主表','本轮复算')
for k,v,u,slot,a,b,f in [('五舱货量',x('总览','C8'),'t','总览!C8','1','—','T01_1'),('任务航速',14,'kn','推进能效!C8','1','5','T01_1'),('任务里程',dist,'海里','续航与净空!B5','1','10','T01_1'),('备料航速',fu['speed'],'kn','续航与净空!C5','1','10','F12_budget'),('围板顶预留',holds[0]['围板顶']-holds[0]['控制面'],'m','引用与条件','4','—','F06_capacity'),('固定辅机时主机降幅',maincut,'比例','续航与净空!B54','10','—','F13_eedi'),('中舵轴向间距',1366,'mm','续航与净空!C43','9','7','G03_stern'),('最低 GM 22 点',min(x('航程调水',f'P{i}') for i in range(8,30)),'m','续航与净空!B51','5','—','F07_trim')]:
    srcname,row={'任务航速':(doc['01'].name,'表 1 约 14 kn'),'任务里程':(doc['01'].name,'表 1 航程'),'备料航速':(fu.p.name,'第2行'),'中舵轴向间距':('03C 艉部详图','中舵轴向标注'),'围板顶预留':(holds[0].p.name,'第2行'),'固定辅机时主机降幅':(X.name,'推进能效 C27:C35'),'最低 GM 22 点':(X.name,'航程调水 P8:P29')}.get(k,(X.name,slot))
    entry(k,u,'原案','基准条件',srcname,row,v,f'{v:,.6f}',a,b,slot,f,'原案')
from 补充来源 import supplement
supplement(globals())
for j,r in enumerate(refs,5):
    line(ref,j,r,ht=max(39,16*max(math.ceil(sum(2 if ord(c)>127 else 1 for c in str(v))/(ref.column_dimensions[col(i)].width-3)) for i,v in enumerate(r,1))+6))
ref.auto_filter.ref='A4:N'+str(ref.max_row)
save(OUT/'引用与条件.csv',[x.value for x in ref[4]],refs)
save(OUT/'来源摘要.csv',['源文件','仓库内原相对路径','SHA256'],[[p.name,p.relative_to(ROOT).as_posix(),sha(p)] for p in sorted(used|{X,Y,statep,prog})])
wb.save(TMP/'附表.xlsx')
print('引用数',len(refs),flush=True)

# 只追加附表使用的工作表、样式和打印设置，原有单元格样式编号及关系不变。
wk='xl/workbook.xml';rels='xl/_rels/workbook.xml.rels';cts='[Content_Types].xml'
with zipfile.ZipFile(X) as z,zipfile.ZipFile(TMP/'附表.xlsx') as aa:
    xx=extract(z,[wk,rels,cts,sty,page(10),page(1),page(5)])
    st1=xx[sty];st2=ET.fromstring(aa.read(sty))
    offsets={}
    for k in ['fonts','fills','borders','numFmts','cellXfs']:
        dest=st1.find(xml+k);frm=st2.find(xml+k)
        offsets[k]=len(dest)
        if k=='numFmts':offsets[k]=max(int(e.get('numFmtId')) for e in dest)+1-164
        for node in frm:
            if k=='numFmts':node.set('numFmtId',str(int(node.get('numFmtId'))+offsets[k]))
            if k=='cellXfs':
                for ident in ['font','fill','border','numFmt']:
                    attr=ident+'Id'
                    if ident!='numFmt' or int(node.get(attr))>=164:node.set(attr,str(int(node.get(attr))+offsets[ident+'s']))
            dest.append(deepcopy(node))
        dest.set('count',str(len(dest)))
    names=ET.SubElement(xx[wk],xml+'definedNames')
    for j,sh in enumerate(wb,1):
        p=page(15+j)
        t=xx[p]=ET.fromstring(aa.read(page(j)))
        for c in t.findall('.//'+xml+'c'):
            if 's' in c.attrib:c.set('s',str(int(c.get('s'))+offsets['cellXfs']))
        rid='rIdV009'+str(j)
        ET.SubElement(xx[wk].find(xml+'sheets'),xml+'sheet',name=sh.title,sheetId=str(j+15),attrib={'{'+docrel+'}id':rid})
        ET.SubElement(xx[rels],xx[rels][0].tag,Type=docrel+'/worksheet',Target='/'+p,Id=rid)
        ET.SubElement(xx[cts],'{http://schemas.openxmlformats.org/package/2006/content-types}Override',PartName='/'+p,ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml')
        ET.SubElement(names,xml+'definedName',name='_xlnm.Print_Titles',localSheetId=str(j+14)).text="'"+sh.title+"'!$1:$"+str(4 if j==1 else 2)
    t=xx[page(10)]
    patch(t,'B5','贡献依据按课程分工列示')
    patch(t,'B15','现有提交材料未记录互评名次，表内顺序按分工排列。')
    patch(t,'B16','名次和本人确认保留空值。记录缺失不参与技术结果判定，原校验规则保留。')
    wrapstyle=styleclone(st1,cell(t,'D8').get('s'),wrap=True)
    for i,v in enumerate(['总体设计、主尺度及重量平衡、推进与供给、能效与费用、全组成果整合','技术规格、总布置、设备及视线、开盖和通风开口分析','船体型线、三维船型、静水力及艉部几何','舱容及液舱、逐舱载荷、完整稳性、航程调水和配载比选'],8):
        patch(t,'D'+str(i),v,style=wrapstyle)
        t.find('.//'+xml+'row[@r="'+str(i)+'"]').set('ht','50')
        for c in 'GH':
            a=c+str(i)
            orig=cell(t,a).findtext(xml+'f')
            expr=orig.replace('待评','未记录') if c=='G' else f'IF(G{i}="未记录","未记录",{orig})'
            patch(t,a,'未记录',expr)
    patch(t,'C13','未记录','IF(COUNTA(E8:F11)=0,"未记录",IF(COUNTIF(H8:H11,"齐全")=4,"四人记录齐全","记录不全"))')
    patch(xx[page(1)],'B2','33,500 DWT 散货船 V009 综合核算')
    patch(xx[page(1)],'B32','黄色栏可试算结构扣除和报价。未指定港口，港口输入及互评名次、本人确认保留空白。')
    patch(xx[page(1)],'B34','数据依据查“引用与条件”，同法端点查“配载比选”，供给、积分及四况浸深查“续航与净空”。')
    patch(xx[page(1)],'G19','　港口未指定，资料空缺不作通过判定')
    patch(xx[page(5)],'B5','港口未指定，输入留空')
    zipedit(X,TMP/A.name,xx)
print(TMP)
