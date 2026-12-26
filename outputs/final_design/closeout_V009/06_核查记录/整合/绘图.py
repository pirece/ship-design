from 共同 import *
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
from matplotlib.lines import Line2D
from PIL import Image
mpl.rcParams.update({'font.family':['Microsoft YaHei','DejaVu Sans'],'svg.fonttype':'none','text.parse_math':False,'axes.unicode_minus':True,'svg.hashsalt':'B3-V009'})
navy='#123551';teal='#007B80';blue='#175993';orange='#B34222';grey='#47647B';light='#DFEAF0'
o=g/'公共素材/计算';o.mkdir(exist_ok=True,parents=True)
log=[]
def new(h=4.2,w=8):
 global fig,scale
 scale=1 if not report else .81
 fig=plt.figure(figsize=(w,h),facecolor='white')
def text(x,y,t,pt=16,col=navy,align='left',bold=False,**kw):
 return fig.text(x,y,t,fontsize=pt*scale,color=col,weight='bold' if bold else 'normal',va='center',ha=align,**kw)
def line(x1,y1,x2,y2,col=light,lw=1):
 fig.add_artist(Line2D([x1,x2],[y1,y2],lw=lw,color=col,transform=fig.transFigure))
def ax(box):
 z=fig.add_axes(box)
 z.spines[:].set_visible(False);z.tick_params(length=0,labelsize=13*scale,colors=navy,pad=5)
 z.grid(axis='y',lw=.9,color=light);z.set_axisbelow(True)
 return z
def finish(n,data,src,width=68):
 fn=n+('_report' if report else '')
 f=o/(fn+'.png')
 if report:wr(o/(n+'.csv'),data)
 fig.canvas.draw()
 renderer=fig.canvas.get_renderer()
 for t in fig.findobj(mpl.text.Text):
  if t.get_visible() and t.get_text():
   bb=t.get_window_extent(renderer)
   if min(bb.x0,bb.y0)<-1 or bb.x1>fig.bbox.width+1 or bb.y1>fig.bbox.height+1:print('边界',fn,t.get_text(),bb.bounds,flush=True)
 fig.savefig(f,dpi=355 if report else 310)
 fig.savefig(f.with_suffix('.svg'),metadata={'Date':None})
 plt.close(fig)
 src_key='|'.join(rel(p)+' '+sha(p) for p in src)
 params=f'{fn} / {fig.get_size_inches()} / {width} / {scale} / {navy} / {teal} / {orange}'
 key=digest(src_key+params+sha(P(__file__))+sha(q/'整合/共同.py')+sha(o/(n+'.csv')))
 log.append([fn,src_key,params,key,sha(f),sha(f.with_suffix('.svg')),str(Image.open(f).size),'160 mm' if report else f'{width}%'])
def col(rows,k):return np.array([float(v[k]) for v in rows])
def head(t,unit):
 text(.015,.928,t,19,navy,bold=True);text(.985,.928,unit,15,grey,'right')
def first():
 path=raw('08_航程浮态与调载对照')
 lr=[sorted([v for v in rd(path) if v['case']==name],key=lambda v:float(v['nm'])) for name in ('loaded','loaded_no_adjust')]
 assert list(map(len,lr))==[22,21]
 new(3.95)
 z=ax([.108,.167,.677,.655])
 for rows,c0,sty in zip(lr,[teal,orange],['-','--']):
  x,y=col(rows,'nm'),col(rows,'trim')
  z.plot(x,y,c= c0,lw=3.3,ls=sty);z.scatter([x[-1]],[y[-1]],s=54,c=c0,clip_on=False,zorder=5)
  z.text(16400,y[-1],f'{y[-1]:+.3f} m'.replace('-','−'),color=c0,weight='bold',va='center',fontsize=16*scale)
 cross=np.interp(0,y[::-1],x[::-1]);diff=float(lr[0][-1]['trim'])-y[-1]
 assert round(cross)==4053
 z.axhline(0,color=grey,lw=1.2);z.scatter([cross],[0],s=54,c=orange,zorder=6)
 z.annotate('约 4,053 海里',xy=(cross,0),xytext=(470,-.575),fontsize=15*scale,color=orange,arrowprops=dict(arrowstyle='->',color=orange,lw=1.5))
 z.set(xlim=(0,16000),ylim=(-1.14,.52),yticks=[-1,-.5,0,.5],xticks=[0,4000,8000,12000,16000])
 z.xaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))
 text(.98,.097,'海里',14,grey,'right')
 text(.016,.936,'艉倾  /  m',16,navy,bold=True);text(.242,.936,'对称补水',16,teal,bold=True);text(.466,.936,'不补水',16,orange,bold=True)
 text(.985,.936,f'抵港改善 {diff:.2f} m',17,navy,'right',True)
 finish('F07_trim',lr[0]+lr[1],[path],64)
 src=ff('F11_power');sp=raw('09_服务点与空泡初筛');cap=raw('09_功率转速与扭矩上限')
 new(4.38);z=ax([.142,.34,.825,.56]);z.set(xlim=(12.5,15),ylim=(3950,8400),yticks=[4000,5000,6255,6950,8000],xticks=[12.5,13,13.5,14,14.5,15])
 z.yaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'));z.axhspan(6950,8400,color='#E7EBEE');z.axhline(6255,c=teal,ls=(0,(6,3)),lw=1.9);z.axvline(14,color=grey,lw=1.25,ls=':')
 z.text(12.55,7650,'高功率区仅示需求',va='center',fontsize=15*scale,color=grey)
 z.text(12.54,5800,'CSR  6,255 kW',fontsize=15*scale,color=teal,weight='bold')
 text(.015,.958,'主机制动功率  /  kW',16,navy,bold=True);text(.98,.958,'清洁静水航速  /  kn',15,grey,'right')
 data=[]
 for ct,name,c0,sty,ypos in [('eq','正浮',blue,'-',.159),('dep','满出',orange,'--',.055)]:
  rows=[r for r in rd(src) if r['工况']==ct and r['状态']=='曲线']
  take=lambda tag:next(r for r in rd(sp) if r['工况']==ct and r['状态']==tag)
  ss=take('at90');v=float(ss['speed_kn']);pb=float(take('at14')['PB_kW'])
  lim=next(i for i in rd(cap) if i['id']==ct)
  knots=[(float(r['speed_kn']),float(r['PB_kW']),'需求') for r in rows]+[(v,6255,'服务点'),(float(lim['maximum_kn']),float(lim['brake_kW']),'扭矩上限')]
  for u,p,t in sorted(knots):data.append({'工况':name,'航速 kn':u,'制动功率 kW':p,'类别':t if u<=float(lim['maximum_kn']) else '超界需求'})
  for j in range(2):
   x,y=zip(*[(u,p) for u,p,t in sorted(knots) if t=='扭矩上限' or (u>float(lim['maximum_kn']))==bool(j)])
   z.plot(x,y,ls=sty,color=grey if j else c0,lw=2.6 if not j else 1.6)
  z.scatter([v],[6255],s=38,c=c0,edgecolors='white',lw=.9,zorder=8)
  line(.02,ypos,.061,ypos,c0,3)
  text(.081,ypos,name,16,c0,bold=True);text(.23,ypos,f'服务点 {v:.3f} kn',16,c0,bold=True);text(.985,ypos,f'14 kn 需 {pb:,.2f} kW',16,navy,'right')
 finish('F11_power',data,[src,sp,cap],68)
 cost=raw('01_成本分项估算');rows=rd(cost);acc=collections.defaultdict(float)
 for v0 in rows:
  if v0['类别']!='总计':acc[v0['类别']]+=float(v0['估算金额元'])
 allc=sum(acc.values());assert abs(allc-float(rows[-1]['估算金额元']))<1e-6
 new(4.6)
 text(.018,.927,'基准配置',17,navy,bold=True);text(.265,.927,f'{allc/10000:,.2f} 万元',20,blue,bold=True);text(.984,.927,f'{allc/33500:,.0f} 元/DWT',18,teal,'right',True)
 z=ax([.15,.02,.817,.815]);z.set_axis_off();z.set(xlim=(0,4900),ylim=(-.5,7.5))
 vals=sorted(acc.items(),key=lambda kv:-kv[1])
 for j,(key,v0) in enumerate(vals):
  y0=7-j
  z.barh(y0,v0/10000,height=.54,color=blue if j<3 else '#528698')
  z.text(-122,y0,key,ha='right',va='center',color=navy,fontsize=15.5*scale)
  z.text(v0/10000+70,y0,f'{v0/10000:,.2f}',va='center',color=navy,fontsize=15.5*scale)
 finish('F14_cost',[{'类别':n,'估算金额元':v,'金额 万元':v/10000,'合计元':allc,'元/DWT':allc/33500} for n,v in vals],[cost],70)

def tab(headers,rows,pos,begin=.73,end=.22,pt=16,accent=-1):
 step=(begin-end)/len(rows)
 for x0,h in zip(pos,headers):text(x0,begin,h,pt-1,grey,'left' if x0==pos[0] else 'right')
 for j,row in enumerate(rows):
  yy=begin-step*(j+.46)
  line(.014,yy,.985,yy,light,1.2)
  for i,(x0,lab) in enumerate(zip(pos,row)):
   text(x0,begin-step*(1+j),str(lab),pt,teal if i==accent%len(pos) else navy,'left' if i==0 else 'right',i==accent%len(pos))
def second():
 load=rd(ff('F05_load'));supply=float(load[3]['额定kW']);demand=float(load[4]['合计kW'])
 new(3.45)
 head('四吊兼单泵','失一台后可用 2 × 600 kW')
 rows=[('四吊含基载',float(load[3]['合计kW'])),('再开单泵' if report else '四吊兼泵',demand),('两台可用',supply)]
 if not report:rows=rows[1:]
 z=ax([.26,.19,.72,.61]);z.set_axis_off();z.set(xlim=(0,1630),ylim=(-.5,len(rows)-.5))
 for j,(name,v) in enumerate(rows[::-1]):
  c0=teal if j==0 else blue
  z.barh(j,v,height=.52,color=c0);z.text(-40,j,name,va='center',ha='right',fontsize=17*scale,color=navy)
  z.text(v+35,j,f'{v:,.0f} kW',va='center',ha='left',fontsize=16*scale,color=c0,weight='bold')
 text(.98,.094,f'静态余量  {supply-demand:,.0f} kW',18,orange,'right',True)
 finish('F05_load',load,[ff('F05_load')],62)
 vals=rd(ff('F06_capacity'));new(4.55)
 head('五舱配货与净容余量','围板内有效  ·  暂扣 5%')
 for r in vals:r['货面减型深 m']=float(r['装满高度'])-14.4066
 tab(['货舱','货重 t','货面高 m','货面减 D m','余量 m³'],[[r['舱名'],f"{float(r['货量']):,.2f}",f"{float(r['装满高度']):.4f}",f"{r['货面减型深 m']:+.3f}".replace('-','−'),f"{float(r['余量']):,.2f}"] for r in vals],[.018,.292,.51,.79,.98],.78,.193,15.4)
 text(.016,.06,'CH1 横剖在 AP 前 149.000 m，货面高度自 BL 量起。',15,grey)
 finish('F06_capacity',vals,[ff('F06_capacity')],72)
 src=raw('08C_满载航程加密复算')
 vals=sorted(rd(src),key=lambda i:float(i['nominal_nm']))
 x=col(vals,'nominal_nm');new(5.6)
 head('逐舱移液复核','满载  ·  270 点')
 for j,(key,top,color,title) in enumerate([('GM_inertia',.535,teal,'修正 GM  /  m'),('FSM_total',.132,blue,'总自由液面矩  /  t·m')]):
  z=ax([.142,top,.81,.244])
  y=col(vals,key);idx=np.argmin(y) if not j else np.argmax(y)
  assert x[idx]==[520,7760][j]
  z.set(xlim=(0,16000),xticks=range(0,16001,4000));z.xaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))
  z.plot(x,y,c=color,lw=2.1);z.scatter(x[idx],y[idx],c=orange,s=51,zorder=5,clip_on=False)
  z.grid(axis='x',color=light,lw=.8)
  if not j:z.set(ylim=(3.405,3.93),yticks=[3.5,3.7,3.9]);z.set_xticklabels([])
  else:z.set(ylim=(0,7900),yticks=[0,3000,6000])
  text(.018,top+.3,title,16,color,bold=True)
  lab=f'最低 {y[idx]:.4f} m' if not j else f'最高 {y[idx]:,.2f} t·m'
  text(.98,top+.3,f'{x[idx]:,.0f} 海里  ·  {lab}',16,orange,'right',True)
 text(.98,.027,'计划里程  /  海里',13,grey,'right')
 finish('F08_liquid',vals,[src],77)
 new(4.2)
 vals=rd(ff('F08_states'));head('四个典型载况','艉倾 = 艉吃水 − 艏吃水')
 tab(['工况','艉倾 m','修正 GM m'],[[r['工况'],f"{float(r['纵倾 m']):+.3f}",f"{float(r['GM0']):.3f}"] for r in vals],[.025,.565,.97],.76,.225,18)
 text(.021,.063,'主案按主舱盖及指定开口可靠关闭计算。',16,orange,bold=True)
 finish('F08_states',vals,[ff('F08_states')],58)
 new(4.5);vals=rd(ff('F09_gz'));z=ax([.1,.17,.867,.603])
 for j,(name,c0) in enumerate(zip(dict.fromkeys(r['工况'] for r in vals),[blue,teal,orange,'#654C83'])):
  rr=[r for r in vals if r['工况']==name]
  z.plot(col(rr,'右倾正 deg'),col(rr,'带符号GZ m'),color=c0,lw=3,ls=['-','--','-','--'][j])
  text(.026+.25*j,.853,name,16,c0,bold=True)
 z.set(xlim=(0,35),xticks=range(0,36,5));text(.014,.963,'复原臂 GZ  /  m',16,navy,bold=True);text(.98,.963,'右倾 0°～35°',16,grey,'right')
 text(.98,.037,'横倾角  /  °',14,grey,'right')
 finish('F09_gz',vals,[ff('F09_gz')],64)
 src=raw('02B_三种配载货舱可用空间')
 vals=rd(src);data=[]
 for r1,r2 in zip(vals[:5],vals[10:]):
  data.append({'舱名':r2['hold'],'原配货 t':r1['mass'],'重配 t':r2['mass'],'货重变化 t':float(r2['mass'])-float(r1['mass']),'扣5%型深内余量 m³':r2['D_margin'],'扣6%型深内余量 m³':r2['Dmargin6']})
 new(4.05);head('型深内重配  ·  逐舱货重变化','合计 −680 t')
 y=col(data,'货重变化 t');assert abs(sum(y)+680)<1e-6
 z=ax([.09,.26,.896,.53]);z.bar(range(5),y,width=.56,color=[orange if t<0 else teal for t in y]);z.set(ylim=(-690,650),yticks=[])
 z.axhline(0,color=grey,lw=1);z.set_xticks(range(5),[r['舱名'] for r in data],fontsize=16*scale)
 for i,v in enumerate(y):z.text(i,v+np.sign(v)*120,f'{v:+,.0f} t'.replace('-','−'),color=teal if v>0 else orange,fontsize=16*scale,ha='center',va='center',weight='bold')
 text(.018,.061,'暂扣 5%  ·  CH1 余 73.77 m³',15,navy,bold=True);text(.982,.061,'暂扣 6%  ·  CH4 余 7.92 m³',15,navy,'right',True)
 finish('F10_delta',data,[src],74)
 new(3.73);vals=rd(ff('F10_plan'));head('等载重量比选','出港均为 33,500 DWT')
 tab(['固定艏水','配货 t','出港艉倾 m','抵港艉倾 m'],[[f"{float(u['FPT']):.0f} t",f"{float(u['cargo']):,.2f}",f"{float(u['trim']):.3f}",f"{float(v['trim']):.3f}"] for u,v in zip(vals[::2],vals[1::2])],[.018,.422,.699,.98],.714,.314,17)
 text(.018,.118,'艉部 WBT5 两案均逐程补至 1,530 t。',16,teal,bold=True)
 finish('F10_plan',vals,[ff('F10_plan')],69)
def third():
 src=raw('09_续航与燃油边界');traj=raw('09_增阻10%配载备选航程');fuel=rd(src)
 budget=rd(ff('F12_budget'));rr=rd(traj);v=col(rr,'R10_kn');t=col(rr,'phase')
 v1=float(fuel[1]['speed']);v2=float(fuel[4]['speed']);s0=float(fuel[0]['speed']);s1=float(budget[0]['增阻10%备选'])
 h=(float(fuel[0]['hfo_dep'])-float(fuel[0]['hfo_unusable']))/(float(fuel[0]['hfo_sea'])/float(fuel[0]['hours'])*1.10)
 integ=np.cumsum(np.r_[0,np.diff(t)*(v[:-1]+v[1:])/2*16000/s1]);D=[h*v1,h*v2,integ[-1]]
 assert np.allclose(D,col(rd(ff('F12_range')),'估算 海里'),rtol=0,atol=1e-5)
 for j,r in enumerate(rr):r['累计时间 h']=16000/s1*t[j];r['梯形累计海里']=integ[j]
 if report:wr(o/'F12_integration.csv',rr)
 new(4.58,9.3)
 text(.012,.916,'原桨  ·  目标 16,000 海里',18,navy,bold=True);text(.988,.916,'服务功率 6,255 kW',16,grey,'right')
 labels=['静水 · 原装重油','持续增阻 10% · 原装重油','持续增阻 10% · 减货 59.18 t 后等重增供']
 modes=['出港点折算','出港点折算','沿程积分']
 for x,label in zip([.016,.516,.787,.984],['条件与方法','备料 kn','工作航速 kn','航程 海里']):text(x,.746,label,16,grey,'left' if x<.1 else 'right')
 data=[]
 for j,dist in enumerate(D):
  yy=.586-.216*j
  line(.014,yy+.092,.986,yy+.092)
  p0=[s0,s0,s1][j];vc=[v1,v2,v[0]][j];vx=[v1,v2,v.max()][j]
  text(.015,yy,'持续增阻 10%' if j==2 else labels[j],16,navy,bold=True)
  text(.015,yy-.085,'减货 59.18 t 后等重增供 · 沿程积分' if j==2 else modes[j],15,grey)
  text(.516,yy,f'{p0:.2f}',16,navy,'right')
  text(.787,yy,f'{vc:.3f}' if j<2 else f'{vc:.3f}～{vx:.3f}',16,navy,'right')
  text(.986,yy,f'{dist:,.0f}',20,teal if j!=1 else orange,'right',True)
  data.append({'条件及算法':labels[j]+' · '+modes[j],'备料 kn':p0,'工作航速下限 kn':vc,'上限 kn':vx,'航时 h':h if j<2 else 16000/s1,'航程 海里':dist,'相对目标 海里':dist-16000})
 finish('F12_range',data,[src,traj,ff('F12_budget')],83)
 new(4.87,9.4);vals=rd(ff('F13_eedi'));limit=float(vals[0]['EEDI比较值'])
 text(.014,.926,'EEDI  /  g CO₂/(t·n mile)',18,navy,bold=True);text(.986,.926,f'课程比较值  {limit:.4f}',18,orange,'right',True)
 tab(['方案','额定 kW','参考 kn','服务 kn','EEDI'],[[label,f"{float(r['power']):,.1f}",f"{float(r['Vref']):.4f}",f"{float(r['Vservice']):.3f}",f"{float(r['EEDI']):.4f}"] for label,r in zip(['常规燃油','仅降功率','减阻 10% 并降功率','减阻 10%＋主机减排 25%'],vals)],[.014,.532,.694,.838,.986],.785,.285,15.6)
 text(.015,.152,'参考取 75%，服务取 90%。末行主机减排按单位功计。',15,grey)
 reduction=1-limit/float(vals[0]['EEDI']);main=float(vals[0]['reduction_required'])
 text(.015,.052,f'原案同吨位同航速需总减排 {reduction:.2%}，若辅机固定则主机需减排 {main:.2%}。',15,orange,bold=True)
 for r in vals:
  r['最低功率初筛']=r.pop('meets_line')
  r['指数不高于课程比较值']=float(r['EEDI'])<=limit
 finish('F13_eedi',vals,[ff('F13_eedi'),raw('01_能效与航速取舍'),raw('01_能效计算')],87)
 new(3.3);vals=rd(ff('F02_balance'));head('满载出港重量平衡','单位  t')
 for j,idx in enumerate([0,3,4,2]):
  x=.113+.255*j
  text(x,.636,vals[idx]['组别'],16,grey,'center');text(x,.465,f"{float(vals[idx]['重量 t']):,.2f}",18,blue if j!=3 else teal,'center',True)
  if j<3:text(x+.127,.465,['+','+','='][j],17,grey,'center')
 line(.02,.307,.98,.307)
 text(.5,.143,'货物与其他载荷合计 33,500 t，计入载重量。',16,navy,'center',True)
 finish('F02_balance',vals,[ff('F02_balance')],69)

if __name__=='__main__':
 for report in (True,False):first();second();third()
 wr(q/'计算图重绘.csv',log,'图号 输入与摘要 版式与图例 生成键 PNG摘要 SVG摘要 像素 建议占宽'.split())
