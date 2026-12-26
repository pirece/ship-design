# F02 计算图

在仓库根目录执行 `python -B outputs/final_design/materials/scripts/figures.py F02`。

[绘图脚本](../../scripts/figures.py)只重绘选中的计算图组并更新本级索引。手工编辑的图件请另存，组内共用素材的刷新方法见[总说明](../../00_index/README.md)。

不带后缀的 PNG 用于投影，_report.png 用于白底报告。SVG 文字可编辑，建议安装微软雅黑。CSV 使用 UTF-8 BOM，字段单位按原表及下文。图题用于索引，不写入图内。

## 空船、载重量与满载出港排水量

[投影](F02_balance.png)　[报告](F02_balance_report.png)　[矢量](F02_balance.svg)　[绘图数据](F02_balance.csv)

四组空船重量汇总，按满载出港组别合计，单位 t。货物与其他载荷共同组成载重量。

原表为 01_空船分组与重量矩.csv、08_四工况重量矩与自由液面.csv。

## 四况重量、三向重心与自由液面矩

[投影](F02_moments.png)　[报告](F02_moments_report.png)　[矢量](F02_moments.svg)　[绘图数据](F02_moments.csv)

186 条载荷分组求和，三向矩分别除以各工况总质量。LCG 自 AP 向艏，TCG 左正，KG 从 BL 向上。

原表为 08_四工况重量矩与自由液面.csv。
