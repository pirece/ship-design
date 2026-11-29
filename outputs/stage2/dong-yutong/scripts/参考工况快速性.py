"""在本轮单一吃水上复算阻力，用固定主设计桨的 DMAU 敞水表配平推力和扭矩。"""
import argparse
import csv
import getpass
import hashlib
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from openpyxl import load_workbook
from scipy.optimize import brentq

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[2]
DATA = BASE / "data"
WANG = BASE.parent / "wang-hongyi"
ARCHIVE = ROOT / "outputs/B组_成员一_中期_v0.2_20261031"
NATIVE = DATA / "DMAU_参考工况"
TEMPLATE = ROOT / "0003_阻力估算模板.xlsx"
SOURCE = WANG / "Resistance_inputs.xlsx"
SPEEDS = range(11, 17)
PS_KW = .7355


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def prepare():
    template = load_workbook(TEMPLATE, data_only=True, read_only=True)
    ship, hm = template["ship"], template["HoltropMennen"]
    indices = dict(L=5, LR=6, B=7, T=8, vol=11, lcb=12, ie=13, cb=14, cp=15, cm=16,
                   cwp=17, S=18, Sa=19, At=21, Ab=22, hb=23, stern=24)
    parent = {key: ship[f"C{row}"].value for key, row in indices.items()}
    parent.update(rho=hm["C2"].value, nu=hm["C3"].value, g=hm["C4"].value,
                  app_factor=hm["I13"].value, kn_m_s=.5144)
    check = resistance(parent, 11)
    expected = {"RF_kN": hm["I11"].value/1000, "RW_kN": hm["I26"].value/1000,
                "RT_kN": hm["I36"].value/1000, "PE_kW": hm["I37"].value}
    for key, value in expected.items():
        assert math.isclose(check[key], value, rel_tol=1e-10), key

    sheet = load_workbook(SOURCE, read_only=True, data_only=True)["性能参考吃水"]
    raw = {r[1]: (r[2], r[3], r[4], index) for index, r in enumerate(sheet.values, 1)
           if len(r) >= 5 and isinstance(r[2], (float, int))}
    p, records = {}, []

    def add(symbol, value, unit, kind, source, note):
        p[symbol] = value
        records.append(dict(symbol=symbol, value=value, unit=unit, kind=kind, source=source, note=note))

    for target, symbol in [("rho_t_m3","ρ"),("Lpp","Lpp"),("B","B"),("D","D"),("T","T"),
                           ("L","LWL"),("BWL","BWL"),("vol","∇"),("S","S"),("Am","Am"),("Aw","Aw"),
                           ("LCB","LCB"),("KB","KB")]:
        val, unit, note, row = raw[symbol]
        add(target,val,unit,"当前模型直接值", f"Resistance_inputs.xlsx｜性能参考吃水!C{row}",note)
    L, B, T = p["L"], p["B"], p["T"]
    for key, val, expr in [("cb",p["vol"]/(L*B*T),"∇/(LWL×B×T)"),
                          ("cp",p["vol"]/(L*p["Am"]),"∇/(LWL×Am)"),
                          ("cm",p["Am"]/(B*T),"Am/(B×T)"),("cwp",p["Aw"]/(L*B),"Aw/(LWL×B)")]:
        add(key,val,"1","当前几何计算值","Resistance_inputs.xlsx｜几何量",expr)
    geo = read_json(DATA / "line_geometry.json")
    assert geo["drawing_sha256"] == hashlib.sha256((WANG/"Lines_1109.dwg").read_bytes()).hexdigest()
    aft, fore = geo["wl_AP_aft_m"], geo["wl_AP_fore_m"]
    for key, val, unit, note in [
        ("x_aft",aft,"m","设计水线最后端，自 AP 向艏为正"),
        ("x_fore",fore,"m","设计水线最前端，自 AP 向艏为正"),
        ("lcb",100*(p["LCB"]-(aft+fore)/2)/L,"%LWL","100×[LCB_AP−(x艉+x艏)/2]/LWL，艏为正"),
        ("LR",geo["parallel_aft_AP_m"]-aft,"m","9站是从艉向前首次取得最大面积的实测站，距水线艉端"),
        ("At",geo["sections"]["transom"]["area_m2"],"m²","艉封板横剖水下两舷面积"),
        ("Ab",geo["sections"]["bulb_FP"]["area_m2"],"m²","FP (20站) 球艏横剖两舷水下面积"),
        ("hb",geo["sections"]["bulb_FP"]["centroid_BL_m"],"m","FP 水下横剖一阶矩/面积，BL 向上")]:
        add(key,val,unit,"当前几何计算值","Lines_1109.dwg；line_geometry.json",note)
    entry = 1+89*math.exp(-(L/B)**.80856*(1-p["cwp"])**.30484
                          *(1-p["cp"]-.0225*p["lcb"])**.6367*(p["LR"]/B)**.34574
                          *(100*p["vol"]/L**3)**.16302)
    add("ie",entry,"°","课程经验估算","课程PDF第5页；模板 ship!E13","艏柱附近曲率变化大，用同一回归定义的有效半进流角")
    add("Sa",parent["Sa"]*(B/parent["B"])**2,"m²","母型缩尺假设","模板 ship!C19","单桨舵湿面积×(B/B母)²，外壳湿面积另列")
    add("stern",parent["stern"],"1","母型缩尺假设","模板 ship!C24；Lines_1109.dwg 艉剖","继承 V 型艉近似")
    add("app_factor",parent["app_factor"],"1","课程经验估算","模板 HoltropMennen!I13","单桨舵等效附体系数 1+k₂")
    add("rho",1000*p["rho_t_m3"],"kg/m³","当前几何计算值","原生海水工况","密度单位由 t/m³ 换算至 kg/m³")
    for key, unit, source in [("nu","m²/s","C3"),("g","m/s²","C4"),("kn_m_s","m/s 每 kn","B7")]:
        add(key,parent[key],unit,"课程经验估算",f"模板 HoltropMennen!{source}","与第一阶段相同的环境及单位")
    add("w",.5*p["cb"]-.05,"1","课程经验估算","已归档计算与软件输入.py 的单桨关系","0.5×CB−0.05，DMAU 输入保留四位")
    add("t",.27*p["cb"],"1","课程经验估算","已归档计算与软件输入.py 的单桨关系","0.27×CB，DMAU 输入保留四位")
    return p, records, parent, {"母型11kn_模板":expected,
                              "母型11kn_复算":{key:check[key] for key in expected}}


def resistance(p, speed):
    # 与课程母型脚本相同的低 Fn 分支，各力先算 N，再统一换为 kN。
    L,B,T,vol,cp,cm,cb,cwp = (p[k] for k in ("L","B","T","vol","cp","cm","cb","cwp"))
    S,Sa,At,Ab,hb,lr,ie = (p[k] for k in ("S","Sa","At","Ab","hb","LR","ie"))
    rho,nu,g = (p[k] for k in ("rho","nu","g"))
    vel = speed*p["kn_m_s"]
    fn, rn = vel/math.sqrt(g*L), vel*L/nu
    assert fn < .4 and .11 < B/L < .25 and cp>.8 and L**3/vol<512 and L/B<12
    cf = .075/(math.log10(rn)-2)**2
    q = .5*rho*vel**2
    rf = q*cf*S
    form = (.93 + .487118*(1+.011*p["stern"])*(B/L)**1.06806*(T/L)**.46106
            *(L/lr)**.121563*(L**3/vol)**.36486*(1-cp)**(-.60247))
    rapp = q*Sa*p["app_factor"]*cf
    c1 = 2223105*(B/L)**3.78613*(T/B)**1.07961*(90-ie)**(-1.37565)
    c3 = .56*Ab**1.5/(B*T*(.31*math.sqrt(Ab)+T-hb))
    c2 = math.exp(-1.89*math.sqrt(c3))
    c5 = 1-.8*At/(B*T*cm)
    c16 = 1.73014-.7067*cp
    m1 = .0140407*L/T-1.75254*vol**(1/3)/L-4.79323*B/L-c16
    m4 = .4*(-1.69385)*math.exp(-.034*fn**(-3.29))
    lam = 1.446*cp-.03*L/B
    rw = rho*g*vol*c1*c2*c5*math.exp(m1*fn**(-.9)+m4*math.cos(lam/fn**2))
    bulb = .56*math.sqrt(Ab)/(T-hb)
    fni = vel/math.sqrt(g*(T-hb-.25*math.sqrt(Ab))+.15*vel**2)
    rb = .11*math.exp(-3*bulb**(-2))*fni**3*Ab**1.5*rho*g/(1+fni**2)
    fnt = vel/math.sqrt(2*g*At/(B+B*cwp))
    rtr = q*At*max(0,.2*(1-.2*fnt))
    ca = .006*(L+100)**(-.16)-.00205+.003*math.sqrt(L/7.5)*cb**4*c2*(.04-min(T/L,.04))
    ra = q*(S+Sa)*ca
    rt = (rf*form+rapp+rw+rb+rtr+ra)/1000
    return dict(speed_kn=speed,V_m_s=vel,Fn=fn,Rn=rn,CF=cf,form_factor=form,
                RF_kN=rf/1000,Rvisc_kN=rf*form/1000,RAPP_kN=rapp/1000,RW_kN=rw/1000,
                RB_kN=rb/1000,RTR_kN=rtr/1000,RA_kN=ra/1000,RT_kN=rt,PE_kW=rt*vel,
                C1=c1,C2=c2,C3=c3,C5=c5,C16=c16,m1=m1,m4=m4,lambda_wave=lam,CA=ca)


def dmau_input(p, brake_kw, rpm):
    prior = (ARCHIVE/"计算依据/DMAU/03_new_G45_L1_CSR/DMAU.IPT").read_text().splitlines()
    # 与已验证的第一阶段输入沿用同一系列、材料、桨径约束和轴高，替换本轮曲线。
    lines = ["2026.11.29. MAU", "HULL_1109 STAGE2 FIXED PITCH CSR", prior[2],
             "".join(f"{x:9.2f}" for x in [brake_kw/PS_KW,rpm,0,0]), prior[4],
             "".join(f"{x:9.4f}" for x in [104.63,p["T"],3.1576,p["w"],p["t"]]),
             "".join(f"{v:9.2f}" for v in SPEEDS),
             "".join(f"{resistance(p,v)['PE_kW']/PS_KW:9.2f}" for v in SPEEDS)]
    return ("\r\n".join(lines)+"\r\n").encode("ascii")


def run_native(input_bytes):
    native = ROOT / "0000DMAU软件2026/0000DMAU软件/DMAU.EXE"
    if sys.stdin.isatty():
        password = getpass.getpass("请输入课程 DMAU 口令（不回显） ")
        answers = (password+"\nn\ny\n").encode("ascii")
    else:
        answers = sys.stdin.buffer.read()
    with tempfile.TemporaryDirectory() as tmp:
        run_dir = Path(tmp)
        (run_dir/"DMAU.IPT").write_bytes(input_bytes)
        # 程序使用默认输入输出名，中文输出。运行成功后才更新本轮记录。
        result = subprocess.run([str(native)], cwd=run_dir, input=answers, capture_output=True, timeout=90)
        output = (run_dir/"DMAU.OUT").read_bytes()
        if b"MAUWM-SERIES" not in output or b"(9)" not in output:
            raise ValueError("DMAU 未产生完整结果")
        # 保留计算交互，省略登录提示与程序显示的数字。
        log = result.stdout.decode("gbk",errors="replace")
        trace = log[log.index("本程序设定输入文件名"):].replace("\r\n", "\n").rstrip()+"\n"
        (NATIVE/"运行日志.txt").write_text("课程 DMAU 本轮运行，已省略登录交互。\n"+trace,
                                         encoding="utf-8")
        (NATIVE/"DMAU.IPT").write_bytes(input_bytes)
        (NATIVE/"DMAU.OUT").write_bytes(output)


def read_prop():
    out = (NATIVE/"DMAU.OUT").read_bytes().decode("gbk")
    design = out.split("(4)")[1].split("(5)")[0]
    def get(pattern):
        return float(re.search(pattern+r"\s*=\s*([.\d]+)",design)[1])
    prop = dict(D_m=get(r"螺旋桨直径\s+D"), Z=int(get(r"螺旋桨叶数\s+Z")),
                pitch_ratio=get(r"设计螺距比\s+P/D"), pitch_ratio_corrected=get(r"厚度修正\)\s+P/D"),
                area_ratio=get("AE/A0"), eta_S=get("ETC"), eta_R=get("ETR"), eta_H_native=get("ETH"),
                eta_0_design=get("ETP"), ETS_native=get("ETS"), speed_design_kn=get(r"设计航速\s+VS"))
    ow = out.split("(7)")[1].split("(8)")[0]
    rows = [[float(v) for v in m] for m in re.findall(
        r"^\s*([\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*$",ow,re.MULTILINE)]
    assert len(rows) >= 9 and math.isclose(prop["eta_0_design"]*prop["eta_H_native"]*prop["eta_R"],
                                           prop["ETS_native"],abs_tol=2e-5)
    return prop,np.array(rows).T


def operating(p, prop, table, speed, smcr):
    # 在 DMAU 给出的这副桨的开水图上作相邻点线性插值，不外推 KT、KQ。
    row = resistance(p,speed)
    w,t = round(p["w"],4),round(p["t"],4)
    advance = row["V_m_s"]*(1-w)
    D = prop["D_m"]
    J,kt,kq,_ = table
    target_N = 1000*row["RT_kN"]/(1-t)

    def thrust_error(j):
        n = advance/(D*j)
        return p["rho"]*n**2*D**4*np.interp(j,J,kt) - target_N

    j = brentq(thrust_error,J[1],J[-2])
    n = advance/(D*j)
    kt_j,kq_j = np.interp(j,J,kt),np.interp(j,J,kq)
    eta0 = j*kt_j/(2*math.pi*kq_j)
    etaH = (1-t)/(1-w)
    pd = 2*math.pi*p["rho"]*n**3*D**5*kq_j/(1000*prop["eta_R"])
    pb = pd/prop["eta_S"]
    eta = eta0*etaH*prop["eta_R"]*prop["eta_S"]
    assert math.isclose(row["PE_kW"]/eta,pb,rel_tol=1e-9)
    row.update(J=j, KT=kt_j, KQ=kq_j,eta_0=eta0,eta_H=etaH,eta_total=eta,
               PD_kW=pd,PB_kW=pb,n_rpm=60*n,load_pct=100*pb/smcr)
    return row


def draw(rows):
    plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","SimHei"],"axes.unicode_minus":False})
    fig, axes = plt.subplots(1,2,figsize=(10.4,4.4),layout="constrained")
    for ax, key, old, unit, title in zip(axes,["RT_kN","PE_kW"],["old_RT_kN","old_PE_kW"],
                                        ["kN","kW"],["总阻力","有效功率"]):
        x = [r["speed_kn"] for r in rows]
        ax.plot(x,[r[old] for r in rows],"--o",label="第一阶段相似估算",color="#8c7d70",ms=4)
        ax.plot(x,[r[key] for r in rows],"-o",label="本轮目标船复算",color="#036977",ms=4)
        v14=rows[3][key]
        ax.annotate(f"14 kn  ·  {v14:,.1f} {unit}",(14,v14),xytext=(-48,19),textcoords="offset points",
                    fontsize=9,color="#074d57",weight="bold",arrowprops=dict(arrowstyle="-",color="#036977"))
        ax.set(xlabel="航速 / kn",ylabel=title+" / "+unit,xticks=x)
        ax.spines[["right","top"]].set_visible(False)
        ax.grid(axis="y",color="#d9e1e5",lw=.65)
        ax.legend(frameon=False,fontsize=9,loc="upper left")
    fig.suptitle("9.70 m 正浮参考工况｜阻力与有效功率",fontsize=16,fontweight="bold")
    fig.savefig(BASE/"figures/参考工况阻力功率对比.png",dpi=175)
    plt.close(fig)


def main(run, smcr, rpm, csr_rpm=None):
    p,records,parent,checks=prepare()
    native_csr_rpm = csr_rpm if csr_rpm is not None else rpm*.9**(1/3)
    csr_kw = smcr*.9
    NATIVE.mkdir(parents=True,exist_ok=True)
    raw_in = dmau_input(p,csr_kw,native_csr_rpm)
    if run:
        run_native(raw_in)
    if (NATIVE/"DMAU.IPT").read_bytes().splitlines() != raw_in.splitlines():
        raise ValueError("归档原生输入与新参数不一致，请使用 --run-dmau 重算。")
    prop,table = read_prop()
    prop.update(w=round(p["w"],4),t=round(p["t"],4),PS_kW=PS_KW,
                smcr_kW=smcr,smcr_rpm=rpm,csr_input_rpm=native_csr_rpm,csr_input_kW=csr_kw,
                series="MAU、单轴直驱、四叶定距桨",shaft_BL_m=3.1576,diameter_limit_m=5.2298,
                sea_margin_pct=0,rpm_reserve_pct=0,PTO_kW=0,PTI_kW=0)
    old = read_json(ARCHIVE/"04_统一参数与结果快照.json")["母型与新船阻力"]
    rows=[]
    for historical, reference in zip(old["新船"],old["母型"]):
        s = historical["v"]
        assert math.isclose(resistance(parent,s)["RT_kN"]*1000,reference["rt"],rel_tol=1e-10)
        rr = operating(p,prop,table,s,smcr)
        rr.update(old_RT_kN=historical["rt"]/1000,old_PE_kW=historical["pe"])
        rows.append(rr)
    with (DATA/"resistance_power_curve.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    p14=rows[3]
    vcsr = brentq(lambda s:operating(p,prop,table,s,smcr)["PB_kW"]-csr_kw,14,16)
    csr=operating(p,prop,table,vcsr,smcr)
    assert abs(csr["n_rpm"]-native_csr_rpm)<1.5
    # 将旧相似法的总差拆至同速各分量。先在对应母型速度计算，再乘原排水量比。
    old_components=resistance(parent,14/math.sqrt(old["k"]))
    changes={}
    for key in ["Rvisc_kN","RAPP_kN","RW_kN","RB_kN","RTR_kN","RA_kN"]:
        previous=old_components[key]*old["r"]
        changes[key]={"old":previous,"current":p14[key],"change":p14[key]-previous}
    checks.update(母型11至16kn="各速度 RT 与归档母型重算一致，相对误差小于1e-10",
                  旧新14kn分量_kN=changes, 两种功率算法="六个稳态点 PE/η 与扭矩计算 PB 相对误差小于1e-9",
                  水线长图表差_m=abs(p["L"]-(p["x_fore"]-p["x_aft"])))
    out=dict(scenario="Hull_1109，9.699753253068533 m 正浮、零横倾、干净船底、平静开阔深水",
             parameters=records,propeller=prop,points={"p14":p14,"csr":csr},checks=checks)
    write_json(DATA/"resistance_inputs.json",out)
    draw(rows)
    print("14 kn", {key:p14[key] for key in ("RT_kN","PE_kW","PB_kW","n_rpm","load_pct")})
    print("90% SMCR",{key:csr[key] for key in ("speed_kn","PB_kW","n_rpm")})
    print("DMAU",prop)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dmau",action="store_true",help="用已安装的课程 DMAU 和标准输入重算原生结果")
    parser.add_argument("--smcr",type=float,default=6950)
    parser.add_argument("--rpm",type=float,default=111)
    parser.add_argument("--csr-rpm",type=float,help="若 CEAS 采用另一负荷曲线，传入其对应 CSR 转速")
    args=parser.parse_args()
    main(args.run_dmau,args.smcr,args.rpm,args.csr_rpm)
