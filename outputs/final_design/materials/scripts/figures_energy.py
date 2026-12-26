"""续航、动力改型、成本与季节边界。"""
from figures import *

def props():
    d=get('09B_两桨净空')
    diam=d[d.grid==d.grid.max()].set_index('design').D
    s=get('09_服务');s=s[s.工况=='dep'].set_index('状态')
    b=get('09B_新桨增阻供给');b=b[(b['case']=='dep')&(b.ratio==1)].iloc[0]
    c=get('09C_推进负荷');c=c[(c.code=='B')&(c.phase==0)&(c.factor==1)].iloc[0]
    u=pd.DataFrame({'方案':['原桨主案','09B 新桨','09C 联合 B'],'输入条件':['原配货、原供给','常规装货、新桨','重配货、增供给、新桨'],
        '桨径 m':[diam.Original,diam.MCR_dep_53400,diam.MCR_dep_53400],'满出服务航速 kn':[s.loc['at90','speed_kn'],b.v90,c.vCSR],
        '14 kn 主机功率 kW':[s.loc['at14','PB_kW'],b.P14,c.P14]})
    rows=[[a,mode,f'{dia:.4f}',f'{speed:.3f}',f'{power:,.2f}'] for a,mode,dia,speed,power in u.itertuples(index=False,name=None)]
    save('F11_props','原桨、新桨与联合配载的服务点','A07','09 表7、09B、09C','09B_两桨净空 09_服务 09B_新桨增阻供给 09C_推进负荷',
        '原桨取 dep 的 at90 和 at14，新桨取 dep 且 ratio = 1，联合 B 取 phase = 0 且 factor = 1','均为满载出港、无持续增阻。联合方案同时调整配载，不能把全部航速差归因于桨径',u,
        lambda:table(['方案','输入条件','桨径（m）','航速（kn）','14 kn 功率（kW）'],rows,[.17,.305,.14,.157,.228],
            '服务航速按 6,255 kW 求解，右列为 14 kn 需求功率。联合 B 同时调整了配载和供给。',[1],fs=13.8))

def f12():
    d=get('09_续航').set_index('mode')
    s=get('09_增阻10%配载备选供').set_index('分项')
    r=get('09_增阻10%配载备选航').sort_values('phase')
    assert len(r)==21 and r.phase.min()==0 and r.phase.max()==1
    target=d.loc['设计预算','loaded_hfo_range_nm']
    speed=s.loc['speed','增阻10%备选']
    x=r.phase.to_numpy()
    v=r.R10_kn.to_numpy()
    pieces=(v[1:]+v[:-1])/2*np.diff(x)*target/speed
    out=[d.loc[k,'loaded_hfo_range_nm'] for k in ['出港CSR','出港阻力增加10%']]+[pieces.sum()]
    names=['出港状态折算','持续增阻 10% 折算','调整供给后沿程积分']
    q=pd.DataFrame({'口径':names,'基准 海里':target,'估算 海里':out,'相对目标 海里':np.array(out)-target,
        '预算航速 kn':[s.loc['speed','原方案']]*2+[speed]})
    def ranges():
        f,a=chart('距 16,000 海里目标的差值（海里）',box=(.303,.22,.646,.608),grid='x',
                  note=f"原案按 {s.loc['speed','原方案']:.2f} kn 备料，增阻备选按 {speed:.2f} kn 备料。前两行为重油折算。")
        a.set_xlim(-570,283);a.set_ylim(-.5,2.5);a.set_xticks([-500,-400,-300,-200,-100,0,100,200])
        a.axvline(0,color=RED,lw=1.75,ls='--')
        txt(a,0,2.79,f'{target:,.0f} 海里',RED,14,b=True)
        for j,val in enumerate(out):
            dx=val-target
            a.hlines(2-j,-570,283,color=GRID,lw=.65)
            a.scatter(dx,2-j,s=127,marker=MARK[j],color=COL[j],zorder=5)
            txt(a,dx+30,2-j,f'{val:,.0f}',COL[j],17.5,'left',True)
        a.set_yticks([2,1,0],names,fontsize=14.2,color=INK)
        a.spines['left'].set_visible(False)
        return f
    save('F12_range','三种供给条件下的 16,000 海里航程估算','P11','09 表10～13','09_续航 09_增阻10%配载备选供 09_增阻10%配载备选航',
        '出港 CSR、出港阻力增加 10% 取 loaded_hfo_range_nm。备选按 21 点 R10_kn 对 phase 梯形积分乘以 16000 / 13.45 小时',
        '点旁标明估算总航程，横轴为相对目标差值。备选沿程各段数据见 F12_integration',q,ranges)
    r['本段海里']=np.r_[0,pieces];r['累计海里']=r.本段海里.cumsum()
    def integrate():
        f,a=chart('预算航时进度（%）','持续增阻 10% 航速（kn）',box=(.148,.223,.799,.678),
            note=f'以 {speed:.2f} kn 备料，按 {target/speed:,.2f} 小时预算航时积分，预计行驶 {out[-1]:,.2f} 海里。')
        line(a,r.phase*100,r.R10_kn,0,'沿程速度',1)
        a.axhline(speed,ls='--',color=RED,lw=1.8)
        a.set_xlim(0,100)
        a.set_ylim(min(speed,min(v))-.026,max(speed,max(v))+.019)
        txt(a,2,speed-.011,'预算航速',RED,12.4,'left')
        return f
    save('F12_integration','增阻备选的 21 点航速与沿程积分','P11','09 表13','09_增阻10%配载备选供 09_增阻10%配载备选航',
        '分段海里 = 相邻 R10_kn 均值 × 航时进度差 × 预算总小时','该曲线仅含调整供给后的沿程情景，budget_nm 为计划值',r,integrate)
    keys=['speed','days','hfo_dep','mdo_dep','freshwater_dep']
    names2=['预算航速（kn）','航行时间（d）','重油（t）','柴油（t）','生活淡水（t）','其余航次载荷（t）','CH3 货量（t）']
    u=s.loc[keys].copy()
    # 供给预算表未列滑油、给养的增量。两套载荷表按编号分开汇总。
    main=get('08_四工');main=main[main.工况=='满载出港'].set_index('舱或项目')
    alt=get('09_增阻10%配载备选载荷');alt=alt[alt.状态=='增阻备选出港'].set_index('编号')
    u.loc['其余航次载荷']=[main[~main.组别.isin(['空船','散货','重油','柴油'])].重量t.sum()-u.loc['freshwater_dep','原方案'],
                           alt[~alt.组别.isin(['lightship','solid_cargo','heavy_fuel','diesel'])].重量t.sum()-u.loc['freshwater_dep','增阻10%备选']]
    u.loc['CH3']=[main.loc['CH3','重量t'],alt.loc['CH3','重量t']]
    u['差额']=u.iloc[:,1]-u.iloc[:,0]
    delta=u.差额.iloc[2:-1].sum()
    assert abs(delta+u.loc['CH3','差额'])<1e-7
    rows=[[names2[i],f'{a:,.2f}',f'{b:,.2f}',f'{c:+.2f}'.replace('-','−')] for i,(a,b,c) in enumerate(u.itertuples(index=False,name=None))]
    save('F12_budget','原案与持续增阻备选的出港供给','P11','09 表10～13','09_增阻10%配载备选供 08_四工 09_增阻10%配载备选载荷','分别核对满载出港和增阻备选出港，其余航次载荷含滑油及给养，供给差额取未舍入值汇总','从 CH3 减等重货物，出港载重量保持 33,500 t',u.reset_index(),
        lambda:table(['预算项目','原案','增阻 10% 备选','增减量'],rows,[.32,.21,.26,.21],
            f'备选共增加供给 {delta:.2f} t，CH3 等重减货，出港载重量仍为 33,500 t。',fs=15))

def f13():
    e=get('01_能效计').set_index('输入输出').数值
    d=get('01_能效与');d=d[~d.csr]
    specs=[(6950,1,1),(4355.9,1,1),(6119.6,.9,1),(6119.6,.9,.75)]
    rows=[]
    for pow_,rf,cf in specs:
        r=d[np.isclose(d.power,pow_,rtol=0,atol=.05)&np.isclose(d.resistance_factor,rf)&np.isclose(d.main_CO2_factor,cf)]
        assert len(r)==1
        rows.append(r.iloc[0])
    q=pd.DataFrame(rows).reset_index(drop=True)
    q['情景']=['现有配置','仅降额定功率','减阻 10% 并降功率','再降主机单位功排放 25%']
    q['EEDI比较值']=e.required
    assert np.isclose(q.EEDI.iloc[0],e.attained)
    def eedi():
        f,a=chart(box=(.029,.189,.942,.664),grid=None,note=f'比较值 {e.required:.4f} g CO₂/(t·n mile)　·　主案参考航速 {e.Vref:.4f} kn（75% MCR）')
        a.set_axis_off();a.set_xlim(0,100);a.set_ylim(-.58,4.05)
        for x,name,align in [(1,'方案','left'),(40,'额定功率（kW）','center'),(59,'满出航速（kn）','center'),(85,'EEDI','center')]:
            txt(a,x,3.83,name,NOTE,13.4,align,True)
        a.axhspan(2.54,3.46,color=PALE)
        a.axhline(2.5,color=GRID,lw=1.4)
        scale=lambda v:70+(v-4)*8.55
        r=scale(e.required)
        a.vlines(r,-.44,3.48,color=RED,lw=1.8,ls='--')
        for i,t in q.iterrows():
            y=3-i
            color=BLUE if not i else NOTE
            txt(a,1,y,t.情景,color,14.2,'left',not i)
            txt(a,40,y,f'{t.power:,.0f}',color,15,b=not i)
            txt(a,59,y,f'{t.Vservice:.3f}',color,15,b=not i)
            x=scale(t.EEDI)
            a.hlines(y,r,x,color=COL[i],lw=2.1)
            a.scatter(x,y,s=82,color=COL[i],marker=MARK[i],zorder=5)
            txt(a,x+1.5 if x>=r-.001 else x-1.5,y,f'{t.EEDI:.4f}',COL[i],14.2,'left' if x>=r-.001 else 'right',True,bbox=dict(fc=PALE if i==0 else 'white',ec='none',pad=.35))
        f.text(.039,.114,'后三行为假设情景。仅降功率方案低于推进功率初筛值。',fontsize=12.5,color=NOTE)
        return f
    save('F13_eedi','现有配置与三种改型试算的航速及能效','P12','01 表10～12','01_能效计 01_能效与',
        'csr 为 False，按额定功率、减阻系数与主机单位功排放系数选取四行。航速为满载出港 Vservice',
        'EEDI 单位 g CO₂/(t·n mile)，红虚线为比较值。meets_line 是推进功率筛查，后三项均为假设',q,eedi)
    geom=get('01_低温罐几何');geom=geom[geom.dia==8.5]
    m=get('01B_占舱');m=m[(m.basis=='D以下') & (m.fraction==.05)].sort_values('excluded_m3').copy()
    tanks=get('01B_双燃料罐')
    volume=tanks[(tanks.diameter_internal==8.5)&(tanks.plate_mm==16)].pair_outer_m3.item()
    m['计两只罐体16毫米壳体']=np.isclose(m.excluded_m3,volume,rtol=0,atol=1e-7)
    shell=int(np.flatnonzero(m['计两只罐体16毫米壳体']).item())+1
    m['罐径 m']=geom.dia.iloc[0];m['每侧宽 m']=geom.B_strip.iloc[0]
    m['可配货上限 t']=m.cargo_t-m.remove_t
    rows=[[f'{r.excluded_m3:,.0f}',f'{r.budget_m3:,.0f}',f'{r.remove_t:,.0f}',f"{r['可配货上限 t']:,.0f}"] for _,r in m.iterrows()]
    save('F13_tank','双燃料气罐的空间要求与装货量试算','A08','01 §7.2、01B','01_低温罐几何 01B_占舱 01B_双燃料罐',
        '几何试算取 8.5 m 内径，16 mm 壁厚的两罐外包容积。占舱假设取型深以下、5% 扣除，按 01B 专项基准货量减去最低减货量',
        '两种筛查分别给出。占舱假设不是罐体实测容积，尚需结合气罐重量和每舱几何限制重算',m,
        lambda:table(['假设占舱（m³）','预算净容（m³）','至少减货（t）','剩余货量上限（t）'],rows,[.242,.26,.227,.271],
            f'每侧余宽 {geom.B_strip.iloc[0]:.2f} m，试算罐径 {geom.dia.iloc[0]:.1f} m。红行计两罐壳体，01B 型深以下基准货量 {m.cargo_t.iloc[0]:,.0f} t。',[shell],fs=14.5))

def f14():
    d=get('01_成本');s=get('01_能效计').set_index('输入输出').数值
    q=d[d.类别!='总计'].groupby('类别').估算金额元.sum().sort_values(ascending=False)
    total=q.sum();assert abs(total-d[d.类别=='总计'].估算金额元.item())<1e-5
    vals=q/10000
    def cost():
        f,a=chart('建造成本（万元人民币）',box=(.119,.194,.828,.667),grid='x')
        a.barh(np.arange(len(vals)),vals,height=.59,color=[BLUE]*3+['#7398AE']*5)
        a.set_yticks(np.arange(len(vals)),vals.index,fontsize=14.6,color=INK)
        a.set_xlim(0,4550);a.set_ylim(len(vals)-.4,-.63);thousands(a.xaxis)
        a.set_xticks(range(0,4500,1000))
        for i,v in enumerate(vals):txt(a,v+65,i,f'{v:,.2f}',INK,14,'left',i<3)
        f.text(.127,.919,f'合计  {total/10000:,.2f} 万元',color=RED,weight='bold',fontsize=18)
        f.text(.927,.919,f'{total/s.cap:,.0f} 元 / DWT',ha='right',color=BLUE,weight='bold',fontsize=17)
        return f
    srcdata=q.reset_index();srcdata['金额 万元']=vals.to_numpy();srcdata['合计元']=total;srcdata['单位造价 元/DWT']=total/s.cap
    save('F14_cost','基准船型的分项成本与单位造价','P13','01 图4、表13～14','01_成本 01_能效计',
        '去除总计行，按类别求和后除以 10,000，单位造价以元计总额除以载重量','间接和预备各计一次，课程估算不含融资、税费、利润和能效改型',srcdata,cost)

def f15():
    d=get('01_分季')
    labels={'both':'两楼计入','foc':'仅计艏楼','none':'均不计入'}
    q=d[d['case'].isin(CASES[:2])].copy()
    q['夏季余量 mm']=q.summer_margin*1000
    q['夏季船中上限 m']=q.amidships+q.summer_margin
    def season():
        f,a=chart('船中夏季余量（mm）',box=(.196,.208,.758,.647),grid='x')
        a.axvline(0,color=NOTE,lw=1.35)
        for j,k in enumerate(CASES[:2]):
            g=q[q['case']==k].set_index('credit').loc[list(labels)]
            y=np.arange(3)+.38*(j-.5)
            a.barh(y,g['夏季余量 mm'],height=.345,color=COL[j],label=k)
            for y0,v in zip(y,g['夏季余量 mm']):
                txt(a,v+5*np.sign(v),y0,f'{v:+.2f}'.replace('-','−'),COL[j],13.3,'left' if v>0 else 'right',True)
        a.set_yticks(range(3),list(labels.values()),color=INK)
        a.set_ylim(2.6,-.6);a.set_xlim(-277,112);leg(a,2)
        return f
    save('F15_season','楼体计入方式与满载船中夏季余量','A04','01 表6','01_分季','两种满载端点按 credit 分列，夏季余量由 summer_margin 未舍入值换算成 mm','船中余量与港口艏艉吃水限制分开',q,season)
    z=get('01_不同')
    z=z[(z.方案=='主方案')&(z.状态=='满载出港')].sort_values('外水密度 t每立方米')
    def density():
        f,a=chart('外水密度（t/m³）','满载出港吃水（m）')
        for j,k in enumerate(['艉垂线吃水 m','艏垂线吃水 m']):
            x=z['外水密度 t每立方米'].values;y=z[k].values
            line(a,x,y,j,k[:-2],1)
            for i,align in [(0,'left'),(-1,'right')]:
                txt(a,x[i],y[i]+.048,f'{y[i]:.3f} m',COL[j],13.8,align,True)
        a.set_xlim(.999,1.026);a.set_ylim(10,10.675)
        a.set_xticks(x);a.xaxis.set_major_formatter(ticker.StrMethodFormatter('{x:.3f}'))
        leg(a,2)
        return f
    save('F15_density','外水密度对满载出港艏艉吃水的影响','A04','01 表8','01_不同','方案为主方案，状态为满载出港，按外水密度升序','两端吃水单位 m，实际港口限值与附体最深点另查',z,density)
    w=get('01_冬季');z2=get('07_不计')
    w=w[w.remove==1050].copy()
    z2=z2[(z2.option=='冬季减载配水')&z2.phase.isin([0,1])].copy()
    base=get('08_航程')
    endpoints=base[(base['case']=='loaded')&base.phase.isin([0,1])].sort_values('phase')
    tab=pd.DataFrame({'方案':['01 冬季减载']*2+['07 型深受限']*2,'状态':list(w.stage)+CASES[:2],
        '货量 t':[*w.cargo,*z2.cargo],'补水 t':[*endpoints.ballast_t,*z2.WBT5_t],'艉倾 m':[*w.trim,*z2.trim],
        '冬季余量 mm':np.r_[w.winter_margin,z2.winter_margin]*1000})
    rows=[[a,b,f'{d:,.0f}',f'{e:+.3f}',f'{f:+.2f}'] for a,b,c,d,e,f in tab.itertuples(index=False,name=None)]
    save('F15_winter','同减载 1,050 t 时的两套冬季配水','A04','01 表7、07 表7','01_冬季 07_不计 08_航程',
        '01 筛选 remove 为 1050，07 筛选冬季减载配水的 0 和 1 端点，分别取各自冬季余量',
        '01 抵港按主案补水 1,530 t，07 型深受限方案抵港补水 820 t，配货和水量分别核算',tab,
        lambda:table(['试算来源','工况','补水（t）','艉倾（m）','冬季余量（mm）'],rows,[.224,.184,.169,.173,.25],
        '两案均减载 1,050 t。01 按主案补水，07 同时限定货面上界并重配五舱。',fs=14.5))
