# F15 计算图

在仓库根目录执行 `python -B outputs/final_design/materials/scripts/figures.py F15`。

[绘图脚本](../../scripts/figures.py)只重绘选中的计算图组并更新本级索引。手工编辑的图件请另存，组内共用素材的刷新方法见[总说明](../../00_index/README.md)。

不带后缀的 PNG 用于投影，_report.png 用于白底报告。SVG 文字可编辑，建议安装微软雅黑。CSV 使用 UTF-8 BOM，字段单位按原表及下文。图题用于索引，不写入图内。

## 楼体计入方式与满载船中夏季余量

[投影](F15_season.png)　[报告](F15_season_report.png)　[矢量](F15_season.svg)　[绘图数据](F15_season.csv)

两种满载端点按 credit 分列，夏季余量由 summer_margin 未舍入值换算成 mm。船中余量与港口艏艉吃水限制分开。

原表为 01_分季干舷比较.csv。

## 外水密度对满载出港艏艉吃水的影响

[投影](F15_density.png)　[报告](F15_density_report.png)　[矢量](F15_density.svg)　[绘图数据](F15_density.csv)

方案为主方案，状态为满载出港，按外水密度升序。两端吃水单位 m，实际港口限值与附体最深点另查。

原表为 01_不同水密度下的两端吃水及附体.csv。

## 同减载 1,050 t 时的两套冬季配水

[投影](F15_winter.png)　[报告](F15_winter_report.png)　[矢量](F15_winter.svg)　[绘图数据](F15_winter.csv)

01 筛选 remove 为 1050，07 筛选冬季减载配水的 0 和 1 端点，分别取各自冬季余量。01 抵港按主案补水 1,530 t，07 型深受限方案抵港补水 820 t，配货和水量分别核算。

原表为 01_冬季减载与浮态校核.csv、07_不计型深以上空间的配货及航程对照.csv、08_航程浮态与调载对照.csv。
