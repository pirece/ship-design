# F12 计算图

在仓库根目录执行 `python -B outputs/final_design/materials/scripts/figures.py F12`。

[绘图脚本](../../scripts/figures.py)只重绘选中的计算图组并更新本级索引。手工编辑的图件请另存，组内共用素材的刷新方法见[总说明](../../00_index/README.md)。

不带后缀的 PNG 用于投影，_report.png 用于白底报告。SVG 文字可编辑，建议安装微软雅黑。CSV 使用 UTF-8 BOM，字段单位按原表及下文。图题用于索引，不写入图内。

## 三种供给条件下的 16,000 海里航程估算

[投影](F12_range.png)　[报告](F12_range_report.png)　[矢量](F12_range.svg)　[绘图数据](F12_range.csv)

出港 CSR、出港阻力增加 10% 取 loaded_hfo_range_nm。备选按 21 点 R10_kn 对 phase 梯形积分乘以 16000 / 13.45 小时。点旁标明估算总航程，横轴为相对目标差值。备选沿程各段数据见 F12_integration。

原表为 09_续航与燃油边界.csv、09_增阻10%配载备选供给预算.csv、09_增阻10%配载备选航程.csv。

## 增阻备选的 21 点航速与沿程积分

[投影](F12_integration.png)　[报告](F12_integration_report.png)　[矢量](F12_integration.svg)　[绘图数据](F12_integration.csv)

分段海里 = 相邻 R10_kn 均值 × 航时进度差 × 预算总小时。该曲线仅含调整供给后的沿程情景，budget_nm 为计划值。

原表为 09_增阻10%配载备选供给预算.csv、09_增阻10%配载备选航程.csv。

## 原案与持续增阻备选的出港供给

[投影](F12_budget.png)　[报告](F12_budget_report.png)　[矢量](F12_budget.svg)　[绘图数据](F12_budget.csv)

分别核对满载出港和增阻备选出港，其余航次载荷含滑油及给养，供给差额取未舍入值汇总。从 CH3 减等重货物，出港载重量保持 33,500 t。

原表为 09_增阻10%配载备选供给预算.csv、08_四工况重量矩与自由液面.csv、09_增阻10%配载备选载荷清单.csv。
