"""五舱、纵倾及推进的优先交付图。"""
from figures import *

def f06():
    d=get('07_五').sort_values('舱名')
    d['预算净容 m³']=d.控制面毛容*.95
    d['需求 m³']=d.货量*1.19
    d['余量 m³']=d['预算净容 m³']-d['需求 m³']
    assert np.allclose(d['余量 m³'],d.余量)
    def plot():
        f,a=chart('容积（m³）',box=(.106,.215,.724,.62),grid='x',
                  note='积载因数 1.19 m³/t　·　围板顶下留 0.50 m　·　控制面毛容扣除 5%')
        i=np.arange(5)
        a.barh(i,d['需求 m³'],color='#D59E47',height=.57,label='装货需求')
        a.barh(i,d['余量 m³'],left=d['需求 m³'],height=.57,color=BLUE,label='可用余量')
        a.set_yticks(i,d.舱名,fontsize=15,weight='bold',color=INK)
        a.set_xlim(0,9400);a.set_ylim(4.58,-.58);thousands(a.xaxis)
        a.set_xticks(range(0,9000,2000));a.spines['left'].set_visible(False)
        leg(a,2)
        for j,(need,left) in enumerate(zip(d['需求 m³'],d['余量 m³'])):
            txt(a,270,j,f'{need:,.2f}',INK,14,'left',True)
            txt(a,11030,j,f'{left:,.2f}',RED if j==0 else BLUE,17 if j==0 else 15,'right',True)
        txt(a,11030,-1.025,'余量（m³）',NOTE,13,'right',True)
        return f
    save('F06_capacity','五舱装货需求与预算净容','P06','01 表4、07 图3','07_五','CH1～CH5，净容为控制面毛容的 95%，需求为货量 × 1.19 m³/t','CH1～CH3 使用部分围板空间，需确认货面平整且舱盖能关闭',d,plot)
    from figures_hull import extra06
    extra06()

def f07():
    v=get('08_航程')
    v=v[v['case'].isin(['loaded','loaded_no_adjust'])].sort_values(['case','nm'])
    c=get('08_四况');c=c[(c.分段参数==128)&(c.工况=='满载抵港')]
    now=c['纵倾 m'].item()
    p,q=(v[v['case']==x] for x in ['loaded','loaded_no_adjust'])
    assert len(p)==22 and len(q)==21
    cross=np.interp(0,q.trim[::-1],q.nm[::-1])
    v['主表抵港艉倾 m']=np.where((v['case']=='loaded')&(v.nm==16000),now,np.nan)
    def plot():
        f,a=chart('已航距离（海里）','艉倾量（m）',box=(.119,.225,.684,.61),
                  note=f'艉倾量 = 艉吃水 − 艏吃水　·　曲线取航程网格，128 分段主表抵港为 {now:+.3f} m')
        a.set(xlim=(0,16000),ylim=(-1.19,.46))
        a.set_xticks(np.arange(0,16001,4000));thousands(a.xaxis)
        a.set_yticks(np.arange(-5,3)/5);a.yaxis.set_major_formatter(ticker.StrMethodFormatter('{x:.1f}'))
        zero(a)
        for j,(s,name) in enumerate([(p,'计划补水'),(q,'不补水')]):
            line(a,s.nm,s.trim,j,name,3)
            end=s.trim.iloc[-1]
            a.scatter(16000,end,color=COL[j],marker=MARK[j],s=67,clip_on=False,zorder=5)
            txt(a,16480,end,f'{end:+.5f} m'.replace('-','−'),COL[j],15.3,'left',True)
        a.scatter(cross,0,color=RED,s=44,zorder=5)
        a.annotate('约 4,000 海里后转为艏倾',xy=(cross,0),xytext=(7350,-.135),fontsize=13.4,color=RED,
                    arrowprops=dict(arrowstyle='-',color=RED,lw=1.25),bbox=dict(fc='white',ec='none',pad=1.3))
        leg(a,2)
        return f
    save('F07_trim','同船同货的补水与不补水纵倾','P07','01 图3、08 航程','08_航程 08_四况','loaded 22 点与 loaded_no_adjust 21 点，按各自航程排序。nm 为海里，trim 为 m，ballast_t 为 t','满载航行，WBT5 两舷最终各补 765 t。主表与航程网格分列',v,plot)

def f11():
    d=get('09_各吃').sort_values(['工况','speed_kn'])
    s=get('09_服务')
    assert d.groupby('工况').size().tolist()==[25]*5
    ss=s[s.工况.isin(['eq','dep']) & s.状态.isin(['at90','at14'])]
    p=d[d.工况.isin(['eq','dep'])]
    csr=round(ss[ss.状态=='at90'].PB_kW.iloc[0])
    def plot():
        f,a=chart('航速（kn）','主机轴端功率（kW）',box=(.135,.19,.82,.733))
        a.set_xlim(10,16);a.set_ylim(1000,11800);thousands(a.yaxis)
        a.axhline(csr,ls=(0,(6,3)),color=RED,lw=1.9)
        txt(a,10.08,csr-495,f'CSR  {csr:,} kW',RED,13,'left',True)
        a.axvline(14,ls=':',lw=1.6,color=NOTE)
        for x,t in [(10.08,'工况'),(11.63,'服务航速'),(13.11,'14 kn 功率差¹')]:
            txt(a,x,11150,t,NOTE,12.4,'left' if x==10.08 else 'center')
        for i,(k,l) in enumerate([('eq','设计正浮'),('dep','满载出港')]):
            g=p[p.工况==k]
            line(a,g.speed_kn,g.PB_kW,i,l,0,lw=3.8 if i==0 else 2.55)
            srv=ss[(ss.工况==k)&(ss.状态=='at90')].speed_kn.item()
            margin=csr-ss[(ss.工况==k)&(ss.状态=='at14')].PB_kW.item()
            a.plot([10.08,10.32],[10290-i*890]*2,lw=3,ls=LS[i],color=COL[i])
            txt(a,10.38,10290-i*890,l,COL[i],13,'left',True)
            txt(a,11.63,10290-i*890,f'{srv:.3f} kn',COL[i],14,b=True)
            txt(a,13.11,10290-i*890,f'{margin:+.2f} kW'.replace('-','−'),COL[i],14,b=True)
        txt(a,10.08,8450,'¹  功率差 = CSR − 需求功率',NOTE,11.6,'left')
        txt(a,14.1,1970,'14 kn',NOTE,13,'left')
        return f
    save('F11_power','设计正浮与满载出港的服务航速','P10','01 §6、09 图1','09_各吃 09_服务','eq 与 dep 各 25 点。交点读 at90，14 kn 需求读 at14。主机轴端 PB 单位 kW','平静开阔深水，清洁船体，原四叶桨，主机额定功率的 90%',pd.concat([p.assign(状态='曲线'),ss],ignore_index=True),plot)
    def four():
        f,a=chart('航速（kn）','主机轴端功率（kW）')
        for i,k in enumerate(['dep','arr','bdep','barr']):
            w=d[d.工况==k]
            line(a,w.speed_kn,w.PB_kW,i,CASES[i],4)
        a.axhline(csr,color=RED,ls=':',lw=1.9)
        txt(a,10.06,csr+490,'CSR  6,255 kW',RED,13,'left')
        a.set_xlim(10,16);a.set_ylim(0,11900);thousands(a.yaxis);leg(a)
        return f
    save('F11_states','四种实际浮态的主机轴端功率','P10','09 图1','09_各吃','dep、arr、bdep、barr，speed_kn 与 PB_kW','设计正浮另见 F11_power，原桨方案',d[d.工况!='eq'],four)
    eq=d[d.工况=='eq'].copy()
    eq['其他阻力 kN']=eq.RAPP_kN+eq.RTR_kN+eq.RB_kN
    parts=['Rvisc_kN','RW_kN','RA_kN','其他阻力 kN']
    assert np.allclose(eq[parts].sum(axis=1),eq.RT_kN)
    def resistance():
        f,a=chart('航速（kn）','总阻力（kN）')
        a.stackplot(eq.speed_kn,*[eq[k] for k in parts],labels=['黏压与摩擦','兴波','相关补贴','附体、方艉及球艏'],colors=[BLUE,'#80B9CA','#E5B456',AMBER],edgecolor='white',lw=.65)
        a.set_xlim(10,16);a.set_ylim(0,825);leg(a,4,size=12.2)
        return f
    save('F11_resistance','设计正浮的总阻力分解','P10','09 图2','09_各吃','eq 的黏性、兴波、相关补贴及附体等分项，单位 kN','黏性阻力已含摩擦阻力，RF 不重复累加',eq,resistance)
    def power():
        f,a=chart('航速（kn）','功率（kW）')
        for j,(key,t) in enumerate([('PE_kW','有效功率 PE'),('PD_kW','桨收到功率 PD'),('PB_kW','主机轴端功率 PB')]):
            line(a,eq.speed_kn,eq[key],j,t,4)
        a.set_xlim(10,16);a.set_ylim(0,11900);thousands(a.yaxis);leg(a,3,size=12.7)
        return f
    save('F11_shaft','设计正浮的有效功率与轴系功率','P10','09 §3','09_各吃','eq 的 PE、PD、PB 单位均为 kW','与主机 CSR 对照时使用 PB',eq,power)
    w=get('09_四叶')
    w=w[w.KT>0].copy()
    w['10KQ']=w.KQ*10
    w['正浮CSR进速系数']=ss[(ss.工况=='eq')&(ss.状态=='at90')].J.item()
    def water():
        f,a=chart('进速系数 J','无量纲系数')
        for j,(key,t) in enumerate([('KT','推力系数 KT'),('10KQ','转矩系数 10KQ'),('η0','敞水效率 η₀')]):
            line(a,w.J,w[key],j,t,1)
        a.axvline(w['正浮CSR进速系数'].iat[0],ls=':',color=RED,label='CSR 匹配点',lw=2.1)
        a.set_xlim(0,1);a.set_ylim(0,.75);leg(a,4,size=12.2)
        return f
    save('F11_openwater','四叶定距桨敞水特性','P10 A07','09 图3','09_四叶 09_服务','KT > 0，转矩系数按十倍绘制，正浮 CSR 取 eq 的 at90 进速系数 J','原桨直径 5.2298 m',w,water)
    from figures_energy import props
    props()
