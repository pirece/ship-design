"""从封口后的交换网格求交，绘制纵剖差异和横剖液面核查图。"""
import argparse
import json
from pathlib import Path

import numpy as np
import trimesh as tm
from PIL import Image, ImageDraw, ImageFont

S = 2
NAVY = "#18384e"
GREY = "#536d7c"
EDGE = "#b7c8d0"
WATER = "#1584a9"
LIGHT = "#e2edf1"
GOLD = "#f1cd82"
RUST = "#bd5842"
WHITE = "#ffffff"
TEAL = "#08756c"


def point(x, y):
    return round(x*S), round(y*S)


def label(d, x, y, text, size=28, color=NAVY, bold=False, anchor="lt"):
    font = ImageFont.truetype("msyhbd.ttc" if bold else "msyh.ttc", size*S)
    d.text(point(x, y), text, font=font, fill=color, anchor=anchor)


def line(d, a, b, color=EDGE, width=2):
    d.line([point(*a), point(*b)], fill=color, width=round(width*S))


def dashed(d, x0, x1, y, color, width=2):
    for x in range(round(x0), round(x1), 20):
        line(d, (x, y), (min(x+12, x1), y), color, width)


def section(data, key, normal, origin, horizontal):
    v, f = data[key+"_v"], data[key+"_f"]
    if f.shape[1] == 4:
        assert np.all(f[:, 2] == f[:, 3])
    mesh = tm.Trimesh(v, f[:, :3], process=False)
    ring, = mesh.section(normal, origin).discrete
    assert np.linalg.norm(ring[0] - ring[-1]) < 1.e-7
    return np.column_stack((ring @ horizontal, ring[:, 2]))


def polygon(d, ring, x, y, ratio, fill=None, stroke=None, width=2.5):
    path = [point(x+ratio*a, y-ratio*b) for a, b in ring]
    if fill:
        d.polygon(path, fill=fill)
    if stroke:
        d.line(path, fill=stroke, width=round(width*S), joint="curve")


def draw(root):
    a = root / ".cache"
    loads = np.load(a / "loads.npz")
    raw = np.load(a / "cargo_raw.npz")
    src = np.load(a / "geometry.npz")
    plan = json.loads((root / "config/loads.json").read_text(encoding="utf8"))
    objects = json.loads((root / "config/layer_map.json").read_text(encoding="utf8"))["objects"]
    parts = {m["key"]: m for m in plan["meshes"]}
    im = Image.new("RGB", point(2260, 1510), WHITE)
    d = ImageDraw.Draw(im)
    label(d, 76, 47, "B3    /    货面与压载水剖面核查", 54, bold=True)
    label(d, 2184, 68, "V007 原配货     ·     基线 BL 以上高度     ·     单位 m", 27, GREY, anchor="rt")
    line(d, (76, 133), (2184, 133), NAVY, 3)
    label(d, 76, 168, "01    高于型深的货面", 36, bold=True)
    label(d, 76, 225, f"纵剖取 y = +0.035 m，左艉右艏。三舱上部同尺度，型深 {plan['depth']:.4f} m，围板顶 {plan['coaming']:.3f} m，控制面 {plan['control']:.3f} m。", 27, GREY)
    for x, color, text in [(1194, GOLD, "展示货物"), (1410, RUST, "展示时略去的原截体"), (1777, TEAL, "型深 D"), (1968, NAVY, "毛容边界")]:
        d.rectangle([point(x, 178), point(x+36, 193)], fill=color)
        label(d, x+50, 172, text, 25)
    ax, ay, az = np.eye(3)
    def strip(arr, key):
        return section(arr, key, ay, ay*.035, ax)
    for i, ch in enumerate(("CH3", "CH2", "CH1")):
        x = 410 + i*720
        m = parts["CARGO_"+ch]
        label(d, x, 305, ch+"    货面 "+format(m["z"], ".4f")+" m", 31, bold=True, anchor="mt")
        bounds = strip(loads, ch+"_boundary")
        mid = .5*(bounds[:, 0].min()+bounds[:, 0].max())
        panel = Image.new("RGB", point(680, 132), WHITE)
        pp = ImageDraw.Draw(panel)
        ratio = 22
        bottom = 77+ratio*plan["depth"]
        origin = 340-mid*ratio
        polygon(pp, strip(raw, ch), origin, bottom, ratio, RUST)
        polygon(pp, strip(loads, m["key"]), origin, bottom, ratio, GOLD)
        polygon(pp, bounds, origin, bottom, ratio, stroke=NAVY, width=3)
        dashed(pp, 10, 670, 77, TEAL, 2.8)
        im.paste(panel, point(x-340, 354))
        delta = m["raw_volume"] - m["display_volume"]
        label(d, x, 508, f"略去 {delta:.3f} m³     /     货量 {m['mass']:,.2f} t", 25, GREY, anchor="mt")
    line(d, (76, 577), (2184, 577))
    label(d, 76, 615, "02    第五货舱两侧的压载水", 36, bold=True)
    label(d, 76, 675, "横剖取 x = 34.200 m，由艉向艏看。第五货舱配货保持不变，两侧边压载舱按 08 表列静态液位截取。", 27, GREY)
    for x, color, text in [(1410, GOLD, "第五货舱货物"), (1720, LIGHT, "空舱空间"), (1968, WATER, "压载水")]:
        d.rectangle([point(x, 626), point(x+36, 641)], fill=color)
        label(d, x+50, 620, text, 25)
    def cross(arr, key):
        return section(arr, key, ax, ax*34.2, -ay)
    for i, code in enumerate(("DEP", "ARR")):
        x, bottom, ratio = 600 + i*1060, 1338, 29
        assert 'DEP_WBT5P' not in parts and 'DEP_WBT5S' not in parts
        water_mass = parts['ARR_WBT5P']['mass']
        assert water_mass == parts['ARR_WBT5S']['mass']
        title = "DEP   满载出港     /     两舷空舱" if i == 0 else f"ARR   满载抵港     /     左右各 {water_mass:.2f} t"
        label(d, x, 750, title, 31, bold=True, anchor="mt")
        polygon(d, cross(loads, "CARGO_CH5"), x, bottom, ratio, GOLD)
        polygon(d, cross(loads, "CH5_boundary"), x, bottom, ratio, stroke=NAVY, width=3)
        for side, desc, mul in (("P", "左舷", -1), ("S", "右舷", 1)):
            key = "WBT5"+side
            original, = [o["key"] for o in objects if o["source"] == "B3" and o["name"].startswith(key)]
            wing = cross(src, original)
            polygon(d, wing, x, bottom, ratio, LIGHT)
            if code == "ARR":
                liquid = code+"_"+key
                polygon(d, cross(loads, liquid), x, bottom, ratio, WATER)
                z = parts[liquid]["z"]
                dashed(d, x-461, x+461, bottom-ratio*z, WATER, 2.2)
            polygon(d, wing, x, bottom, ratio, stroke=NAVY)
            label(d, x+mul*414, 915, desc, 27, GREY, anchor="mt")
            label(d, x+mul*414, 958, key, 26, NAVY, bold=True, anchor="mt")
        label(d, x, 1040, f"CH5    /    {parts['CARGO_CH5']['mass']:,.2f} t", 29, bold=True, anchor="mt")
        if i == 1:
            label(d, x, 1154, f"液位 {z:.6f} m", 27, NAVY, bold=True, anchor="mt")
        line(d, (x-441, bottom+2), (x+441, bottom+2), GREY)
        label(d, x-462, bottom-10, "BL", 22, GREY, anchor="rt")
    line(d, (76, 1398), (2184, 1398))
    label(d, 76, 1440, "来源    B3_V007 船体舱室及总布置    /    07 五舱与结构余量    /    08 四工况重量矩与自由液面", 25, GREY)
    label(d, 2184, 1440, "截体按原网格求交，图线宽度为展示设置", 25, GREY, anchor="rt")
    root.joinpath("qa/comparison").mkdir(parents=True, exist_ok=True)
    im.resize((2260, 1510), Image.Resampling.LANCZOS).save(root / "qa/comparison/load_sections.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    draw(parser.parse_args().root)

