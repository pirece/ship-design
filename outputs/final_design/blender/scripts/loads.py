"""从 3DM 与原表提取静态载荷、切面和舱容复算记录。以仓库根目录为工作目录。"""
import argparse
import csv
import json
from pathlib import Path
from collections import defaultdict
import numpy as np
import manifold3d as md
import openpyxl
import rhino3dm as rh

ORIGINAL = Path("outputs/stage3/03_V007四人原档/outputs/stage3")
W = ORIGINAL / "wang-hongyi"
M = ORIGINAL / "meng-yeran" / "11_数据与核算依据"
DONG = ORIGINAL / "dong-yutong"
STATES = dict(DEP="满载出港", ARR="满载抵港", BDEP="压载出港", BARR="压载抵港")


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def write(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def solid(o):
    """按原始双精度提取，不把 3DM 的四边面顶点写成两次三角面。"""
    g = o.Geometry
    assert g.IsClosed and g.Faces.QuadCount == 0
    v = np.array([(t.X, t.Y, t.Z) for t in g.Vertices.ToPoint3dArray()], dtype=np.float64)
    f = np.array(g.Faces.ToIntArray(True), dtype=np.uint64).reshape(-1, 3)
    vol = np.einsum("ij,ij->", np.cross(v[f[:, 0]], v[f[:, 1]]), v[f[:, 2]]) / 6
    if vol < 0:
        f = f[:, [0, 2, 1]]
    s = md.Manifold(md.Mesh64(v, np.ascontiguousarray(f)))
    assert s.status() == md.Error.NoError and abs(s.volume() - abs(vol)) < 1e-6, o.Attributes.Name
    return s


def prepare_faces(v, f):
    """重分共面四边形对角线，避免 Blender 单精度下极细三角形退化。保持双精度顶点原位。"""
    vf = v.astype(np.float32).astype(np.float64)
    a, b, c = vf[f].transpose(1, 0, 2)
    bad = np.flatnonzero(~np.any(np.cross(b-a, c-a), axis=1))
    for i in bad:
        for d in range(3):
            a, b, c = np.roll(f[i], d)
            j, = np.flatnonzero((f == a).any(axis=1) & (f == b).any(axis=1) & ~(f == c).any(axis=1))
            x, = [t for t in f[j] if t != a and t != b]
            if abs(np.linalg.det(v[[b, c, x]] - v[a])) > 1e-13:
                continue
            tri = np.array([(a, x, c), (x, b, c)], dtype=f.dtype)
            normal = np.cross(v[a]-v[b], v[x]-v[b])
            def valid(verts):
                p, q, r = verts[tri].transpose(1, 0, 2)
                return np.all(np.cross(q-p, r-p) @ normal > 0)
            if valid(vf) and valid(v):
                f[[i, j]] = tri
                break
        else:
            raise ValueError("无法在原平面内重分退化三角面")
    return len(bad)


def store(arrays, key, s):
    assert s.status() == md.Error.NoError and s.volume() > 0, key
    g = s.to_mesh64()
    arrays[key + "_v"] = np.asarray(g.vert_properties[:, :3], dtype=np.float64)
    arrays[key + "_f"] = np.asarray(g.tri_verts, dtype=np.int32)


def verify_arrays(data, source):
    rows = []
    for key in [k[:-2] for k in data if k.endswith("_v")]:
        v, f = data[key+"_v"], data[key+"_f"]
        count = prepare_faces(v, f)
        check = md.Manifold(md.Mesh64(v, f.astype(np.uint64)))
        assert check.status() == md.Error.NoError and check.volume() > 0, key
        a, b, c = v.astype(np.float32).astype(np.float64)[f].transpose(1, 0, 2)
        degenerate = int(np.sum(~np.any(np.cross(b-a, c-a), axis=1)))
        assert not degenerate, key
        diff = np.einsum("ij,ij->", np.cross(a, b), c) / 6 - check.volume()
        rows.append(dict(来源=source, 几何键=key, 顶点数=len(v), 三角面数=len(f),
                         共面三角对角线调整数=count, 单精度退化面数=degenerate, 双精度毛容m3=check.volume(),
                         单精度减双精度m3=diff, 状态="闭合"))
    return rows


def waterlines(root, ledger):
    tables = W / "11_数据与核算依据"
    lpp, = {float(r["剖切面"]) for r in read(tables / "04_三向型线有序坐标_m.csv")
            if r["族"] == "stations" and abs(float(r["剖切面"]) - 169.721) < 0.001}
    wb = openpyxl.load_workbook(DONG / "11_综合核算与四工况逐舱表_V007.xlsx", read_only=True, data_only=True)
    cols = {c[0]: c for c in zip(*wb["总览"].iter_rows(min_row=7, max_row=14, min_col=3, max_col=6, values_only=True))}
    wb.close()
    rows = {r["工况"]: r for r in read(M / "08_四况浮态及网格收敛.csv") if r["分段参数"] == "128"}
    out, checks = {}, []
    for code, name in STATES.items():
        ref = rows[name]
        rows8 = [r for (n, _), r in ledger.items() if n == name]
        def total(column, group=None):
            return sum(float(x[column]) for x in rows8 if group is None or x["组别"] == group)
        a, f = float(ref["艉吃水 m"]), float(ref["艏吃水 m"])
        draft = float(ref["排水量 t"])
        cargo, ballast = total("重量t", "散货"), total("重量t", "压载水")
        out[code] = dict(name=name, lpp=lpp, aft=a, fore=f, mid=(a+f)/2, trim=a-f, slope=(f-a)/lpp,
                         displacement=draft, cargo=cargo, ballast=ballast, source="08_四况浮态及网格收敛.csv / 128")
        deltas = [u - v for u, v in zip([cargo, ballast, draft, f, a, a-f],
                                       [cols[name][i] for i in (1, 2, 4, 5, 6, 7)])]
        assert max(map(abs, deltas + [total("重量t") - draft, total("自由液面矩tm") - float(ref["FSM tm"])])) < 1e-7
        checks.append(dict(工况=name, 代码=code, 总重差t=total("重量t") - draft,
                           自由液面矩合计差tm=total("自由液面矩tm") - float(ref["FSM tm"]),
                           货物差t=deltas[0], 压载差t=deltas[1], 排水量差t=deltas[2],
                           艏差m=deltas[3], 艉差m=deltas[4], 艉倾差m=deltas[5],
                           总览范围="C7:F14 按工况名匹配", 水面="中线端点外推，未另叠加横倾"))
    eq, = [r for r in read(tables / "06_原生与三角面复核.csv") if abs(float(r["native_t"])-out["DEP"]["displacement"]) < 0.001]
    z = float(eq["T"])
    out["EQ"] = dict(name="正浮参考", lpp=lpp, aft=z, fore=z, mid=z, trim=0, slope=0,
                     displacement=float(eq["native_t"]), cargo=None, ballast=None, source="06_原生与三角面复核.csv / native_t")
    write(root / "config/conditions.csv", [dict(code=k, **v) for k, v in out.items()])
    write(root / "qa/draft_check.csv", checks)
    return out


def limits(o_list):
    """取围板内表面位置，分辨横围板、纵围板，按船体坐标排序。"""
    boxes = [o.Geometry.GetBoundingBox(True) for o in o_list]
    sides = sorted([b for b in boxes if b.Max.Y - b.Min.Y < 0.1], key=lambda b: b.Min.Y)
    ends = sorted([b for b in boxes if b.Max.X - b.Min.X < 0.1], key=lambda b: b.Min.X)
    assert len(sides) == len(ends) == 2
    return ends[0].Max.X, ends[1].Min.X, sides[0].Max.Y, sides[1].Min.Y


def above_deck(s, opening, depth, z):
    """舱口外的甲板梁拱下空间保存在独立核查网格；展示去掉高于型深且超出围板内壁的部分。"""
    if z < depth:
        return s
    x0, x1, y0, y1 = opening
    box = md.Manifold.cube((x1-x0, y1-y0, z-depth+1)).translate((x0, y0, depth))
    base = s.trim_by_plane((0, 0, -1), -depth)
    display = base + (s ^ box)
    assert len(display.decompose()) == 1
    x, y, _, x2, y2, _ = display.trim_by_plane((0, 0, 1), depth+1e-5).bounding_box()
    assert x >= x0-1e-6 and x2 <= x1+1e-6 and y >= y0-1e-6 and y2 <= y1+1e-6
    return display


def main(root):
    for d in (".cache", "qa", "config"):
        (root / d).mkdir(exist_ok=True, parents=True)
    ledger = {(r["工况"], r["舱或项目"]): r for r in read(M / "08_四工况重量矩与自由液面.csv")}
    conditions = waterlines(root, ledger)
    cargos = {r["舱名"]: r for r in read(M / "07_五舱与结构余量.csv")}
    tanks = {r["name"]: r for r in read(M / "07_46个液舱汇总与四况重量.csv")}
    volume = {r["舱名"]: r for r in read(M / "05_三维模型重开逐舱体积核对.csv")}
    source = W / "12_计算模型与原生记录" / "02_Rhino设计模型" / "B3_V007_船体舱室及总布置.3dm"
    model = rh.File3dm.Read(str(source))
    assert model.Settings.ModelUnitSystem == rh.UnitSystem.Meters and len(model.Objects) == 931
    src, rims = defaultdict(list), defaultdict(list)
    for obj in model.Objects:
        name, layer = obj.Attributes.Name, obj.Attributes.LayerIndex
        if 12 <= layer < 20:
            src["FPT_recess" if name == "FPT_recess" else name.split("_")[0]].append(obj)
        if layer == 4 and name.endswith("_RIM"):
            rims[name.split("_")[0]].append(obj)
    assert len(cargos) == 5 and len(tanks) == 46 and set(src) == set(volume) | {"FPT_recess"}
    assert [len(src[n]) for n in cargos] == [53, 60, 59, 60, 59]
    depth = src["WBT3P"][0].Geometry.GetBoundingBox(True).Max.Z
    assert abs(depth - 14.40655) < 1e-5
    solids, arrays, uncut, details = {}, {}, {}, {}
    meshes, volumes, checks, state_log = [], [], [], []
    for tank, vref in volume.items():
        cargo = tank in cargos
        label = cargos[tank] if cargo else tanks[tank]
        parts = [solid(obj) for obj in src[tank]]
        gross = sum(s.volume() for s in parts)
        s = md.Manifold.batch_boolean(parts, md.OpType.Add) if cargo else parts[0]
        if cargo:
            assert len(s.decompose()) == 1 and abs(s.volume()-gross) < 1e-6
            store(arrays, tank+"_boundary", s)
        neg = 0.
        if tank == "FPT":
            recess = solid(src["FPT_recess"][0])
            neg = recess.volume()
            s = s - recess
            store(arrays, "FPT_boundary", s)
        solids[tank] = s
        after, design, reopened = s.volume(), float(vref["计算书毛容m3"]), float(vref["重开几何体积m3"])
        assert abs(after - reopened) < 1e-6 and abs(after - (gross-neg)) < 1e-6, tank
        usable = float(label["估计使用容积"] if cargo else label["net"])
        cn = tank[2:] + "号货舱" if cargo else label["cn"]
        group = "散货" if cargo else label["group"]
        openings = limits(rims[tank]) if cargo else None
        details[tank] = dict(name=cn, group=group, design=design, net=usable, geometry=after, opening=openings,
                             source=[dict(guid=str(obj.Id), name=obj.Attributes.Name, sign=1) for obj in src[tank]])
        if neg:
            details[tank]["source"].append(dict(guid=str(src["FPT_recess"][0].Id), name="FPT_recess", sign=-1))
        volumes.append(dict(舱名=tank, 名称=cn, 类型=group, 正体数量=len(parts), 设计毛容m3=design,
                            重开几何体积m3=reopened, 正体求和m3=gross, 单次扣除m3=neg, 网格复算毛容m3=after,
                            复算减重开m3=after-reopened, 复算减设计m3=after-design, 预算可用容积m3=usable,
                            毛容处理="分段布尔并集" if cargo else ("单次布尔差集" if neg else "闭合三角面"),
                            **{k+"装载t": float(ledger.get((name, tank), {}).get("重量t", 0.0)) for k, name in STATES.items()}))
        by_level = {}
        for code, name in STATES.items():
            rec = ledger.get((name, tank))
            expected = (float(label["货量"]) if code in ("DEP", "ARR") else 0.) if cargo else float(label[name])
            mass = float(rec["重量t"]) if rec else 0.
            assert abs(expected-mass) < 1e-7, (tank, code, mass, expected)
            row = dict(工况=code, 工况名=name, 舱名=tank, 组别=group, 名称=cn, 表列重量t=mass, 名录重量t=expected,
                       液货面BL_m="", 表列体积m3="", 自由液面矩tm="", 原舱截体毛容m3="", 展示体毛容m3="",
                       围板外梁拱空间m3="", 截面高差m="", 结果="核对空舱，不生成液货体", 几何键="")
            if mass > 0:
                z = float(rec["水平面高m"])
                if cargo:
                    assert abs(z-float(label["装满高度"])) < 1e-8 and z < float(label["控制面"])
                state = "CARGO" if cargo else code
                key = state+"_"+tank
                if z not in by_level:
                    raw = s.trim_by_plane((0, 0, -1), -z)
                    display = above_deck(raw, openings, depth, z) if cargo else raw
                    if cargo:
                        store(uncut, tank, raw)
                    by_level[z] = raw, display
                raw, display = by_level[z]
                if key + "_v" not in arrays:
                    store(arrays, key, display)
                    meshes.append(dict(key=key, tank=tank, condition=state, z=z, mass=mass, group=group, name=cn,
                                       raw_volume=raw.volume(), display_volume=display.volume(),
                                       table_volume=float(rec["体积m³"]), fsm=float(rec["自由液面矩tm"])))
                diff = display.bounding_box()[-1] - z
                assert abs(diff) < 1e-6, (key, diff)
                row.update(液货面BL_m=z, 表列体积m3=float(rec["体积m³"]), 自由液面矩tm=float(rec["自由液面矩tm"]),
                           原舱截体毛容m3=raw.volume(), 展示体毛容m3=display.volume(),
                           围板外梁拱空间m3=raw.volume()-display.volume(), 截面高差m=diff,
                           结果="按表列高度切割并封口", 几何键=key)
            state_log.append(row)
    assert len(state_log) == 204
    topology = verify_arrays(arrays, "loads") + verify_arrays(uncut, "cargo_raw")
    write(root / "qa/load_topology.csv", topology)
    for stem, data in (("cargo_raw", uncut), ("loads", arrays)):
        temporary = root / ".cache" / (stem + "_working.npz")
        np.savez(temporary, **data)
        temporary.replace(root / ".cache" / (stem + ".npz"))
    write(root / "qa/volume_check.csv", volumes)
    write(root / "qa/state_check.csv", state_log)
    output = dict(conditions=conditions, meshes=meshes, tanks=details, depth=depth,
                  coaming=float(cargos["CH1"]["围板顶"]), control=float(cargos["CH1"]["控制面"]),
                  notes="外海面按中线吃水作纵倾展示。舱内截体均取表列 BL 绝对高度，未另做流体模拟。CARGO 在 DEP 和 ARR 复用。")
    (root / "config/loads.json").write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print("载荷交换文件已生成", len(meshes), flush=True)
    for ref in read(M / "07_液舱分级与自由液面.csv"):
        tank = ref["舱号"]
        z = float(ref["水平液位BL m"])
        net = float(ref["估计净容积m³"])
        value = solids[tank].trim_by_plane((0, 0, -1), -z).volume() * (1-float(tanks[tank]["deduction"]))
        checks.append(dict(舱名=tank, 液位BL_m=z, 原表净容m3=net, 截体折算净容m3=value, 差m3=value-net,
                           原表质量t=float(ref["质量t"]), 原表体积分数=float(ref["体积分数"])))
    write(root / "qa/liquid_levels.csv", checks)
    print("分级表核对", len(checks), "最大绝对差", max(abs(r["差m3"]) for r in checks))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    main(parser.parse_args().root)

