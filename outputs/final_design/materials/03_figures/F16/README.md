# F16 计算图

在仓库根目录执行 `python -B outputs/final_design/materials/scripts/figures.py F16`。

[绘图脚本](../../scripts/figures.py)只重绘选中的计算图组并更新本级索引。手工编辑的图件请另存，组内共用素材的刷新方法见[总说明](../../00_index/README.md)。

不带后缀的 PNG 用于投影，_report.png 用于白底报告。SVG 文字可编辑，建议安装微软雅黑。CSV 使用 UTF-8 BOM，字段单位按原表及下文。图题用于索引，不写入图内。

## 800 海里左倾谷物移位与剩余面积

[投影](F16_grain.png)　[报告](F16_grain_report.png)　[矢量](F16_grain.svg)　[绘图数据](F16_grain.csv)

phase 0.05、direction −1、逐剖面积守恒，角度为度，力臂为 m，面积为 m·rad。面积值取原表精算值，阴影由同工况逐角数据在两端插值展示。

原表为 08_谷物移位衡准及边界.csv、08_谷物工况逐点稳性.csv。

## 常开风筒加高备选的接水角

[投影](F16_vents.png)　[报告](F16_vents_report.png)　[矢量](F16_vents.svg)　[绘图数据](F16_vents.csv)

高风筒满载出港和抵港状态按两舷取小值，角度为度。常开加高备选 96 点与主案 66 点分开；全船首个接水开口未必是风筒。

原表为 08_常开风筒加高备选汇总.csv。
