# F03 计算图

在仓库根目录执行 `python -B outputs/final_design/materials/scripts/figures.py F03`。

[绘图脚本](../../scripts/figures.py)只重绘选中的计算图组并更新本级索引。手工编辑的图件请另存，组内共用素材的刷新方法见[总说明](../../00_index/README.md)。

不带后缀的 PNG 用于投影，_report.png 用于白底报告。SVG 文字可编辑，建议安装微软雅黑。CSV 使用 UTF-8 BOM，字段单位按原表及下文。图题用于索引，不写入图内。

## 正浮排水量与设计吃水插值

[投影](F03_displacement.png)　[报告](F03_displacement_report.png)　[矢量](F03_displacement.svg)　[绘图数据](F03_displacement.csv)

55 个非等距吃水点，按满载出港排水量对相邻两点做线性插值。历史原生表，T 单位 m，排水量单位 t，TPC 单位 t/cm。横倾和纵倾另核。

原表为 06_正浮静水力55点及派生量.csv、08_四况浮态及网格收敛.csv。

## 设计点与插值邻点

[投影](F03_interp.png)　[报告](F03_interp_report.png)　[矢量](F03_interp.svg)　[绘图数据](F03_interp.csv)

相邻两点分别内插 T 与 TPC。静水力正浮，独立三角面积分结果另核。

原表为 06_正浮静水力55点及派生量.csv、08_四况浮态及网格收敛.csv。

## 11 个吃水的排水量差值

[投影](F03_validation.png)　[报告](F03_validation_report.png)　[矢量](F03_validation.svg)　[绘图数据](F03_validation.csv)

delta_t = int_t − native_t，单位 t。同一船壳的积分与历史原生记录对照。

原表为 06_原生与三角面复核.csv。

## 浮心距 AP随吃水变化

[投影](F03_lcb.png)　[报告](F03_lcb_report.png)　[矢量](F03_lcb.svg)　[绘图数据](F03_lcb.csv)

T 与 lcb，原表 55 点，单位 m。红点为设计正浮插值，横稳心高度与装载后初稳性高度需区分。

原表为 06_正浮静水力55点及派生量.csv、08_四况浮态及网格收敛.csv。

## 漂心距 AP随吃水变化

[投影](F03_lcf.png)　[报告](F03_lcf_report.png)　[矢量](F03_lcf.svg)　[绘图数据](F03_lcf.csv)

T 与 lcf，原表 55 点，单位 m。红点为设计正浮插值，横稳心高度与装载后初稳性高度需区分。

原表为 06_正浮静水力55点及派生量.csv、08_四况浮态及网格收敛.csv。

## 横稳心距 BL随吃水变化

[投影](F03_kmt.png)　[报告](F03_kmt_report.png)　[矢量](F03_kmt.svg)　[绘图数据](F03_kmt.csv)

T 与 kmt，原表 55 点，单位 m。红点为设计正浮插值，横稳心高度与装载后初稳性高度需区分。

原表为 06_正浮静水力55点及派生量.csv、08_四况浮态及网格收敛.csv。

## 每厘米吃水吨数随吃水变化

[投影](F03_tpc.png)　[报告](F03_tpc_report.png)　[矢量](F03_tpc.svg)　[绘图数据](F03_tpc.csv)

T 与 tpc，原表 55 点，单位 t/cm。红点为设计正浮插值，横稳心高度与装载后初稳性高度需区分。

原表为 06_正浮静水力55点及派生量.csv、08_四况浮态及网格收敛.csv。

## 每厘米纵倾力矩随吃水变化

[投影](F03_mct.png)　[报告](F03_mct_report.png)　[矢量](F03_mct.svg)　[绘图数据](F03_mct.csv)

T 与 mct，原表 55 点，单位 t·m/cm。红点为设计正浮插值，横稳心高度与装载后初稳性高度需区分。

原表为 06_正浮静水力55点及派生量.csv、08_四况浮态及网格收敛.csv。
