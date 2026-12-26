# F06 计算图

在仓库根目录执行 `python -B outputs/final_design/materials/scripts/figures.py F06`。

[绘图脚本](../../scripts/figures.py)只重绘选中的计算图组并更新本级索引。手工编辑的图件请另存，组内共用素材的刷新方法见[总说明](../../00_index/README.md)。

不带后缀的 PNG 用于投影，_report.png 用于白底报告。SVG 文字可编辑，建议安装微软雅黑。CSV 使用 UTF-8 BOM，字段单位按原表及下文。图题用于索引，不写入图内。

## 五舱装货需求与预算净容

[投影](F06_capacity.png)　[报告](F06_capacity_report.png)　[矢量](F06_capacity.svg)　[绘图数据](F06_capacity.csv)

CH1～CH5，净容为控制面毛容的 95%，需求为货量 × 1.19 m³/t。CH1～CH3 使用部分围板空间，需确认货面平整且舱盖能关闭。

原表为 07_五舱与结构余量.csv。

## 五舱货面高度、装载量与实装点

[投影](F06_level.png)　[报告](F06_level_report.png)　[矢量](F06_level.svg)　[绘图数据](F06_level.csv)

各舱按水平货面排序，仅用控制面以内的曲线，单独叠加五个实装点。货面自 BL 起算，积载因数 1.19 m³/t，暂扣 5%。

原表为 07_货舱液位与容积重心.csv、07_五舱与结构余量.csv。

## 分项结构扣除与统一预算

[投影](F06_structure.png)　[报告](F06_structure_report.png)　[矢量](F06_structure.svg)　[绘图数据](F06_structure.csv)

allowance_total 与 uniform_5pct，单位 m³。分项估算与统一假设并列，不能叠加扣除。

原表为 07_分项结构扣除预算.csv。

## 左舷五个边压载舱的自由液面矩

[投影](F06_fsm.png)　[报告](F06_fsm_report.png)　[矢量](F06_fsm.svg)　[绘图数据](F06_fsm.csv)

WBT1P 至 WBT5P 各自按体积分数递增，自由液面矩单位 t·m。每舱单独分级，折线仅连接原记录。

原表为 07_液舱分级与自由液面.csv。
