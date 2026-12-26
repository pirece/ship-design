"""重读六册 Word 与 PDF。此脚本仅生成核查目录，原始文档只读。"""
from 六册定稿 import qa,v,base,root,main,mat,white,eng,fig,read,dong,meng,cases,states,cargo,svc,ids,actions
from pathlib import Path
from urllib.parse import urlparse,unquote
from collections import Counter
from hashlib import sha256
from zipfile import ZipFile
from docx import Document
from docx.oxml.ns import qn
from lxml import etree as E
from PIL import Image
import csv, fitz, json, posixpath, io, re, math

def hashid(x):return sha256(x).hexdigest()
def clean(t):return re.sub(r'\s+','',t).replace('−','-').replace('～','~')
def record(file,rows):
    with (qa/file).open('w',encoding='utf-8-sig',newline='') as h:
        w=csv.writer(h)
        w.writerows(rows)
def table_data(t):
    return [[c.text for c in r.cells] for r in t.rows]
def shape_data(d,s):
    node=next(s._inline.iter(qn('a:blip')))
    assert node.get(qn('r:link')) is None
    return d.part.related_parts[node.get(qn('r:embed'))].blob
def assets(d,n):
    imgs=iter(d.inline_shapes)
    tabs=iter(d.tables)
    result={}
    for p in d.paragraphs:
        if p.style.name!='Caption':continue
        m=re.match(r'^(附)?(图|表)\s*([A-Z]?\d+[A-Z]?)',p.text)
        assert m,p.text
        typ='R' if m[2]=='图' else 'T'
        key=f'{typ}{n}_{m[3]}'
        assert key not in result,key
        if typ=='R':
            item=next(imgs)
            blob=shape_data(d,item)
            im=Image.open(io.BytesIO(blob))
            dim=f'{im.width}×{im.height} px'
            im.verify()
        else:
            item=next(tabs)
            blob=json.dumps(table_data(item),ensure_ascii=False).encode()
            dim=f'{len(item.rows)} 行 {len(item.columns)} 列'
            assert p._p.getnext() is item._tbl
        result[key]=(p.text,hashid(blob),dim)
    assert len(result)==len(d.tables)+len(d.inline_shapes)
    return result
def relations(z):
    names=set(z.namelist())
    external=[]
    assert z.testzip() is None
    for name in names:
        if not name.endswith(('.xml','.rels')):continue
        doc=E.fromstring(z.read(name))
        if not name.endswith('.rels'):continue
        folder=posixpath.dirname(posixpath.dirname(name))
        for rel in doc:
            link=rel.get('Target')
            if rel.get('TargetMode')=='External':
                assert rel.get('Type').endswith('/hyperlink') and urlparse(link).scheme=='https' and urlparse(link).netloc,link
                external.append(link)
            else:
                target=posixpath.normpath(posixpath.join(folder,unquote(link))).lstrip('/')
                assert target in names,target
    for name in ['word/document.xml','word/footnotes.xml','word/header1.xml','word/footer1.xml']:
        el=E.fromstring(z.read(name))
        relfile='word/_rels/'+name[5:]+'.rels'
        ids=set() if relfile not in names else {r.get('Id') for r in E.fromstring(z.read(relfile))}
        for e in el.iter():
            for attr,value in e.attrib.items():
                if attr in (qn('r:id'),qn('r:embed')):assert value in ids,(name,value)
            assert e.tag not in [qn('w:'+k) for k in ('ins','del','moveFrom','moveTo','commentRangeStart')]
    return sorted(external)
files={
'R01_1':white/'B01_full_bow.png','R01_2':mat/'02_drawings/G04/G04_body_report.png',
'R01_3':fig/'F07_trim_report.png','R01_4':fig/'F14_cost_report.png','R01_4A':eng/'CH1_section_report.png',
'R09_1':fig/'F11_power_report.png','R09_2':mat/'03_figures/F11/F11_resistance_report.png',
'R09_3':mat/'03_figures/F11/F11_openwater_report.png','R09_4':white/'B09_prop_stern.png'}
index={r['asset_id']:r for src in ['report_figures','report_tables'] for r in read(mat/'05_mapping'/(src+'.csv'))}
assert len(index)==118
mapping=[['图表代码','处理','原母本','原定位','原题注','成稿','成稿题注','PDF 起页','原规模','成稿规模','原图或表内容 SHA256','成稿图或表内容 SHA256','新版配图路径或沿用依据']]
pages=[['文件','页','正文及脚注字符数（去空白）','嵌图数','题注','可辨识续表','页码和总页数','图题同页','超出版面字符','点阵复核']]
codes=[['文件','页','原文检索值','情景与处置']]
books=[['母本','母本 SHA256','定稿','DOCX SHA256','阅读件','PDF SHA256','页','段落','表','表格单元格','图','脚注','含等式文字段落','书签','外部文献链接','包结构及阅读件回查']]
checks=[['项目','位置','原数据或计算来源','未舍入值','成稿显示值','绝对差','末位半单位','结论']]
def check(label,where,src,raw,shown):
    x=float(raw)
    s=shown.replace(',','').replace('−','-')
    shown_num=float(s)
    tol=.5*10**(-len(s.split('.')[-1]) if '.' in s else 0)
    err=abs(x-shown_num)
    assert err<=tol+1e-10,(label,where,x,shown,err,tol)
    checks.append([label,where,src,raw,shown,err,tol,'通过'])
all_docs={}
for n in actions:
    src=next(base.glob(n+'_*.docx'))
    final=next(main.glob(n+'_*.docx'))
    out=v/'02_阅读版'/(final.stem+'.pdf')
    original=Document(src)
    d=Document(final)
    all_docs[n]=d
    pdf=fitz.open(out)
    assert 'Microsoft' in pdf.metadata['producer'] or 'Word' in pdf.metadata['producer']
    titles=assets(d,n)
    old=assets(original,n)
    assert old.keys()<=titles.keys()
    assert len(set(h for k,(_,h,_) in titles.items() if k[0]=='T'))==len(d.tables)
    assert all(index[k]['source_hash']==hashid(src.read_bytes()) for k in old)
    assert all(z._p.xpath('./w:pPr/w:keepNext') for z in d.paragraphs if z._p.xpath('.//w:drawing'))
    assert all(row._tr.xpath('./w:trPr/w:cantSplit') for t in d.tables for row in t.rows)
    assert all(t.rows[0]._tr.xpath('./w:trPr/w:tblHeader') for t in d.tables)
    full=[clean(pg.get_text()) for pg in pdf]
    texts=[clean(pg.get_text(clip=fitz.Rect(40,60,570,740))) for pg in pdf]
    searchable=''.join(texts)
    for p in d.paragraphs:
        assert clean(p.text) in searchable,(n,p.text)
    data=[table_data(t) for t in d.tables]
    vals=[x for rows in data for row in rows for x in row]
    for s in vals:assert clean(s) in searchable,(n,s)
    assert not any(x in searchable for x in ['待组员','待交稿','下轮补图','请重新求解','待集体确认','。‚','。，','�','□','Error!','错误!未找到引用源'])
    with ZipFile(final) as z,ZipFile(src) as srcz:
        ex=relations(z)
        assert ex==relations(srcz)
        refs=E.fromstring(z.read('word/footnotes.xml'))
        notes={el.get(qn('w:id')):''.join(el.itertext()) for el in refs if el.get(qn('w:type')) is None}
        ids0=lambda doc:[r.get(qn('w:id')) for r in doc.element.xpath('//w:footnoteReference')]
        assert ids0(original)==ids0(d)
        assert set(notes)==set(ids0(d))
        for k,text in notes.items():assert clean(text) in searchable,(n,k,text)
        fields=' '.join(e.text for e in E.fromstring(z.read('word/footer1.xml')).iter(qn('w:instrText')))
        assert 'PAGE' in fields and 'NUMPAGES' in fields
    bms=d.element.xpath('//w:bookmarkStart')
    assert len(bms)==len(original.element.xpath('//w:bookmarkStart'))==len(d.element.xpath('//w:bookmarkEnd'))
    page_of={}
    for key,(caption,digest,dim) in titles.items():
        ix=[i for i,page in enumerate(texts,1) if clean(caption) in page]
        assert len(ix)==1,(key,caption,ix)
        page_of[key]=ix[0]
        orig,od,odim=old.get(key,('','',''))
        source=index.get(key,{})
        status='新增' if not orig else '替换' if digest!=od else '保留'
        if orig and caption!=orig and digest==od:status='保留，更新题注'
        if key in files:
            assert hashid(files[key].read_bytes())==digest,key
            ref=files[key].relative_to(root).as_posix()
        else:ref='同号原件' if '保留' in status else '表格内容见定稿，原表见原定位'
        mapping.append([key,status,source.get('source_path',''),source.get('source_locator',''),orig,final.name,caption,ix[0],odim,dim,od,digest,ref])
    headers={k:clean(''.join(rows[0])) for k,rows in zip([s for s in titles if s.startswith('T')],data)}
    for i,pg in enumerate(pdf):
        j=i+1
        assert 'V009' in full[i] and f'第{j}页，共{len(pdf)}页' in full[i],(n,j)
        assert len(texts[i])>90,(n,j)
        ids_on=[k for k,x in page_of.items() if x==j]
        figs=[k for k in ids_on if k.startswith('R')]
        info=pg.get_image_info()
        assert len(info)==len(figs),(n,j,len(info),figs)
        for a in info:assert pg.rect.contains(fitz.Rect(a['bbox']))
        bad=[w[4] for w in pg.get_text('words') if w[0]<28 or w[2]>580 or w[1]<10 or w[3]>780]
        assert not bad,(j,bad)
        repeats=[]
        seq=list(headers)
        for k,h in headers.items():
            c=seq.index(k)
            last=page_of[seq[c+1]] if c+1<len(seq) else len(pdf)
            if page_of[k]<j<=last and texts[i].startswith(h):repeats.append(k)
        pix=pg.get_pixmap(matrix=fitz.Matrix(.85,.85))
        assert pix.width>400 and pix.height>600
        pages.append([out.name,j,len(texts[i]),len(info),'、'.join(ids_on),'、'.join(repeats),'一致','一致',len(bad),'已渲染'])
        for val in re.findall(r'(?<![\d.])(?:9\.700|490\.39|8,?310\.70|41,?810\.70|14\.28|14\.30|0\.992)(?![\d])',pg.get_text()):
            source={'9.700':'早期参考吃水，仅回算。','490.39':'旧吃水下 14 kn 的阻力。','14.30':'早期图谱曲线，主案按表 6。','8,310.70':'等比缩尺空船起点。','41,810.70':'等比缩尺排水量起点。'}
            codes.append([out.name,j,val,source[val]])
    books.append([src.name,hashid(src.read_bytes()),final.name,hashid(final.read_bytes()),out.name,hashid(out.read_bytes()),len(pdf),len(d.paragraphs),len(d.tables),len(vals),len(d.inline_shapes),len(notes),sum('=' in p.text for p in d.paragraphs),len(bms),len(ex),'通过'])
    print(n,len(pdf),'页',len(vals),'个单元格',len(notes),'个脚注')
assert len(mapping)==120
assert {r[0] for r in mapping[1:]}==set(index)|{'R01_4A'}
record('图表逐项对照.csv',mapping)
record('逐页回读.csv',pages)
record('母本与同版阅读件核验.csv',books)
record('历史数值定位.csv',codes)


# 只从同一情景的原表取值，定稿显示数不参与原值计算。
all_tables={n:{i:table_data(t) for i,t in enumerate(d.tables,1)} for n,d in all_docs.items()}
def verify(n,tab,row,col,label,ref,raw,shown=None):
    value=all_tables[n][tab][row][col] if shown is None else shown
    check(label,f'{n} 表 {tab} 数据行 {row} 第 {col+1} 列',ref,raw,value.strip('%'))
for i,case in enumerate(cases,1):
    for n,t in [('01',5),('06',6),('08',1)]:
        for j,k in enumerate(['排水量 t','艏吃水 m','艉吃水 m','纵倾 m','GM0'],1):
            verify(n,t,i,j,k,'四况主表 / '+case,states[k,case])
    for j,k in enumerate(['area_30_limit','GM0']):
        verify('08',12,3+3*j,1+i,k,'四况主表 / '+case,states[k,case])
for i,hold in enumerate(['CH1','CH2','CH3','CH4','CH5'],1):
    for n,t,ks in [('01',4,['货量','需求','估计使用容积','余量',None,'装满高度']),('07',3,['货量','需求','余量','装满高度','顶距'])]:
        for j,k in enumerate(ks,1):
            if k:verify(n,t,i,j,k,'五舱配货 / '+hold,cargo[k,hold])
    assert abs(cargo['货量',hold]*1.19-cargo['需求',hold])<1e-8
    assert abs(cargo['控制面毛容',hold]*.95-cargo['需求',hold]-cargo['余量',hold])<1e-8
lin=meng.parents[1]/'lin-senqi/11_数据与核算依据'
for i,r in enumerate(read(lin/'02_起重机覆盖核算.csv'),1):
    verify('02',4,i,1,'中心','02_起重机覆盖核算',r['x'])
    verify('02',4,i,3,'舱口','02_起重机覆盖核算',r['required_rim'])
    verify('02',4,i,4,'舱界','02_起重机覆盖核算',r['required_hold'])
    verify('02',4,i,5,'余量','02_起重机覆盖核算',float(r['radius'])-float(r['required_hold']))
for i,r in enumerate(read(lin/'02_机电设备外包络及重量.csv'),1):
    assert all_tables['02'][5][i][0]==r['编号']
    length,width=all_tables['02'][5][i][2].split(' × ')
    low,high=all_tables['02'][5][i][3].split('～')
    for k,raw,display,j in [('xG',r['xG'],None,1),('长',float(r['x艏'])-float(r['x艉']),length,2),('宽',float(r['y左'])-float(r['y右']),width,2),('z低',r['z低'],low,3),('z高',r['z高'],high,3),('重量',r['t'],None,4)]:
        verify('02',5,i,j,k,'02_机电设备外包络及重量',raw,display)
for i,r in enumerate(read(lin/'02_电力负荷概算.csv'),1):
    for j,k in enumerate(['基负荷kW','吊机kW','泵与处理kW','合计kW','运行台数','负载率'],1):
        verify('02',6,i,j,k,'02_电力负荷概算',float(r[k])*(100 if k=='负载率' else 1))
hyd=meng.parents[1]/'wang-hongyi/11_数据与核算依据/06_正浮静水力55点及派生量.csv'
for i,r in enumerate(read(hyd),1):
    for j,k in enumerate(['T','delta','aw','lcb','lcf','kb','kmt','tpc']):
        verify('06',7,i,j,k,hyd.stem,r[k])
tanks=read(meng/'07_46个液舱汇总与四况重量.csv')
lookup={r['name']:r for r in tanks}
assert len(lookup)==46
for table in [10,11]:
    for i,r in enumerate(all_tables['07'][table][1:],1):
        for j,k in enumerate(['gross','net','x','y','z'],2):
            verify('07',table,i,j,k,'07_46个液舱汇总与四况重量 / '+r[0],lookup[r[0]][k])
for i,r in enumerate(all_tables['07'][8][1:],1):
    members=[s for s in tanks if s['group']==r[0]]
    assert len(members)==int(r[1])
    for j,k in enumerate(['gross','net']+cases,3):
        total=sum(float(m[k]) for m in members)
        verify('07',8,i,j,k,'07_46个液舱汇总与四况重量 / '+r[0],total)
        if j<=5:verify('02',7,i,j-1,k,'07_46个液舱汇总与四况重量 / '+r[0],total)
for i,r in enumerate((s for s in read(meng/'07_液舱分级与自由液面.csv') if s['舱号']=='WBT5P'),1):
    for j,k in enumerate(['体积分数','水平液位BL m','估计净容积m³','质量t','x AP','z BL','自由液面矩tm']):
        verify('07',9,i,j,k,'07_液舱分级与自由液面 / WBT5P',float(r[k])*(100 if j==0 else 1))
crit=read(meng/'08_一般衡准与开口情景.csv')
for i,config in enumerate(['normal','CH1','CH2','CH3','CH4','CH5'],1):
    for c,case in enumerate(cases[:2]):
        rows=[r for r in crit if r['设置']==config and r['工况']==case]
        verify('08',8,i,2+2*c,'30° 后两舷面积小值','08_一般衡准与开口情景 / '+case+' / '+config,min(float(r['area_30_limit']) for r in rows))
for i,code in enumerate(ids,1):
    ref='09_服务点与空泡初筛 / '+code
    a=svc[code,'at14']
    b=svc[code,'at90']
    for j,k in enumerate(['RT_kN','PE_kW','PB_kW','rpm'],1):
        verify('09',5,i,j,k,ref+' / at14',a[k])
    for j,k in enumerate(['speed_kn','rpm'],1):
        verify('09',6,i,j,k,ref+' / at90',b[k])
    for j,k in enumerate(['immersion','thrust_kN','required_EAR','margin'],1):
        verify('09',8,i,j,k,ref+' / at90',b[k])
    if i<=3:
        for j,k in enumerate(['RT_kN','PB_kW','rpm'],1):verify('01',9,i,j,k,ref+' / at14',a[k])
        verify('01',9,i,4,'功率余量',ref+' / 6255－PB',6255-float(a['PB_kW']))
        verify('01',9,i,5,'服务航速',ref+' / at90',b['speed_kn'])
for i,r in enumerate(read(dong/'09_续航与燃油边界.csv'),1):
    for j,k in enumerate(['speed','hfo_dep','loaded_hfo_range_nm','max_range_hfo_nm'],1):
        verify('09',11,i,j,k,'09_续航与燃油边界 / '+r['mode'],r[k])
    if i==1:
        for j,k in enumerate(['cap','98','sea','port','reserve','unusable','dep','arr','spare'],1):
            for col,fuel in enumerate(['hfo','mdo'],1):
                name=fuel+'_'+k
                if name!='hfo_port':verify('09',10,j,col,name,'09_续航与燃油边界 / 设计预算',r[name])
nodes=read(dong/'09_增阻10%配载备选航程.csv')
dist=0
for idx,r in enumerate(nodes):
    if idx:
        prev=nodes[idx-1]
        dist+=(float(r['phase'])-float(prev['phase']))*(float(prev['R10_kn'])+float(r['R10_kn']))*.5*16000/13.45
    if idx%10==0:
        for j,k in enumerate(['FP','AP','trim','GM','R10_kn'],1):
            verify('09',13,1+idx//10,j,k,'09_增阻10%配载备选航程',r[k])
        verify('09',13,1+idx//10,6,'累计海里','09_增阻10%配载备选航程 / 梯形积分',dist)
curve=read(dong/'09_各吃水阻力推进曲线.csv')
assert len(curve)==125
for code in ids:
    assert sorted(float(r['speed_kn']) for r in curve if r['工况']==code)==[10+.25*i for i in range(25)]
for i,r in enumerate([s for s in curve if s['工况']=='eq' and (float(s['speed_kn'])*2).is_integer()],1):
    for j,k in enumerate(['speed_kn','RT_kN','PE_kW','PB_kW','rpm','J','eta_total']):
        verify('09',14,i,j,k,'09_各吃水阻力推进曲线 / eq',r[k])
record('关键数值回查.csv',checks)
print('数值核对',len(checks)-1,'项')

