"""从 Lines_1109.dwg 的等精度 ASCII DXF 导出读取水线和横剖。"""
import argparse
import hashlib
import json
from pathlib import Path

import ezdxf
import numpy as np
from openpyxl import load_workbook

BASE = Path(__file__).resolve().parents[1]
WANG = BASE.parent / "wang-hongyi"


def section(block, draft):
    # 横剖图 CL=(205000,40000) mm。将半剖逐段裁至水面，再对两舷积分。
    xy = np.asarray(block.get_points("xy")) / 1000
    y = abs(xy[:, 0] - 205)
    z = xy[:, 1] - 40
    stop = np.flatnonzero(z > draft)[0]
    yz = np.interp(draft, z[stop-1:stop+1], y[stop-1:stop+1])
    y, z = np.r_[y[:stop], yz], np.r_[z[:stop], draft]
    assert np.all(np.diff(z) >= -1e-7)
    area = sum(np.diff(z) * (y[:-1] + y[1:]))
    moment = sum(np.diff(z) * ((2*z[:-1]+z[1:])*y[:-1] + (z[:-1]+2*z[1:])*y[1:])/3)
    return {"area_m2": area, "centroid_BL_m": moment/area,
            "waterline_halfbreadth_m": yz, "bottom_BL_m": z[0]}


def main(dxf):
    doc = ezdxf.readfile(dxf)
    offsets = list(load_workbook(WANG / "Offsets_1109.xlsx", read_only=True, data_only=True).active.values)
    values = {r[0]: r for r in offsets if r[6] and "性能参考吃水" in r[6]}
    draft = values["TRANSOM"][2]
    wline = np.asarray(doc.entitydb["F7"].get_points("xy")) / 1000
    # 半宽图 AP 与 CL 均在图纸坐标 8000 mm，F7 是十六层中的第十层。
    x = wline[:, 0] - 8
    end_sections = {key: section(doc.entitydb[handle], draft) for key, handle in
                    [("transom", "62"), ("bulb_FP", "E5"), ("station8", "9B"),
                     ("station9", "A0"), ("station10", "A6")]}
    for name, station in [("transom", "TRANSOM"), ("bulb_FP", 20), ("station8", 8),
                          ("station9", 9), ("station10", 10)]:
        assert abs(end_sections[name]["waterline_halfbreadth_m"] - values[station][3]) < 0.0005
    assert abs(x.min() - values["TRANSOM"][1]) < .0005
    assert abs(x.max() - x.min() - 172.900) < .002
    result = {"drawing": "outputs/stage2/wang-hongyi/Lines_1109.dwg",
              "drawing_sha256": hashlib.sha256((WANG / "Lines_1109.dwg").read_bytes()).hexdigest(),
              "draft_m": draft, "wl_AP_aft_m": x.min(), "wl_AP_fore_m": x.max(),
              "parallel_aft_station": 9, "parallel_aft_AP_m": values[9][1],
              "sections": end_sections,
              "extraction": "AutoCAD Core Console 2026 从原 DWG 的副本以 SAVEAS DXF、ASCII 精度16转换。F7 为性能水线。62、E5 为艉封板及 FP 全半剖，E5 与 E6、E7 共边仅计一次。9B、A0、A6 分别对应8、9、10站。横剖裁至参考水线后按线性分段积分面积和一阶矩，半宽同型值表误差小于0.5 mm。"}
    (BASE / "data/line_geometry.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dxf", type=Path, help="用原 DWG 副本另存的等精度 ASCII DXF")
    main(p.parse_args().dxf)
