"""从同版的设计计算原始表补足正文及答疑数字。"""
def supplement(ns):
    names=['read','entry','extra','match','x','fu','eedi','route','alternative','prop0','pwr','X','doc','y','ends','ns','holds','one']
    globals().update({k:ns[k] for k in names})
    def sourced(r,cond,plan,fields,na,nb,fig):
        for k,t,u in fields:
            extra(t,u,plan,cond,r,k,na,nb,'引用与条件',fig,6)
    for r in read('09_阻力参数'):
        sourced(r,r['工况'],'原桨几何',[('Lpp','垂线间长','m'),('B','型宽','m'),('D','型深','m'),('T','几何与平均吃水','m'),('L','水线长','m'),('cb','水线长方形系数','—'),('LR','模板尾长','m'),('lcb','浮心位置','%'),('w','伴流分数','—'),('t','推力减额分数','—')],'2、9','1、3','F11_resistance')
        if r['工况']=='eq':sourced(r,'正浮','原桨几何',[('Sa','附体湿面积','m²'),('At','方艉浸水面积','m²'),('Ab','球艏面积','m²'),('hb','球艏中心高','m'),('app_factor','附体形状因子','—'),('rho','密度','kg/m³'),('nu','运动黏度','m²/s'),('g','重力加速度','m/s²')],'2','2','F11_resistance')
    for r in pwr:
        if r['状态']=='at90':
            sourced(r,r['工况']+' at90','原案',[('required_EAR','Keller 需求','—'),('immersion','轴心浸深','m'),('margin','面积比余量','—'),('thrust_kN','推力','kN'),('static_Pa','轴心静压','Pa')],'9','8','T09_8')
        if r['工况']=='eq' and r['状态']=='at14':
            sourced(r,'设计正浮 14 kn','原案',[('V_m_s','航速','m/s'),('Fn','傅汝德数','—'),('Rn','雷诺数','—'),('KQ','转矩系数','—'),('PD_kW','桨吸收功率','kW'),('KT','推力系数','—')],'9','2、4','F11_openwater')
    for r in read('09_功率转速与扭矩上限'):
        sourced(r,r['id']+' '+r['constraint'],'原桨约束',[('maximum_kn','受限航速','kn'),('rpm','受限转速','r/min'),('brake_kW','受限功率','kW'),('engine_torque_kNm','主机扭矩','kN·m')],'9','6','T09_6')
    for r in read('01_双燃料能效边界'):
        sourced(r,r['scheme'],'双燃料改型',[('SMCR_kW','额定功率','kW'),('g_CO2_kWh','主机单位功排放','g CO₂/kWh'),('EEDI_gas_primary','燃气主燃料能效','g CO₂/(t·n mile)'),('margin','能效余量','g CO₂/(t·n mile)'),('if_50kW','辅机附加 50 kW','g CO₂/(t·n mile)'),('if_6pct','能耗增加 6%','g CO₂/(t·n mile)'),('gas90','服务点耗气','t'),('pilot90','引燃油','t'),('gas_tank','燃气舱','m³'),('md_tank','柴油舱','m³')],'12','—','T01_12')
    for r in read('01_气液燃料容量比'):
        sourced(r,r['plan'],'双燃料改型',[('LNG_m3','LNG 舱','m³'),('HFO_m3','重油舱','m³'),('MDO_m3','柴油舱','m³'),('fDFgas_raw','可用比例','—')],'12','—','F13_tank')
    for r in eedi:
        if r['输入输出'] in ['pme','pae','csr_factor','if_csr','needed_me_reduction']:
            extra(r['输入输出'],{'pme':'kW','pae':'kW','if_csr':'g CO₂/(t·n mile)'}.get(r['输入输出'],'比例'),'原案及修正试算','固定参考航速',r,'数值','10','—','推进能效!C16:C37','F13_eedi',6)
    for r in read('01_能效与航速取舍'):
        if not r['csr']=='True' and .19<r['reduction_required']<.2:
            extra('主机单位功排放还需降幅','比例','减阻降功率',str(r['power'])+' kW',r,'reduction_required','11','—','引用与条件','F13_eedi',6)
    for r in read('09_增阻10%配载备选衡准'):
        if r['情景']=='normal':
            sourced(r,r['工况']+' 方向 '+str(r['方向']),'增阻备料独立稳性',[('进水角','下浸角','°'),('GM0','独立修正 GM','m'),('仅正常关闭b比a','气象 b/a','—')],'—','13','T09_13')
    for k,u in [('hfo_98','t'),('hfo_arr','t'),('mdo_98','t'),('mdo_arr','t'),('mdo_spare','t'),('hfo_spare','t'),('hours','h'),('days','d')]:
        extra(k,u,'原案','13.90 kn 备料',fu,k,'1、9','10','续航与净空!A5:I9','F12_budget',6)
    growth=0
    for r in alternative:
        k=r['分项']
        if k not in ['speed','days','hours','hfo_dep','mdo_dep','freshwater_dep']:continue
        u={'speed':'kn','days':'d','hours':'h'}.get(k,'t')
        extra(k,u,'增阻备料','CH3 等重减货',r,'增阻10%备选','9','12','引用与条件','F12_budget',6)
        if u=='t':
            delta=r['增阻10%备选']-r['原方案'];growth+=delta
            entry(k+' 增量','t','增阻备料','备选−原案',r.p.name,'第%d行'%r.line,delta,f'{delta:.2f}','9','12','引用与条件','F12_budget',k,'本轮复算')
    row=one(r for r in ns['ns']['altload'] if r['编号']=='CH3')
    extra('CH3 装货','t','增阻备料','等重减货',row,'重量t','9','12','引用与条件','F12_budget',6)
    entry('其他载荷净增','t','增阻备料','减货扣除三项增装',alternative[0].p.name,'第9、19、22行和 CH3 差额',ns['ns']['diffcargo']-growth,f"{ns['ns']['diffcargo']-growth:.2f}",'9','12','引用与条件','F12_budget','供给增量','本轮复算')
    for r in route:
        for key,label,u in [('GM','节点 GM','m'),('largest_service_fraction','最大服务舱装载率','比例')]:
            extra(label,u,'增阻备料','时间比例 '+r.d['phase'],r,key,'9','13','续航与净空!I'+str(r.line+15) if key!='GM' else '引用与条件','F12_integration',6)
    for k,v,u,addr,lbl,n1,n2,fig in [('CSR 比例',x('推进能效','C17'),'比例','推进能效!C17','原案','1、9','1','F11_power'),('持续服务功率',x('推进能效','C18'),'kW','推进能效!C18','原案','1、9','6','F11_power'),('BC-A 隔舱货量',x('专项装载','C22'),'t','专项装载!C22','专项隔舱','5','—','T08_17'),('夏季余量',x('总览','C17')*1000,'mm','总览!C17','计两楼','6','—','T01_6'),('船中吃水',x('工况平衡','C42'),'m','工况平衡!C42','满载出港','6','1','T01_6'),('WBT5P',x('液舱分配','N49'),'t','液舱分配!N49','满载抵港','5','—','F07_trim'),('WBT5S',x('液舱分配','N50'),'t','液舱分配!N50','满载抵港','5','—','F07_trim'),('其他航次载荷',sum(x('工况平衡','C'+str(j)) for j in range(13,17)),'t','工况平衡!C13:C16','满载出港','4','—','F02_balance')]:
        entry(k,u,lbl,'原簿及单位换算',X.name,addr,v,f'{v:,.6f}',n1,n2,addr,fig,'原簿','本轮复算')
    for j in range(22,26):
        v=x('造价估算','I'+str(j))/10000
        entry(['直接成本','间接费','预备费','估算建造成本'][j-22],'万元','基准造价','未舍入金额÷10,000',X.name,'造价估算!I'+str(j),v,f'{v:,.2f}','13、14','—','续航与净空!'+'CDEF'[j-22]+'54','T01_13','造价估算','本轮复算')
    for r in read('01_密度两端加密检查'):
        if r['name']=='满载出港':sourced(r,'满出 '+str(r['rho']),'88 与 128 分段',[('AP88_128','艉吃水差','m'),('FP88_128','艏吃水差','m')],'8','—','T01_8')
