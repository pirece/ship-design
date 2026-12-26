"""从仓库内各册的原始 DOCX 定稿。保留段落、表格、脚注和分节结构。"""
from pathlib import Path
from copy import deepcopy
from docx import Document
from docx.shared import Mm,Pt
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.enum.text import WD_ALIGN_PARAGRAPH as A
from docx.table import _Cell
from lxml import etree as E
from PIL import Image
from zipfile import ZipFile
import sys, csv, json, re

qa=Path(__file__).resolve().parent
v=qa.parents[1]
root=v.parents[2]
main=v/'01_课程主件'
stage=root/'outputs/stage3'
base=stage/'01_十项课程主件'
raw=stage/'03_V007四人原档/outputs/stage3'
dong=raw/'dong-yutong/11_数据与核算依据'
meng=raw/'meng-yeran/11_数据与核算依据'
mat=v.parent/'materials'
fig=v/'05_汇报取材/公共素材/计算'
eng=v/'05_汇报取材/公共素材/工程'
white=v.parent/'blender/renders/white'
q=json.loads((qa/'正文片段.json').read_text(encoding='utf8'))
b=q['段落']
coords='03A 的机舱侧视仅示设备布置。外包络和安装位置见 03B、03C 及 02 册表 5，配套说明见《03A 机舱设备布置说明》。'
def read(f):
    with f.open(encoding='utf-8-sig') as h:
        return list(csv.DictReader(h))
def extract(name):
    return {(r['key'],r['scenario']):float(r['value_raw']) for r in read(mat/'01_data/machine'/(name+'.csv'))}
states=extract('四况主表')
cargo=extract('五舱配货')
cases=['满载出港','满载抵港','压载出港','压载抵港']
ids=['eq','dep','arr','bdep','barr']
svc={(r['工况'],r['状态']):r for r in read(dong/'09_服务点与空泡初筛.csv')}
def change(p,value):
    # 脚注和域保留在原位置，只替换普通文字。
    runs=[r for r in p.runs if r.text and r.style.style_id!='FootnoteReference']
    if runs:
        runs[0].text=value
        for r in runs[1:]:r.text=''
    else:p.add_run(value)
def repl(items):
    for i,t in items.items():change(P[i],t)
def put(before,s,sty='Normal'):
    return P[before].insert_paragraph_before(s,style=sty)
def note(i,s):return put(i,s,'Supporting')
def cell(t,i,j,val):
    change(t.cell(i,j).paragraphs[0],val)
def table(n,lines,widths,align='',size=9.5):
    t=T[n]
    # 克隆已有深色标题行及正文单元格，列宽按版心控制。
    nr=len(lines);nc=len(widths)
    for i in range(len(t.rows),nr):
        t._tbl.append(deepcopy(t.rows[-1]._tr))
    for row in list(t.rows)[nr:]:t._tbl.remove(row._tr)
    for j in range(len(t.columns),nc):
        t._tbl.tblGrid.append(deepcopy(t._tbl.tblGrid[-1]))
        for row in t.rows:row._tr.append(deepcopy(row._tr.tc_lst[-1]))
    assert nc==len(t.columns)
    for j,w in enumerate(widths):t.columns[j].width=Mm(w)
    for i,row in enumerate(t.rows):
        assert len(lines[i])==nc,lines[i]
        for j,c in enumerate(row.cells):
            c.width=Mm(widths[j])
            p=c.paragraphs[0]
            change(p,str(lines[i][j]))
            p.paragraph_format.keep_with_next=i==0
            if align:p.alignment={'l':A.LEFT,'r':A.RIGHT,'c':A.CENTER}[align[j]]
            for r in p.runs:r.font.size=Pt(size)
def four(n):
    table(n,[['工况','排水量 t','艏吃水 m','艉吃水 m','艉倾 m','修正 GM m']]+[[s]+[f'{states[k,s]:,.3f}' for k in ('排水量 t','艏吃水 m','艉吃水 m','纵倾 m','GM0')] for s in cases],[25,31,27,27,24,30],'lrrrrr')
def picture(i,file,mm,caption):
    p=P[i]
    # 原图使用单独的媒体部件。替换内容时保留图元和段落的环绕、缩放属性。
    sh=p._p.xpath('.//wp:inline')[0]
    r=next(sh.iter(qn('a:blip'))).get(qn('r:embed'))
    part=d.part.related_parts[r]
    assert part.content_type=='image/png'
    part._blob=file.read_bytes()
    next(sh.iter(qn('pic:cNvPr'))).set('name',file.name)
    w,h=Image.open(file).size
    for e in [next(sh.iter(qn('wp:extent'))),next(sh.iter(qn('a:ext')))]:
        e.set('cx',str(int(Mm(mm))));e.set('cy',str(int(Mm(mm*h/w))))
    change(P[i+1],caption)
def add_ch1():
    p=P[30].insert_paragraph_before()
    p.alignment=A.CENTER
    p.paragraph_format.line_spacing=1.0
    p.paragraph_format.first_line_indent=Mm(0)
    p.paragraph_format.space_after=Pt(1)
    p.add_run().add_picture(str(eng/'CH1_section_report.png'),width=Mm(162))
    c=put(30,'附图 4A　CH1 在 AP 前 149.000 m 处的横剖与装货高度，基准为 BL。','Caption')
    c.alignment=A.CENTER
    note(30,'货面高度取自 07 的配载计算。为显示围板内的装载状态，B07 省略围板外梁拱下的部分货体。装货容积按计算控制面和结构扣除率核算。')
def report():
    repl({1:b[0],3:'图 1　B3 v002 双舷侧散货船。五舱关盖，四台甲板吊收存，机舱位于艉部。',4:b[1].replace('6.4726，高于本次采用的比较值 4.6745。','6.4726 g CO₂/(t·n mile)，高于课程比较值 4.6745 g CO₂/(t·n mile)。'),
    10:'母型为 35,000 DWT 级散货船，装载手册列名义载重量 34,800 t。缩尺取吃水 10.27 m 时的平浮参考载重量 34,867.7 t，以排水体积与线尺度的三次方成比例估算线性缩尺比。',
    11:'λ = ∛(33,500 / 34,867.7) = 0.98675008',
    13:'等比起点用来选择主尺度，空船重量按第 3 节重新分组。外壳总长约 177.281 m，Lpp/B 为 5.97，B/D 为 1.97。平行中体容纳四个大舱口，艏部收窄的 CH1 采用较小舱口。坐标 x 从艉垂线 AP 向艏，y 向左舷，z 从基线 BL 向上。',
    22:'母型钢料、机电分别估为 5,935.01、797.84 t，舾装余项 1,917.15 t 保持不变。设计船钢料 5,730.28 t，机电按 6,950 kW 估为 826.27 t。三组净重加 2% 余量 169.47 t，空船重 8,643.17 t。',
    24:'以母型装载手册的 17 个区段为起点，机电组单列主机 165 t、三台发电机组共 36.3 t、轴系、锅炉及舵机等，舾装组单列四台起重机共 280 t。设备先从所属组扣出，再按安装位置分配。锚链和舱盖已有预算，调整时只计差额。',
    25:'各组力矩求和后除以空船重量，得纵向重心 xG = 77.337 m，自 AP 量起，垂向重心 KG = 10.291 m，自 BL 量起。若实际 KG 高于预算 0.50 m，满载出港 GM 约减 0.103 m。',
    29:b[2],30:'表 5　四工况自由纵倾及修正初稳性高度，艉倾为艉吃水减艏吃水',31:b[4],
    34:'主案按 66 个开口点检查。主舱盖及指定开口航行关闭，A 层四点仍按可进水处理，两舷一般衡准六项数值均达到比较值。若满载出港时 CH2 舱盖失效，30° 至限制角的可用面积仅 0.0236 m·rad，低于 0.0300 m·rad。',
    35:'压载时宽吃水比超出气象衡准横摇经验式范围。静水剪力与弯矩见 08 册表 17，母型 FR220 仅供比较，不能给出设计船许用值。08 册第 10 节另按拟申请的 BC-A 符号试算 CH2、CH4 空舱，隔舱减载后装货 29,360 t，与 08D 五舱重配分列。',
    41:'所需艏高约 5.604 m，艏部储备面积约 143.31 m²。无艏楼计入时两项均不足。艏、艉楼均有效时，满载出港的载重线船中吃水约 10.213577 m，夏季余量仅 44.75 mm，空船重量及水密度变化均会影响该余量。',
    43:'冬季从 CH3 减 819 t、CH4 减 231 t，抵港 WBT5 共补水 1,530 t。表 7 基线艉倾 0.342 m 取自冬季试算网格，表 5 的 0.343 m 取自四况主表。07 册表 6、7 的冬季方案限货面于型深以下，减货同为 1,050 t，抵港补水为 820 t。',
    44:'载重线按航段和季节适用。港口限吃水须结合航道、泊位和潮窗另行比较，本设计未指定港口限值。',
    48:'由海水转入淡水，满载出港艉吃水由 10.386 m 增至 10.564 m，抵港艉倾仅 0.049 m。四工况两端密度下的 88、128 档船壳积分对照中，艏艉吃水之差均小于 0.32 mm。',
    50:'14 组载况、6 档密度共 84 行原始结果见 11 的密度试算。港口吃水页的实测输入留空，未作港口通过判定。',
    52:'主机 5G45ME-C9.7 EGB 额定功率 6,950 kW，额定转速 111 r/min，直驱直径 5.2298 m 的 MAUWM 四叶定距桨。由三角面湿表面积估阻，结合敞水曲线和船后推力平衡求转速、扭矩及主机功率。',
    53:'表 9　14 kn 时的需求与功率余量，末列按持续服务功率反求航速',54:b[6],
    56:'散货船第三阶段的课程比较值按基准线降低 30% 计算，容量取 33,500 t。以下能效设计指数单位均为 g CO₂/(t·n mile)。',
    57:'EEDI 比较值 = 0.70 × 961.79 × 33,500^(−0.477) = 4.6745',
    61:'保持参考航速，总排放需下降约 27.78%。若辅机排放固定，主机单位功排放需下降约 30.36%。即使采用共同结构规范修正因子 1 + 0.08 LW/DWT = 1.02064，估算值仍为 6.3417，高于 4.6745。',
    65:'表 11　主机额定功率、船体减阻和主机单位功排放的组合试算',
    66:b[8],67:'表 11 采用设定的主机排放倍率，表 12 采用双燃料机参数。两表均按未舍入值比较。减阻 10% 并保持出港 14 kn 时，辅机排放固定，主机单位功排放至少再降约 19.44% 才能达到比较值。',
    72:'比较值为 4.6745。末列单计辅助功率增加 50 kW 的影响。6,000 kW 时余量仅 0.0025，若主机单位能耗增加 6%，估算值升至 4.9239。',
    74:'按 2,700 m³ 燃气舱试算，原油舱配置下燃气可用比例仅 0.479，低于 0.50。重油及柴油净舱容调整为 1,000、260 m³ 后，该比例约为 0.572。计算参数及燃料舱比选见 01B。',
    83:'按预算汇率 7.1 元兑 1 美元，基准价约 2,594 万美元。Intermodal 2026 年第 3 周市场周报列出 40,000 t、38,000 t 散货船价格 3,000 万与 2,950 万美元。分别乘以（33,500 / 报价船载重量）的 0.70 次方，约为 2,650 万和 2,701 万美元。合同配置、利润与交期仍有差别。',
    86:'表 15 按课程分工列出主要交付件及对应成员。表 16 以各自提交的设计文件和计算成果为依据。',
    88:'现有提交材料未记录互评名次，表内顺序按分工排列。“未记录”表示缺少名次或本人确认的原始记录。',
    89:'表 16　成员贡献依据与互评记录',91:b[10],92:b[11]})
    P[4].runs[0].bold=False
    table(1,[['任务或指标','估算与设计结果','使用条件'],
        ['载重量 33,500 t','货物 31,465.17 t，其他 2,034.83 t','空船 8,643.17 t，含 2% 余量'],
        ['散货 1.19 m³/t','五舱装货 31,465.17 t，CH1 余 97.13 m³','围板内空间可用，满足盖下净空和平舱条件'],
        ['设计吃水下约 14 kn','设计正浮 14.004 kn','90% MCR，清洁船底、平静开阔深水'],
        ['CSR 下 16,000 海里','满载出港服务点折算 16,078 海里','13.90 kn 备料，重油按原储备规则'],
        ['四工况','均艉倾，最低修正 GM 为 3.479 m','规定开口可靠关闭，压载气象条件另论'],
        ['建造成本','18,415.06 万元人民币','基准配置，不含改型增量'],
        ['能效设计指数','常规燃油估算 6.4726','高于比较值 4.6745，单位为 g CO₂/(t·n mile)']],[38,61,65],'lll',9)
    note(26,coords)
    rows=[['货舱','货重 t','需求 m³','净容 m³','余量 m³','占用率','货面高 m']]
    for s in ['CH1','CH2','CH3','CH4','CH5']:
        rows.append([s]+[f'{cargo[k,s]:,.2f}' for k in ('货量','需求','估计使用容积','余量')]+[f"{cargo['需求',s]/cargo['估计使用容积',s]:.1%}",f"{cargo['装满高度',s]:.4f}"])
    table(4,rows,[15,26,26,26,24,21,26],'lrrrrrr',9)
    change(P[28],'表 4　五舱散货配载，CH1 在艏，货面高度自 BL 量起')
    add_ch1()
    put(30,b[3])
    four(5)
    put(34,b[5])
    rows=[['状态','RT kN','PB kW','转速 r/min','余量 kW','CSR 航速 kn']]
    for s,k in zip(['设计正浮']+cases[:2],ids):
        r=svc[k,'at14']
        rows.append([s]+[f'{float(r[a]):,.2f}' for a in ('RT_kN','PB_kW','rpm')]+[f"{6255-float(r['PB_kW']):+.2f}".replace('-','−'),f"{float(svc[k,'at90']['speed_kn']):.3f}"])
    table(9,rows,[25,23,28,28,25,35],'lrrrrr')
    put(55,b[7])
    lines=[['额定 kW','减阻率','主机降碳','出港 kn','EEDI','与比较值','推进功率初筛']]
    for r in read(dong/'01_能效与航速取舍.csv'):
        if r['csr']!='False' or float(r['power'])==6255 or float(r['main_CO2_factor'])==0.7 or (float(r['power'])==5930.35 and float(r['main_CO2_factor'])<1):continue
        if len(lines)==7:break
        x=float(r['residual'])
        lines.append([f"{float(r['power']):,.1f}",f"{1-float(r['resistance_factor']):.0%}",f"{1-float(r['main_CO2_factor']):.0%}",f"{float(r['Vservice']):.3f}",f"{float(r['EEDI']):.4f}",'临界' if abs(x)<1e-9 else '高于' if x>0 else '低于','达到' if r['meets_line']=='True' else '低于'])
    assert len(lines)==7
    table(11,lines,[24,18,21,22,21,23,35],'rrrrrcc',9)
    for i,r in enumerate(read(dong/'01_双燃料能效边界.csv')[:4],1):
        for j,k in enumerate(['EEDI_gas_primary','if_50kW'],4):cell(T[12],i,j,f'{float(r[k]):.4f}')
    put(81,b[9])
    cell(T[15],1,2,'01、09、11 及答辩资料')
    for i,s in enumerate(['总体设计、主尺度及重量平衡、推进与供给、能效与费用、全组成果整合','技术规格、总布置、设备及视线、开盖和通风开口分析','船体型线、三维船型、静水力及艉部几何','舱容及液舱、逐舱载荷、完整稳性、航程调水和配载比选'],1):
        for j,a in enumerate([s,'未记录','未记录'],1):cell(T[16],i,j,a)
    for rel in d.part.rels.values():
        if rel.reltype.endswith('/footnotes'):
            fn=rel.target_part
            fn._blob=fn.blob.replace('表中分工为组长安排，需由各成员核对。'.encode(),'分工与各成员提交成果相互对照。'.encode())
    picture(2,white/'B01_full_bow.png',161,P[3].text)
    picture(15,mat/'02_drawings/G04/G04_body_report.png',148,'图 2　B3 v002 横剖线。三向型线见正式图 04。')
    picture(32,fig/'F07_trim_report.png',162,'图 3　满载航程补水与不补水时的纵倾，正值为艉倾。')
    picture(81,fig/'F14_cost_report.png',162,'图 4　基准船建造成本构成，单位为万元人民币。')

def fast():
    repl({1:'清洁静水中，设计正浮与满载出港以 14 kn 航行分别需要 6,248.62、6,309.31 kW。固定持续服务功率 6,255 kW，设计正浮、满载出港、满载抵港的解分别为 14.003770、13.967634、13.996849 kn。设计正浮的功率余量仅 6.38 kW。',
    5:'按 B3 v002 船壳和 V007 原配货计算设计正浮与四载况的水线、湿表面积、球艏及方艉浸没面积。取清洁船底、平静开阔深水和无风条件，持续服务功率为主机最大持续功率的 90%。',
    7:'T 为 AP 与 FP 吃水的算术平均值。满载出港的平均吃水为 10.214246 m，载重线船中为 10.213577 m。正浮三角面计算用 10.2182208 m，06 册和船模 B03 的表内插值为 10.2180803 m。S 为三角面湿面积，At 为浸没方艉面积，Cb、Cp 按水线长计算。',
    8:'历史对照采用早期 9.700 m 吃水，沿用当时的几何和敞水参数，14 kn 时总阻力 490.39 kN、有效功率 3,531.62 kW。按同一桨平衡，主机功率约 5,783 kW。几何及附体更新后，设计正浮需求增加约 465 kW。',
    10:'采用课程组 Holtrop 低速分支。航速 Vs 用 kn，V = Vs × 1852 / 3600，单位 m/s。海水密度 1,025 kg/m³，运动黏度 1.189 × 10⁻⁶ m²/s，重力加速度 9.81 m/s²。设计点 Fn = 0.1749，Rn 约 1.047 × 10⁹。',
    12:'RF = ρ V² S CF / 2,000　　 RT = (1 + k) RF + RAPP + RW + RB + RTR + RA',
    15:'PE = RT V ≈ 520.451 × 7.20222 = 3,748.40 kW',
    22:'经验尾长使满载出港服务航速降低 0.186 kn，远大于设计正浮仅高出 14 kn 的 0.004 kn。表 3 同时保留两种方法，反映尾段长度取法对航速预报的影响。',
    28:'伴流分数 w = 0.5 Cb − 0.05，推力减额 t = 0.27 Cb，均取四位小数。下式 n 用 r/s，表列 60n 用 r/min。将 RT 从 kN 换成 N，算得推力、扭矩和功率的单位依次为 N、N·m 和 W。',
    33:'按表 4 未舍入值，桨吸收功率 PD 除以 0.99 得主机功率 6,248.62 kW，有效功率 PE 除以总效率也得 6,248.62 kW。历史图谱的 14.30 kn 取自早期参考吃水与旧功率曲线，当前服务点见表 6。',
    35:'表 5　指定航速 14 kn 的功率需求，负荷率按 6,950 kW 计算',
    37:'表 6　6,255 kW 服务点和受限点。两列转速分别对应其左侧的航速',
    38:'满载出港首先受扭矩约束。压载抵港在 CSR 下为 110.33 r/min，距额定转速仅 0.67 r/min。表 6 为额定转速、功率、扭矩三项约束下的估算，未作厂家连续运行范围判定。',
    42:'轴心位于 AP 前 3.400 m、BL 上 3.1576 m，桨半径 2.6149 m。按原图谱 0.20R 至 0.95R 的九个半径处截面，将叶宽及厚度沿轴向投影并加 50 mm 余量。09B 净空表取 Original 的 136 分段记录，轴向尺寸与 03C 对照。',
    43:'表 7　原桨几何约束和上叶尖静态浸深',
    44:'按直线纵倾近似，桨位吃水为 T_AP + (T_FP − T_AP) × 3.400 / Lpp。减 3.1576 m 为表 8 轴心浸深，再减 2.6149 m 得上叶尖浸深。压载抵港的两项值分别约为 3.228 m 和 0.613 m。波浪中的叶尖浸没还受纵摇及升沉影响。',
    49:'以服务点推力和轴心静压计，压载抵港的需求 0.6364 最大，实际为 0.72319。原算参考转速 107.17 r/min 时，0.25R 和 0.60R 的最低厚度分别为 143.12、72.98 mm，参考厚度为 200.04、114.01 mm。采用均匀伴流假设，静态初筛不能预报非均匀伴流中的空泡及噪声。',
    52:'表 9 逐项改变输入，各项影响不累计。满载出港增阻 10% 时，维持 14 kn 需 7,143.1 kW，超过额定功率。下文固定 CSR 反求航速，并据该速度比较航程。',
    54:b[12],55:'海上重油量 = 6,255 × (16,000 / 13.90) × 166.7 × (42,700 / 40,200) × 1.05 / 10⁶',
    56:'出港重油量 = 1.10 × 海上重油量 + 0.01 × 重油净舱质量 ≈ 1,488.30 t',
    57:b[13],59:'按净舱质量 98% 计，重油与柴油最多增装 61.27、12.44 t。若保持出港载重量，须等重扣减其他载荷。能效计算另取主机 75% 负荷的比油耗 162.9 g/(kW·h)。航区燃料适用性另按燃油牌号与供油资料核定。',
    60:'表 11　原桨、出抵港单点、按重油折算的续航比较',
    61:'13.90 kn 仅用于备料。各服务点按实际求得的航速折算，原装重油为 1,488.30 t，加至净舱质量的 98% 为 1,549.57 t。续航里程等于可用重油量除以每海里耗量及其 10% 储备之和。',
    63:b[15],
    65:'备选的重油日用及沉淀舱合计 145 t，余量由储舱分担。蒸馏水沿用出港存量。表 12 的变化取自未舍入重量，生活淡水由 220.4374 t 增至 226.4549 t，增量取两位小数为 6.02 t。',
    66:'设 p 为预算时间比例，H = 16,000 / 13.45 h，v 为各节点的增阻服务速度。令 S₀ = 0，以下式逐段累加。首、末速度分别为 13.492246、13.539280 kn，积分终值为 16,081.7984 海里。',
    67:'表 13　增阻备选的时间节点、航速和积分里程，主舱盖及指定开口关闭',
    68:'表 13 的吃水、纵倾和修正 GM 来自 21 点航程记录。中点 GM 取 3.683839 m，独立两舷复核为 3.683404 m。三处共复核 450 个角度点，正常关闭时一般稳性六项达到比较值。FR220 剪力约 −252 kN，超出母型参考带，目标船许用值尚未确定。',
    69:'原配货增阻 10% 的出港单点为 13.5012 kn，约支持 15,541 海里。等重增供采用沿程积分，可覆盖预算航程。供给与算法同时变化，两者的里程差不能单独归因于增供。增阻 15% 时，原出港姿态的重油需求超过 98% 舱限。',
    72:'表 14 按 0.5 kn 节选。电子附表《09_各吃水阻力推进曲线》含 10～16 kn、步长 0.25 kn 的五种浮态共 125 点。超出功率、转速或扭矩限制的部分仅供比较。09B 新桨与 09C 联合方案单独比选。',
    73:'本册结果为理论预报。试验计划按设计、结构及压载吃水分别开展阻力和自航试验，测定伴流与推力减额，检查湿艉板和球艏浸没影响。试航阶段据实测结果复核清洁静水功率曲线、负荷范围、扭振及航速储备。'})
    cell(T[2],7,2,'520.451')
    note(14,'阻力统一按 kN 列示。摩擦阻力式分母含 N 到 kN 的换算，黏性项含摩擦阻力。')
    cell(T[2],7,1,'按未舍入分项求和，RF 已含在船体黏性项中')
    cell(T[2],2,1,'按舵面积估算，未计其他小附体')
    table(7,q['间隙'],[53,35,76],'lcl',9)
    rows=[['浮态','CSR kn','r/min','扭矩比','受限 kn','r/min','受限 kW','限制项']]
    lim={r['id']:r for r in read(dong/'09_功率转速与扭矩上限.csv')}
    for s,k in zip(['设计正浮']+cases,ids):
        r=svc[k,'at90'];w=lim[k]
        rows.append([s,f"{float(r['speed_kn']):.3f}",f"{float(r['rpm']):.2f}",f"{float(r['constant_rated_torque_ratio']):.1%}",f"{float(w['maximum_kn']):.3f}",f"{float(w['rpm']):.2f}",f"{float(w['brake_kW']):,.1f}",'额定扭矩' if '扭矩' in w['constraint'] else '额定转速'])
    table(6,rows,[22,18,18,18,19,18,25,26],'lrrrrrrc',9)
    cell(T[11],0,4,'加至 98% 海里')
    note(58,'海上发电取 300 kW、效率 94%、比油耗 220 g/(kW·h)，耗柴油 80.82 t。另计 0.20 t/d 辅助用油和 2 t 启动油。分项均按原精度合计。')
    put(62,b[14])
    r=read(dong/'09_增阻10%配载备选航程.csv')
    S=[0]
    for prev,cur in zip(r,r[1:]):
        S.append(S[-1]+(float(cur['R10_kn'])+float(prev['R10_kn']))/2*(float(cur['phase'])-float(prev['phase']))*16000/13.45)
    assert len(r)==21 and round(S[-1],4)==16081.7984
    put(67,'Sᵢ = Sᵢ₋₁ + ½ (vᵢ + vᵢ₋₁) (pᵢ − pᵢ₋₁) H').alignment=A.CENTER
    rows=[['时间比','艏吃水 m','艉吃水 m','艉倾 m','GM m','航速 kn','累计海里']]
    for j in [0,10,20]:
        rows.append([f"{float(r[j]['phase']):.0%}"]+[f'{float(r[j][k]):.3f}' for k in ['FP','AP','trim','GM','R10_kn']]+[f'{S[j]:,.2f}'])
    table(13,rows,[19,26,26,20,19,22,32],'lrrrrrr',9)
    note(68,'原表 budget_nm 是预算进度，末值 16,000 海里。独立两舷核验的下浸角分别为 38.45°、38.80°、39.02°，较小 b/a 分别为 2.51、2.56、2.59。')
    picture(2,fig/'F11_power_report.png',162,'图 1　正浮和满载出港各取 25 个逐速点，图示服务区段。交点为 at90 独立解。')
    picture(16,mat/'03_figures/F11/F11_resistance_report.png',162,'图 2　设计正浮总阻力与各分项，黏性项已含摩擦阻力。')
    picture(26,mat/'03_figures/F11/F11_openwater_report.png',147,'图 3　原桨敞水特性。图示 10KQ，14 kn 正浮计算采用 KQ = 0.04368。')
    picture(40,white/'B09_prop_stern.png',123,'图 4　原四叶桨、轴和舵。叶型取自 DMAU.OUT，桨根与叶梢为近似过渡。')


def spec():
    repl({26:'以回转中心为圆心，32 m 名义幅度至最远舱界 31.58 m 尚余 0.42 m。抬臂 20° 时水平投影 30.319 m，可及最远舱口角点 26.02 m，但距最远舱界仍差 1.261 m。MacGregor GLB 系列仅供选型，单台暂计 70 t、160 kW，额定负荷与速度须由同一配置曲线确认。',
    32:'图 3　机舱设备及服务舱相对位置。设备尺寸见表 5 和图 03B、03C。',
    38:'四叶 MAUWM 桨直径 5.2298 m，中心 x = 3.400 m。下叶尖高于 BL 0.5427 m，扫掠范围至壳体净距约 1.2371 m。中舵轴向投影间距 1.366 m，转舵包络间距下界 1.3012 m。舵侧投影面积 24.48 m²，详见 03C 和 09 册表 7。',
    42:'四吊作业需 870 kW，兼开一台泵需 1,085 kW。三台并车失一台后可用 1,200 kW，静态余量 115 kW。靠离港双泵加两台锚机的上界约 861.5 kW，两台负荷率 71.8%。启动电流、故障卸载和失电恢复另核。',
    59:'03A～03C 为主案，03D 为常开风筒备选。04、05A、05B 分别给出型线及舱容。常规燃油的 EEDI 为 6.4726 g CO₂/(t·n mile)，高于课程比较值 4.6745 g CO₂/(t·n mile)，见 01 册表 11。',
    60:'按 09 册表 10、11，海上主机用重油，辅机用柴油，组合锅炉利用余热。按 13.90 kn 备料，原装重油按满载出港 CSR 服务点 13.968 kn 折算约 16,078 海里。若持续增阻 10%，仅约 15,541 海里。'})
    note(34,coords)
    cell(T[1],6,1,'设计正浮约 14 kn')
    cell(T[1],7,1,'16,000 海里')
    cell(T[1],7,2,'按 CSR 持续运行，备料取 13.90 kn')
def hydro():
    repl({1:'B3 v002 船壳在海水中承载 33,500 t 载重量时，设计正浮排水量为 42,143.17 t。06 册按原生静水力表插值得 10.2180803 m，09 册用船壳三角面独立求得 10.2182208 m。两者相差约 0.14 mm。',
    14:'两条艏部接缝的最大法向夹角约 0.029°、0.063°。另对照图 04 的 4,895 个离散点，艉部 1 m 水线第 3 点距展示面约 34.75 mm，是唯一超过内部 20 mm 目标的点。该点距与艏部接缝角分开评价，保留原点和原曲面。',
    20:'T = 10.21 + 0.01 × (42,143.169445 − 42,106) / (42,152 − 42,106) ≈ 10.2180803 m',
    39:'表 6 采用 08 册表 1 的四个独立纵倾解。满载出港艏艉吃水的算术平均为 10.214246 m，载重线船中为 10.213577 m，正浮查算表不能代替两端吃水及纵倾计算。',
    43:'表 7 载有全部 55 个原生吃水点。水线长、湿表面积、纵稳心高度及无量纲系数见王弘毅的《06_正浮静水力55点及派生量.csv》。表内插值范围为 2.00～10.50 m。'})
    four(6)
    f=read(raw/'wang-hongyi/11_数据与核算依据/06_正浮静水力55点及派生量.csv')
    assert len(f)==55
    for j,r in enumerate(f,1):
        assert float(T[7].cell(j,0).text)==float(r['T'])
        assert float(T[7].cell(j,1).text.replace(',',''))==float(r['delta'])
def volume():
    repl({2:'CH1、CH2 和 CH3 的货面高于型深线，三舱配载均要求上部空间可用、舱盖能关闭且货面能平整。货面限于型深内时，08D 比较等载重量重配，本册第 4 节另列季节减载和相应补水。',
    37:'08D 另按相同的 5% 扣率重配五舱，出港在艏尖舱固定装水 680 t，货量降至 30,785.17 t，载重量保持 33,500 t。最小舱余量为 73.77 m³。抵港 WBT5 合计补水 1,530 t。此项与表 6、7 的季节减载分别比较，主舱盖均要求可靠关闭。',
    45:'全船按 5 个货舱和 46 个液舱分别统计。艏尖舱凹入体仅从正体扣除一次，扣除约 9.905 m³ 后毛容为 739.112 m³。3DM 分层保留扣除体，不能将闭合网格体积直接相加。',
    51:'计算点按体积分数选取。中间最大值另作过渡载况检查。液舱分级与货舱容积重心原表分别有 411 和 120 条记录。'})
    note(23,'CH1 货面距 BL 15.6254 m，比型深 14.4066 m 高约 1.219 m，低于控制面 16.1267 m。01 册附图 4A 的剖面在 AP 前 149.000 m，表 4 的 149.206 m 为全舱货物重心位置。B07 为展示围板内货物省略局部体积，不参与舱容计算。')
    for i in range(1,6):
        cell(T[3],i,4,f"{cargo['装满高度',f'CH{i}']:.4f}")
def stability():
    repl({5:'图 1　四况右倾复原力臂 GZ，虚线段已超过条件下浸角。投影图 F09 仅节选至 35°。',
    6:'本册沿用 B3 v002 船壳和 V007 分舱重量表的独立计算。原生软件记录对应历史载况，四份单项合量输入仅供核对。各项面积依据两舷完整逐角数据计算，不能由截至 35° 的节选曲线另取面积。',
    15:'各舱重量及自由液面矩见《08_四工况重量矩与自由液面.csv》。合量输入采用未修正 KG 和 FSM，避免重复修正。',
    26:'表 5 的满载航程采用较疏网格、校准液位表和单侧小角斜率。22 个采样点最低 GM 为 3.438832 m，抵港艉倾为 0.15411 m。表 1 的四况独立解最低 GM 为 3.478639 m，满载抵港艉倾取 0.155 m。',
    49:'30° 后面积比较值为 0.0300 m·rad。若 CH2 舱盖失效，满载出港仅约 0.0236 m·rad。CH2 或 CH3 失效时，两次满载均不足。CH4 或 CH5 失效时，出港面积不足，抵港曲线在峰值附近截断，仍无法确认完整峰值。',
    67:'依次按满载出港、满载抵港、压载出港、压载抵港取两舷较小值，30° 至 α 的面积约为 0.2213、0.2655、0.6949、0.7373 m·rad。满载出港的峰值角约为 31.25°。压载时 GM 较大而横摇周期较短。',
    103:'表 19、20 采用 07 册两组季节减载方案。夏季减货 550 t，抵港 WBT5 补 400 t。冬季减货 1,050 t，抵港补 820 t。两组均从空边舱出港。08D 的等载重量方案则重配五舱，装货 30,785.17 t，固定艏尖舱压载 680 t，抵港 WBT5 补 1,530 t，艉倾 0.257 m。',
    159:'12.2　计算记录的适用范围',
    160:'原始船壳记录包括 MSD 和 HMD。四个 HML 按单项总载荷写入，已有核对仅覆盖字节字段，未验证原生软件导入或求解。',
    161:'原始合量表采用右舷为正的 TCG、未修正 KG 和独列 FSM。对照本册时，横坐标按左舷为正换号。两端吃水和两舷 0° 至 90° 曲线分别比较，空船及液面修正各计一次。'})
    four(1)
    note(57,'03D 为独立备选。主案按 66 个开口点核查，扣除 10 个原风筒点并加入 40 个角点后，备选共 96 点。')
    put(28,'08C 另按逐舱移液核查 270 个满载航程点。最低修正 GM 为 3.443568 m，出现在 520 海里处。总自由液面矩在 7,760 海里处达到约 7,184.17 t·m。两处极值分属不同状态，取样与表 5～7 分开。')

def format_book():
    h=d.sections[0].header.paragraphs[0]
    change(h,re.sub('V00[78]','V009',h.text))
    d.core_properties.title=P[0].text+'　V009'
    d.core_properties.subject='船舶设计Ⅱ　B 组　课程设计'
    d.core_properties.comments=''
    # 注号间标点用短分隔空格，注号和目标均保留。
    pp=d.paragraphs
    for i,p in enumerate(pp):
        for r in p.runs:
            if r.text=='，' and r.style.style_id=='FootnoteReference':
                r.text=' '
        if p._p.xpath('.//w:drawing'):
            z=p._p.xpath('.//wp:docPr')[0]
            z.set('descr',pp[i+1].text)
            p.paragraph_format.keep_with_next=True
        elif p.style.name=='Caption':
            p.paragraph_format.keep_with_next=p.text.startswith(('表','附表'))
        p.paragraph_format.widow_control=True
    if n=='06':P[39].paragraph_format.keep_with_next=True
    for ix,t in enumerate(d.tables,1):
        for i,r in enumerate(t.rows):
            trp=r._tr.get_or_add_trPr()
            for tag in (['w:cantSplit','w:tblHeader'] if not i else ['w:cantSplit']):
                if trp.find(qn(tag)) is None:trp.append(OxmlElement(tag))
            for x in r._tr.tc_lst:
                for p in _Cell(x,t).paragraphs:
                    p.paragraph_format.keep_with_next=i==0 or i==len(t.rows)-2 or (i<len(t.rows)-1 and ((n,ix) in {('09',4),('06',6),('06',4),('08',29),('07',6),('07',8)}))
    # 图表编号不随换页而变。Word 动态更新页码及总页数。
    for pi in breaks.get(n,[]):P[pi].paragraph_format.page_break_before=True

breaks={'01':[8,31,79,85],'07':[30,38],'08':[80,145,153],'09':[60]}
actions={'01':report,'02':spec,'06':hydro,'07':volume,'08':stability,'09':fast}
if __name__=='__main__':
    main.mkdir(exist_ok=True,parents=True)
    for n in sys.argv[1:] or actions.keys():
        src=next(base.glob(n+'_*.docx'))
        d=Document(src)
        P=d.paragraphs
        T=[None]+list(d.tables)
        actions[n]()
        format_book()
        path=main/(src.stem[:-4]+'V009.docx')
        d.save(path)
        copy=Document(path)
        print(path.name,len(copy.tables),len(copy.inline_shapes))

