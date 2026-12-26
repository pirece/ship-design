# F08 计算图

在仓库根目录执行 `python -B outputs/final_design/materials/scripts/figures.py F08`。

[绘图脚本](../../scripts/figures.py)只重绘选中的计算图组并更新本级索引。手工编辑的图件请另存，组内共用素材的刷新方法见[总说明](../../00_index/README.md)。

不带后缀的 PNG 用于投影，_report.png 用于白底报告。SVG 文字可编辑，建议安装微软雅黑。CSV 使用 UTF-8 BOM，字段单位按原表及下文。图题用于索引，不写入图内。

## 四个端点的艉倾与修正初稳性高度

[投影](F08_states.png)　[报告](F08_states_report.png)　[矢量](F08_states.svg)　[绘图数据](F08_states.csv)

分段参数 128，设置 normal，按两舷取较小值，排除过渡状态。指定开口可靠关闭，气象衡准另核。四端点与沿程最小值分开。

原表为 08_四况浮态及网格收敛.csv、08_一般衡准与开口情景.csv。

## 四况两端吃水与条件下浸边界

[投影](F08_boundary.png)　[报告](F08_boundary_report.png)　[矢量](F08_boundary.svg)　[绘图数据](F08_boundary.csv)

分段参数 128，normal 取两舷较小值，30° 后面积单位 m·rad。指定开口可靠关闭。面积积分上限取 40° 与该舷条件下浸角中较小者。

原表为 08_四况浮态及网格收敛.csv、08_一般衡准与开口情景.csv。
