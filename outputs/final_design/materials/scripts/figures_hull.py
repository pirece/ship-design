"""船型、静水力、甲板及机舱设备、舱容补图。"""
from figures import *

def f01():
    d=get('04_艏')
    rows=[]
    for k,t in d.groupby('seam',sort=False):
        v=t.set_index('version')
        assert all(v.valid_samples==1999)
        rows.append([k,'1,999',f'{v.max_angle_deg.B2:.2f}°',f"{v.max_angle_deg['B3 v002']:.3f}°"])
    save('F01_seams','艏部两道接缝的最大法向夹角','P02','01 表2、06 表2','04_艏','按 version、seam 配对，角度单位为度','B2 仅作原接缝对照，B3 v002 为光顺后船型',d,
         lambda:table(['接缝','有效样点 / 缝','B2 原始','B3 v002 光顺后'],rows,[.33,.19,.2,.28],'同一接缝按有效样点取最大法向夹角'))
    d=get('04_三向')
    for k,code,label in [('stations','body','横剖线'),('WL','waterlines','半宽水线'),('buttocks','profile','纵剖线')]:
        u=d[d.族==k].sort_values(['剖切面','线段','序号'])
        def plot():
            body=k=='stations'
            f,a=chart('距中线（m）' if body else '距艉垂线 AP（m）','半宽（m）' if k=='WL' else '距基线（m）',
                      box=(.107,.205,.853,.705) if body else (.103,.34,.866,.55),h=6.55 if body else 3.7)
            for (v,_),q in u.groupby(['剖切面','线段']):
                x=q['x AP m']
                y=-q['y 左正m']
                z=q['z BL m']
                if body:x=y*(1 if v>=169.721/2 else -1)
                a.plot(x,y if k=='WL' else z,lw=1 if body else .9,color=BLUE)
            a.set_aspect('equal','box')
            a.grid(axis='both',lw=.6)
            if body:
                a.axvline(0,lw=1.1,color=NOTE)
                a.set_xlim(-15,15);a.set_ylim(0,16)
                a.set_xticks(np.arange(-14,15,3.5),['14','10.5','7','3.5','0','3.5','7','10.5','14'])
                txt(a,-7,16.95,'艉部',NOTE,13);txt(a,7,16.95,'艏部',NOTE,13)
            else:
                a.set_xlim(-5,176);a.set_ylim(0,16);a.set_yticks([0,7,14])
            return f
        save('F01_'+code,'有序坐标复绘'+label,'P02','06 图2','04_三向',f'族 {k}，剖切面及线段分别分组，按序号连线，坐标单位 m','各段保持断开，横剖按半船长分艏艉，原正式图见 G04',u,plot)

def f02():
    raw=get('08_四工')
    d=raw[raw.工况=='满载出港'].groupby('组别',sort=False)['重量t'].sum()
    light=d['空船'];total=d.sum();cargo=d['散货'];dwt=total-light
    l=get('01_空船').groupby('分组')['重量 t'].sum()
    assert abs(l.sum()-light)<1e-6
    t=pd.DataFrame({'组别':['空船','载重量','排水量','货物','其他载荷','WH','WM','WO','margin'],
        '重量 t':[light,dwt,total,cargo,dwt-cargo,*[l[k] for k in ['WH','WM','WO','margin']]]})
    def plot():
        f,a=chart(box=(.028,.18,.944,.74),grid=None,h=4.35,note='空船包含设备及 2% 余量，货物已计入载重量。')
        a.set_axis_off()
        for j,(names,vals) in enumerate([(['空船','载重量','满载出港排水量'],[light,dwt,total]),(['散货','其他载荷','载重量'],[cargo,dwt-cargo,dwt])]):
            y=.79-j*.51
            for i,(n,w) in enumerate(zip(names,vals)):
                x=.143+.355*i
                txt(a,x,y+.071,n,NOTE,14.3)
                txt(a,x,y-.098,f'{w:,.2f} t',RED if i==2 else BLUE,20,b=True)
                if i<2:txt(a,x+.176,y-.087,['+','='][i],NOTE,20)
        a.axhline(.505,color=GRID,lw=1.35)
        a.set(xlim=(0,1),ylim=(0,1))
        return f
    save('F02_balance','空船、载重量与满载出港排水量','P03','01 表3','01_空船 08_四工','四组空船重量汇总，按满载出港组别合计，单位 t','货物与其他载荷共同组成载重量',t,plot)
    q=raw.groupby('工况',sort=False)[['重量t','x矩tm','y矩tm','z矩tm','自由液面矩tm']].sum()
    for axis,letter in zip('xyz',['LCG','TCG','KG']):q[letter]=q[axis+'矩tm']/q['重量t']
    rows=[[k,f'{r.重量t:,.2f}',f'{r.LCG:.3f}',f'{r.TCG:.5f}',f'{r.KG:.3f}',f'{r.自由液面矩tm:,.2f}'] for k,r in q.iterrows()]
    save('F02_moments','四况重量、三向重心与自由液面矩','P03 P08','01 §3、08 表1','08_四工','186 条载荷分组求和，三向矩分别除以各工况总质量','LCG 自 AP 向艏，TCG 左正，KG 从 BL 向上',q.reset_index(),
         lambda:table(['工况','总重（t）','LCG（m）','TCG（m）','KG（m）','液面矩（t·m）'],rows,[.15,.19,.15,.17,.14,.2],'重心基准为艉垂线、船中纵剖面和基线，横向取左舷为正。',fs=14))

def f03():
    d=get('06_正浮').sort_values('T');z=get('06_原生')
    assert len(d)==55 and len(z)==11
    q=get('08_四况');target=q[(q.工况=='满载出港')&(q.分段参数==128)]['排水量 t'].item()
    t=np.interp(target,d.delta,d['T'])
    p=np.interp(t,d['T'],d.tpc)
    a0=d.iloc[np.searchsorted(d.delta,target)-1];a1=d.iloc[np.searchsorted(d.delta,target)]
    def plot():
        f,a=chart('正浮吃水 T（m）','排水量（t）',box=(.148,.205,.802,.72))
        line(a,d['T'],d.delta,0,'正浮表',1,lw=2.2);thousands(a.yaxis)
        a.set_xlim(2,10.7);a.set_ylim(0,47100)
        a.vlines(t,0,target,color=RED,ls='--',lw=1.5)
        a.scatter([t],[target],s=88,c=RED,zorder=5)
        a.annotate(f'{target:,.2f} t  ·  {t:.5f} m',xy=(t,target),xytext=(4.8,42700),
                   ha='center',va='center',color=RED,weight='bold',fontsize=16,arrowprops=dict(arrowstyle='-',color=RED,lw=1.3))
        txt(a,4.8,38200,f'TPC  {p:.3f} t/cm',NOTE,14)
        for j,(name,r) in enumerate([('下邻点',a0),('上邻点',a1)]):
            txt(a,6.3,10400-j*4300,f"{name}    {r['T']:.2f} m     {r.delta:,.0f} t",INK,13,'left')
        return f
    data=d.copy()
    data['类别']='原表'
    data=pd.concat([data,pd.DataFrame([{'类别':'插值点','T':t,'delta':target,'tpc':p}])],ignore_index=True)
    save('F03_displacement','正浮排水量与设计吃水插值','P03 A01','01 表2、06 图3','06_正浮 08_四况','55 个非等距吃水点，按满载出港排水量对相邻两点做线性插值','历史原生表，T 单位 m，排水量单位 t，TPC 单位 t/cm。横倾和纵倾另核',data,plot)
    u=data[data['T'].between(a0['T'],a1['T'])].sort_values('T')
    rows=[[k,f"{r['T']:.5f}",f'{r.delta:,.3f}',f'{r.tpc:.3f}'] for k,(_,r) in zip(['下邻点','设计点','上邻点'],u.iterrows())]
    save('F03_interp','设计点与插值邻点','P03 A01','06 表3～4','06_正浮 08_四况','相邻两点分别内插 T 与 TPC','静水力正浮，独立三角面积分结果另核',u,
         lambda:table(['记录','正浮 T（m）','排水量（t）','TPC（t/cm）'],rows,[.2,.26,.28,.26],'正浮设计点与实际满载出港采用相同的排水量。',[2]))
    def delta():
        f,a=chart('正浮吃水 T（m）','积分值 − 原生值（t）',box=(.139,.205,.817,.727))
        zero(a);a.scatter(z['T'],z.delta_t,color=BLUE,s=53)
        w=z.iloc[np.argmax(z.delta_t.abs())]
        a.annotate(f'最大绝对差 {abs(w.delta_t):.3f} t',xy=(w['T'],w.delta_t),xytext=(3.6,-.97),
                   color=RED,fontsize=15,arrowprops=dict(arrowstyle='-',color=RED))
        a.set_ylim(-1.15,.22)
        return f
    save('F03_validation','11 个吃水的排水量差值','P03 A01','06 表5','06_原生','delta_t = int_t − native_t，单位 t','同一船壳的积分与历史原生记录对照',z,delta)
    for col,label,unit,ref in [('lcb','浮心距 AP','m',3),('lcf','漂心距 AP','m',3),('kmt','横稳心距 BL','m',3),('tpc','每厘米吃水吨数','t/cm',4),('mct','每厘米纵倾力矩','t·m/cm',4)]:
        def curve():
            f,a=chart('正浮吃水 T（m）',f'{label}（{unit}）',box=(.14,.194,.818,.725))
            line(a,d['T'],d[col],0,label,1,lw=2.3)
            a.set_xlim(2,10.65)
            value=np.interp(t,d['T'],d[col])
            a.scatter(t,value,color=RED,s=79,zorder=4)
            a.annotate(f'{value:.3f} {unit}',xy=(t,value),xytext=(-18,82 if col in ('lcb','lcf','kmt') else -91),
                       textcoords='offset points',ha='right',color=RED,weight='bold',arrowprops=dict(arrowstyle='-',color=RED))
            return f
        save('F03_'+col,label+'随吃水变化','A01',f'06 图{ref}','06_正浮 08_四况',f'T 与 {col}，原表 55 点，单位 {unit}','红点为设计正浮插值，横稳心高度与装载后初稳性高度需区分',data[['T','类别',col]].assign(**{col:np.interp(data['T'],d['T'],d[col])}),curve)

def f04():
    d=get('02_起').merge(get('02C_起'),on=['name','x'])
    d['抬臂20度幅度 m']=d.rigid_length*np.cos(np.radians(20))
    d['名义余量 m']=d.radius-d.required_hold
    rows=[[r['name'],r.holds.replace("'",'').strip('[]').replace(', ',' / '),f'{r.required_rim:.2f}',f'{r.required_hold:.2f}',f"{r['名义余量 m']:.2f}"] for _,r in d.iterrows()]
    save('F04_radius','四台起重机的名义覆盖与舱界余量','P04','02 表3～4','02_起 02C_起','以回转中心至舱界的最远距离核名义幅度，长度均以 m 计','20° 仅核舱口覆盖，额定起重量与幅度需结合厂家曲线复核',d,
        lambda:table(['吊机','相邻舱','最远舱口（m）','最远舱界（m）','名义余量（m）'],rows,[.114,.209,.214,.232,.231],
        f"名义幅度 {d.radius.iloc[0]:.0f} m　·　收臂投影 {d.stowed_proj_m.iloc[0]:.3f} m　·　抬臂 20° 水平幅度 {d['抬臂20度幅度 m'].iloc[0]:.3f} m",[3],fs=14.6))
    c=get('开盖干')
    rows=[[r.舱号,r.干涉吊机,str(r['含凸缘首碰角deg']),f'{r.错序中缝最小mm:.2f}',f"{r['抬臂20度净距下界m']:.3f}"] for _,r in c.iterrows()]
    save('F04_hatches','开盖时的吊臂干涉与中缝净空','P04 A02','02 附表A1','开盖干','V008 开盖干涉表，按货舱保留实际组合','抬臂 20° 为几何核算状态，不能推定同姿态覆盖舱角',c,
        lambda:table(['货舱','干涉吊机','首碰角（°）','错序中缝（mm）','抬臂净距（m）'],rows,[.12,.209,.19,.26,.221],
            f'CH1 同步中缝 {c.同步中缝最小mm.iloc[0]:.2f} mm，需错序。CH3 开盖须联查两台吊臂。',[3],fs=15))

def f05():
    d=get('02_电');check=get('浮态视')
    capacity=d[d.运行台数==2].额定kW.iloc[0]
    assert all(d.合计kW==check.set_index('检查项目').loc[d.状态,'复核结果'].values)
    allowance=capacity-d.合计kW.max()
    assert allowance==check.loc[check.检查项目=='最大负荷失一台余量','复核结果'].item()
    def plot():
        f,a=chart('估算负荷（kW）',box=(.25,.215,.687,.65),grid='x',note=f'三台并车失去一台后，静态余量 {allowance:.0f} kW。瞬态启动能力需另核。')
        a.barh(range(5),d.合计kW,color=[BLUE]*3+[WATER,RED],height=.57)
        a.axvline(capacity,color=RED,ls='--',lw=2)
        txt(a,capacity,-1.05,f'两台容量  {capacity:,} kW',RED,14,'right',True)
        for i,v in enumerate(d.合计kW):txt(a,v-29,i,f'{v:,.0f}','white',15,'right',True)
        a.set_yticks(range(5),d.状态,fontsize=14.5,color=INK);a.set_ylim(4.61,-.63)
        a.set_xlim(0,1250);thousands(a.xaxis)
        return f
    save('F05_load','五种工况的电力负荷与两台机组容量','P05','02 表5～6','02_电 浮态视','五工况分别取合计 kW，按 V008 设备复核表校验','最大工况为四吊与单泵同时工作，各工况不累加',d,plot)

def extra06():
    h=get('07_五');q=get('07_货')
    q=q[q.控制面以内].copy()
    pts=h[['舱名','装满高度','货量']].rename(columns={'舱名':'舱号','装满高度':'货面BL m','货量':'1.19货量t'})
    def level():
        f,a=chart('水平货面距 BL（m）','可装货量（t）')
        for i,(_,p) in enumerate(pts.iterrows()):
            d=q[q.舱号==p.舱号].sort_values('货面BL m')
            line(a,d['货面BL m'],d['1.19货量t'],i,p.舱号,0,lw=2.5)
            a.scatter(p['货面BL m'],p['1.19货量t'],color=COL[i],marker=MARK[i],edgecolor='white',s=93,zorder=6)
        thousands(a.yaxis);leg(a,5);a.set_ylim(bottom=0)
        return f
    save('F06_level','五舱货面高度、装载量与实装点','P06','07 图2','07_货 07_五','各舱按水平货面排序，仅用控制面以内的曲线，单独叠加五个实装点','货面自 BL 起算，积载因数 1.19 m³/t，暂扣 5%',pd.concat([q.assign(记录='分级曲线'),pts.assign(记录='实装点')]),level)
    s=get('07_分')
    def struct():
        f,a=chart('','结构扣除量（m³）')
        x=np.arange(len(s))
        for i,(k,label) in enumerate([('allowance_total','分项估扣'),('uniform_5pct','统一扣减 5%')]):
            a.bar(x+(i-.5)*.35,s[k],width=.33,color=COL[i],label=label)
        a.set_xticks(x,s.name);leg(a,2)
        return f
    save('F06_structure','分项结构扣除与统一预算','P06','07 图3','07_分','allowance_total 与 uniform_5pct，单位 m³','分项估算与统一假设并列，不能叠加扣除',s,struct)
    w=get('07_液')
    names=[f'WBT{i}P' for i in range(1,6)]
    w=w[w.舱号.isin(names)].sort_values(['舱号','体积分数'])
    def liquid():
        f,a=chart('体积分数（%）','单舷自由液面矩（t·m）')
        for j,k in enumerate(names):
            r=w[w.舱号==k];line(a,r.体积分数*100,r.自由液面矩tm,j,k,1,lw=2.2)
        leg(a,5,size=12);thousands(a.yaxis)
        return f
    save('F06_fsm','左舷五个边压载舱的自由液面矩','P07 A05','07 图5','07_液','WBT1P 至 WBT5P 各自按体积分数递增，自由液面矩单位 t·m','每舱单独分级，折线仅连接原记录',w,liquid)
