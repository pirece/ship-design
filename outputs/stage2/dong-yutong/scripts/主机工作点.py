"""从官方选型响应、CEAS 的 ISO 性能表和固定桨配平结果生成工作点记录及汇报图。"""

import json
from pathlib import Path

from openpyxl import load_workbook
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OFFICIAL = ROOT / "official_engine"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def make_figure(record):
    # 采用独立的表格列，由同一份机器可读记录输出三个工况。
    canvas = Image.new("RGB", (1600, 790), "white")
    draw = ImageDraw.Draw(canvas)
    def label(x, y, value, size=34, color="#162F43", bold=False, anchor="la"):
        font = ImageFont.truetype("msyhbd.ttc" if bold else "msyh.ttc", size)
        draw.text((x, y), str(value), font=font, fill=color, anchor=anchor)

    engine = record["engine"]
    target, csr = (record["workpoints"][name] for name in ("target14", "csr90"))
    label(60, 35, "参考工况主机与工作点", 52, bold=True)
    label(63, 119, f'{engine["model"]}  ·  Tier II / DI  ·  LL-EGB  ·  单轴定距桨', 34, "#245F70")
    columns = [65, 510, 860, 1240]
    draw.rectangle((42, 203, 1558, 278), fill="#133E54")
    for x, title in zip(columns, ["项目", "14 kn 需求点", "90% 工作点", "SMCR"]):
        label(x, 219, title, 32, "white", True)
    rows = [
        ("航速 / kn", "14.000", f'{csr["speed_kn"]:.3f}', "—"),
        ("主机功率 / kW", f'{target["power_kw"]:,.1f}', f'{csr["power_kw"]:,.0f}', f'{engine["smcr_power_kw"]:,.0f}'),
        ("负荷率 / %", f'{target["load_pct"]:.2f}', "90.00", "100.00"),
        ("固定桨配平转速 / rpm", f'{target["rpm_propeller"]:.2f}', f'{csr["rpm_propeller"]:.2f}', "—"),
        ("CEAS 转速 / rpm", f'{target["rpm_ceas"]:.2f} *', f'{csr["rpm_ceas"]:.1f}', f'{engine["smcr_rpm"]:.1f}'),
        ("ISO 油耗率 / (g/kWh)", f'{target["sfoc_g_kwh"]:.2f} *', f'{csr["sfoc_g_kwh"]:.1f}', f'{engine["smcr_sfoc_g_kwh"]:.1f}'),
    ]
    for row_no, row in enumerate(rows):
        y = 278 + row_no * 64
        draw.rectangle((42, y, 1558, y + 63), fill="#EEF5F7" if row_no % 2 == 0 else "white")
        for x, cell in zip(columns, row):
            label(x, y + 10, cell, 31)
    label(62, 695, "* 按同一配置的 80% 与 85% 负荷插值。燃油低热值为 42,700 kJ/kg，油耗列为名义值。", 26, "#385364")
    label(62, 743, "航速和桨配平取自 9.70 m 正浮工况。其余直接值见 CEAS 报告第 1、7 页。", 26, "#385364")
    canvas.save(ROOT / "figures" / "主机方案与工作点.png")


def main():
    response = read_json(OFFICIAL / "ESG_筛选返回布局.json")
    config = read_json(OFFICIAL / "CEAS_网页提交配置.json")
    performance = read_json(DATA / "resistance_inputs.json")
    workbook = load_workbook(next(OFFICIAL.glob("*.xlsx")), read_only=True, data_only=True)
    sheet = workbook["TII HFO"]
    assert sheet["C1"].value == "5G45ME-C9.7 LL-EGB"
    assert sheet["A18"].value == "ISO"
    assert sheet["C13"].value == config["lcv_DI_kJ_pr_kg"]
    iso = {}
    for load, power, rpm, sfoc in sheet.iter_rows(min_row=21, max_row=39, max_col=4, values_only=True):
        iso[load] = {"load_pct": load, "power_kw": power, "rpm": rpm, "sfoc_g_kwh": sfoc}
    workbook.close()
    assert response["isSuccess"]
    model = next(m for m in response["value"] if m["nameEngineType"] == config["engineType"])
    cylinders = config["noOfCyl"]
    assert config["smcrPower_kW"] == model["l1Power_kw"] * cylinders == iso[100]["power_kw"]
    assert config["smcrSpeed_rpm"] == model["l1Speed_rpm"] == iso[100]["rpm"]
    assert performance["propeller"]["smcr_kW"] == config["smcrPower_kW"]
    assert performance["propeller"]["smcr_rpm"] == config["smcrSpeed_rpm"]
    workpoints = {}
    for key, src_key in [("target14", "p14"), ("csr90", "csr")]:
        p = performance["points"][src_key]
        workpoints[key] = dict(speed_kn=p["speed_kn"], power_kw=p["PB_kW"],
                               rpm_propeller=p["n_rpm"], load_pct=p["load_pct"])
    target = workpoints["target14"]
    frac = (target["load_pct"] - 80) / 5
    assert 0 < frac < 1
    for source, dest in [("rpm", "rpm_ceas"), ("sfoc_g_kwh", "sfoc_g_kwh")]:
        target[dest] = iso[80][source] + frac * (iso[85][source] - iso[80][source])
    target.update(sfoc_method="ISO表80%、85%两行按负荷率线性插值",
                  budget_tolerance_fraction=0.06,
                  tolerance_basis="阶段预算按《Marine Engine Programme 2026》第8页65%至84.99%分档")
    csr = workpoints["csr90"]
    assert abs(csr["power_kw"] - iso[90]["power_kw"]) < 1e-6
    csr.update(power_kw=iso[90]["power_kw"], load_pct=90, rpm_ceas=iso[90]["rpm"],
               sfoc_g_kwh=iso[90]["sfoc_g_kwh"], sfoc_method="CEAS第7页ISO行直接输出",
               budget_tolerance_fraction=0.05, tolerance_basis="CEAS第11页NCR点容差")
    layout = {
        corner: {"power_kw": model[corner.lower() + "Power_kw"] * cylinders,
                 "rpm": model[("l1" if corner in ("L1", "L2") else "l3") + "Speed_rpm"]}
        for corner in ("L1", "L2", "L3", "L4")
    }
    record = {
        "access_date": config["queryDate"], "scenario": performance["scenario"],
        "engine": {"model": sheet_title(model, cylinders), "category": "Official / ME",
                   "cylinders": cylinders, "fuel_injection": "DI", "tier": "II",
                   "tuning": "Low load / EGB", "smcr_power_kw": iso[100]["power_kw"],
                   "smcr_rpm": iso[100]["rpm"], "smcr_sfoc_g_kwh": iso[100]["sfoc_g_kwh"],
                   "smcr_location": "L1", "layout_points": layout,
                   "turbocharger": "1 × Everllence TCT30-ML，高效率"},
        "esg": {"url": "https://extranet.mandieselturbo.com/engineselectionguide/list",
                "state": "已筛选并从所选变体进入CEAS",
                "min_cyl": 5, "max_cyl": 5, "returned": [sheet_title(x, x["noOfCyl"]) for x in response["value"]]},
        "ceas": {"url": "https://extranet.mandieselturbo.com/ceaserd/v1/wizard",
                 "state": "匿名生成并下载PDF及XLSX", "web_version": config["uiversion"],
                 "report_version": "7.4.3", "metric_source": "第7页ISO、TII HFO!A21:D39",
                 "ambient_iso": {"air_c": 25, "scavenge_coolant_c": 25, "rh_pct": 30, "p_mbar": 1000},
                 "cooling": "淡水中央冷却", "scrubber": "未安装", "fuel_sulphur_pct": 0.5,
                 "exhaust_backpressure_mbar": 30, "load_curve": "FPP，发动机设计曲线",
                 "diagram_light_running_margin_pct": 5, "propulsion_extra_rpm_margin_pct": 0,
                 "shaft_power_offtake_kw": 0, "shaft_power_input_kw": 0},
        "fuel": {"lcv_kj_kg": config["lcv_DI_kJ_pr_kg"], "sfoc_includes_tolerance": False,
                 "voyage_budget_lcv_kj_kg": 40200},
        "iso_check_rows": [iso[k] for k in [80, 85, 90, 100]], "workpoints": workpoints,
        "csr_headroom_kw_at_14kn": csr["power_kw"] - target["power_kw"],
        "evidence": sorted(p.name for p in OFFICIAL.iterdir() if p.is_file()),
    }
    (DATA / "engine_selection_record.json").write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (ROOT / "figures").mkdir(exist_ok=True)
    make_figure(record)


def sheet_title(model, cylinders):
    return f'{cylinders}{model["nameEngineType"]}'


if __name__ == "__main__":
    main()
