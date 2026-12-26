# F10 计算图

在仓库根目录执行 `python -B outputs/final_design/materials/scripts/figures.py F10`。

[绘图脚本](../../scripts/figures.py)只重绘选中的计算图组并更新本级索引。手工编辑的图件请另存，组内共用素材的刷新方法见[总说明](../../00_index/README.md)。

不带后缀的 PNG 用于投影，_report.png 用于白底报告。SVG 文字可编辑，建议安装微软雅黑。CSV 使用 UTF-8 BOM，字段单位按原表及下文。图题用于索引，不写入图内。

## 等载重量下的原配货与固定 680 t 艏水

[投影](F10_plan.png)　[报告](F10_plan_report.png)　[矢量](F10_plan.svg)　[绘图数据](F10_plan.csv)

原配货及艏水 680 t 各取出港和抵港，采用同法 trim 列。两案均沿程补 WBT5 至 1,530 t。锚链移矩敏感性不纳入主对照。

原表为 02B_三种配载六个端点.csv。

## 限制货面不超过型深时的五舱余量

[投影](F10_limits.png)　[报告](F10_limits_report.png)　[矢量](F10_limits.svg)　[绘图数据](F10_limits.csv)

两案按 D_margin 比较，单位 m³。top_spare 是另一个围板边界。原配货可利用围板时的余量见 F06，备选最小余量见 CH1。

原表为 02B_三种配载货舱可用空间.csv。

## 三种出港配载的 FR220 剪力比较

[投影](F10_fr220.png)　[报告](F10_fr220_report.png)　[矢量](F10_fr220.svg)　[绘图数据](F10_fr220.csv)

出港 Q220 对母型 220 肋位剪力区间，单位 kN。计算值均来自同法配载比选，母型数据只取参考上下限。

原表为 02B_三种配载六个端点.csv、08_母型15站参照_非目标许用.csv。
