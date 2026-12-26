"""检查字段、版本、图表、页码和可打开的路径，生成组长验收摘要。"""
from preview import *
from urllib.parse import unquote
from collections import Counter

def reports(items,pages,missing,src):
    rows=read(Q/'data_checks.csv')
    ncal=len(rows)
    def test(k,x,y,note='',at='',scenario='素材验收'):
        rows.append(dict(check=k,scenario=scenario,actual=x,reference=y,difference=x-y if type(x)==int else '',tolerance=0,status='通过' if x==y else '复核',source_path=at,note=note))
    a={r['asset_id']:r for r in items}
    cnt=Counter(k[0] for k in a)
    hashes={r['source_path']:r['sha256'] for r in src}
    models=[r for r in items if r['asset_id'].startswith('B')]
    active=[r['asset_id'] for r in models if r['status']=='已接入']
    pending=[r['asset_id'] for r in models if r['file'] and r['status']!='已接入']
    absent=[r['asset_id'] for r in models if not r['file']]
    s1=sum(r['check']=='一致' for r in src)
    test('附录文件数',len(cfg['附录']),96)
    test('附录原件 SHA256',sum(r['check']=='一致' and r['scope']=='附录' for r in src),95,'清单自身单列')
    test('输入未通过核对',sum(r['check'] not in ['一致','独立记录'] for r in src),0)
    test('原件缺失或 LFS 指针',sum(r['check'] in ('缺失','LFS 指针') for r in src),0)
    test('主讲页数',sum(r['page'][0]=='P' for r in pages),14)
    test('备查主题',sum(r['page'][0]=='A' for r in pages),8)
    test('总时长 / s',sum(int(r['seconds']) for r in pages),540)
    test('逐页未联结的素材数',len(missing),0,str(missing))
    for g,count in [('F',16),('G',8)]:
        test(g+' 系列编号',len({k[:3] for k in a if k.startswith(g)}),count)
    for g,count in [('B',12),('R',28),('T',90)]:
        test(g+' 索引条目',cnt[g],count)
    test('模型视图有成图或可打开的取材入口',sum((B/r['fallback']).is_file() for r in models),12,'实际状态见 04_models/render_links.csv')
    test('已接入视图的模型、原图、白底图摘要及分辨率',sum(r['manifest_match']=='一致' and r['white_match']=='一致' and r['status']=='已接入' for r in models),len(active))
    test('模型附图摘要差异',sum(sha(B/f)!=h for r in models if r['overlays'] for f,h in zip(r['overlays'].split('|'),r['overlay_hash'].split('|'),strict=True)),0)
    for r in models:
        if r['asset_id'] not in active:
            rows.append(dict(check='模型接入',scenario=r['asset_id'],actual=r['status'],reference='有图、有正式清单',difference='',tolerance='',status='待接入',source_path=r['source_path'],note='对应临时材料 '+r['fallback_id']))
    test('七张整图 PDF、DWG、DXF 共 21 条入口',sum((ROOT/r[k]).is_file() and sha(ROOT/r[k])==r[k+'_sha256'] for r in read(B/'02_drawings/originals.csv') for k in ('pdf','dwg','dxf')),21)
    test('主册编号图的媒体匹配',sum(sha(B/r['file'])==r['media_hash'] for r in read(M/'report_figures.csv')),28)
    test('旧稿备注页数',len(read(M/'speaker_notes_V007.csv')),19)
    test('旧稿内嵌工作簿',sum(r['file'].endswith('.xlsx') for r in items),4)
    ref=read(M/'media_references.csv')
    test('原始媒体归档的摘要差异',sum(sha(B/r['file'])!=r['hash'] for r in ref if r['file']),0)
    bad=[];sizes=[];broken=[];urls=[]
    for r in items:
        for key in ('file','projection','vector','report','data','plain','plain_vector','fallback','suggested_files'):
            if r.get(key):
                for sub in r[key].split('|'):
                    f=B/sub;urls.append(f)
                    if not f.is_file():continue
                    if f.suffix.lower()=='.png' and r['asset_id'][0] in 'FG':
                        with Image.open(f) as im:
                            sizes.append(max(im.size))
                            im.verify()
                    if f.suffix.lower()=='.svg':ET.parse(f)
        for s,h in zip(r['source_path'].split('|'),r['source_hash'].split('|'),strict=True):
            if not (ROOT/s).is_file() or sha(ROOT/s)!=h:bad.append(s)
        if r.get('replacement'):
            broken.extend(k for k in r['replacement'].split() if k not in a)
    test('原图建议素材缺项',len(broken),0,str(broken))
    test('素材来源摘要差异',len(bad),0,str(bad))
    test('PNG 规格及完整性',len(sizes),cnt['F']*2+cnt['G']*3)
    test('长边不足 2,400 像素',sum(n<2400 for n in sizes),0)
    machine=B/'01_data/machine'
    vals=read(machine/'design_values.csv')
    unmapped={s for r in vals+rows[:ncal] for s in r['source_path'].split('|') if s not in hashes}
    test('字段与校核表中未登记输入',len(unmapped),0,str(unmapped))
    nblank=sum(not r['value_raw'] for r in vals)
    test('字段元数据缺列',len(set('key scenario method value_raw value_display unit source_path sheet_or_table filter formula revision'.split())-set(vals[0])),0)
    grouped=[]
    for f in (machine/'scenarios').glob('*.csv'):
        part=read(f)
        test('工况分表类别一致',sum(r['category']!=f.stem for r in part),0,scenario=f.stem)
        grouped.extend(part)
    test('四类工况加独立复核记录总量',len(grouped)+len(read(machine/'数值复核.csv')),len(vals))
    test('工况分表与主数据差集',sum((Counter(tuple(r.values()) for r in vals if r['category']!='校核')-Counter(tuple(r.values()) for r in grouped)).values()),0)
    with ZipFile(B/'01_data/design_values.xlsx') as z:
        sheets=[s.get('name') for s in ET.fromstring(z.read('xl/workbook.xml')).find('{*}sheets')]
        test('XLSX 对应 CSV 缺数',sum(not (machine/(s+'.csv')).is_file() for s in sheets),0)
        errs=0;formula=0
        for j in range(1,len(sheets)+1):
            t=ET.fromstring(z.read('xl/worksheets/sheet%d.xml'%j))
            errs+=len(t.findall('.//{*}c[@t="e"]'))
            for cell in t.iterfind('.//{*}c'):
                if cell.find('{*}f') is not None:
                    formula+=1;errs+=not cell.findtext('{*}v')
        test('工作簿错误值或公式无缓存',errs,0)
    # 历史原件另列，只认清单内当前版本的主件
    test('十项课程成果',len(set(r['item'] for r in read(M/'course_outputs.csv'))),10)
    test('主件 02 和 03A～D 取 V008',sum(p.stem.endswith('V008') for k,p in book.items() if k[:2] in ('02','03')),5)
    full=next(r for r in read(B/'03_figures/F10/F10_plan.csv') if r['plan']=='艏水680' and r['point']=='出港')
    test('08D 出港货量和艏水与 P09 一致',int(f"{float(full['cargo']):,.2f}" in pages[8]['numbers'] and float(full['FPT'])==680),1,'按 08D 端点，出港 DWT 保持 33,500 t')
    test('互评与签名空白',sum(bool(v) for r in list(csv.reader((M/'tables/T01_16.csv').open(encoding='utf-8-sig')))[1:] for v in r[-2:]),0)
    return locals()

def finalize(items,pages,missing,src):
    st=reports(items,pages,missing,src)
    cnt=st['cnt'];ncal=st['ncal'];rows=st['rows'];urls=st['urls']
    active=st['active'];pending=st['pending'];absent=st['absent']
    active_n=len(active);blank=st['nblank'];new=len(st['sheets']);calok=sum(r['status']=='通过' for r in rows[:ncal])
    bstatus='已接入 '+str(active_n)+' / 12。'
    if pending:bstatus+='已有图、待清单确认的视图为 '+ '、'.join(pending)+'。'
    if absent:bstatus+='尚无同名图的视图为 '+ '、'.join(absent)+'。'
    media=st['ref'];stored={r['hash'] for r in media if r['file']}
    md(I/'problems.md',f"""# 需确认事项与处理结果

## 版本和图件

- 以工作分支的 V008 整合包为入口。第 02 册和 03A～D 使用 V008。其余主件沿用 V007。03D 仅为常开风筒备选。五件旧版归入历史对照。
- 本地找到第二次汇报同名稿。第一次仅找到无“完善版”后缀的稿件，作为历史参考留档，未将它认定为实讲终版。未从旧稿位图拷录新数据或校徽。
- 模型{bstatus} [视图用途及临时取材](../04_models/README.md)。工程图和计算图可独立打开。
- 规划附录 96 件均已逐路径检查。另核对补充计算表、旧版与参考稿。[原件校核表](sources.csv)列出实际 SHA256 和预期值，清单自身、指导书与两次旧稿独立记录。

## 已定位的差异

1. 01 正文宜补 680 t 艏水受限配载，季节减载根据对应补水量分别引用。09 表 7 的 1.301 m 需改称转舵包络下界，09 表 10 须分开两种储备规则和锅炉用油条件。[三处建议文字与依据](../05_mapping/corrections.md)
2. 08 主表、航程网格、08C 移液和 08D 备选保留不同解。谷物剩余面积按离散点积分与原表细化值有约 0.00000122 m·rad 差异，保留两者。[误差记录](../06_qa/data_verification.md)
3. 原表有 {blank} 条空值，涉及开口角度不足和谷物倾侧臂超出定义范围。保留空白，不能用零补齐。
4. 历史数值留在原文的缩尺起点和旧算例。检索正文、页眉页脚、图例文字与备注时，纳入 9.700 m、490.39 kN 等不同显示精度。[命中位置](../06_qa/legacy_hits.csv)

## 组长和交课环境

- 请四位成员确认各自贡献、互评与签名。01 表 16 和 11 工作簿的名次、签名均未代填。
- 交课机需另验 Excel、CAD 字体、线型、图层和 A0 出图。船级审查、目标船许用强度、船模试验、新版 Maxsurf 计算、厂家曲线、港口限制及实际开口条件均不属于本轮已验证结果。""")
    md(I/'README.md',f"""# B 组最终汇报素材库

**33,500 DWT 双舷侧散货船　·　董昱彤主讲　·　14 页共 540 秒，另备 8 个答疑主题**

[打开离线目录](preview.html)　[按页取材](../05_mapping/pages.md)　[工作簿](../01_data/design_values.xlsx)　[验收记录](../06_qa/verification.md)　[待确认事项](problems.md)

## 组长速查

原配货出港装 **31,465.17 t**，其他载荷 **2,034.83 t**。CH1 只余 **97.13 m³**，前三舱须能利用围板内空间。保持货物不动，WBT5 左右各逐步补入 765 t，08 主表抵港艉倾 **0.155 m**。受限配载、换桨、增供和改型均单独列示。

设计正浮和满载出港服务航速分别为 **14.004 kn** 和 **13.968 kn**。原案重油按出港静水状态折算约 **16,078 海里**，持续增阻 10% 时约 **15,541 海里**。常规燃油 EEDI 估值 **6.4726** 高于比较值 **4.6745**。基准成本约 **1.84 亿元**，不含能效改型。

| 取材目的 | 入口与说明 |
|---|---|
| 演讲与备查 | [逐页来源及时间](../05_mapping/page_assets.csv) · [设计成果与责任人](../05_mapping/course_outputs.csv) · [原 19 页备注](../05_mapping/speaker_notes_V007.csv) |
| 图表与数据 | [图表总索引](assets.csv) · [工况说明](../01_data/scenario_notes.md) · [可追溯字段总表](../01_data/machine/design_values.csv) · [四类工况](../01_data/machine/scenarios/) |
| 工程图 | [七张全图与 {cnt['G']} 个局部](../02_drawings/README.md) · [裁切框](../02_drawings/crops.json)。可关闭标注 PDF 的引线图层 |
| 计算图 | [16 组共 {cnt['F']} 幅](../03_figures/index.csv)，每幅独立保存投影、报告、可编辑矢量和绘图 CSV |
| 模型视图 | [渲染清单与后备件](../04_models/README.md) · {bstatus} |
| 报告与原稿 | [28 幅原图及去向](../05_mapping/report_figures.csv) · [90 张表](../05_mapping/report_tables.csv) · [媒体引用](../05_mapping/media_references.csv) · [终校建议](../05_mapping/corrections.md) |
| 核对与复用 | [版本](../06_qa/version.md) · [原件摘要](sources.csv) · [完整检查](../06_qa/checks.csv) · [运行说明](../scripts/README.md) |

打开 preview.html 即可在本机按主讲页、备查主题、主册或素材类型查找。表格可点开查看全行。搜索用图号、页码或词语，如 F07、P08、艏倾、WBT5。原件链接依赖当前仓库结构，移动时保留相对位置。

素材清单的 file、report、projection、vector、plain、data、fallback 相对 materials，source_path 以仓库根目录为起点。多原件以竖线分隔，与摘要顺序一致。CSV 采用 UTF-8 BOM。仅供历史取证的早期演示稿媒体按包内地址回查。""")
    html=(I/'preview.html').read_text('utf8')
    body=json.loads(html.split('const d=',1)[1].split(', $=id=>',1)[0])
    refs=re.findall(r'(?:src|href)="([^"]+)"',html.split('<script>',1)[0])
    for c in body['cards']:refs.extend([c['img']]+[r[1] for r in c['src']+c['actions']])
    for p in body['pages']:refs.extend(r[1] for r in p['refs'])
    for g in ['course','src','data']:refs.extend(r['url'] for r in body[g])
    refs.extend(l[1] for r in body['whole'] for l in r['links'])
    urls.extend(I/unquote(s) for s in refs if s and not s.startswith('data:'))
    web=len([s for s in refs if s.startswith(('http:','https:'))])
    md(Q/'verification.md',f"""# 组长验收记录

本轮交付可独立取用的工程图、计算图、数据和索引。未改写原始主件，未生成新演示稿、整页幻灯片图片或正式报告。

| 检查项 | 结果 |
|---|---|
| 输入 | 规划 96 件，另有 {len(src)-96} 件指导、历史和专项资料。{st['s1']} 件与 SHA256 清单一致，清单自身及清单外参考件单列 |
| 页码 | 14 个主讲页，540 秒。另有 8 个备查主题。逐页清单和专业分工分别列出 |
| 数据 | {new} 张工作表、{st['formula']} 个带结果缓存的公式、{len(st['vals']):,} 条字段记录。{blank} 条源值为空，未补零 |
| 技术复算 | {calok} / {ncal} 项在各自容差内。[差异、容差和来源](data_checks.csv) · [按专业汇总](data_verification.md) |
| 工程图 | 7 张 A0 原图，每张有 PDF、DWG 和 DXF 入口。{cnt['G']} 个局部，{cnt['G']*2} 份 PDF 和 {cnt['G']*3} 张 PNG |
| 计算图 | {cnt['F']} 幅，白底报告和投影各一组 PNG，另存 SVG 和各图 CSV。图纸及计算图共 {len(st['sizes'])} 个 PNG，长边最小 {min(st['sizes'])} px |
| 归档 | 六主册 28 幅图、90 张表。19 页原备注。共登记 {len(media)} 处媒体引用，实际归档 {len(stored)} 份去重媒体，含底稿 4 份嵌入工作簿。早期稿件仅留原包定位 |
| 外部渲染 | {bstatus} 每个视图单独提供临时取材 |
| 离线目录 | 内嵌检索数据、样式和脚本，无远程资源。路径核验详见下文 |

## 实际核验范围

- **本轮复算**　空船与载荷平衡、四况 186 条质量及三向矩和液面矩、五舱和 46 液舱、600 原始点的分舷积分、补水与续航、125 个推进点的功率关系、能效和成本。08C 和受限配载分别复核，保留原始精度。
- **沿用原件**　Maxsurf 正浮表、独立船壳积分、08 独立求解、移液与桨图谱数列、设备外形和专业计算书的输入条件。未对新几何或新配载重新求解。
- **交课前另核**　原生 Excel 及 CAD 字体、线型、A0 实机出图，厂家资料、开口闭合、港口水深、目标船纵强度及试验。互评与签名留给成员本人。[问题清单](../00_index/problems.md)

## 抽查重点

G04 横剖和 G01 甲板按实际分区缩看，另核 CR3 覆盖线。F06 逐舱核对 CH1 余量。F07 按各自网格取值并保留零线。F11 保留相近曲线的真实间隔，以交点读数区分。七张图纸在 PDF 阅读本检查原比例局部与缩图，图层检查见[工程图记录](../02_drawings/README.md)。

[完整校核表](checks.csv)　[生成与增量运行](../scripts/README.md)　[逐页取材](../05_mapping/pages.md)""")
    write(Q/'checks.csv',rows)
    for f in B.rglob('*.md'):
        txt=f.read_text('utf-8-sig')
        for raw in re.findall(r'\]\(([^)\n]+)\)',txt):
            val=unquote(raw.split('#')[0])
            if val and not val.startswith(('https:','http:')):urls.append(f.parent/val)
    for r in pages:urls.extend(B/u for u in r['files'].split('|'))
    paths={Path(os.path.abspath(p)) for p in urls}
    bad=sorted(rel(p) for p in paths if not p.exists())
    for label,v in [('离线目录外链',web),('汇总相对链接失效',len(bad))]:
        rows.append(dict(check=label,scenario='素材验收',actual=v,reference=0,difference=v,tolerance=0,status='通过' if not v else '复核',source_path='',note='、'.join(bad)))
    write(Q/'checks.csv',rows)
    issues=[r for r in rows if r['status'] not in ('通过','待接入')]
    with (Q/'verification.md').open('a',encoding='utf8') as f:
        f.write(f"\n## 文件与路径\n\n索引及说明共检查 {len(urls):,} 处路径引用，去重后 {len(paths)} 条，失效 {len(bad)} 条。检查表中需复核 {len(issues)} 项，待接入视图 {12-active_n} 项。浏览器测试见[离线检查](browser.md)。\n")
    print('数据检查',calok,ncal,'链接',len(paths),'失效',bad,'异常',issues[:4],bstatus)
    if issues:raise ValueError('已有复核项，见 06_qa/checks.csv')
