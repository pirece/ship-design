"""四况、完整稳性、配载及谷物倾侧图。"""
from figures import *

def f08():
    d=get('08_四况');o=get('08_一般')
    d=d[d.分段参数==128]
    q=o[(o.设置=='normal') & o.工况.isin(CASES)]
    assert len(q)==8 and q.六项明确达到.all()
    t=d.merge(q.groupby('工况')[['GM0','下进水角 deg','area_30_limit']].min().reset_index(),on='工况')
    rows=[[r.工况,f"{r['纵倾 m']:+.3f}",f'{r.GM0:.3f}'] for _,r in t.iterrows()]
    save('F08_states','四个端点的艉倾与修正初稳性高度','P08','08 表1、8','08_四况 08_一般','分段参数 128，设置 normal，按两舷取较小值，排除过渡状态','指定开口可靠关闭，气象衡准另核。四端点与沿程最小值分开',t,
        lambda:table(['工况','艉倾（m）','修正 GM（m）'],rows,[.34,.32,.34],'艉倾取艉吃水减艏吃水。四个端点中，满载出港的修正 GM 最小。',[1],fs=18))
    rows=[[r.工况,f"{r['排水量 t']:,.2f}",f"{r['艏吃水 m']:.3f}",f"{r['艉吃水 m']:.3f}",f"{r['下进水角 deg']:.2f}°",f'{r.area_30_limit:.4f}'] for _,r in t.iterrows()]
    save('F08_boundary','四况两端吃水与条件下浸边界','P08 A05','08 表1、8','08_四况 08_一般','分段参数 128，normal 取两舷较小值，30° 后面积单位 m·rad','指定开口可靠关闭。面积积分上限取 40° 与该舷条件下浸角中较小者',t,
        lambda:table(['工况','排水量（t）','艏吃水（m）','艉吃水（m）','下浸角','30° 后面积（m·rad）'],rows,[.132,.155,.174,.174,.106,.259],'条件下浸角与积分面积分别取两舷较小值。',fs=13.5))

def f09():
    raw=get('08_两舷');o=get('08_一般')
    d=raw[raw.工况.isin(CASES)]
    assert len(d)==600 and all(d.groupby(['工况','倾向']).size()==75)
    right=raw[raw.倾向=='右'].sort_values('右倾正 deg')
    normal=o[(o.设置=='normal')&(o.倾向=='右')].set_index('工况')
    def gzplot(names,short=False):
        f,a=chart('右倾角（°）','复原力臂 GZ（m）',box=(.122,.219,.828,.628),
            note='按指定开口可靠关闭计算，压载气象衡准另核。' if short else '圆点标出右倾条件下浸角，点线仅显示下浸后的几何计算值。')
        for j,k in enumerate(names):
            df=right[right.工况==k]
            x=df['右倾正 deg'].to_numpy();y=df['朝该舷的复原臂 m'].to_numpy()
            lim=35 if short else normal.loc[k,'下进水角 deg']
            yl=np.interp(lim,x,y)
            if short:
                line(a,x[x<=lim],y[x<=lim],j,k,5)
            else:
                line(a,np.r_[x[x<lim],lim],np.r_[y[x<lim],yl],j,k)
                a.scatter(lim,yl,color=COL[j],s=59,zorder=5)
                a.plot(np.r_[lim,x[x>lim]],np.r_[yl,y[x>lim]],lw=1.9,ls=':',color=COL[j])
        a.set_xlim(0,35 if short else 90)
        if short:a.set_ylim(0,4.9)
        else:zero(a)
        leg(a,4)
        return f
    save('F09_gz','四个典型工况右倾 0° 至 35° 的复原力臂','P08','08 图1','08_两舷','四工况只取右倾，角度 0° 至 35°，GZ 单位 m','仅用于展示，积分须回到两舷完整角度序列',right[(right.工况.isin(CASES))&(right['右倾正 deg']<=35)],lambda:gzplot(CASES,True))
    full=raw.merge(o[o.设置=='normal'][['工况','倾向','下进水角 deg']],on=['工况','倾向'])
    save('F09_full','四况复原力臂与条件下浸角','P08 A05','08 图1','08_两舷 08_一般','图示右倾至 90°，随附两舷 600 点与对应下浸角','normal 设置，下浸后曲线不作为完整稳性可用区间',full[full.工况.isin(CASES)],lambda:gzplot(CASES))
    transition=['满载出港','满载抵港','满载过渡']
    save('F09_transition','满载出港、抵港与补水过渡的复原力臂','P07 P08','08 图2','08_两舷 08_一般','按原图例选同名三况，右倾至 90°，GZ 单位 m','满载过渡与另表满载初期 5% 为两个状态，分图处理',full[full.工况.isin(transition)],lambda:gzplot(transition))
    alt=get('08_备选及过渡载况两')
    alt=alt[alt.工况.isin(['满载初期5%','压载过渡80%','冬减压载过渡'])&(alt.方向==1)].sort_values('heel_signed_deg')
    def altplot():
        f,a=chart('右倾角（°）','复原力臂 GZ（m）')
        for j,(k,v) in enumerate(alt.groupby('工况',sort=False)):
            line(a,v.heel_signed_deg,v.GZ_signed_m,j,k,7)
        a.set_xlim(0,90);zero(a);leg(a,3)
        return f
    save('F09_other_transition','三种专项过渡载况的几何复原臂','A05','08 图2 补充','08_备选及过渡载况两','方向 1，满载初期 5%、压载过渡 80% 及冬减压载过渡','全角度仅作几何比较，不据此判定开口下浸后的可用稳性',alt,altplot)
    dep=o[o.工况.isin(CASES[:2])].copy()
    dep['两舷小值']=dep.groupby(['工况','设置']).area_30_limit.transform('min')
    def opens():
        labels=['normal','CH1','CH2','CH3','CH4','CH5','routine_vent','all']
        f,a=chart('','30° 后面积（m·rad）',box=(.147,.185,.809,.658),note='无区间表示下浸角小于 30°，不将其计为零面积。')
        for j,k in enumerate(CASES[:2]):
            xx=np.arange(len(labels))+(j-.5)*.36
            vals=dep[dep.工况==k].groupby('设置').area_30_limit.min().loc[labels]
            a.bar(xx,vals,width=.34,color=COL[j],label=k)
        a.axhline(.03,ls='--',color=RED,label='比较值 0.0300',lw=1.8)
        a.set_xticks(np.arange(len(labels)),['关闭','CH1','CH2','CH3','CH4','CH5','风筒开','全开'],fontsize=13)
        for x in [6,7]:txt(a,x,.062,'无区间',NOTE,12)
        a.set_ylim(0,.29);a.set_xlim(-.6,7.6);leg(a,3)
        return f
    save('F09_openings','舱盖与通风开口失效对 30° 后面积的影响','P08 A05','08 图3','08_一般','满载出港、满载抵港各设置面积取两舷小值，单位 m·rad，CSV 另含全部舱盖失效','横轴 CH1～CH5 为相应舱盖单独失效；无有效区间时保持空值',dep,opens)
    ck=dep[(dep.工况=='满载出港') & dep.设置.isin(['normal','CH2'])]
    def ch2():
        f,a=chart('30° 后可用面积（m·rad）',box=(.218,.28,.728,.54),grid='x',h=4.9,note='满载出港，按两舷取较小值。')
        v=ck.groupby('设置').area_30_limit.min().loc[['normal','CH2']]
        a.barh([1,0],v,color=[BLUE,RED],height=.48)
        a.set_yticks([1,0],['设计关闭','CH2 失效'],color=INK)
        a.axvline(.03,ls='--',lw=1.8,color=RED)
        txt(a,.03,1.67,'比较值 0.0300',RED,14)
        a.set_xlim(0,.275);a.set_ylim(-.48,1.51)
        for j,m in enumerate(v):txt(a,m+.009,1-j,f'{m:.4f}',[BLUE,RED][j],16,'left',True)
        return f
    save('F09_ch2','满载出港时 2 号舱盖失效的面积变化','P08 A05','08 表12','08_一般','normal 与 CH2 的 area_30_limit 取两舷小值，单位 m·rad','各情景按实际下浸角截断，比较值 0.0300 m·rad',ck,ch2)
    q=get('08_静水')
    for code,key,label,unit in [('shear','剪力 kN','静水剪力','MN'),('moment','弯矩 kNm','静水弯矩','MN·m')]:
        def forces():
            f,a=chart('距艉垂线 AP（m）',label+f'（{unit}）')
            for j,k in enumerate(CASES):
                g=q[q.工况==k].sort_values('x AP m')
                line(a,g['x AP m'],g[key]/1000,j,k,30,lw=2.3)
            leg(a);zero(a)
            return f
        save('F09_'+code,'四况沿船长的'+label,'A06','08 图4','08_静水',f'按工况对 x AP m 排序，{key} 除以 1,000 转为 {unit}','使用主列，集中载荷列仅供对照。不能据母型参考带判定目标船纵强度',q,forces)
    k=get('08_专项逐舱')
    k=k[k.状态.isin(['等比例隔舱出港','隔舱减载出港'])&(k.组别=='solid_cargo')]
    def altcargo():
        f,a=chart('','货量（t）');x=np.arange(3)
        for j,(name,r) in enumerate(k.groupby('状态',sort=False)):
            a.bar(x+(j-.5)*.36,r.sort_values('项目').质量t,width=.34,color=COL[j],label=name)
        a.set_xticks(x,['CH1','CH3','CH5']);leg(a,2);thousands(a.yaxis)
        return f
    save('F09_alternate','等比例隔舱与减载方案的逐舱货量','A06','08 图5','08_专项逐舱','两种隔舱出港状态，solid_cargo 的 CH1、CH3、CH5 质量，单位 t','隔舱重货专项单独计算，不与主案五舱配载叠加',k,altcargo)
    b=get('08_隔');b=b[b.name=='隔舱重货减载'].sort_values('phase')
    def history():
        f,a=chart('航程进度（%）','艉倾（m）',box=(.124,.21,.83,.706))
        line(a,b.phase*100,b.trim,0,'隔舱减载',1)
        a.set_ylim(0,.825);a.set_xlim(0,100)
        for i,name,align in [(0,'出港','left'),(-1,'抵港','right')]:
            val=b.trim.iloc[i]
            txt(a,1 if i==0 else 99,val+.084,f'{name}  {val:.3f} m',BLUE,15,align,True)
        return f
    save('F09_alternate_trim','隔舱重货减载时的沿程纵倾','A06','08 图5','08_隔','仅选隔舱重货减载，按航程比例升序，取 trim，单位 m','与压载换尖舱、第三舱满水试算分开',b,history)
    old=get('08_相同')
    assert old.groupby('旧载况').size().to_dict()=={'V006_ALT5_满载出港':49,'V006_ALT5_满载抵港':49,'V005_压载出港':49,'V005_压载抵港':49}
    assert np.allclose(old['独立GZ m']-old['原生GZ m'],old.GZ差m,atol=1e-12,rtol=0)
    def oldplot():
        f,a=chart('横倾角，右倾为正（°）','独立法 − 原生 GZ（mm）',box=(.139,.222,.816,.635),note='仅作旧载况复核。满载为 V006 调货备选 ALT5，压载为 V005。')
        for j,(key,v) in enumerate(old.groupby('旧载况',sort=False)):
            r=v.sort_values('右倾为正deg')
            line(a,r.右倾为正deg,r.GZ差m*1000,j,key.split('_')[-1],4,lw=1.7)
        zero(a);leg(a)
        return f
    save('F09_historical','旧载况 196 点复原臂残差','A01','08 图7','08_相同','四个旧载况独立分组，GZ 差值由 m 转为 mm','历史对照，不能作为 V007 四况的原生验证',old,oldplot)

def f10():
    p=get('02B_三种配载六');m=get('02B_三种配载货')
    v=p[p.plan!='艏水220'];dep=v[v.point=='出港'];arr=v[v.point=='抵港']
    rows=[[name]+[f'{x:{fmt}}' for x in col] for name,col,fmt in [
        ('出港载重量（t）',dep.DWT,',.0f'),('散货（t）',dep.cargo,',.2f'),('艏尖舱水（t）',dep.FPT,',.0f'),
        ('出港艉吃水（m）',dep.AP,'.3f'),('抵港艉倾（m）',arr.trim,'+.3f')]]
    save('F10_plan','等载重量下的原配货与固定 680 t 艏水','P09 A06','08D 表1～3','02B_三种配载六','原配货及艏水 680 t 各取出港和抵港，采用同法 trim 列','两案均沿程补 WBT5 至 1,530 t。锚链移矩敏感性不纳入主对照',v,
        lambda:table(['项目','原配货','固定艏水 680 t'],rows,[.408,.288,.304],'五舱重新分配并减货 680 t，保留等重艏尖舱水。两案抵港 WBT5 均为 1,530 t。',[2]))
    t=m[m.plan!='艏水220']
    def limits():
        f,a=chart('','型深以下余量（m³）',box=(.141,.18,.814,.665),note='同一上界、相同 5% 结构扣除率。负值表示该舱货物无法全部装在型深以下。')
        x=np.arange(5)
        for j,(key,g) in enumerate(t.groupby('plan',sort=False)):
            xs=x+(j-.5)*.37
            vals=g.sort_values('hold').D_margin
            a.bar(xs,vals,color=[BLUE,WATER][j],width=.34,label=['原配货','固定艏水 680 t'][j])
            for x0,y0 in zip(xs,vals):
                txt(a,x0,y0+np.sign(y0)*82,f'{y0:,.2f}'.replace('-','−'),RED if y0<0 else INK,11.5)
        a.set_xticks(x,[f'CH{i}' for i in range(1,6)])
        a.set_ylim(-655,1370);zero(a);leg(a,2);thousands(a.yaxis)
        return f
    save('F10_limits','限制货面不超过型深时的五舱余量','P09','08D 表3、13','02B_三种配载货','两案按 D_margin 比较，单位 m³。top_spare 是另一个围板边界','原配货可利用围板时的余量见 F06，备选最小余量见 CH1',t,limits)
    r=get('08_母型15站')
    ref=r[(r.母型肋位==220)&(r.工况=='满载出港')].iloc[0]
    b=p[p.point=='出港'].copy()
    b['母型下限 kN']=ref.母型剪力下限;b['母型上限 kN']=ref.母型剪力上限
    def fr():
        f,a=chart('FR220 出港静水剪力（kN）',box=(.226,.233,.72,.62),grid='x',note='母型参考区间不能代替目标船许用剪力。')
        a.axvspan(ref.母型剪力下限,ref.母型剪力上限,color=PALE)
        txt(a,-800,2.73,f'母型参考区间　{ref.母型剪力下限:,} 至 {ref.母型剪力上限:,} kN',BLUE,14,b=True)
        for y,val in enumerate(b.Q220):
            a.scatter(val,2-y,marker=MARK[y],s=120,color=COL[y],zorder=4)
            txt(a,val+46,2-y,f'{val:.2f}'.replace('-','−'),COL[y],15,'left',True)
        a.set_yticks([2,1,0],['原配货','艏水 220 t','艏水 680 t'])
        a.set_xlim(-1250,0);a.set_ylim(-.46,2.46)
        return f
    save('F10_fr220','三种出港配载的 FR220 剪力比较','P09 A06','08D 表1～3','02B_三种配载六 08_母型15站','出港 Q220 对母型 220 肋位剪力区间，单位 kN','计算值均来自同法配载比选，母型数据只取参考上下限',b,fr)

def f16():
    t=get('08_谷物移位')
    w=t[(t.phase==.05)&(t.direction==-1)&(t['mode']=='逐剖面积守恒')].iloc[0]
    v=get('08_谷物工况')
    v=v[(v.航程比例==.05)&(v.方向==-1)&(v.横倾角<=40)].sort_values('横倾角').copy()
    for k in ['heel','area','area_limit','downflood']:v[k]=w[k]
    def grain():
        f,a=chart('向左横倾角（°）','力臂（m）',box=(.113,.221,.842,.62),note=f'已航 {w.nm:,.0f} 海里　·　左倾　·　逐剖面积守恒')
        x=v.横倾角.to_numpy();y=v['GZ m'];z=v['谷物倾侧臂 m']
        line(a,x,y,0,'复原力臂 GZ');line(a,x,z,1,'谷物倾侧臂')
        xx=np.r_[w.heel,x[(x>w.heel)&(x<w.area_limit)],w.area_limit]
        a.fill_between(xx,np.interp(xx,x,y),np.interp(xx,x,z),color='#D1E9EF',zorder=.5)
        a.vlines(w.area_limit,np.interp(w.area_limit,x,z),np.interp(w.area_limit,x,y),color=WATER,ls='--',lw=1.7)
        a.axvline(w.downflood,ls=':',lw=1.8,color=RED)
        yy=np.interp(w.heel,x,z);a.scatter(w.heel,yy,s=64,color=RED,zorder=5)
        a.annotate(f'平衡角 {w.heel:.2f}°',xy=(w.heel,yy),xytext=(1,1.03),color=RED,weight='bold',
                   arrowprops=dict(arrowstyle='-',color=RED))
        txt(a,24.3,.796,f'剩余面积 {w.area:.3f} m·rad',BLUE,14,b=True)
        txt(a,w.area_limit-.5,1.125,f'积分至 {w.area_limit:.2f}°',NOTE,12.5,'right')
        txt(a,w.downflood-.4,.19,f'下浸 {w.downflood:.2f}°',RED,12.5,'right')
        a.set_xlim(0,40);a.set_ylim(-.025,1.675);leg(a,2)
        return f
    save('F16_grain','800 海里左倾谷物移位与剩余面积','A05','08 图6、表25～27','08_谷物移位 08_谷物工况','phase 0.05、direction −1、逐剖面积守恒，角度为度，力臂为 m，面积为 m·rad','面积值取原表精算值，阴影由同工况逐角数据在两端插值展示',v,grain)
    d=get('08_常开风筒加高备选汇')
    d=d[d.name.isin(['高风筒满载出港','高风筒满载抵港'])]
    rows=[[k.replace('高风筒',''),f'{v.vent_flood.min():.2f}°',f'{v.flood.min():.2f}°',v.loc[v.flood.idxmin(),'control']] for k,v in d.groupby('name',sort=False)]
    save('F16_vents','常开风筒加高备选的接水角','A05','08 开口备选、03D','08_常开风筒加高备选汇','高风筒满载出港和抵港状态按两舷取小值，角度为度','常开加高备选 96 点与主案 66 点分开；全船首个接水开口未必是风筒',d,
        lambda:table(['常开备选','风口接水角','全船首个接水角','控制开口'],rows,[.23,.245,.295,.23],'常开风筒加高备选采用 96 个开口点，与 66 点主案分开。'))

