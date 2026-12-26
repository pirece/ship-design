"""按 OOXML 关系和相邻图题导出主册插图、表格及底稿媒体。"""
from base import *
from urllib.parse import unquote
from collections import defaultdict
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
A='{http://schemas.openxmlformats.org/drawingml/2006/main}'
O='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
STORE=M/'media'
MAP={
'01':['B01','G04','F07','F14'],
'02':['B10 G01','B04 G01','B06 G02','B09 G03'],
'06':['B03','G04','F03','F03'],
'07':['B07 G05','F06','F06','G07 B06','F06'],
'08':['F09','F09','F09','F09 F10','F09','F16','F09'],
'09':['F11','F11','F11','B09 G03']}
PAGES={'01':['P01','P02','P07','P13'],'02':['P14','P04','P05','P10 A07'],'06':['P03','P02','P03 A01','P03 A01'],'07':['P06','P06','P06','P05','P07 A05'],'08':['P08','P07 P08','P08 A05','A06','A06','A05','A01'],'09':['P10','P10','P10 A07','P10 A07']}
USAGE={'01':'P01|P02 P03|P03|P06 P09|P07 P08 P14|A04|A04|A04|P10 P14|P12|P12|A08|P13|P13|P01|本人确认',
'02':'P01 P03|A05|P04|P04|P05|P05|P05 P11|P05 A03|A03|A02 A03|P04 A02|P09 A05',
'06':'P03|P02|P03 A01|P03 A01|A01|P08|A01',
'07':'P04 P06|P06|P06|P06|P06|P09|P09 A04|P05 P06|P07|P07|P05 P11|P06',
'08':'P07 P08|P07 P08|P08|P08|P07|P07|P07|P08 A05|A05|A05|A05|P08|P08|P08|P08|P08|A06|A06|A06|A06|A06|A06|A06|A06|A05|A05|A05|P07|A01',
'09':'P10|P10|P10|P10|P10|P10|P10 A07|A07|A07|P11|P11 P14|P11|P11|P10'}
def relations(z,x):
    fold,name=posixpath.split(x)
    path=posixpath.join(fold,'_rels',name+'.rels')
    if path not in z.namelist():return {}
    return {e.get('Id'):posixpath.normpath(posixpath.join(fold,unquote(e.get('Target')))).lstrip('/') for e in ET.fromstring(z.read(path)) if e.get('TargetMode')!='External'}
def tx(n):
    return ''.join(t.text or '' for t in n.iter() if t.tag in {W+'t',A+'t'}).strip()
def crop(n):
    return ' '.join(k+'='+v for x in n.iter(A+'srcRect') for k,v in x.attrib.items()) or '完整画幅'
def port(p,z,entry,cat):
    b=z.read(entry);h=digest(b)
    f=STORE/(h+Path(entry).suffix.lower())
    if cat!='旧稿' and not f.exists(): f.write_bytes(b)
    return h,rel(f) if f.exists() else ''
def media_rows(z,p,cat,checks,notes):
    bins={x for x in z.namelist() if any(part in x for part in ['/media/','/embeddings/']) and not x.endswith('/')}
    seen=set()
    for part in z.namelist():
        if not part.endswith('.xml') or not part.startswith(('word/','ppt/')):continue
        links=relations(z,part)
        node=ET.fromstring(z.read(part))
        # 逐段复查正文、页眉页脚、图例文字和备注中的历史值
        if cat!='旧稿':
            for seg in [tx(n) for n in node.iter() if n.tag in (W+'p',A+'p')]:
                for hit in re.finditer(r'(?<![\d.])(?:8[, ]?310\.70|41[, ]?810\.70|9\.70|490\.393?|14\.28|0\.992)0*(?!\d)',seg):
                    checks.append(dict(source_path=rel(p,ROOT),part=part,number=hit.group(),context=seg[:220]))
            if re.search('notesSlides/notesSlide[0-9]+.xml$',part):
                notes.append(dict(page=int(re.search(r'(\d+).xml$',part).group(1)),part=part,note='\n'.join(tx(n) for n in node.iter(A+'p') if tx(n)),source_path=rel(p,ROOT)))
        # 图表引用嵌入工作簿时，连回真正引用的幻灯片
        if not bins.intersection(links.values()):continue
        where=part
        if '/charts/' in part:
            for s in z.namelist():
                if re.search(r'/slides/slide\d+\.xml$',s) and part in relations(z,s).values():where=s+' → '+part
        parent={c:e for e in node.iter() for c in e}
        for r,entry in links.items():
            if entry not in bins:continue
            refs=[e for e in node.iter() if any(k.startswith(O) and v==r for k,v in e.attrib.items())]
            h,f=port(p,z,entry,cat)
            for num,e in enumerate(refs or [node],1):
                while e in parent and e.tag.split('}')[-1] not in ('pic','drawing','oleObj','p','blipFill'):e=parent[e]
                loc=where
                if part=='word/document.xml':
                    b=node.find(W+'body')
                    while e in parent and parent[e]!=b:e=parent[e]
                    if e in list(b):loc+=f' 第{list(b).index(e)+1}块'
                yield dict(hash=h,file=f,source_path=rel(p,ROOT),part=loc,rId=r,occurrence=num,embedded=entry,crop=crop(e),status='仅留原稿引用' if not f else '已去重归档',category=cat)
                seen.add(entry)
    for name in sorted(bins-seen):
        h,f=port(p,z,name,cat)
        yield dict(hash=h,file=f,source_path=rel(p,ROOT),part='包内无引用',rId='',occurrence='',embedded=name,crop='',status='原包留存',category=cat)
def export():
    STORE.mkdir(exist_ok=True)
    (M/'tables').mkdir(exist_ok=True)
    figs=[];tabs=[];media=[];hits=[];notes=[]
    inputs=[(i,f,'主册') for i,f in book.items() if f.suffix in ('.docx','.pptx')]
    inputs += [(k,ROOT/source(k),'交接') for k in ['00_组长','10B_']]+[('旧',ROOT/s,'旧稿') for s in cfg['旧稿']]
    for k,p,cat in inputs:
        with ZipFile(p) as z:
            media.extend(media_rows(z,p,cat,hits,notes))
            if k not in MAP:continue
            part='word/document.xml'
            body=ET.fromstring(z.read(part)).find(W+'body')
            links=relations(z,part)
            m=n=0
            for i,x in enumerate(body):
                data=dict(book=k,source_path=rel(p,ROOT),source_hash=sha(p),source_locator=part+f' 正文第{i+1}块',revision=p.stem[-4:])
                if x.tag==W+'tbl':
                    title=tx(body[i-1]);match=re.match(r'^(?:附)?表\s*([A]?\d+)\s',title)
                    if not match:raise ValueError((k,i,title))
                    idx=match.group(1);sid='T'+k+'_'+idx
                    f=M/'tables'/(sid+'.csv')
                    rows=[]
                    for tr in x.findall(W+'tr'):
                        row=[]
                        for cell in tr.findall(W+'tc'):
                            row.append('\n'.join(tx(pr) for pr in cell.findall(W+'p')))
                            span=cell.find(W+'tcPr/'+W+'gridSpan')
                            if span is not None:row.extend(['']*(int(span.get(W+'val'))-1))
                        rows.append(row)
                    with f.open('w',encoding='utf-8-sig',newline='') as outf:csv.writer(outf).writerows(rows)
                    tabs.append(dict(asset_id=sid,caption=title,file=rel(f),**data,number=idx,ppt_page=USAGE[k].split('|')[n],report_section=k+' 表 '+idx,rows=len(rows),columns=max(map(len,rows)),condition='本人确认，保留空格' if sid=='T01_16' else '主册显示精度，计算用原表',status='原表摘录'))
                    n+=1
                blips=x.findall('.//'+A+'blip')
                if not blips:continue
                assert len(blips)==1
                r=blips[0].get(O+'embed')
                ent=links[r];h,f=port(p,z,ent,cat)
                title=tx(body[i+1]);m+=1
                assert re.match(r'^图\s*'+str(m)+r'\s',title),title
                dest=MAP[k][m-1]
                act='换视图' if 'B' in dest else '重绘'
                if (k,m) in [('01',2),('06',2)]:act='沿用'
                if (k,m)==('08',7):act='留作历史比较'
                figs.append(dict(asset_id=f'R{k}_{m}',caption=title,file=f,**data,number=m,ppt_page=PAGES[k][m-1],report_section=k+' 图 '+str(m),embedded=ent,rId=r,media_hash=h,crop_or_camera=crop(x),action=act,replacement=dest,condition='旧载况，禁止换入主表' if (k,m)==('08',7) else '主册原始媒体，使用前对照建议素材',status='原图留档'))
            assert n==len(USAGE[k].split('|')) and m==len(MAP[k])
    write(M/'media_references.csv',media)
    write(M/'report_figures.csv',figs)
    write(M/'report_tables.csv',tabs)
    write(M/'speaker_notes_V007.csv',sorted(notes,key=lambda r:r['page']))
    write(Q/'legacy_hits.csv',hits,['source_path','part','number','context'])
    print('图、表、媒体引用、内容哈希、原备注、旧值命中',len(figs),len(tabs),len(media),len(set(r['hash'] for r in media)),len(notes),len(hits))
if __name__=='__main__':export()
