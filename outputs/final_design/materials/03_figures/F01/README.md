# F01 计算图

在仓库根目录执行 `python -B outputs/final_design/materials/scripts/figures.py F01`。

[绘图脚本](../../scripts/figures.py)只重绘选中的计算图组并更新本级索引。手工编辑的图件请另存，组内共用素材的刷新方法见[总说明](../../00_index/README.md)。

不带后缀的 PNG 用于投影，_report.png 用于白底报告。SVG 文字可编辑，建议安装微软雅黑。CSV 使用 UTF-8 BOM，字段单位按原表及下文。图题用于索引，不写入图内。

## 艏部两道接缝的最大法向夹角

[投影](F01_seams.png)　[报告](F01_seams_report.png)　[矢量](F01_seams.svg)　[绘图数据](F01_seams.csv)

按 version、seam 配对，角度单位为度。B2 仅作原接缝对照，B3 v002 为光顺后船型。

原表为 04_艏部接缝光顺对照.csv。

## 有序坐标复绘横剖线

[投影](F01_body.png)　[报告](F01_body_report.png)　[矢量](F01_body.svg)　[绘图数据](F01_body.csv)

族 stations，剖切面及线段分别分组，按序号连线，坐标单位 m。各段保持断开，横剖按半船长分艏艉，原正式图见 G04。

原表为 04_三向型线有序坐标_m.csv。

## 有序坐标复绘半宽水线

[投影](F01_waterlines.png)　[报告](F01_waterlines_report.png)　[矢量](F01_waterlines.svg)　[绘图数据](F01_waterlines.csv)

族 WL，剖切面及线段分别分组，按序号连线，坐标单位 m。各段保持断开，横剖按半船长分艏艉，原正式图见 G04。

原表为 04_三向型线有序坐标_m.csv。

## 有序坐标复绘纵剖线

[投影](F01_profile.png)　[报告](F01_profile_report.png)　[矢量](F01_profile.svg)　[绘图数据](F01_profile.csv)

族 buttocks，剖切面及线段分别分组，按序号连线，坐标单位 m。各段保持断开，横剖按半船长分艏艉，原正式图见 G04。

原表为 04_三向型线有序坐标_m.csv。
