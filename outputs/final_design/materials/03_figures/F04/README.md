# F04 计算图

在仓库根目录执行 `python -B outputs/final_design/materials/scripts/figures.py F04`。

[绘图脚本](../../scripts/figures.py)只重绘选中的计算图组并更新本级索引。手工编辑的图件请另存，组内共用素材的刷新方法见[总说明](../../00_index/README.md)。

不带后缀的 PNG 用于投影，_report.png 用于白底报告。SVG 文字可编辑，建议安装微软雅黑。CSV 使用 UTF-8 BOM，字段单位按原表及下文。图题用于索引，不写入图内。

## 四台起重机的名义覆盖与舱界余量

[投影](F04_radius.png)　[报告](F04_radius_report.png)　[矢量](F04_radius.svg)　[绘图数据](F04_radius.csv)

以回转中心至舱界的最远距离核名义幅度，长度均以 m 计。20° 仅核舱口覆盖，额定起重量与幅度需结合厂家曲线复核。

原表为 02_起重机覆盖核算.csv、02C_起重机几何回读.csv。

## 开盖时的吊臂干涉与中缝净空

[投影](F04_hatches.png)　[报告](F04_hatches_report.png)　[矢量](F04_hatches.svg)　[绘图数据](F04_hatches.csv)

V008 开盖干涉表，按货舱保留实际组合。抬臂 20° 为几何核算状态，不能推定同姿态覆盖舱角。

原表为 开盖干涉与净空_V008.csv。
