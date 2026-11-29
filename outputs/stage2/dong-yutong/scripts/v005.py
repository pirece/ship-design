"""从 V005 原始台账复核重量矩、舱容和航次预算，生成工作簿共用数据与汇报图。"""
import csv
import json
import math
import os
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


OUT = Path(__file__).resolve().parents[1]
SRC = OUT.parent / "meng-yeran" / "V005"
DATA = OUT / "data"
FIG = OUT / "figures"
CASES = dict(TGT_FULL_DEP="满载出港", TGT_FULL_ARR="满载到港",
             TGT_BALLAST_DEP="压载出港", TGT_BALLAST_ARR="压载到港")
GROUPS = dict(lightship="空船", ballast="压载水", miscellaneous="其他（母型运营参考）",
              crew_and_effect="人员及随身物品", provision="伙食", spare="备件",
              heavy_fuel="重油", diesel="辅助用油", freshwater="淡水", lube_oil="滑油")


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        table = csv.DictWriter(file, fieldnames=rows[0].keys())
        table.writeheader()
        table.writerows(rows)


def close(x, y, tol=1e-8):
    if abs(x-y) > tol:
        raise ValueError(f"与来源不符，计算 {x}，原值 {y}，容限 {tol}")


def ledger(data):
    details, summaries, inventories, diffs = [], [], {}, []
    for case in data["cases"]:
        key, label = case["case_id"], CASES[case["case_id"]]
        items = case["items"]
        if len({i["name"] for i in items}) != len(items):
            raise ValueError(f"{label}项目重复")
        parts = defaultdict(list)
        rows = []
        for i in items:
            name = i["name"]
            group = "货物" if "cargo_required_m3" in i else GROUPS[i.get("group", name)]
            mass, fsm = i["mass_t"], i["reference_FSM_tm"]
            x, y, z = i["centres_AP_port_BL_m"]
            rows.append(dict(case_id=key, case_name=label, group=group, item=name, mass_t=mass,
                             x_AP_m=x, y_port_m=y, z_BL_m=z, Mx_tm=mass*x, My_tm=mass*y,
                             Mz_tm=mass*z, FSM_tm=fsm))
            parts[group].append(mass)
        inventory = {g: math.fsum(a) for g, a in parts.items()}
        total = {k: math.fsum(r[k] for r in rows) for k in ("mass_t", "Mx_tm", "My_tm", "Mz_tm", "FSM_tm")}
        mass, fsm = total["mass_t"], total["FSM_tm"]
        peak_moment = 0
        for axis, k in enumerate(("Mx_tm", "My_tm", "Mz_tm")):
            raw = case["centres_AP_port_BL_m"][axis]
            close(total[k]/mass, raw)
            peak_moment = max(peak_moment, abs(total[k] - case["total_mass_t"]*raw))
        dwt = mass - inventory["空船"]
        close(mass,case["total_mass_t"])
        close(fsm,case["FSM_tm"])
        close(dwt,case["DWT_t"])
        u = case["upright"]
        close(u["draft_AP_m"]-u["draft_FP_m"],u["stern_trim_m"])
        summaries.append(dict(case_id=key,case_name=label,item_count=len(rows),DWT_t=dwt,**total,
                              LCG_AP_m=total["Mx_tm"]/mass,TCG_port_m=total["My_tm"]/mass,
                              KG_BL_m=total["Mz_tm"]/mass,FS_rise_m=fsm/mass,
                              draft_AP_m=u["draft_AP_m"],draft_FP_m=u["draft_FP_m"],
                              stern_trim_m=u["stern_trim_m"]))
        diffs.append(dict(case_id=key,mass_difference_t=mass-case["total_mass_t"],
                          max_abs_moment_difference_tm=peak_moment,
                          FSM_difference_tm=fsm-case["FSM_tm"]))
        details.extend(rows)
        inventories[key] = inventory
    return details,summaries,inventories,diffs


def hold_check(case, budget):
    holds = []
    for i in case["items"]:
        if "cargo_required_m3" not in i:
            continue
        hold = i["name"]
        upper = budget["below_D_assumed_net_maxmass_t"][hold]
        required = i["cargo_required_m3"]
        close(required, i["mass_t"]*1.19)
        close(i["assumed_uniform_deduction_fraction"],0.01)
        holds.append(dict(hold=hold, mass_t=i["mass_t"], working_max_mass_t=upper,
                          cargo_required_m3=required, working_capacity_m3=upper*1.19,
                          unused_m3=upper*1.19-required))
    return holds


def budget_check(b, inventories):
    v, e, m = b["voyage"], b["engine"], b["MDO"]
    hours = v["distance_nm"]/v["speed_kn"]
    days, port = hours/24, v["destination_port_days_reserved"]
    arrival = inventories["TGT_FULL_ARR"]
    depart = inventories["TGT_FULL_DEP"]
    gross_unit_t = hours*e["SFOC_90pct_g_kWh_LCV42700"]*(42700/e["HFO_LCV_kJ_kg"])*(1+e["SFOC_tolerance_fraction"])/1e6
    use = e["CSR_kW"]*gross_unit_t
    reserve = 0.1*use
    check = {}
    def record(key, result, expected):
        close(result,expected)
        check[key] = result
    record("sea_days",days,v["sea_days"])
    record("HFO_sea_use_t",use,b["HFO"]["main_use_t"])
    record("HFO_departure_t",use+reserve,depart["重油"])
    record("HFO_arrival_t",reserve,arrival["重油"])
    record("HFO_margin_t",b["HFO"]["reference_98pct_capacity_t"]-use-reserve,b["HFO"]["margin_t"])
    sea_gen = hours*m["sea_average_electric_kW_assumed"] / m["generator_efficiency_assumed"] *m["SFOC_budget_g_kWh_assumed"]/1e6
    port_gen = port*24*m["port_average_electric_kW_assumed"] / m["generator_efficiency_assumed"] *m["SFOC_budget_g_kWh_assumed"]/1e6
    port_total = port_gen+port*m["boiler_port_t_day_assumed"]
    sea_total = sea_gen+days*m["boiler_sea_t_day_assumed"]+m["manoeuvre_t_assumed"]
    stocks = max(0.1*(sea_total+port_total),0.1*m["reference_98pct_capacity_t"]/0.98)
    record("MDO_sea_generator_t",sea_gen,m["sea_generator_t"])
    record("MDO_port_generator_t",port_gen,m["port_generator_t"])
    record("MDO_sea_total_t",sea_total,m["sea_through_arrival_consumption_t"])
    record("MDO_port_allowance_t",port_total,m["destination_port_allowance_t"])
    record("MDO_reserve_t",stocks,m["protected_arrival_reserve_t"])
    record("MDO_departure_t",sea_total+port_total+stocks,depart["辅助用油"])
    record("MDO_arrival_t",port_total+stocks,arrival["辅助用油"])
    record("MDO_margin_t",m["reference_98pct_capacity_t"]-sea_total-port_total-stocks,m["margin_t"])
    water = b["freshwater"]
    record("potable_sea_use_t",days*water["persons"]*water["potable_m3_person_day_assumed"],water["potable_use_t"])
    record("all_freshwater_sea_use_t",check["potable_sea_use_t"]+days*water["distilled_makeup_t_day_sea_assumed"], depart["淡水"]-arrival["淡水"])
    record("LO_use_t",b["LO"]["voyage_use_t_assumed"],depart["滑油"]-arrival["滑油"])
    for group, name in (("重油","HFO"),("辅助用油","MDO")):
        close(depart[group], b[name]["departure_t"])
        close(arrival[group], b[name]["arrival_reserve_t" if name=="HFO" else "arrival_inventory_t"])
    stores = b["solid_stores"]
    for inv, boundary in ((depart,"departure"),(arrival,"arrival")):
        close(inv["人员及随身物品"], stores["crew_and_effect_t_assumed"])
        close(inv["备件"], stores["spare_t_assumed"])
        close(inv["伙食"], stores[f"provision_{boundary}_t_assumed"])
        same_voyage = inventories["TGT_BALLAST_DEP" if boundary=="departure" else "TGT_BALLAST_ARR"]
        for group in inv:
            if group != "货物":
                close(inv[group],same_voyage[group])
    noncargo = math.fsum(w for g,w in depart.items() if g not in ("空船","货物"))
    record("noncargo_DWT_t",noncargo,b["noncargo_DWT_departure_t"])
    record("departure_DWT_t",depart["货物"]+noncargo,33500)
    check["sensitivity_HFO_departure_t_per_100kW"] = 100*gross_unit_t*1.10
    return check


def chart_canvas(title, subtitle, footer):
    im = Image.new("RGB", (1500,800), "white")
    draw = ImageDraw.Draw(im)
    def txt(x, y, value, size, color="#183044", bold=False, anchor="la"):
        fonts = Path(os.environ.get("WINDIR", "C:/Windows"))/"Fonts"
        face = ImageFont.truetype(str(fonts/("msyhbd.ttc" if bold else "msyh.ttc")),size)
        draw.text((x,y),value,font=face,fill=color,anchor=anchor)
    txt(64,48,title,50,bold=True)
    txt(66,126,subtitle,27,"#455d6d")
    draw.line((65,704,1435,704),fill="#b8c9cf",width=2)
    txt(66,730,footer,23,"#455d6d")
    return im,draw,txt


def figures(summaries, inventory):
    dark, warm = "#145571","#bf653a"
    full = {s["case_id"]:s for s in summaries}
    dep = full["TGT_FULL_DEP"]
    im,draw,txt = chart_canvas("满载出港的载重量组成", "V005 工作载况   ·   载重量 33,500 t",
                               "来源  孟也然 V005 逐项台账，组长按项目分类复核。空船重量另计。")
    cargo = inventory["货物"]
    right = 66+1360*cargo/dep["DWT_t"]
    draw.rectangle((66,216,right,310),fill=dark)
    draw.rectangle((right,216,1426,310),fill=warm)
    txt(93,237,f"货物   {cargo:,.3f} t    /    {cargo/dep['DWT_t']:.2%}",36,"white",True)
    txt(68,379,f"其余载重量   {dep['DWT_t']-cargo:,.3f} t",36,warm,True)
    other = sum(inventory[k] for k in ("伙食","人员及随身物品","备件","其他（母型运营参考）"))
    breakdown = [("重油",inventory["重油"]),("淡水",inventory["淡水"]),("辅助用油",inventory["辅助用油"]),
                 ("滑油",inventory["滑油"]),("人员、伙食、备件及其他",other)]
    for j,(label,val) in enumerate(breakdown):
        x=68+275*j
        txt(x,475,label,22)
        txt(x,526,f"{val:,.3f} t",34,dark,True)
    im.save(FIG/"满载出港重量组成.png",optimize=True)
    im,draw,txt = chart_canvas("满载出港与到港的首尾吃水","V005 逐项台账所附独立平衡结果   ·   吃水单位 m",
                               "来源  孟也然 V005 独立平衡结果。出港较深端在艉，到港较深端在艏。")
    for j,k in enumerate(("TGT_FULL_DEP","TGT_FULL_ARR")):
        s=full[k]
        x=120+j*700
        txt(x,195,s["case_name"],32,"#183044",True)
        txt(x,249,("艉倾" if s["stern_trim_m"] > 0 else "艏倾")+f" {abs(s['stern_trim_m']):.3f} m",27,warm)
        axs=x+60
        def yy(v):
            return 610-(v-9)*180
        for tick in (9,9.5,10,10.5):
            h=yy(tick)
            draw.line((axs,h,x+565,h),fill="#cbd6da",width=2)
            txt(axs-12,h,f"{tick:.1f}",20,"#506572",anchor="rm")
        points=[(axs+80,yy(s["draft_AP_m"])),(x+480,yy(s["draft_FP_m"]))]
        draw.line(points,fill=dark,width=7)
        for (a,b),field,side in zip(points,("draft_AP_m","draft_FP_m"),("艉","艏")):
            draw.ellipse((a-8,b-8,a+8,b+8),fill=dark)
            txt(a,b-20,f"{s[field]:.3f}",26,dark,True,"mb")
            txt(a,635,side,26,anchor="ma")
    im.save(FIG/"满载出到港首尾吃水.png",optimize=True)


def main():
    DATA.mkdir(parents=True,exist_ok=True)
    FIG.mkdir(parents=True,exist_ok=True)
    b=json.loads((SRC/"unified_voyage_budget.json").read_text("utf-8"))
    l=json.loads((SRC/"four_working_case_ledgers.json").read_text("utf-8"))
    detail,cases,stocks,errors = ledger(l)
    dep = next(c for c in l["cases"] if c["case_id"]=="TGT_FULL_DEP")
    holds = hold_check(dep,b)
    budget = budget_check(b,stocks)
    close(sum(h["mass_t"] for h in holds),b["cargo_t"])
    close(b["cargo_distribution_base_t"]["CH5"]-holds[-1]["mass_t"],b["transfer_from_CH5_t"])
    for name,rows in (("V005_重量矩明细",detail),("V005_四工况汇总",cases)):
        write_csv(DATA/f"{name}.csv",rows)
    summary=dict(cases=cases, inventories_t=stocks,holds=holds,budget_check=budget,
                 source_residual=errors,transfer_from_CH5_t=b["transfer_from_CH5_t"])
    (DATA/"v005_checked.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n","utf-8")
    figures(cases,stocks["TGT_FULL_DEP"])


if __name__ == "__main__":
    main()
