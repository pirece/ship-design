"""联结逐页计划、工程图、计算图、主册与外部渲染的相对路径。"""
from base import *
from urllib.parse import quote
from PIL import Image
MODELS=B/'04_models'
RENDERS=B.parent/'blender/renders'
views="""B01_full_bow|航行收臂、关盖，全船含水下部分|艏侧斜俯|P01|01 图1|R01_1|船体占右六成，左侧留标题与署名
B02_bow_lines|B3 v002 艏部与两条接缝，型线参考另存|艏部近景|P02|06 图2|G04_body|右上留接缝引线，禁用虚构旧艏
B03_hull_dwl|船壳等排水正浮，吃水 10.218 m|水线侧视|P03|06 图1|R06_1|沿水线两端留标高，备用图含上建
B04_deck_top|收臂上甲板、五舱与四个回转中心|正投影俯视|P04|02 图2|G01_deck|保留舱号和回转中心两侧空白
B05a_closed|CH3 关盖，CR2 与 CR3 收存|同机位甲板局部|P04 A02|02 附表A1|02C_折叠|与开盖图等宽并排，留中缝
B05b_open|CH3 开盖 89°，双臂抬起 20° 几何试算|同机位甲板局部|P04 A02|02 附表A1|02C_舱盖折叠|与关盖图等比对齐，右侧留角度
B06_engine_cut|主机、锅炉、机组、轴系及服务舱|艉机舱剖视|P05|02 图3、07 图4|G02_engine|两侧留出设备引线，框体表示位置
B07_cargo_cut|CH5 至 CH1 实装货面、围板和型深线|纵向剖切|P06|07 图1|G05_profile|上方留货面高度，保留空舱原图
B08a_wbt5_dep|满载出港，WBT5 左右空舱|艉部同位剖视|P07|01 图3、08|G06_dep|与抵港等宽，外侧留水量
B08b_wbt5_arr|满载抵港，WBT5 左右各 765 t|艉部同位剖视|P07|01 图3、08|G06_arr|同出港镜位，勿更改货面
B09_prop_stern|原四叶桨直径 5.2298 m、轴和舵|艉侧下方|P10 A07|09 图4|G03_stern|左下留净空说明，备选桨另列
B10_profile_dep|满载出港实际水线，左艉右艏|右舷正侧视|P14|01 结论|G01_profile|横向通栏，下方留出致谢和异工况说明"""
replacements={'01':['B01','G04_body','F07_trim','F14_cost'],'02':['B10 G01_profile','B04 G01_deck','B06 G02_engine','B09 G03_stern'],'06':['B03','G04_body','F03_displacement F03_lcb F03_lcf F03_kmt','F03_tpc F03_mct'],'07':['B07 G05_profile','F06_level','F06_capacity F06_structure','G07_section B06','F06_fsm'],'08':['F09_gz F09_full','F09_transition F09_other_transition','F09_openings F09_ch2','F09_shear F09_moment','F09_alternate F09_alternate_trim','F16_grain','F09_historical'],'09':['F11_power F11_states F11_shaft','F11_resistance','F11_openwater','B09 G03_prop']}
def link(p,where=M):
    return quote(rel(p,where),safe='/._-')
def models(index):
    mf=RENDERS/'manifest.csv'
    catalog=read(mf) if mf.exists() else []
    result=[]
    for line in views.splitlines():
        stem,cond,cam,page,rep,alt,blank=line.split('|')
        code=stem.split('_')[0]
        entry=next((r for r in catalog if r['asset_id']==stem),{})
        img=RENDERS/(stem+'.png')
        state=entry.get('status','')
        ok=img.is_file() and img.stat().st_size>0
        if ok:
            with Image.open(img) as im: dims=' × '.join(map(str,im.size));im.verify()
        else:dims=''
        model=source('B3_V007_船体')
        white=RENDERS/'white'/img.name
        match=bool(ok and entry and entry['relative_path']==img.name and entry['png_sha256']==sha(img) and entry['source_hash']==sha(ROOT/model) and dims==entry['width']+' × '+entry['height'])
        white_ok=bool(entry and white.is_file() and entry['white_path']==rel(white,RENDERS) and sha(white)==entry['white_sha256'])
        usable=match and state=='已生成并核对'
        status=('已接入' if usable else ('图已生成，待清单确认' if ok else '待接入'))
        if alt.startswith('02C'):
            path=source(alt)
            fallback=rel(ROOT/path);alt=Path(path).name
        else:
            ref=index[alt]
            fallback=ref.get('projection') or ref['file'];path=ref['source_path']
        raw=rel(img,ROOT) if ok else path
        result.append(dict(asset_id=code,basename=stem,file=rel(img) if ok else '',expected=rel(img),source_path=raw,source_hash=sha(ROOT/raw),source_locator='renders/manifest.csv · '+stem if ok else '后备件 '+alt,crop_or_camera=cam,condition=cond,caption=cond,ppt_page=page,report_section=rep,status=status,model=model,manifest_status=state,manifest_record=json.dumps(entry,ensure_ascii=False) if entry else '',size=dims,fallback_id=alt,fallback=fallback,layout=blank))
        current=result[-1]
        current.update(report=rel(white) if white_ok else '',model_hash=entry.get('source_hash',''),report_hash=entry.get('white_sha256',''),manifest_match='一致' if match else '待确认',white_match='一致' if white_ok else '待确认')
        if entry:
            current['condition']=entry['condition']+' · '+entry['hatch_state']+'。'+entry['caption']
            current['crop_or_camera']=cam+' · '+entry['camera']+' · '+entry['section']
        notes=sorted(f for f in (RENDERS/'overlays').glob('*.png') if f.stat().st_size>0 and (f.stem.startswith(stem+'_') or f.stem.startswith('参考_'+code)))
        current['overlays']='|'.join(rel(f) for f in notes)
        current['overlay_hash']='|'.join(sha(f) for f in notes)
    write(MODELS/'render_links.csv',result)
    doc=['# 模型视图取材','',
         '按基名取用相邻的 Blender 任务输出。外部清单与图像均在位时才接入正式入口。保留原图与标注层分离，图中尺寸应回到工程图核对。临时取材不代表渲染完成。','',
         '在仓库根目录运行下列命令，重新匹配清单与视图并更新离线目录。','','    python -B outputs/final_design/materials/scripts/build.py --refresh','',
         '|视图|用途与留白|使用状态|临时取材|','|---|---|---|---|']
    for r in result:
        stat=r['status']
        if r['file']:stat='['+stat+']('+link(B/r['file'],MODELS)+')'
        if r['report']:stat+=' [白底]('+link(B/r['report'],MODELS)+')'
        for f in filter(None,r['overlays'].split('|')):stat+=' ['+Path(f).stem+']('+link(B/f,MODELS)+')'
        doc.append(f"|{r['basename']} · {r['ppt_page']}|{r['caption']}。{r['layout']}|{stat}|[{r['fallback_id']}]({link(B/r['fallback'],MODELS)})|")
    if mf.exists():doc+=['','[交付清单]('+link(mf,MODELS)+')　[匹配状态与模型哈希](render_links.csv)　[船体模型原件]('+link(ROOT/model,MODELS)+')','', '主图匹配基名、尺寸、PNG 摘要和 3DM 原件摘要，白底版另核摘要。参考图、标注和宽幅版本独立链接，不改写渲染交付。']
    md(MODELS/'README.md','\n'.join(doc))
    return result
def inventory():
    drawings=read(B/'02_drawings/index.csv')
    figures=read(B/'03_figures/index.csv')
    old=read(M/'report_figures.csv');tables=read(M/'report_tables.csv')
    for r in old:r['replacement']=replacements[r['book']][int(r['number'])-1]
    for r in tables:r['crop_or_camera']='完整表格'
    next_to={'1':'P01','2':'P14','3':'P02','5':'P04','6':'P05','7':'P06','9':'P07','10':'P08','14':'A05','15':'P10','18':'P13','19':'P14'}
    extras=[]
    for r in read(M/'media_references.csv'):
        m=re.search(r'ppt/slides/slide(\d+)\.xml',r['part'])
        if not m or r['category']!='主册':continue
        n=m.group(1)
        extras.append(dict(asset_id='V007_'+n.zfill(2),file=r['file'],source_path=r['source_path'],source_hash=sha(ROOT/r['source_path']),source_locator=r['part'],crop_or_camera=r['crop'],condition='仅供追溯，主讲数据使用相应 F 系列',caption='V007 第 '+n+' 页'+('嵌入图表工作簿' if r['file'].endswith('.xlsx') else '原始插图'),ppt_page=next_to[n],report_section='10 答辩底稿',status='原稿媒体'))
    items=drawings+figures+old+tables+extras
    index={r['asset_id']:r for r in items}
    mods=models(index)
    items+=mods
    index.update((r['asset_id'],r) for r in mods)
    assert len(index)==len(items)
    def resolve(k):
        r=index[k]
        return r.get('fallback') if k.startswith('B') and r['status']!='已接入' else r.get('projection') or r['file']
    def buttons(keys):
        return '　'.join(f'[{k}{("（临时）" if k.startswith("B") and index[k]["status"]!="已接入" else "")}]({link(B/resolve(k))})' for k in keys)
    for r in old:
        r['suggested_files']='|'.join(resolve(k) for k in r['replacement'].split() if k in index)
    write(M/'report_figures.csv',old)
    pages=list(csv.DictReader((S/'pages.txt').open(encoding='utf8'),delimiter='|'))
    lines=['# 一次 16,000 海里航行的装载与性能','',
    '船舶设计Ⅱ B 组　·　33,500 DWT 双舷侧散货船　·　董昱彤主讲　·　14 页共 9 分钟','',
    '主讲按一人计算，切换包含在各页时长内。四人发言可采用下表的替代分配。专业责任另见[成果对照](course_outputs.csv)。备查不占主讲时间。','',
    '|页次|讲述内容|时段|秒|四人发言建议|','|---|---|---|---:|---|']
    cur=0;detail=[]
    stamp=lambda t:f'{t//60}:{t%60:02d}'
    missing=[]
    for j,r in enumerate(pages):
        k=r['page'];t=int(r['seconds']);orig=[source(x) for x in r.pop('source_prefixes').split()]
        r['source_path']='|'.join(orig)
        r['entry']='|'.join(rel(ROOT/s,M) for s in orig)
        r['interval']=stamp(cur)+'–'+stamp(cur+t) if t else '答疑，不计时'
        r['speaker']='董昱彤' if t else '按提问选择'
        r['alternative_speaker']=('董昱彤' if j==0 or j>8 else '王弘毅' if j<3 else '林森崎' if j<5 else '孟也然') if t else '按专业分工'
        cur+=t
        if t:lines.append(f"|[{k}](#{k.lower()})|{r['title']}|{r['interval']}|{t}|{r['alternative_speaker']}|")
        ids=(r['primary']+' '+r['secondary']).split()
        missing.extend(x for x in ids if x not in index)
        for x in ids:
            if x in index and k not in index[x]['ppt_page']:index[x]['ppt_page']+=' '+k
        r['files']='|'.join(resolve(x) for x in ids if x in index)
        r['status']=' | '.join(x+' '+index[x]['status'] for x in ids if x in index)
        ref='　'.join('['+Path(s).stem+']('+link(ROOT/s)+')' for s in orig)
        if j==14:detail+=['','## 八个备查主题','']
        detail.extend(['',f'<a id="{k.lower()}"></a>',f"### {k}　{r['title']}　·　{r['interval']}",'',r['judgment'],'',r['numbers'],'',
                       '- 主图　'+buttons(x for x in r['primary'].split() if x in index),'- 补充　'+buttons(x for x in r['secondary'].split() if x in index),
                       f"- [V007 底稿]({link(book['10'])})　原页 {r['old_page']}　·　{r['locator']}",'- 原件　'+ref,'- 使用条件　'+r['boundary'],'- 转场　'+r['transition']])
    assert cur==540
    lines+=['','**压到 8 分钟**　P02、P03、P04、P06、P08、P12 各减 5 秒，P05、P09、P11 各减 10 秒。保留 P07 与 P10 的因果说明。','',
        '**扩到 9 分 40 秒**　P04 增加开盖细节，P07 解释中途自由液面，P09 补充剪力比较，P10 补充尾段长度敏感性。每项增 10 秒，其余 20 秒用于切换。','',
        '工程图优先于模型示意，标为“临时”的链接指向真实后备件。原稿页码只用于回查。[备注原文](speaker_notes_V007.csv)保留原顺序。','',
        '## 主讲取材']+detail
    md(M/'pages.md','\n'.join(lines));write(M/'page_assets.csv',pages)
    fields='asset_id file source_path source_hash source_locator crop_or_camera condition caption ppt_page report_section status projection report vector data plain plain_vector fallback fallback_id replacement suggested_files action layout note overlays overlay_hash model model_hash report_hash'.split()
    write(I/'assets.csv',items,fields)
    print('主讲',cur,'秒，素材条目',len(items),'，待联结',missing)
    return items,pages,missing
if __name__=='__main__':inventory()
