# F14 计算图

在仓库根目录执行 `python -B outputs/final_design/materials/scripts/figures.py F14`。

[绘图脚本](../../scripts/figures.py)只重绘选中的计算图组并更新本级索引。手工编辑的图件请另存，组内共用素材的刷新方法见[总说明](../../00_index/README.md)。

不带后缀的 PNG 用于投影，_report.png 用于白底报告。SVG 文字可编辑，建议安装微软雅黑。CSV 使用 UTF-8 BOM，字段单位按原表及下文。图题用于索引，不写入图内。

## 基准船型的分项成本与单位造价

[投影](F14_cost.png)　[报告](F14_cost_report.png)　[矢量](F14_cost.svg)　[绘图数据](F14_cost.csv)

去除总计行，按类别求和后除以 10,000，单位造价以元计总额除以载重量。间接和预备各计一次，课程估算不含融资、税费、利润和能效改型。

原表为 01_成本分项估算.csv、01_能效计算.csv。
