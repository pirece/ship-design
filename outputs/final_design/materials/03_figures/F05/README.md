# F05 计算图

在仓库根目录执行 `python -B outputs/final_design/materials/scripts/figures.py F05`。

[绘图脚本](../../scripts/figures.py)只重绘选中的计算图组并更新本级索引。手工编辑的图件请另存，组内共用素材的刷新方法见[总说明](../../00_index/README.md)。

不带后缀的 PNG 用于投影，_report.png 用于白底报告。SVG 文字可编辑，建议安装微软雅黑。CSV 使用 UTF-8 BOM，字段单位按原表及下文。图题用于索引，不写入图内。

## 五种工况的电力负荷与两台机组容量

[投影](F05_load.png)　[报告](F05_load_report.png)　[矢量](F05_load.svg)　[绘图数据](F05_load.csv)

五工况分别取合计 kW，按 V008 设备复核表校验。最大工况为四吊与单泵同时工作，各工况不累加。

原表为 02_电力负荷概算.csv、浮态视线与设备核对_V008.csv。
