// 用法：在安装了 @oai/artifact-tool 的目录运行，参数 1 为组长成果目录，参数 2 可选为预览目录。
import fs from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { Workbook, SpreadsheetFile } from "@oai/artifact-tool";

const out = path.resolve(process.argv[2]);
const data = path.join(out, "data");
const readJson = async (p) => JSON.parse((await fs.readFile(p, "utf8")).replace(/^\uFEFF/, ""));
const checked = await readJson(path.join(data, "v005_checked.json"));
const member = path.resolve(out, "../meng-yeran/V005");
const budget = await readJson(path.join(member, "unified_voyage_budget.json"));
const ledger = await readJson(path.join(member, "four_working_case_ledgers.json"));
const book = Workbook.create();
const sheets = {};
for (const name of ["总体与浮态", "重量矩明细", "分舱容量", "供给影响", "航次预算", "阻力与功率", "快速性输入", "主机工作点", "来源与核验"]) {
  sheets[name] = book.worksheets.add(name);
}
const font = "Microsoft YaHei";
const net = "#183949", navy = "#174963", blue = "#1F6890", green = "#08605C";
const fmt = "#,##0.000;-#,##0.000;0.000";
const c = (n) => String.fromCharCode(65 + n);
function cell(sh, addr, v) {
  if (typeof v === "string" && v.startsWith("=")) sh.getRange(addr).formulas = [[v]];
  else if (v !== null && v !== undefined) sh.getRange(addr).values = [[v]];
}
function row(sh, n, values) {
  values.forEach((v, j) => cell(sh, c(j) + n, v));
}
function heading(sh, n, fields) {
  row(sh, n, fields);
  const r = sh.getRange(`A${n}:${c(fields.length - 1)}${n}`);
  r.format.fill = navy;
  r.format.font = {name: font, bold: true, size: 10, color: "#FFFFFF"};
  r.format.rowHeight = 26;
  r.format.verticalAlignment = "center";
}
function section(sh, n, nCols, title) {
  const rng = sh.getRange(`A${n}:${c(nCols - 1)}${n}`);
  rng.merge();
  cell(sh, "A" + n, title);
  rng.format.fill = "#E6EFF1";
  rng.format.font = {name: font, size: 11, color: navy, bold: true};
  rng.format.rowHeight = 25;
}
function setUp(sh, title, note, widths, nRows) {
  const col = c(widths.length - 1);
  const used = sh.getRange(`A1:${col}${nRows}`);
  used.format.font = {name: font, size: 10, color: net};
  used.format.rowHeight = 21;
  used.format.verticalAlignment = "center";
  used.format.numberFormat = fmt;
  sh.showGridLines = false;
  widths.forEach((w,j) => { sh.getRange(`${c(j)}1:${c(j)}${nRows}`).format.columnWidthPx = w; });
  sh.getRange(`A2:${col}2`).merge();
  cell(sh, "A2", title);
  sh.getRange("A2").format.font = {name: font, size: 16, bold: true, color: navy};
  sh.getRange("A2").format.rowHeight = 36;
  sh.getRange(`A3:${col}3`).merge();
  cell(sh, "A3", note);
  sh.getRange("A3").format.font = {name: font, size: 10, color: green};
}
const groups = {lightship:"空船",ballast:"压载水",miscellaneous:"其他（母型运营参考）",
  crew_and_effect:"人员及随身物品",provision:"伙食",spare:"备件",heavy_fuel:"重油",diesel:"辅助用油",freshwater:"淡水",lube_oil:"滑油"};

const det = sheets["重量矩明细"];
setUp(det, "逐项重量与质量矩", "四工况各行仅计一次。X 自 AP 向艏，Y 向左舷，Z 自 BL 向上。蓝色数值来自 V005 逐项台账。", [127,180,172,111,108,103,108,116,128,126,126],150);
heading(det,5,["工况","类别","源项目","质量 / t","X / m","Y / m","Z / m","FSM / t·m","纵向矩 / t·m","横向矩 / t·m","垂向矩 / t·m"]);
const spans = {};
let n = 6;
for (const k of ["TGT_FULL_DEP","TGT_FULL_ARR","TGT_BALLAST_DEP","TGT_BALLAST_ARR"]) {
  const block = ledger.cases.find(s => s.case_id === k);
  const name = checked.cases.find(s => s.case_id === k).case_name;
  const start = n;
  for (const it of block.items) {
    row(det, n, [name, "cargo_required_m3" in it ? "货物" : groups[it.group ?? it.name], it.name,
      it.mass_t,...it.centres_AP_port_BL_m,it.reference_FSM_tm,`=D${n}*E${n}`,`=D${n}*F${n}`,`=D${n}*G${n}`]);
    n++;
  }
  spans[k] = [start,n-1];
}
det.getRange(`D6:H${n-1}`).format.font.color = blue;
det.freezePanes.freezeRows(5);
const srcRange = (col, a, b) => `'重量矩明细'!${col}${a}:${col}${b}`;

const sum = sheets["总体与浮态"];
setUp(sum, "四工况重量重心与浮态", "重量与质量矩从可编辑台账逐行相乘后汇总。吃水是 V005 独立平衡输出，修改重量后需要另行重算浮态。", [188,145,145,130,130,130,145,123,128,123,128],36);
heading(sum,5,["V005 工况","排水量 / t","载重量 / t","LCG / m","TCG 左正 / m","KG / m","FSM / t·m","FSM/Δ / m","艉吃水 / m","艏吃水 / m","艉倾为正 / m"]);
checked.cases.forEach((s, j) => {
  const r = j+6, [a,b] = spans[s.case_id];
  row(sum, r, [s.case_name,`=SUM(${srcRange("D",a,b)})`,`=B${r}-SUMIF(${srcRange("B",a,b)},"空船",${srcRange("D",a,b)})`,
    ...["I","J","K"].map(col => `=SUM(${srcRange(col,a,b)})/B${r}`),`=SUM(${srcRange("H",a,b)})`,`=G${r}/B${r}`,s.draft_AP_m,s.draft_FP_m,`=I${r}-J${r}`]);
});
sum.getRange("D6:K9").format.numberFormat = "#,##0.000000;-#,##0.000000;0.000000";
section(sum,12,5,"满载出、到港的库存变化");
heading(sum,13,["项目","满载出港 / t","满载到港 / t","到港减出港 / t","占出港 DWT"]);
const groupNames = ["货物","重油","辅助用油","淡水","滑油","人员及随身物品","伙食","备件","其他（母型运营参考）"];
groupNames.forEach((g,j) => {
  const r=14+j;
  const values = ["TGT_FULL_DEP","TGT_FULL_ARR"].map(k => {
    const [a,b] = spans[k];
    return `=SUMIF(${srcRange("B",a,b)},A${r},${srcRange("D",a,b)})`;
  });
  row(sum,r,[g,...values,`=C${r}-B${r}`,`=B${r}/$C$8`]);
});
row(sum,23,["载重量合计","=SUM(B14:B22)","=SUM(C14:C22)","=C23-B23","=SUM(E14:E22)"]);
sum.getRange("E14:E23").format.numberFormat="0.00%";
section(sum,26,7,"到港库存边界");
sum.getRange("A27:G27").merge();
cell(sum,"A27","到港取目的港使用供给和卸货之前，货物数量沿用出港值。");
sum.getRange("A28:G28").merge();
cell(sum,"A28","“其他”按母型运营参考保留到港增加。空船含机电及舾装的整体暂估。");

const cap = sheets["分舱容量"];
setUp(cap,"满载货舱装载与工作上限","上限取预算表 below_D_assumed_net_maxmass_t。其数值已扣 1% 结构占容，实际净舱容待核。",[121,150,159,175,148,154,150,160],18);
row(cap,5,["积载因数 / m³/t",1.19]);
heading(cap,7,["货舱","货物质量 / t","扣后上限 / t","源货物需求 / m³","复算需求 / m³","工作可用 / m³","剩余 / m³","源需求差 / m³"]);
checked.holds.forEach((h,j) => {
  const r=j+8,[a,b]=spans.TGT_FULL_DEP;
  row(cap,r,[h.hold,`=SUMIF(${srcRange("C",a,b)},A${r},${srcRange("D",a,b)})`,h.working_max_mass_t,h.cargo_required_m3,`=B${r}*$B$5`,`=C${r}*$B$5`,`=F${r}-E${r}`,`=E${r}-D${r}`]);
});
section(cap,15,8,"CH1 与 CH2 达到各自的工作上限，其余三舱余量仅供本舱使用");

const voy = sheets["航次预算"];
setUp(voy,"V005 航次供给复核","目的港 3 天库存保留至到港。假设取孟也然统一预算，出、到港量与逐舱台账相核。",[270,146,141,470],53);
heading(voy,5,["输入与计算项目","取值","单位","来源及含义"]);
const eng=budget.engine, voyage=budget.voyage, mdo=budget.MDO, hfo=budget.HFO;
const runs=[
  ["航程",voyage.distance_nm,"nm","V005 航次预算"],
  ["航速",voyage.speed_kn,"kn","V005 航次预算"],
  ["海上时间","=B6/B7","h","完整航程除以预算航速"],
  ["目的港预留",voyage.destination_port_days_reserved,"d","到港时仍保留"],
  ["主机连续功率",eng.CSR_kW,"kW","5G45ME-C9.7，90% × 6950 kW"],
  ["目录 SFOC",eng.SFOC_90pct_g_kWh_LCV42700,"g/kWh","90% 负荷工作基准"],
  ["目录低热值",42700,"kJ/kg","V005 基准"],
  ["预算低热值",eng.HFO_LCV_kJ_kg,"kJ/kg","重油工作假设"],
  ["厂家油耗容差",eng.SFOC_tolerance_fraction,"比例","施加于单位油耗"],
  ["航次重油储备",0.1,"比例","另留海上用量的 10%"],
  ["主机重油海上用量","=B10*B11*(B12/B13)*(1+B14)*B8/1000000","t","初始 SFOC 按热值与容差换算一次"],
  ["重油到港库存","=B16*B15","t","航次储备留存"],
  ["重油出港库存","=B16+B17","t","海上用量与到港库存之和"],
  ["重油参考可装量",hfo.reference_98pct_capacity_t,"t","母型缩尺容量 × 98%"],
  ["重油容量余量","=B19-B18","t","按工作假设"],
  ["海上平均电负荷",mdo.sea_average_electric_kW_assumed,"kWe","辅助用油功率输入"],
  ["港内平均电负荷",mdo.port_average_electric_kW_assumed,"kWe","辅助用油功率输入"],
  ["发电机效率",mdo.generator_efficiency_assumed,"比例","阶段假设"],
  ["发电机预算油耗",mdo.SFOC_budget_g_kWh_assumed,"g/kWh","阶段假设"],
  ["海上锅炉日耗",mdo.boiler_sea_t_day_assumed,"t/d","阶段假设"],
  ["港内锅炉日耗",mdo.boiler_port_t_day_assumed,"t/d","阶段假设"],
  ["操纵用油",mdo.manoeuvre_t_assumed,"t","计入到港前消耗"],
  ["辅助用油参考可装量",mdo.reference_98pct_capacity_t,"t","母型缩尺容量 × 98%"],
  ["辅助用油海上用量","=B21/B23*B24*B8/1000000+B25*B8/24+B27","t","含海上发电、锅炉和操纵"],
  ["目的港预留 MDO","=B22/B23*B24*24*B9/1000000+B26*B9","t","含目的港发电与锅炉"],
  ["MDO 安全留存","=MAX((B29+B30)*0.1,B28/0.98*0.1)","t","总预算的 10% 与缩尺满舱量的 10% 取大"],
  ["MDO 到港库存","=B30+B31","t","含目的港供给及安全留存"],
  ["MDO 出港库存","=B29+B32","t","核对海上与港内边界"],
  ["MDO 容量余量","=B28-B33","t","按工作假设"],
  ["固定功率增量",100,"kW","假设未来对应载况的连续功率增加"],
  ["重油增量示例","=B35/B10*B18","t","同航时、同油耗、同热值及储备"],
  ["在船人数",budget.freshwater.persons,"人","淡水预算"],
  ["每人生活用水",budget.freshwater.potable_m3_person_day_assumed,"m³/(人·天)","预算以 1 t/m³ 换算"],
  ["海上蒸馏水补充",budget.freshwater.distilled_makeup_t_day_sea_assumed,"t/d","冷却水库存保持"],
  ["海上淡水总用量","=(B37*B38+B39)*B8/24","t","不抵扣造水机产水"],
  ["海上滑油用量",budget.LO.voyage_use_t_assumed,"t","只动用储存、沉淀和汽缸油库存"],
  ["港内蒸馏水预留",budget.freshwater.distilled_makeup_t_day_port_assumed,"t/d","到港前保留"]
];
runs.forEach((r,j)=>row(voy,j+6,r));
voy.getRange("B14:B15").format.numberFormat="0.0%";
voy.getRange("B23").format.numberFormat="0.0%";
voy.freezePanes.freezeRows(5);

const audit = sheets["来源与核验"];
setUp(audit,"来源、假设与数值核验","差额为工作簿复算减去源数据。原结果保存于分支及 05 素材与数值来源清单。",[195,153,160,151,148,150,150],35);
heading(audit,5,["工况","质量差 / t","纵向矩差 / t·m","横向矩差 / t·m","垂向矩差 / t·m","FSM 差 / t·m","纵倾差 / m"]);
ledger.cases.forEach((s,j) => {
  const r=6+j, h=r+7, [a,b]=spans[s.case_id];
  row(audit,r,[checked.cases[j].case_name,`='总体与浮态'!B${r}-B${h}`,...["I","J","K"].map((q,k)=>`=SUM(${srcRange(q,a,b)})-$B${h}*${c(k+2)}${h}`),
    `='总体与浮态'!G${r}-F${h}`,`='总体与浮态'!K${r}-G${h}`]);
  row(audit,h,[checked.cases[j].case_name,s.total_mass_t,...s.centres_AP_port_BL_m,s.FSM_tm,s.upright.stern_trim_m]);
});
audit.getRange("B6:G9").format.numberFormat = "0.00E+00;-0.00E+00;0";
section(audit,11,7,"既有 JSON 汇总值");
heading(audit,12,["V005 工况","质量 / t","LCG / m","TCG 左正 / m","KG / m","FSM / t·m","艉倾为正 / m"]);
section(audit,19,7,"工作依据（路径相对于组长成果目录）");
for (const [j, [scope,src]] of [
  ["整体重量与浮态","../meng-yeran/V005/four_working_case_ledgers.json"],
  ["航次库存与舱容","../meng-yeran/V005/unified_voyage_budget.json"],
  ["目标船原生阻力输入","../wang-hongyi/Resistance_inputs.xlsx，性能参考吃水表"],
  ["局部几何与阶段假设","data/resistance_inputs.json，scripts/ 下型线及阻力复算脚本"],
  ["阻力分量与机桨匹配","data/resistance_power_curve.csv，data/resistance_inputs.json"],
  ["机型配置、油耗依据","data/engine_selection_record.json，official_engine/"],
  ["首次同工况估算","../../B组_成员一_中期_v0.2_20261031/02_阻力快速性与总体校核.xlsx"],
  ["稳性复核范围","V005 对应 v003 输入。原报告列出 196 个既有输出点。组长本轮复核原载荷与重量矩。"]
].entries()){
  const r=20+j;
  cell(audit,"A"+r,scope);
  audit.getRange(`B${r}:G${r}`).merge();
  cell(audit,"B"+r,src);
}
async function records(filename) {
  // 本项目的曲线和影响表每条记录占一行，双引号遵循 CSV 转义规则。
  const lines=(await fs.readFile(path.join(data,filename),"utf8")).trim().replace(/^\uFEFF/,"").split(/\r?\n/);
  const parse=line=> Array.from((line+",").matchAll(/(?:"((?:[^"]|"")*)"|([^,]*)),/g),m=>(m[1]??m[2]).replaceAll('""','"'));
  const fields=parse(lines[0]);
  return lines.slice(1).map(line => Object.fromEntries(parse(line).map((v,j) => [fields[j], v!=="" && Number.isFinite(Number(v)) ? Number(v) : v])));
}

const inputs = await readJson(path.join(data,"resistance_inputs.json"));
const speed = await records("resistance_power_curve.csv");
const geo = sheets["快速性输入"];
setUp(geo,"9.70 m 参考工况输入与假设","取 Hull_1109 模型的 9.699753253 m 正浮工况。参数类型与取数依据逐行列出。",[175,165,132,205,450,530],inputs.parameters.length+10);
heading(geo,5,["符号","数值","单位","性质","来源","说明"]);
inputs.parameters.forEach((p,j) => row(geo,j+6,[p.symbol,p.value,p.unit==="1"?"无量纲":p.unit,p.kind,p.source,p.note]));
geo.getRange("B6:B"+(inputs.parameters.length+5)).format.numberFormat="0.000000";
geo.getRange("E6:F"+(inputs.parameters.length+5)).format.wrapText=true;
geo.getRange("A6:F"+(inputs.parameters.length+5)).format.rowHeight=45;
geo.freezePanes.freezeRows(5);

const curve=sheets["阻力与功率"];
setUp(curve,"参考工况阻力与功率","11～16 kn 按同一目标船几何直接计算。Holtrop 分量与机桨配平见脚本，组分合计与功率传递在本表复算。",[96,100,112,108,101,104,113,106,116,114,124,105,105,114,128,105,108,124,126,114],24);
heading(curve,5,["航速 / kn","V / m/s","黏性 / kN","附体 / kN","兴波 / kN","球艏 / kN","艉板 / kN","相关 / kN","合计 RT / kN","PE / kW","准推进效率","轴系效率","PD / kW","PB / kW","桨转速 / rpm","SMCR 负荷","旧 RT / kN","旧 PE / kW","RT 差 / kN","敞水效率"]);
speed.forEach((p,j)=>{
  const r=j+6;
  row(curve,r,[p.speed_kn,p.V_m_s,p.Rvisc_kN,p.RAPP_kN,p.RW_kN,p.RB_kN,p.RTR_kN,p.RA_kN,`=SUM(C${r}:H${r})`,`=I${r}*B${r}`,`=T${r}*'主机工作点'!$B$19*'主机工作点'!$B$23`,"='主机工作点'!$B$20",`=J${r}/K${r}`,`=M${r}/L${r}`,p.n_rpm,`=N${r}/'主机工作点'!B7`,p.old_RT_kN,p.old_PE_kW,`=I${r}-Q${r}`,p.eta_0]);
});
curve.getRange("K6:L11").format.numberFormat="0.00000";
curve.getRange("P6:P11").format.numberFormat="0.00%";
section(curve,14,12,"分量与效率的口径");
for (const [j,desc] of [
  "黏性阻力包含裸船摩擦阻力与形状系数。其余分量按附体、兴波、球艏、艉板与模型关联逐项相加。",
  "准推进效率由固定桨敞水效率、船身效率和相对旋转效率相乘得到。桨端功率 PD 再除以轴系效率得 PB。",
  "原始系数、固定主设计桨敞水数据与配平方法见 data/ 和复算脚本。重新定义船体、桨型或效率时须重跑该脚本。",
  "旧估算取第一阶段同吃水、同航速的相似估算。负荷超过 100% 的行表示需求超过推荐额定功率。"
].entries()){
  const r=15+j; curve.getRange(`A${r}:L${r}`).merge();cell(curve,"A"+r,desc);
}

const engine=sheets["主机工作点"], prop=inputs.propeller;
setUp(engine,"主设计桨与主机工作点","工作点分列固定桨平衡转速与 CEAS 配置曲线转速。SFOC 的基础与容差见官方选型记录。",[204,155,135,146,146,156,166,150,145],37);
heading(engine,5,["主机配置","采用值","单位"]);
row(engine,7,["SMCR 功率",prop.smcr_kW,"kW"]);
row(engine,8,["SMCR 转速",prop.smcr_rpm,"rpm"]);
heading(engine,10,["工作点","航速 / kn","PB / kW","桨平衡 / rpm","SMCR 负荷","CEAS 曲线 / rpm","SFOC / (g/kWh)","预算容差","方法"]);
const p14=inputs.points.p14, csr=inputs.points.csr;
const targetRow=6+speed.findIndex(p=>p.speed_kn===14);
row(engine,11,["14 kn 需求点",`='阻力与功率'!A${targetRow}`,`='阻力与功率'!N${targetRow}`,`='阻力与功率'!O${targetRow}`,"=C11/$B$7"]);
row(engine,12,["90% SMCR",csr.speed_kn,"=$B$7*0.9",csr.n_rpm,"=C12/$B$7"]);
engine.getRange("E11:E12").format.numberFormat="0.00%";
engine.getRange("H11:H12").format.numberFormat="0.0%";
heading(engine,15,["固定主设计桨","参数值","单位"]);
[
  ["桨直径",prop.D_m,"m"],["叶数",prop.Z,"片"],["展开盘面比",prop.area_ratio,"1"],
  ["相对旋转效率",prop.eta_R,"1"],["轴系效率",prop.eta_S,"1"],["推力减额系数",prop.t,"1"],
  ["伴流分数",prop.w,"1"],["船身效率","=(1-B21)/(1-B22)","1"],["设计螺距比",prop.pitch_ratio,"1"],
  ["修正螺距比",prop.pitch_ratio_corrected,"1"],["设计点敞水效率",prop.eta_0_design,"1"],
  ["设计航速",prop.speed_design_kn,"kn"],["桨轴高度 BL",prop.shaft_BL_m,"m"],
  ["海况裕量",prop.sea_margin_pct,"%"],["另加转速储备",prop.rpm_reserve_pct,"%"],
  ["PTO",prop.PTO_kW,"kW"],["PTI",prop.PTI_kW,"kW"],
  ["90% SMCR 立方律转速","=B8*(C12/B7)^(1/3)","rpm"]
].forEach(([label,value,unit],j)=>row(engine,j+16,[label,value,unit==="1"?"无量纲":unit]));
engine.getRange("B18:B26").format.numberFormat="0.00000";

const fuel = sheets["供给影响"];
setUp(fuel,"航次重油的条件性影响","固定 16,000 nm。参考工况取对应速度、功率和油耗，仅用于衡量预算敏感程度。V005 工作配载沿用原预算。",[249,179,180,189,470],30);
heading(fuel,5,["项目","V005 工作预算","参考工况 14 kn","参考工况 90% SMCR","含义"]);
row(fuel,6,["工况","V005 航次假设","9.70 m 正浮","9.70 m 正浮","固定桨，平静开阔深水"]);
row(fuel,7,["航速 / kn","='航次预算'!B7","='主机工作点'!B11","='主机工作点'!B12","各点按本列航速计算航时"]);
row(fuel,8,["航程 / nm","='航次预算'!B6","=$B8","=$B8","任务书的航程目标"]);
row(fuel,9,["海上时间 / h","=B8/B7","=C8/C7","=D8/D7","到港时另留目的港供给"]);
row(fuel,10,["主机功率 / kW","='航次预算'!B10","='主机工作点'!C11","='主机工作点'!C12","参考点不替换 V005 满载功率"]);
row(fuel,11,["负荷点 SFOC / (g/kWh)","='航次预算'!B11","='主机工作点'!G11","='主机工作点'!G12","各列采用自身负荷的数据"]);
row(fuel,12,["SFOC 参考低热值 / (kJ/kg)","='航次预算'!B12",null,null,"厂家资料或既有 V005 预算"]);
row(fuel,13,["预算燃料低热值 / (kJ/kg)","='航次预算'!B13","=$B13","=$B13","同热值比较"]);
row(fuel,14,["需计入的油耗容差","='航次预算'!B14","='主机工作点'!H11","='主机工作点'!H12","按本列 SFOC 的来源与负荷口径计入"]);
row(fuel,15,["单列的航次储备率","='航次预算'!B15","=$B15","=$B15","沿用 V005，独立于单位油耗容差"]);
const budgetFormulas = [
  ["预算单位油耗 / (g/kWh)",q=>`=${q}11*(${q}12/${q}13)*(1+${q}14)`,"统一按预算燃料热值、含本列容差"],
  ["主机海上重油用量 / t",q=>`=${q}10*${q}16*${q}9/1000000`,"功率 × 单位油耗 × 海上小时数"],
  ["到港重油储备 / t",q=>`=${q}17*${q}15`,"另计航次储备"],
  ["出港重油需求 / t",q=>`=${q}17+${q}18`,"满航程条件下的用量与储备之和"],
  ["相对 V005 重油变化 / t",q=>`=${q}19-$B19`,"仅比较功率、油耗及航时的作用"],
  ["参考容量余量 / t",q=>`='航次预算'!B19-${q}19`,"使用同一母型缩尺 98% 可装量"]
];
budgetFormulas.forEach(([label,formula,note],j)=>row(fuel,j+16,[label,...["B","C","D"].map(formula),note]));
fuel.getRange("B14:D15").format.numberFormat="0.0%";
section(fuel,23,5,"维持 V005 配载与库存");
for (const [j,x] of [
  "载重量固定时，供给每增加 1 t，其他条件相同可装货量将相应减少 1 t。新满载配载须使用同工况功率、舱容和稳性重算。",
  "MDO 沿用 V005 的辅机、锅炉与操纵消耗。港内库存和安全留存随船到港，98% 参考容量的实际余量见航次预算。",
  "固定功率增长 100 kW 的重油灵敏度另见航次预算。真实设备负荷与目标液舱可用容量需在下阶段核定。"
].entries()){
  const r=24+j; fuel.getRange(`A${r}:E${r}`).merge();cell(fuel,"A"+r,x);
}

function near(value, expected, label, tolerance=1e-7) {
  if (typeof value!=="number" || !Number.isFinite(value) || Math.abs(value-expected)>tolerance) {
    throw new Error(`${label} 的复算值 ${value} 与核验值 ${expected} 不符`);
  }
}
const scalar=(sheet, address)=>sheet.getRange(address).values[0][0];
function verifyTotals(){
  checked.cases.forEach((cs,j)=>{
    const r=6+j;
    for (const [i,val] of [cs.mass_t,cs.DWT_t,cs.LCG_AP_m,cs.TCG_port_m,cs.KG_BL_m,cs.FSM_tm,cs.FS_rise_m,cs.draft_AP_m,cs.draft_FP_m,cs.stern_trim_m].entries()){
      near(scalar(sum,c(i+1)+r),val,cs.case_name+" "+c(i+1));
    }
  });
  checked.holds.forEach((h,j)=>near(scalar(cap,"G"+(8+j)),h.unused_m3,h.hold));
  for(const [i,p] of speed.entries()){
    for(const [col,key] of [["I","RT_kN"],["J","PE_kW"],["M","PD_kW"],["N","PB_kW"]]){
      near(scalar(curve,col+(6+i)),p[key],p.speed_kn+" kn "+key);
    }
  }
  for(const [addr,field] of Object.entries({B16:"HFO_sea_use_t",B17:"HFO_arrival_t",B18:"HFO_departure_t",B20:"HFO_margin_t",B29:"MDO_sea_total_t",B30:"MDO_port_allowance_t",B31:"MDO_reserve_t",B32:"MDO_arrival_t",B33:"MDO_departure_t",B34:"MDO_margin_t",B36:"sensitivity_HFO_departure_t_per_100kW",B40:"all_freshwater_sea_use_t"})){
    near(scalar(voy,addr),checked.budget_check[field],field);
  }
}

function fuelRecords(sfocSources) {
  return ["B","C","D"].map((q,j)=>{
    const val=r=>scalar(fuel,q+r);
    return {
      scenario:["V005 原工作预算","9.70 m 参考工况 14 kn","9.70 m 参考工况 90% SMCR"][j],
      model: j===0?budget.engine.model:scalar(engine,"B6"),distance_nm:val(8),speed_kn:val(7),sea_h:val(9),PB_kW:val(10),
      smcr_load_fraction:j===0?budget.engine.CSR_fraction:scalar(engine,"E"+(10+j)),sfoc_g_kWh:val(11),
      sfoc_source:sfocSources[j],sfoc_ref_LCV_kJ_kg:val(12),target_LCV_kJ_kg:val(13),added_sfoc_tolerance:val(14),
      voyage_reserve_fraction:val(15),adjusted_sfoc_g_kWh:val(16),HFO_sea_use_t:val(17),HFO_arrival_t:val(18),
      HFO_departure_t:val(19),difference_vs_V005_t:val(20),HFO_capacity_margin_t:val(21),
      MDO_V005_departure_t:checked.budget_check.MDO_departure_t,MDO_V005_arrival_t:checked.budget_check.MDO_arrival_t,
      MDO_V005_margin_t:checked.budget_check.MDO_margin_t,
      scope:j===0?"V005 出港库存含航次储备，到港预留目的港供给":"参考工况独立情景，保持 V005 货量、库存和 GZ"
    };
  });
}
async function saveCsv(name, dataRows) {
  const fields=Object.keys(dataRows[0]);
  const quote=v=>'"'+String(v??"").replaceAll('"','""')+'"';
  const table=[fields,...dataRows.map(r=>fields.map(k=>r[k]))];
  await fs.writeFile(path.join(data,name),"\uFEFF"+table.map(r=>r.map(quote).join(",")).join("\r\n")+"\r\n","utf8");
}

async function publish(sfocSources) {
  book.recalculate();
  verifyTotals();
  // 改写一个质量输入检验贯穿明细和工况汇总的依赖关系，再恢复交付状态。
  const before = scalar(sum,"B8"), originalMass = scalar(det,"D6");
  cell(det,"D6",originalMass+1);
  book.recalculate();
  near(scalar(sum,"B8"),before+1,"满载出港质量修改");
  cell(det,"D6",originalMass);
  book.recalculate();
  verifyTotals();
  for (const [j, expected] of [p14,csr].entries()){
    near(scalar(engine,"C"+(11+j)),expected.PB_kW,"主机工作点功率");
    near(scalar(engine,"D"+(11+j)),expected.n_rpm,"主机工作点转速");
  }
  near(scalar(fuel,"B19"),budget.HFO.departure_t,"V005 航次重油衔接");
  const check = await book.inspect({kind:"match",searchTerm:"#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",options:{useRegex:true,maxResults:20}});
  if (/#REF!|#DIV\/0!|#VALUE!|#NAME\?|#NUM!|#NULL!|#SPILL!|#CALC!/.test(check.ndjson)) throw new Error(check.ndjson);
  if (process.argv[3]){
    await fs.mkdir(process.argv[3],{recursive:true});
    const previews={"总体与浮态":"A1:K28","重量矩明细":"A1:K17","分舱容量":"A1:H16","供给影响":"A1:E26",
      "航次预算":"A1:D42","阻力与功率":"A1:T18","快速性输入":"A1:F20","主机工作点":"A1:I34","来源与核验":"A1:G27"};
    for (const [name,range] of Object.entries(previews)){
      const png=await book.render({sheetName:name,range,scale:0.9,format:"png"});
      await fs.writeFile(path.join(process.argv[3],name+".png"),new Uint8Array(await png.arrayBuffer()));
    }
  }
  const tmp = await fs.mkdtemp(path.join(os.tmpdir(),"ship-stage2-xlsx-"));
  const filename = "01_组长第二阶段计算.xlsx";
  const file = await SpreadsheetFile.exportXlsx(book);
  await file.save(path.join(tmp,filename));
  await fs.copyFile(path.join(tmp,filename),path.join(out,filename));
  await saveCsv("power_fuel_impact.csv",fuelRecords(sfocSources));
}

const record = await readJson(path.join(data,"engine_selection_record.json"));
cell(engine,"A6","阶段推荐型号");
cell(engine,"B6",record.engine.model);
near(record.engine.smcr_power_kw,prop.smcr_kW,"额定功率与固定桨方案");
near(record.engine.smcr_rpm,prop.smcr_rpm,"额定转速与固定桨方案");
const points = [record.workpoints.target14,record.workpoints.csr90];
const sfocSources = ["V005 航次预算，旧目录 90% 负荷"];
for (const [j,wp] of points.entries()){
  const n=11+j, q=j===0?"C":"D";
  const match=j===0?p14:csr;
  near(wp.power_kw,match.PB_kW,"同一固定桨的功率",0.01);
  near(wp.load_pct,match.load_pct,"主机负荷",0.01);
  cell(engine,"F"+n,wp.rpm_ceas);
  cell(engine,"G"+n,wp.sfoc_g_kwh);
  cell(engine,"I"+n,j===0?"80～85% 插值":"90% 直接表值");
  cell(engine,"H"+n,wp.budget_tolerance_fraction);
  cell(fuel,q+"12",record.fuel.lcv_kj_kg);
  sfocSources.push(wp.sfoc_method);
}
cell(fuel,"E14","14 kn 的 6% 为目录分档预算。90% 点的 5% 取本次 CEAS 第 11 页。");
if (record.fuel.sfoc_includes_tolerance !== false) throw new Error("本预算需要未含容差的 CEAS 表值");
for (const [j,wp] of points.entries()){
  if (!Number.isFinite(wp.budget_tolerance_fraction)) throw new Error("缺少负荷对应的油耗预算容差");
  near(wp.budget_tolerance_fraction,[0.06,0.05][j],"油耗预算容差");
}
await publish(sfocSources);
