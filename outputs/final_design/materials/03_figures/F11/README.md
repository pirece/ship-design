# F11 计算图

在仓库根目录执行 `python -B outputs/final_design/materials/scripts/figures.py F11`。

[绘图脚本](../../scripts/figures.py)只重绘选中的计算图组并更新本级索引。手工编辑的图件请另存，组内共用素材的刷新方法见[总说明](../../00_index/README.md)。

不带后缀的 PNG 用于投影，_report.png 用于白底报告。SVG 文字可编辑，建议安装微软雅黑。CSV 使用 UTF-8 BOM，字段单位按原表及下文。图题用于索引，不写入图内。

## 设计正浮与满载出港的服务航速

[投影](F11_power.png)　[报告](F11_power_report.png)　[矢量](F11_power.svg)　[绘图数据](F11_power.csv)

eq 与 dep 各 25 点。交点读 at90，14 kn 需求读 at14。主机轴端 PB 单位 kW。平静开阔深水，清洁船体，原四叶桨，主机额定功率的 90%。

原表为 09_各吃水阻力推进曲线.csv、09_服务点与空泡初筛.csv。

## 四种实际浮态的主机轴端功率

[投影](F11_states.png)　[报告](F11_states_report.png)　[矢量](F11_states.svg)　[绘图数据](F11_states.csv)

dep、arr、bdep、barr，speed_kn 与 PB_kW。设计正浮另见 F11_power，原桨方案。

原表为 09_各吃水阻力推进曲线.csv。

## 设计正浮的总阻力分解

[投影](F11_resistance.png)　[报告](F11_resistance_report.png)　[矢量](F11_resistance.svg)　[绘图数据](F11_resistance.csv)

eq 的黏性、兴波、相关补贴及附体等分项，单位 kN。黏性阻力已含摩擦阻力，RF 不重复累加。

原表为 09_各吃水阻力推进曲线.csv。

## 设计正浮的有效功率与轴系功率

[投影](F11_shaft.png)　[报告](F11_shaft_report.png)　[矢量](F11_shaft.svg)　[绘图数据](F11_shaft.csv)

eq 的 PE、PD、PB 单位均为 kW。与主机 CSR 对照时使用 PB。

原表为 09_各吃水阻力推进曲线.csv。

## 四叶定距桨敞水特性

[投影](F11_openwater.png)　[报告](F11_openwater_report.png)　[矢量](F11_openwater.svg)　[绘图数据](F11_openwater.csv)

KT > 0，转矩系数按十倍绘制，正浮 CSR 取 eq 的 at90 进速系数 J。原桨直径 5.2298 m。

原表为 09_四叶桨敞水特性.csv、09_服务点与空泡初筛.csv。

## 原桨、新桨与联合配载的服务点

[投影](F11_props.png)　[报告](F11_props_report.png)　[矢量](F11_props.svg)　[绘图数据](F11_props.csv)

原桨取 dep 的 at90 和 at14，新桨取 dep 且 ratio = 1，联合 B 取 phase = 0 且 factor = 1。均为满载出港、无持续增阻。联合方案同时调整配载，不能把全部航速差归因于桨径。

原表为 09B_两桨净空对照.csv、09_服务点与空泡初筛.csv、09B_新桨增阻供给对照.csv、09C_推进负荷与功率上限.csv。
