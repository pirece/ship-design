# F07 计算图

在仓库根目录执行 `python -B outputs/final_design/materials/scripts/figures.py F07`。

[绘图脚本](../../scripts/figures.py)只重绘选中的计算图组并更新本级索引。手工编辑的图件请另存，组内共用素材的刷新方法见[总说明](../../00_index/README.md)。

不带后缀的 PNG 用于投影，_report.png 用于白底报告。SVG 文字可编辑，建议安装微软雅黑。CSV 使用 UTF-8 BOM，字段单位按原表及下文。图题用于索引，不写入图内。

## 同船同货的补水与不补水纵倾

[投影](F07_trim.png)　[报告](F07_trim_report.png)　[矢量](F07_trim.svg)　[绘图数据](F07_trim.csv)

loaded 22 点与 loaded_no_adjust 21 点，按各自航程排序。nm 为海里，trim 为 m，ballast_t 为 t。满载航行，WBT5 两舷最终各补 765 t。主表与航程网格分列。

原表为 08_航程浮态与调载对照.csv、08_四况浮态及网格收敛.csv。
