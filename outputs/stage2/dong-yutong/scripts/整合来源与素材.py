"""在组长分支核对已采用的版本，复制上屏原图并生成两份来源索引。"""
import csv
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[2]
DATA = OUT / 'data'
ASSETS = OUT / 'presentation_assets'
BASE = 'outputs/B组_成员一_中期_v0.2_20261031/'
WANG = 'outputs/stage2/wang-hongyi/'
LIN = 'outputs/stage2/lin-senqi/'
MENG = 'outputs/stage2/meng-yeran/'
V005 = MENG + 'V005/'
GA = 'outputs/33500DWT_图纸模型表格_20261101/04图纸_旧方案概念稿/'
DOC = '04_第二次汇报材料确认与逐页规划.md'
VERSIONS = {
    'main': ('课程／B组首次归档', 'ac8f558d9d1decb0c11ded0b0d63dd1be0ba168e'),
    'work/wang-hongyi': ('王弘毅', '2196bc43bfc80a604467f7152e7b501b59c074d4'),
    'work/lin-senqi': ('林森崎', '9668b27a5df91dc967424a93e6dae0747cdc317d'),
    'work/meng-yeran': ('孟也然', '8b4a67c293c5db419414570161f2cbc5736474df'),
}
SOURCE = [
    ('A01','main','《船舶设计Ⅱ》_课程设计指导书_20261016.docx','课程指导书','课程任务','任务目标','t、kn、nm、m³/t','P1、P2、P10；组别、分工及性能条件'),
    ('A02','main','第一次汇报ppt/船舶设计II_B组_第一次汇报.pptx','首次课堂汇报','第一阶段','历史归档','按页面','P1、P2、P9；首次技术路线与实际工作'),
    ('A03','main','0002_Holtrop阻力估算方法介绍.pdf','课程方法','低速分支','方法','SI','P4；分项阻力及经验系数'),
    ('A04','main','0003_阻力估算模板.xlsx','课程算例','母型设计吃水','课程校核值','m、N、kW','P4；原始输入及单元格核对'),
    ('A05','main',BASE+'01_成员一中期设计计算报告.docx','v0.2','母型与相似估算','历史计算','m、kN、kW、rpm','P2、P4、P5；初估方法、适用条件及修正'),
    ('A06','main',BASE+'02_阻力快速性与总体校核.xlsx','v0.2','9.70 m 性能参考','历史计算','N、kW、PS、rpm','P4；首次同工况曲线'),
    ('A07','main',BASE+'03_重量重心与浮态待补.xlsx','v0.2','空船／待填载况','历史初估','t、m；舯前后分列','P2、P3；首次空船基准及空载况表'),
    ('A08','main',BASE+'04_统一参数与结果快照.json','v0.2','9.70 m 相似估算','历史计算','m、kN、kW，详见字段','P4、P5；旧曲线与桨机候选'),
    ('A09','main',BASE+'05_后续任务与数据交接.txt','v0.2','首次交接','历史归档','按条目','P2、P9；辨认首次待补输入'),
    ('A10','main',BASE+'计算依据/DMAU/03_new_G45_L1_CSR/DMAU_中文结果.txt','v0.2','候选 A 的首次 CSR','历史软件结果','m、kn、PS、rpm','P4、P5；对照首次桨方案'),
    ('A11','main','归档依据/外部资料/Everllence_Marine_Engine_Programme_2026.pdf','2026产品目录','传统燃油主机','厂家归档资料','kW、rpm、g/kWh','P5；V005历史油耗与主机额定点基准'),
    ('A12','main',GA+'目标船_总布置图_预览.png','旧概念稿','概念布置','提交原图','x 从 AP 向艏；回转中心','P7；展示五货舱与甲板设备'),
    ('A13','main','0000DMAU软件2026/0000DMAU软件/DMAU.EXE','课程 DMAU','固定设计桨','课程程序','PS、rpm、m','P4、P5；本轮原生设计与敞水性能表'),
    ('A14','main','0000DMAU软件2026/0000DMAU软件/图谱设计说明书.pdf','课程 DMAU','桨图谱','课程方法','PS、rpm、m','P4、P5；解释软件输入与输出'),
    ('A15','main',BASE+'计算依据/重算脚本/计算与软件输入.py','v0.2','母型与相似估算','历史计算程序','N、kW、PS','P4、P5；母型算例、相似换算及DMAU单位'),
    ('L01','work/lin-senqi',LIN+'03_设备与布置参数表.md','第二阶段交接','旧概念图','提交摘录','m、t；坐标为图示位置','P7、P9；图示起重量与未知自重'),
    ('L02','work/lin-senqi',LIN+'02_已有布置参数与缺项.json','第二阶段交接','旧概念图','提交原表','x 从 AP 向艏，设备重心未定','P7；设备位置及缺项'),
    ('L03','work/lin-senqi',LIN+'05_PPT整合交接.md','第二阶段交接','课堂示例','组员说明','按条目','P7；原图用途及解释'),
    ('W01','work/wang-hongyi',WANG+'Hull_1109.msd','Hull_1109','性能参考外壳','提交模型','m；AP 向艏／BL 向上','P4、P6；性能外壳标识'),
    ('W02','work/wang-hongyi',WANG+'Hull_1109.png','Hull_1109','阶段外壳','提交原图','左艉右艏','P6；外壳曲面'),
    ('W03','work/wang-hongyi',WANG+'Lines_1109.dwg','Hull_1109','同壳剖切','提交图纸','图纸 mm、换算 m；AP、BL','P4、P6；型线原件、水线端点、去流段及首尾剖面积'),
    ('W04','work/wang-hongyi',WANG+'Lines_1109.png','Hull_1109','同壳剖切','提交原图','m；AP、BL','P6；型线与型值对应'),
    ('W05','work/wang-hongyi',WANG+'Offsets_1109.xlsx','Hull_1109','同壳剖切','提交原表','m；Y 为右舷半宽','P4、P6；465个站与水线交点'),
    ('W06','work/wang-hongyi',WANG+'Hydrostatics_12_drafts.csv','水下几何 11-02','12个正浮吃水','既有独立积分','t、m²、m³；系数带 _Lpp','P6；静水力随吃水变化'),
    ('W07','work/wang-hongyi',WANG+'Hydrostatics.png','水下几何 11-02','12个正浮吃水','提交原图','横轴 m，纵轴 t、m²','P6；静水力曲线'),
    ('W08','work/wang-hongyi',WANG+'Resistance_inputs.xlsx','原生 11-09','9.699753253 m 正浮','既有原生摘要','m、m²、m³；LCB 自 AP','P4、P6；High 精度117站'),
    ('W09','work/wang-hongyi',WANG+'PPT整合交接.md','11-09模型交接','外壳及静水力','组员说明','AP 向艏，BL 向上','P6、P9；双计算出口及图模接口'),
    ('M01','work/meng-yeran',V005+'four_working_case_ledgers.json','V005／v003','四个工作载况','提交明细及独立平衡','t、t·m、m；AP 向艏、左舷正、BL 向上','P3、P8；重量矩、逐舱货物和独立浮态'),
    ('M02','work/meng-yeran',V005+'unified_voyage_budget.json','V005','统一航次预算','提交原表／阶段假设','kW、g/kWh、t、m³；见字段','P3、P5、P8；供给、货量及每舱上限'),
    ('M03','work/meng-yeran',V005+'R07_R08_统一供给与四工况原生复算_V005_20261116.docx','V005／v003','四载况／闭合外壳','既有原生摘要','m、mm、°；原生 TCG 右舷正','P3、P8；取原生GZ摘要及开口条件'),
    ('M04','work/meng-yeran',V005+'四工况原生GZ与独立复核.png','V005／v003','四载况／闭合外壳','提交原图','横倾 °；GZ m、差值 mm','P8；原生曲线及独立复核差值'),
]
COPIES = {
    'W02': 'P06_目标船外壳.png', 'W04':'P06_同壳三视型线.png', 'W07':'P06_十二吃水静水力.png',
    'A12':'P07_总布置概念示意.png', 'M04':'P08_V005四工况GZ.png',
}
CAPTIONS = {
    'W02': ('Hull_1109 阶段外壳三维曲面，左艉右艏。','三维外壳与同版剖切型线有文件对应。'),
    'W04': ('同一外壳剖切的横剖线、水线和纵剖线。','31组站、16个水线平面、7个纵剖平面。'),
    'W07': ('12个正浮吃水的型排水量及湿表面积，来自水下外壳独立积分。','单点阻力参数另取11月9日原生结果。'),
    'A12': ('总布置概念示意，供方案说明；源图为既有概念版本，局部尺寸及设备配置待深化。','五货舱、艉机舱、生活区及四台起重机，30 t 为图示起重量。'),
    'M04': ('V005 四个工作载况闭合船壳的既有原生 GZ 及独立复核，来源孟也然。','报告记载196点，最大GZ差1.158 mm，实际开口与净舱容待定。'),
}


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def original_sources():
    records = {}
    for sid, branch, path, version, scenario, kind, unit, used in SOURCE:
        person, commit = VERSIONS[branch]
        file = ROOT / path
        blob = subprocess.check_output(['git', 'rev-parse', f'{commit}:{path}'], cwd=ROOT).strip()
        actual = subprocess.check_output(['git', 'hash-object', '--path', path, path], cwd=ROOT).strip()
        if blob != actual:
            raise ValueError(f'{sid} 的工作文件与记录提交不符：{path}')
        records[sid] = dict(source_id=sid, member=person, path=path, branch=branch, commit=commit,
                            sha256=digest(file), version=version, scenario=scenario, source_kind=kind,
                            unit_or_coordinate=unit, use=used)
    return records


def summarize():
    weight = json.loads((DATA/'v005_checked.json').read_text('utf-8'))
    perf = json.loads((DATA/'resistance_inputs.json').read_text('utf-8'))
    engine = json.loads((DATA/'engine_selection_record.json').read_text('utf-8'))
    params = {row['symbol']: row['value'] for row in perf['parameters']}
    points = {}
    for name, p in perf['points'].items():
        points[name] = {k:p[k] for k in ('speed_kn','RT_kN','PE_kW','PD_kW','PB_kW','n_rpm','load_pct')}
    p14 = perf['points']['p14']
    comparison = {k:p14[k] for k in ('old_RT_kN','old_PE_kW')}
    comparison['RT_change_pct'] = 100*(p14['RT_kN']/p14['old_RT_kN']-1)
    with (DATA/'power_fuel_impact.csv').open(encoding='utf-8-sig',newline='') as f:
        labels = {'scenario','model','sfoc_source','scope'}
        impact = [{k:(v if k in labels else float(v)) for k,v in row.items()} for row in csv.DictReader(f)]
    summary = {
        'date':'2026-11-29',
        'scope':'V005 工作配载与 Hull_1109 性能参考吃水分别核算。满载实际快速性待第三阶段。',
        'working_load': {'version':'V005／v003', 'cases':weight['cases'], 'holds':weight['holds'],
                         'inventory_FULL_DEP_t':weight['inventories_t']['TGT_FULL_DEP'],
                         'transfer_from_CH5_t':weight['transfer_from_CH5_t'],
                         'budget':weight['budget_check']},
        'performance': {'scenario':perf['scenario'], 'draft_m':params['T'],
                        'moulded_displacement_t':params['vol']*params['rho_t_m3'],
                        'points':points,'stage1_comparison':comparison,'propeller':perf['propeller']},
        'manufacturer':engine, 'fuel_impact':impact,
        'presentation':{'pages':10,'duration_seconds':[10,45,50,50,45,35,20,50,30,25],
                        'outline':DOC},
    }
    (DATA/'stage2_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def build():
    ASSETS.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)
    sources = original_sources()
    rows = []

    def add(page, sid, title, out, refs, version, scene, kind, units, caption, conclusion):
        file = OUT / out.split('#')[0]
        if not file.is_file():
            raise FileNotFoundError(file)
        inputs = [sources[r] for r in refs]
        rows.append([page,sid,title,out,' | '.join(r['path'] for r in inputs),
                     ' | '.join(dict.fromkeys(r['commit'] for r in inputs)),version,scene,kind,
                     units,caption,conclusion,'已核对文件与来源',digest(file)])

    for sid, name in COPIES.items():
        r = sources[sid]
        shutil.copyfile(ROOT / r['path'], ASSETS / name)
        add(name[1:3],sid,name[4:-4],'presentation_assets/'+name,[sid],r['version'],r['scenario'],
            r['source_kind'],r['unit_or_coordinate'],*CAPTIONS[sid])

    # 组长图表共用成果包中的一份原图，路径可供排版直接打开。
    report_rows = [
        ('01','D01','组别和题名',DOC+'#p1',['A01','A02'],'任务书','封面','任务','DWT','B组灵便型散货船母型改造设计。','成员及目标载重量已核对。'),
        ('02','D02','分工与路线',DOC+'#p2',['A01','A02','W08','M01'],'第二阶段','任务和进度','整理表','t、kn、nm','母型改造与本阶段取数路径。','四人分工和两组计算输入。'),
        ('03','D03a','满载出港载重量组成','figures/满载出港重量组成.png',['M01','M02'],'V005','满载出港','本轮台账复核','t','V005 满载出港载重量组成。','货物与其他载重量相加为33,500 t。'),
        ('03','D03b','满载出到港吃水','figures/满载出到港首尾吃水.png',['M01'],'V005','满载出到港','既有独立浮态／本轮制图','m；艉倾为正','取台账独立平衡的艏艉吃水。','较深一端由艉转艏，两端最深值均约10.307 m。'),
        ('04','D04','参考工况新旧快速性','figures/参考工况阻力功率对比.png',['W08','W03','W05','A03','A04','A06','A15'],'Hull_1109','9.70 m 正浮','本轮复算及历史估算','kn、kN、kW','同一参考吃水的11～16 kn阻力和功率。','14 kn的精确值与同速差异见阻力功率表。'),
        ('05','D05','主机及工作点','figures/主机方案与工作点.png',['W08','A10','A13','A14','M02'],'第二阶段','9.70 m 正浮','本轮匹配，网页证据见记录','kW、rpm','14 kn需求与90% SMCR连续服务点。','SFOC及来源逐点见03与官方证据。'),
        ('05','D05b','供给影响','data/power_fuel_impact.csv',['M02','M01'],'V005／参考工况','冻结预算及影响情景','本轮复核','kW、g/kWh、t','固定航次预算下比较功率及油耗。','保留满载出到港库存。'),
        ('08','D08','五舱可用空间',DOC+'#p8',['M01','M02','M03'],'V005','满载','本轮复核','m³','扣除1%后的各舱剩余工作容积。','CH1与CH2达到工作上限。'),
        ('09','D09','困难与处理措施',DOC+'#p9',['L02','W08','M01','M03'],'第二阶段','专业接口','核对表','按条目','当前问题、已采取的措施及适用界限。','逐站几何、真实净容和设备条件仍待核定。'),
        ('10','D10','第三阶段成果顺序',DOC+'#p10',['A01','A09','W09','M03'],'第三阶段','后续计划','计划表','按条目','几何与设备确认后联算满载性能、稳性和供给。','最终报告与规格书取定型数据。'),
    ]
    for args in report_rows:
        add(*args)
    package_path = OUT.relative_to(ROOT).as_posix()
    current_inputs = {
        'D03a':['v005_checked.json'], 'D03b':['v005_checked.json'], 'D04':['resistance_power_curve.csv'],
        'D05':['resistance_inputs.json','engine_selection_record.json'],
        'D05b':['v005_checked.json','resistance_inputs.json','engine_selection_record.json'],
        'D08':['v005_checked.json'],
    }
    for row in rows:
        for name in current_inputs.get(row[1],[]):
            row[4] += ' | '+package_path+'/data/'+name
        if row[1] in current_inputs:
            row[5] += ' | 组长本次提交（与本表同版）'
    site = 'https://extranet.mandieselturbo.com/engineselectionguide/list'
    esg = 'official_engine/ESG_01_额定点筛选.png'
    rows.append(['05','E01','额定点筛选实录',esg,site,'网页存档 2026-11-29','在线目录',
                 '5缸／DI／Tier II','厂家网页实录','kW、rpm','选型器在额定点返回匹配型号。',
                 '6950 kW、111 rpm 的筛选列表包含 5G45ME-C9.7。','已核对截图与查询配置',digest(OUT/esg)])
    pdf = OUT/'official_engine/5G45ME-C9-7-LL-EGB-LS-111-0-rpm-6950-kW-full-report.pdf'
    rows.append(['05','E02','CEAS 报告及 ISO 性能表',pdf.relative_to(OUT).as_posix(),
                 'https://extranet.mandieselturbo.com/ceaserd/v1/wizard','厂家导出 2026-11-29',
                 'CEAS v7.4.3','Tier II，LL-EGB，ISO','厂家直接结果及行间插值','kW、rpm、g/kWh',
                 '第1页布局、第7页ISO油耗、第11页热值和容差。','90% SMCR 直接读表；14 kn 对应负荷按80%与85%两行插值。',
                 '已核对与原数据表相同的额定点与油耗',digest(pdf)])
    fieldnames = ('page_id asset_id title output_path source_path source_commit version scenario '
                  'source_kind unit_or_coordinate caption key_conclusion checked_status sha256').split()
    with (OUT/'05_素材与数值来源清单.csv').open('w',encoding='utf-8-sig',newline='') as f:
        wr = csv.writer(f)
        wr.writerow(fieldnames)
        wr.writerows(sorted(rows))
    external = []
    for file in sorted((OUT/'official_engine').rglob('*')):
        if file.is_file():
            source_url = site if file.name.startswith('ESG') else 'https://extranet.mandieselturbo.com/ceaserd/v1/wizard'
            external.append({'path':file.relative_to(ROOT).as_posix(),'sha256':digest(file),
                             'source_url':source_url,'visited':'2026-11-29','member':'董昱彤',
                             'source_kind':'本次厂家网页操作或导出','scenario':'参考吃水主机初选',
                             'use':'P5；具体来源、网页配置及步骤见03和engine_selection_record.json'})
    (DATA/'source_manifest.json').write_text(json.dumps({
        'snapshot_date':'2026-11-29','path_base':'仓库根目录','sha256_basis':'检出的工作文件字节',
        'inputs':list(sources.values()),'official_evidence':external,
        'engine_record':'outputs/stage2/dong-yutong/data/engine_selection_record.json',
        'derived_index':'outputs/stage2/dong-yutong/05_素材与数值来源清单.csv',
    },ensure_ascii=False,indent=2)+'\n', encoding='utf-8')
    summarize()


if __name__ == '__main__':
    build()
