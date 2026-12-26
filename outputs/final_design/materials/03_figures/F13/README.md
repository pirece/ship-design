# F13 计算图

在仓库根目录执行 `python -B outputs/final_design/materials/scripts/figures.py F13`。

[绘图脚本](../../scripts/figures.py)只重绘选中的计算图组并更新本级索引。手工编辑的图件请另存，组内共用素材的刷新方法见[总说明](../../00_index/README.md)。

不带后缀的 PNG 用于投影，_report.png 用于白底报告。SVG 文字可编辑，建议安装微软雅黑。CSV 使用 UTF-8 BOM，字段单位按原表及下文。图题用于索引，不写入图内。

## 现有配置与三种改型试算的航速及能效

[投影](F13_eedi.png)　[报告](F13_eedi_report.png)　[矢量](F13_eedi.svg)　[绘图数据](F13_eedi.csv)

csr 为 False，按额定功率、减阻系数与主机单位功排放系数选取四行。航速为满载出港 Vservice。EEDI 单位 g CO₂/(t·n mile)，红虚线为比较值。meets_line 是推进功率筛查，后三项均为假设。

原表为 01_能效计算.csv、01_能效与航速取舍.csv。

## 双燃料气罐的空间要求与装货量试算

[投影](F13_tank.png)　[报告](F13_tank_report.png)　[矢量](F13_tank.svg)　[绘图数据](F13_tank.csv)

几何试算取 8.5 m 内径，16 mm 壁厚的两罐外包容积。占舱假设取型深以下、5% 扣除，按 01B 专项基准货量减去最低减货量。两种筛查分别给出。占舱假设不是罐体实测容积，尚需结合气罐重量和每舱几何限制重算。

原表为 01_低温罐几何敏感性.csv、01B_占舱与五舱总货量下界.csv、01B_双燃料罐体直径厚度重量.csv。
