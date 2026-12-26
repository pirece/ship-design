# 从原件重新生成

命令在船舶设计仓库根目录运行。Python 依据脚本所在位置定位仓库和素材库，中文路径可用。运行前关闭正在编辑的输出工作簿。原始输入始终只读。

## 首次生成和增量更新

本机实测的全量构建命令如下。

    python -B outputs/final_design/materials/scripts/build.py --all

当相邻的 Blender 任务有新视图或修改了逐页文字，仅更新链接、预览、源件及检查清单即可。

    python -B outputs/final_design/materials/scripts/build.py --refresh

选组重绘只接受 F01～F16、G01～G08 并自动重建索引。例如要更新调水图，可执行以下命令。

    python -B outputs/final_design/materials/scripts/build.py --group F07

远端版本核查是唯一用到网络的步骤。已用下面的命令读取分支，无切换、同步或推送。

    python -B outputs/final_design/materials/scripts/base.py --remote

## 依赖和修改范围

- 本机使用 Windows、Python 3.13、Git。Python 依赖见 [requirements.txt](requirements.txt)。图纸标注使用等线，计算图使用微软雅黑。其他设备须先检查能否读取同名字体。
- 工作簿生成使用 Codex 主运行时的 Node.js、@oai/artifact-tool 和 Windows PowerShell。data.py 从 PATH 查找主运行时 node 目录，也可将 CODEX_NODE_DIR 指向含 bin/node.exe 和 node_modules 的目录。临时模块联接和预览位于仓库 tmp/final_data。仅读取成品不需要这些依赖。
- [输入清单](inputs.json)保存规划附录中的 96 个相对路径和补充来源。base.py 核对文件摘要和来源版本。清单内文件变化时，将差异写入 sources.csv，并在生成新图前要求核实源版本。数据条件变动时还须审核 [逐页取材底表](pages.txt)及[更正建议](../05_mapping/corrections.md)，脚本不会自动改写口头判断。
- originals.py 通过包关系、相邻段落和表头导出主册原图、全部表格、原稿插图、图表工作簿和备注。表格 CSV 保持主册显示精度，计算时读取源 CSV。历史演示稿保留包内定位，避免复制整页位图。
- data.py 与 data_book.mjs 生成数据和 445 项数值检查。drawings.py 读取七张 PDF，按裁切框及源坐标导出有标和无标两版。figures.py 按原始工况筛选数列并绘图。三个入口都已单独运行。
- link.py 合并逐页、报告、图表及外部视图入口，preview.py 将检索信息内嵌到离线目录，verify.py 核对来源、文字、图表、工作簿和相对路径。当前外部渲染仅以文件基名和渲染清单联结，不调用 Blender。
- 全组更新请用 build.py。它在重写前比对上次生成后的输出摘要 06_qa/generated_sha256.csv，把被手工改过的生成件另存到同级 materials_history 的带时间目录中，并在终端显示位置。脚本目录、静态终校意见、初始版本记录和浏览器测试记录不参与覆盖。直接调用单项生成器时不经过整包历史保护。
- 需要换图时先核对图号、原件版本和工况。仅刷新目录不会重算工程数据。计算条件或几何变化，需要重新求解并更新原始计算文件。
