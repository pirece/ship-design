"""生成无需本地服务、网络字体和数据请求的离线图表目录。"""
from link import *
from html import escape
from collections import defaultdict

def directory(items,pages):
    raw=read(I/'sources.csv')
    whole=read(B/'02_drawings/originals.csv')
    docs=read(M/'course_outputs.csv')
    rels=defaultdict(list)
    for r in read(M/'media_references.csv'):
        if r['file']:rels[r['file']].append(Path(r['source_path']).name+' · '+r['part'])
    def files(ss):
        return [[Path(p).name,link(ROOT/p,I)] for p in ss.split('|') if p]
    def path(f):
        return link(B/f,I) if f else ''
    def rows(f):
        with (B/f).open(encoding='utf-8-sig',newline='') as inp:return list(csv.reader(inp))
    cards=[]
    for r in items:
        k=r['asset_id'];g=k[0]
        thumb=r.get('projection') or r.get('file')
        temp=g=='B' and r['status']!='已接入'
        if temp:thumb=r['fallback']
        actions=[]
        for key,label in [('projection','投影 PNG'),('file',{'F':'投影 PNG','G':'报告 PNG','T':'表格 CSV','R':'原图','B':'模型原图','V':'原始文件'}[g]),('report','报告 PNG'),('plain','无标 PNG'),('vector','标注 PDF' if g=='G' else '矢量 SVG'),('plain_vector','无标 PDF'),('data','绘图数据'),('fallback','临时取材')]:
            if r.get(key):actions.append([label if key!='file' or not temp else '待核视图',path(r[key])])
        for f in filter(None,r.get('overlays','').split('|')):actions.insert(-1,[Path(f).stem,path(f)])
        cap=r['caption']
        if g in 'TR':cap=r['book']+'  /  '+cap
        pageset=list(dict.fromkeys(re.findall('[AP][0-9]{2}',r['ppt_page'])))
        books=list(dict.fromkeys(re.findall(r'(?<!\d)(0[126789]|10)(?=[^\d]|$)',r['report_section'])))
        if g=='B':hint=r['layout']+('。临时取材用 '+r['fallback_id'] if temp else '')
        elif g=='R':hint=r['action']+'　'+r['replacement']
        elif g=='G':hint=r.get('note','') or r['condition']
        else:hint=r['condition']
        if k=='T09_7':hint='原稿“中舵”称谓需更正。1.301 m 为转舵包络下界，中舵投影 1.366 m。'
        if k=='T09_10':hint='港用 11.61 t 计入柴油，锅炉正常燃油与航次预算假设需分开。'
        if k=='T01_2':hint='等比起点只用于历史比较，定型值取末列。'
        cards.append(dict(id=k,g=g,title=cap,p=pageset,sec=r['report_section'],b=books,note=hint,condition=r['condition'],state=r['status'],img=path(thumb) if thumb and thumb.lower().endswith(('.jpg','.png','.webp','.jpeg')) else '',actions=actions,src=files(r['source_path']),locator=r['source_locator'],crop=r['crop_or_camera'],refs=rels.get(r['file'],[]),table=rows(r['file']) if g=='T' else [],dest=r.get('replacement','').split()))
    pg=[{**{x:r[x] for x in ('page','title','judgment','numbers','boundary','transition','locator','interval','old_page','primary','secondary')},'refs':files(r['source_path'])} for r in pages]
    ori=[dict(id=r['sheet'],title=r['name'],links=[[t.upper(),link(ROOT/r[t],I)] for t in ('pdf','dwg','dxf')]) for r in whole]
    course=[dict(id=r['part'],title=Path(r['source_path']).name,note=r['author']+'　·　'+r['use']+'　·　'+r['scenario'],url=link(ROOT/r['source_path'],I)) for r in docs]
    src=[dict(id=r['revision'],title=Path(r['source_path']).name,note=r['category']+'　·　'+r['scope']+'　·　'+r['check'],url=link(ROOT/r['source_path'],I)) for r in raw]
    data=[dict(id='CSV',title=f.stem,note='核算数据',url=link(f,I)) for f in sorted((B/'01_data/machine').glob('*.csv'))]
    txt=(S/'preview.html').read_text('utf8')
    payload=dict(pages=pg,cards=cards,whole=ori,course=course,src=src,data=data)
    txt=txt.replace('@@PAYLOAD@@',json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('</','<\\/'))
    ship=next(r for r in cards if r['id']=='B01')
    if ship['state']=='已接入':
        txt=txt.replace('01 册图 1　/　原稿全船视图','B01　/　航行收臂状态').replace('01 册船型','B01 全船艏侧斜俯图')
    txt=txt.replace('@@SHIP@@',ship['img'])
    md(I/'preview.html',txt)
if __name__=='__main__':
    items,pages,missing=inventory()
    directory(items,pages)
