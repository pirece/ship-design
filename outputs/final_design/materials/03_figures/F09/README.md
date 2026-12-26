# F09 计算图

在仓库根目录执行 `python -B outputs/final_design/materials/scripts/figures.py F09`。

[绘图脚本](../../scripts/figures.py)只重绘选中的计算图组并更新本级索引。手工编辑的图件请另存，组内共用素材的刷新方法见[总说明](../../00_index/README.md)。

不带后缀的 PNG 用于投影，_report.png 用于白底报告。SVG 文字可编辑，建议安装微软雅黑。CSV 使用 UTF-8 BOM，字段单位按原表及下文。图题用于索引，不写入图内。

## 四个典型工况右倾 0° 至 35° 的复原力臂

[投影](F09_gz.png)　[报告](F09_gz_report.png)　[矢量](F09_gz.svg)　[绘图数据](F09_gz.csv)

四工况只取右倾，角度 0° 至 35°，GZ 单位 m。仅用于展示，积分须回到两舷完整角度序列。

原表为 08_两舷逐角复原力臂.csv。

## 四况复原力臂与条件下浸角

[投影](F09_full.png)　[报告](F09_full_report.png)　[矢量](F09_full.svg)　[绘图数据](F09_full.csv)

图示右倾至 90°，随附两舷 600 点与对应下浸角。normal 设置，下浸后曲线不作为完整稳性可用区间。

原表为 08_两舷逐角复原力臂.csv、08_一般衡准与开口情景.csv。

## 满载出港、抵港与补水过渡的复原力臂

[投影](F09_transition.png)　[报告](F09_transition_report.png)　[矢量](F09_transition.svg)　[绘图数据](F09_transition.csv)

按原图例选同名三况，右倾至 90°，GZ 单位 m。满载过渡与另表满载初期 5% 为两个状态，分图处理。

原表为 08_两舷逐角复原力臂.csv、08_一般衡准与开口情景.csv。

## 三种专项过渡载况的几何复原臂

[投影](F09_other_transition.png)　[报告](F09_other_transition_report.png)　[矢量](F09_other_transition.svg)　[绘图数据](F09_other_transition.csv)

方向 1，满载初期 5%、压载过渡 80% 及冬减压载过渡。全角度仅作几何比较，不据此判定开口下浸后的可用稳性。

原表为 08_备选及过渡载况两舷复原力臂.csv。

## 舱盖与通风开口失效对 30° 后面积的影响

[投影](F09_openings.png)　[报告](F09_openings_report.png)　[矢量](F09_openings.svg)　[绘图数据](F09_openings.csv)

满载出港、满载抵港各设置面积取两舷小值，单位 m·rad，CSV 另含全部舱盖失效。横轴 CH1～CH5 为相应舱盖单独失效；无有效区间时保持空值。

原表为 08_一般衡准与开口情景.csv。

## 满载出港时 2 号舱盖失效的面积变化

[投影](F09_ch2.png)　[报告](F09_ch2_report.png)　[矢量](F09_ch2.svg)　[绘图数据](F09_ch2.csv)

normal 与 CH2 的 area_30_limit 取两舷小值，单位 m·rad。各情景按实际下浸角截断，比较值 0.0300 m·rad。

原表为 08_一般衡准与开口情景.csv。

## 四况沿船长的静水剪力

[投影](F09_shear.png)　[报告](F09_shear_report.png)　[矢量](F09_shear.svg)　[绘图数据](F09_shear.csv)

按工况对 x AP m 排序，剪力 kN 除以 1,000 转为 MN。使用主列，集中载荷列仅供对照。不能据母型参考带判定目标船纵强度。

原表为 08_静水剪力弯矩与集中载荷对照.csv。

## 四况沿船长的静水弯矩

[投影](F09_moment.png)　[报告](F09_moment_report.png)　[矢量](F09_moment.svg)　[绘图数据](F09_moment.csv)

按工况对 x AP m 排序，弯矩 kNm 除以 1,000 转为 MN·m。使用主列，集中载荷列仅供对照。不能据母型参考带判定目标船纵强度。

原表为 08_静水剪力弯矩与集中载荷对照.csv。

## 等比例隔舱与减载方案的逐舱货量

[投影](F09_alternate.png)　[报告](F09_alternate_report.png)　[矢量](F09_alternate.svg)　[绘图数据](F09_alternate.csv)

两种隔舱出港状态，solid_cargo 的 CH1、CH3、CH5 质量，单位 t。隔舱重货专项单独计算，不与主案五舱配载叠加。

原表为 08_专项逐舱重量.csv。

## 隔舱重货减载时的沿程纵倾

[投影](F09_alternate_trim.png)　[报告](F09_alternate_trim_report.png)　[矢量](F09_alternate_trim.svg)　[绘图数据](F09_alternate_trim.csv)

仅选隔舱重货减载，按航程比例升序，取 trim，单位 m。与压载换尖舱、第三舱满水试算分开。

原表为 08_隔舱减载及压载备选航程.csv。

## 旧载况 196 点复原臂残差

[投影](F09_historical.png)　[报告](F09_historical_report.png)　[矢量](F09_historical.svg)　[绘图数据](F09_historical.csv)

四个旧载况独立分组，GZ 差值由 m 转为 mm。历史对照，不能作为 V007 四况的原生验证。

原表为 08_相同旧载况196点独立法与原生对照.csv。
