from 共同 import *
from 页稿 import rows
from PIL import Image,ImageOps
old={r['asset_id']:r for r in rd(m/'00_index/assets.csv')}
pages_0={r['page']:r for r in rd(m/'05_mapping/page_assets.csv')}
figs={r['图表代码']:r['PDF 起页'] for r in rd(q/'六册/图表逐项对照.csv')}
folders={r['页码']:g/('主讲' if r['页码'].startswith('P') else '答疑')/r['页码'] for r in rows}
tags=['T01_1 T02_1','T01_2 T06_2','T01_3 T06_3 T06_7','T02_3 T02_4 T02_A1','T02_5 T02_6','T07_2 T07_3 T01_4 R01_4A','R01_3 T08_1 T08_5 T07_9','T08_1 T08_8 T08_12','T07_6 T07_7','T09_5 T09_6 T09_7','T09_10 T09_11 T09_12 T09_13','T01_10 T01_11 T01_12','T01_13 T01_14','T01_5 T09_6','T06_7 T09_1','T02_A1','T02_5 T02_8 T02_9','T01_6 T01_7 T01_8 T07_7','T08_8 T08_25 T08_26 T08_27','T08_17','T09_7','T01_12']
uses=collections.defaultdict(list)
for r in rows:
 for key in ['主图ID','辅图ID','备用ID']:
  for ident in r[key].split():uses[ident].append(r['页码'])
eng=g/'公共素材/工程';chart=g/'公共素材/计算';blank=g/'公共素材/工程净图';thumbnail=g/'公共素材/缩略图'
thumbnail.mkdir(parents=True,exist_ok=True)
index={};srcnotes=[];model=[];bridge=[];entries=[]
title={'B07':'五舱等效货面纵剖','F08_liquid':'逐舱移液的修正 GM 和总自由液面矩','F10_delta':'限制在型深内时五个货舱的货重增减','CH1_section':'CH1 原剖及独立货面高程尺','F07_trim':'补水与不补水的艉倾变化','F08_states':'四个典型载况的艉倾与修正 GM','F11_power':'服务点交线与功率需求','F12_range':'原装重油折算和增供后沿程积分','F13_eedi':'常规燃油和三个能效试算','F05_load':'失去一台发电机后的静态余量','F02_balance':'满载出港三个重量分项','F06_capacity':'货面与型深之差及净容余量','F10_plan':'原配货和固定艏水 680 t 比选','F14_cost':'基准配置成本，单位万元','G08_plan':'03D 常开货舱风筒加高备选 · 96 点'}
widths={r['图号']:r['建议占宽'] for r in rd(q/'计算图重绘.csv')}
widths.update({P(r['文件名']).stem:r['最小建议投影占宽'] for r in rd(q/'图纸/工程配图核查.csv') if '_report' not in r['文件名']})
state={'F08_liquid':'08C 满载加密 270 点。修正 GM 最低与液面矩最高分属两处。','F10_delta':'08D 备选，固定艏水 680 t，逐舱重配。','CH1_section':'AP 前 149.000 m，横向轮廓为原图。独立高度尺按 07 表值。','G06_plan':'艉部 WBT5 两案共用。艏尖舱固定水仅限 08D 备选。','F08_states':'08 表 1 的四端点。指定开口可靠关闭。','F10_plan':'08D 同法端点。主案抵港不以此表替换 08 主表。','F13_eedi':'75% 功率作参考，90% 功率作服务点。课程比较值 4.6745 g CO₂/(t·n mile)。','F12_range':'前两行出港点折算，第三行持续增阻，减货等重增供后按时间积分。','F14_cost':'只计基准配置。间接费率 7.5%，再计预备费率 5%。','F05_load':'四吊与单泵同时投入，失一台后只比较静态容量。','G08_plan':'03D 备选。主舱盖可靠关闭，常开风筒替换后共 96 点。','F11_power':'清洁静水，原桨。额定扭矩以上仅示需求。','F07_trim':'08 航程网格，两组分别按里程排序。末端与四端点表分列。'}
def sub(p):return rel(p,g) if p else ''
def link(f,home=g):return os.path.relpath(f,home).replace('\\','/')
for ident,pages in uses.items():
 prev=old.get(ident,{})
 dest=folders[pages[0]];dest.mkdir(parents=True,exist_ok=True)
 clean=None;data=None;vec=None
 png=eng/(ident+'.png')
 if not png.exists():png=chart/(ident+'.png')
 if png.is_file():
  vec=png.with_suffix('.pdf' if png.parent==eng else '.svg')
  if png.with_suffix('.csv').exists():data=png.with_suffix('.csv')
 else:
  png=dest/(ident+'.png')
  src=m/(prev['projection'] if ident.startswith('G') else prev['file'])
  cp(src,png)
  if ident.startswith('F'):
   data=png.with_suffix('.csv');cp(m/prev['data'],data)
   if prev.get('vector'):
    vec=png.with_suffix('.svg');cp(m/prev['vector'],vec)
 if ident.startswith('B'):
  rawfile=m/prev['file']
  if png.parent==eng:
   clean=dest/(ident+'_plain.png');cp(rawfile,clean)
  assert sha(clean or png)==sha(rawfile)
  model.append([ident,sub(clean or png),sub(png),title.get(ident,prev['caption']),prev['condition'],sha(rawfile)])
 if ident.startswith('G') or ident=='CH1_section':
  sourceid=ident if ident!='CH1_section' else 'G05_CH1'
  clean=blank/(sourceid+'_plain.png');cp(m/old[sourceid]['plain'],clean)
 if ident=='G01_deck':
  # 总图只做位置索引，单独在 CR3 图标中心。
  cp(clean,png)
 if ident=='B02':
  data=dest/'F01_seams.csv'
  wr(data,[{'接缝':r['seam'],'有效点':r['valid_samples'],'原法向夹角 °':prevv['max_angle_deg'],'现法向夹角 °':r['max_angle_deg']} for prevv,r in zip(rd(ff('F01_seams'))[:2],rd(ff('F01_seams'))[2:])])
 if ident=='F12_range':cp(ff('F12_budget'),dest/'F12_budget.csv')
 with Image.open(png) as im:
  dims=f'{im.width} × {im.height}'
  thumb=thumbnail/(ident+'.jpg')
  im.thumbnail((640,360));canvas=Image.new('RGB',im.size,'white');canvas.paste(im,mask=im.getchannel('A') if 'A'in im.getbands() else None)
  canvas.save(thumb,quality=87,optimize=True)
 state_txt=state.get(ident,prev.get('condition',''))
 if ident=='G01_CR3':state_txt='航行收存姿态，回转中心用于几何覆盖校核。'
 if ident=='F06_capacity':state_txt='CH1～CH3 使用部分围板空间，按平舱和主舱盖可靠关闭计算。'
 if ident=='F13_tank':state_txt='仅按罐体占位试算空间，未完成分舱。'
 label=title.get(ident,prev.get('caption',''))
 if ident=='B07':state_txt='按 07 配货。为显示围板内状态，局部货体作展示省略。计量以 07 控制面和暂扣率为准。'
 index[ident]=dict(ID=ident,题名=label,状态=state_txt,使用页=' '.join(pages),首选图=sub(png),无标注原图=sub(clean),矢量=sub(vec),数据=sub(data),缩略图=sub(thumb),像素=dims,建议占宽=widths.get(ident,'单图放大' if ident.startswith('F') else '按细节裁放'),SHA256=sha(png))
 assert all(f.exists() for f in [png,data,clean,vec]if f)
 srcnotes.append([ident,prev.get('source_path',{'F10_delta':rel(raw('02B_三种配载货舱可用空间')),'CH1_section':old['G05_CH1']['plain'],'F08_liquid':rel(raw('08C_满载航程加密复算'))}.get(ident)),sub(png),sha(png)])
assert len(model)==12
wr(g/'05_资产索引.csv',index.values());wr(q/'取材图源.csv',srcnotes,['ID','源档标识','取材内位置','SHA256'])
wr(g/'公共素材/船模状态.csv',model,['ID','原视图','默认图','标题','状态','原图SHA256'])
video=g/'候场/绕视_9秒.mp4';cp(bl/'renders/B3_33500_Orbit.mp4',video)
poster=video.parent/'静帧备份.png'
subprocess.run(['ffmpeg','-v','error','-y','-ss','3','-i',video,'-frames:v','1',poster],check=True)
cp(q/'整合/答疑.md',g/'03_答辩问答.md')
extras={'P02':['F01_seams'],'P05':['B06'],'P06':['CH1_section'],'P07':['F08_liquid'],'P09':['F10_delta'],'P11':['F12_integration','F12_budget']}
service=rd(raw('09_服务点与空泡初筛'))
mini=[]
for sid,desc in [('eq','正浮'),('dep','满载出港'),('arr','满载抵港')]:
 v0=next(v for v in service if v['工况']==sid and v['状态']=='at90')
 v1=next(v for v in service if v['工况']==sid and v['状态']=='at14')
 mini.append([desc,v1['PB_kW'],6255,6255-float(v1['PB_kW']),v0['speed_kn'],v0['rpm']])
wr(folders['P10']/'F11_服务点小表.csv',mini,['原机原桨','14 kn 需求 kW','服务功率 kW','余量 kW','服务航速 kn','服务转速 r/min'])
table_more={'P10':[folders['P10']/'F11_服务点小表.csv'],'P11':[chart/'F12_integration.csv',folders['P11']/'F12_budget.csv']}
lookup={'G05_CH1':'CH1_section','F01_seams':'B02','F12_integration':'F12_range','F12_budget':'F12_range','F04_radius':'G01_CR3','F10_limits':'F10_delta','F16_vents':'G08_elevation','F09_openings':'G08_plan','G01_profile':'B10','G02_bridge':'G03_sight','G07_section':'G02_engine'}
for j,r in enumerate(rows):
 no=r['页码'];h=folders[no];h.mkdir(parents=True,exist_ok=True);ids=' '.join([r[key] for key in ['主图ID','辅图ID','备用ID']]).split()
 tbl=h/(no+'_屏显数表.csv')
 # 只含本页取用项，曲线全精度和数值列由下方原表补充。
 lines=[]
 for i,v in enumerate(r['屏显数字及单位'].split('；'),1):
  vnum=re.sub(r'^(01 |07 |08B |09B |09C )','',v)
  rawvals=re.findall(r'(?<![a-zA-Z])(?<!\d)[+−]?\d[\d,]*(?:\.\d+)?',vnum)
  nums=[n.replace('−','-').replace(',','').lstrip('+')for n in rawvals]
  lines.append([no,i,v,r['适用条件'],r['图源及页表号']]+nums)
 size=max(len(line0) for line0 in lines)
 wr(tbl,[line0+['']*(size-len(line0)) for line0 in lines],['页码','顺序','读数含单位','条件','来源']+['屏显值'+str(ix+1)for ix in range(size-5)])
 tbs=[sub(tbl)]+[index[key]['数据'] for key in ids if index[key]['数据']]+[sub(f)for f in table_more.get(no,[])]
 r['可编辑数表']='|'.join(tbs)
 r['主图相对路径']=index[r['主图ID']]['首选图']
 r['辅图相对路径']='|'.join(index[z]['首选图']for z in r['辅图ID'].split())
 r['备查相对路径']='|'.join(index[z]['首选图']for z in r['备用ID'].split())
 r['定版PDF定位']='，'.join(z[1:3]+' '+('表' if z[0]=='T' else '图')+z.split('_')[1]+' 第'+figs[z]+'页' for z in tags[j].split())
 md=[f"# {no}　{r['标题']}",r['唯一核心结论'],r['屏显数字及单位']+'。',r['适用条件'],'## '+r['图题']]
 for role,key in [('主图','主图ID'),('辅图','辅图ID'),('备查','备用ID')]:
  for key2 in r[key].split():
   it=index[key2];buttons=['['+tag+']('+link(g/it[z],h)+')' for z,tag in [('首选图','默认图'),('无标注原图','原图'),('矢量','矢量'),('数据','数表')] if it[z]]
   md.append(f"**{role}　{key2}　{it['题名']}**　"+'　'.join(buttons)+'\n\n'+it['状态']+'　'+it['建议占宽'])
 md+=['## 数据与出处','　'.join('['+P(f).stem+']('+link(g/f,h)+')'for f in tbs),r['图源及页表号']+'。'+r['定版PDF定位']+'。','**转场**　'+r['转场句'],'[返回目录](../../04_取材预览.html#'+no+')']
 put(h/'取材.md','\n\n'.join(md));r['本页索引']=sub(h/'取材.md')
 origin=pages_0[no]
 for oldid in (origin['primary']+' '+origin['secondary']).split():
  newid=lookup.get(oldid,oldid)
  if oldid.startswith(('R0','T0')):route=sub(tbl);newid=no+'_屏显数表';why='摘入本页，原表或原图以成稿编号定位'
  elif oldid in ('F01_seams','F12_budget','F12_integration'):
   route=next(t for t in tbs if oldid in t);newid=oldid;why='保留为数表'
  else:
   route=index[newid]['首选图'];why='用于本页' if newid in ids else '转入 '+index[newid]['使用页']
  if oldid=='T02_8' and no=='P05':why='更正为 02 表 5、6，表 8 仅对应层高'
  bridge.append([no,oldid,newid,route,why])
 for ii in ids:
  if ii not in (origin['primary']+' '+origin['secondary']).split():bridge.append([no,'新增或移入',ii,index[ii]['首选图'],'本页 '+('备查' if ii in r['备用ID'].split() else '默认')])
wr(g/'01_逐页定稿.csv',rows)
wr(g/'06_原ID与定稿对应.csv',bridge,['页码','原ID','定稿ID','成品路径','处理'])
put(g/'00_先读我.md',"""# 33,500 DWT 双舷侧散货船　｜　B 组汇报取材 V009

[从缩略图目录开始](04_取材预览.html)　·　[逐页定稿](01_逐页定稿.csv)　·　[主讲稿](02_主讲稿.md)　·　[答辩问答](03_答辩问答.md)

董昱彤主讲，14 页共 540 秒。8 个答疑主题单列。先按一次航行讲货量、装载和浮态，再讲推进、航程、能效与费用。沿用深海蓝、青色与橙色强调，风险和限制用橙色。各页取材.md 的第一张为默认主图，辅图与备查分列。曲线数表保留原精度。多路径用竖线分隔，相对路径从本目录起算。表号与页码均指 V009 成稿或注明的专项原件。

- [图片与状态](05_资产索引.csv)列出唯一插图、原图、矢量件、数据和建议宽度。无后缀的图用于投影，_report 用于纸面，_plain 为无标注来源。公共素材按编号共用。制图时只选首选图列。关键读数若并排放不下，分步放大显示或取本页数表大字排版。
- [原编号对应](06_原ID与定稿对应.csv)覆盖原来 22 个主题。旧表格摘取当前需要的项目，旧封面、讲者安排、预览与过期图不进入成稿。
- [船模状态](公共素材/船模状态.csv)含 12 个视图。B01 在正式计时开始后静置。[九秒绕视](候场/绕视_9秒.mp4)仅供候场，另备[静帧](候场/静帧备份.png)。B09 为原桨。B10 为出港，两端标注不能拿作抵港吃水。
- 固定原案为 B3 v002、原配货、原机原桨、WBT5 对称补水和主案 66 点。03D 的 96 点、08D 固定艏水、新桨和减货增供均独立标注。03A 机舱侧视仅示位置。P05 设备用 G02_engine，电力读 02 表 6。
- P06 附 CH1 的独立高度说明。货面高度取自 07 的配载计算。为显示围板内的装载状态，B07 省略围板外梁拱下的部分货体。装货容积按计算控制面和结构扣除率核算。
- P07 航程网格与主表端点分列。P11 三行分别说明工作速度和计算方法。P12 的比较值为 4.6745 g CO₂/(t·n mile)。A05 中谷物与常开风筒各自打开。
- 全包本地解压使用。图题和转场可直接取用，文件夹内无演示稿。""")
print('主讲与答疑',len(rows),'定稿图',len(index),'对应行',len(bridge))
