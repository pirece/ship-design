# B 组 · 33,500 DWT 双舷侧散货船

[先看 12 幅展示图](renders/contact_sheet.jpg)　|　[播放 9 秒绕视](renders/B3_33500_Orbit.mp4)　|　[打开视图索引](renders/manifest.csv)　|　[查看差异与验收记录](qa/review.md)

## 现场怎么用

1. **编辑与讲解**　用 Blender 4.5.3 LTS 打开 [B3_33500_Final.blend](model/B3_33500_Final.blend)。原工作区也可双击“打开船模.cmd”，使用项目缓存里的便携版。主件没有外链库，日常查看不需要启用脚本。
2. **切换视图**　默认 B01 全船关盖收臂。在 Blender 顶栏右侧的“场景”下拉框选下表基名。每个场景已保存相机与视图层。按小键盘 0 进入或退出相机，中键旋转，滚轮缩放。首次打开若未使用文件界面，可从“视图 → 相机 → 活动相机”进入。F12 渲染当前视图。
3. **只看外形**　将 [B3_33500_Exterior.glb](model/B3_33500_Exterior.glb) 导入支持 glTF 2.0 的离线查看器，或在 Blender 空场景中用“文件 → 导入 → glTF 2.0”。仅保留 290 件外观网格和 21 种材质。
4. **用于答辩或报告**　[透明 PNG](renders/) 与 [白底 PNG](renders/white/) 一一对应。[另存图](renders/overlays/) 含 B02 三向型线、B07 三条高度基准、B10 低留白宽幅和五幅中文标注图。短片为 1920 × 1080、24 帧/秒、216 帧，无音轨，仅相机绕行。

| 场景 | 画面与用法 | 汇报位置 |
|---|---|---|
| [B01_full_bow](renders/B01_full_bow.png) | 从右舷艏侧俯看全船 | P01 |
| [B02_bow_lines](renders/B02_bow_lines.png) | 球鼻艏。金色线为曲面共边，[叠加型线](renders/overlays/参考_B02_白底.png) | P02 |
| [B03_hull_dwl](renders/B03_hull_dwl.png) | 纯船壳，正浮 10.218 m | P03 |
| [B04_deck_top](renders/B04_deck_top.png) | 左舷在上，五舱与四吊 | P04 |
| [B05a_closed](renders/B05a_closed.png) / [B05b_open](renders/B05b_open.png) | CH3 收存与开盖 89°、抬臂 20°，共用相机 | P04 / A02 |
| [B06_engine_cut](renders/B06_engine_cut.png) | 右舷剖开，保留设备外包络。[机组定位](renders/overlays/B06_engine_cut_标注.png) | P05 |
| [B07_cargo_cut](renders/B07_cargo_cut.png) | 左为 CH5，右为 CH1。[货面标高](renders/overlays/B07_cargo_cut_标注.png) · [三线对照](renders/overlays/参考_B07_白底.png) | P06 |
| [B08a_wbt5_dep](renders/B08a_wbt5_dep.png) / [B08b_wbt5_arr](renders/B08b_wbt5_arr.png) | 从艉向艏看，两舷由空舱变为各 765 t。[抵港标注](renders/overlays/B08b_wbt5_arr_标注.png) | P07 |
| [B09_prop_stern](renders/B09_prop_stern.png) | 原四叶桨、毂、轴、舵和艉壳 | P10 / A07 |
| [B10_profile_dep](renders/B10_profile_dep.png) | 满载出港，艉左艏右。[吃水标注](renders/overlays/B10_profile_dep_标注.png) · [宽幅](renders/overlays/B10_profile_dep_wide.png) | P14 |

## 查工况与零件

- 选择“载况_DEP、载况_ARR、载况_BDEP、载况_BARR”，依次为满载出港、满载抵港、压载出港、压载抵港。外壳会遮住实装体。在大纲视图中隐藏 01_HULL、02_DECK 和 SEA_CLOSED，可按实装集合逐类查看。只想看水线时保留船壳，青色交线为中线吃水的纵倾示意。EQ 正浮只在 B03 使用。各工况的实装集合互相独立，满载两态共用同一组货物。
- 默认 SEA_CLOSED。切换“姿态_AFT_45、姿态_OPEN_89、姿态_LIFT_PAIR”分别查看艉侧先行、全开及 CH2/CH4 联合作业。DIAG_CH1 和 DIAG_STOW 为干涉反例。各状态完整替换 20 块盖板、60 根加强材和 4 套吊臂缆索。保留主模围板、机座、支承和玻璃。避免把两种姿态同时勾选。
- 在 B01 场景的大纲视图里展开集合并勾选排除框，可单独查看 11_OPENINGS、12_MACHINERY、货舱原段、合并舱界、14～20 液舱及扣除体、房间边界、三向型线、链舱 B 和各姿态轴线。查开口与曲线时启用视口叠加层。16_RECESS_MINUS 仅作扣除核查。原件_02C已替换 与 02C 姿态组件互斥。
- 各场景共享原件，编辑会同步影响引用它的场景。建议先另存副本。每件的自定义属性可回查来源键，外板在面域保留“3DM片号”0～13。构成剖图的切片与截体是独立副本，原船体未切除。具体剖面与保留方向见[相机配置](config/cameras.json)。
- 统一 1 单位 = 1 m，原点为 AP、CL、BL 交点，+X 指艏，+Y 指左舷，+Z 向上。原桨直径 5.2298 m，主机 6,950 kW，货物 31,465.17 t。海面与舱内液面分别取外部纵倾和表列水平高度。涂装分色取距基线 8.15 m，仅为视觉选择。

## 依据与边界

工作分支为 work/dong-yutong-stage3。启动时本地 HEAD 与远端均为 47a83a518949a981dd189240b7d00ced73bec76b。取 B3 v002 原壳与 V007 原配载、原桨，02 和 03A～C 按 V008 校核。03D 常开风筒、换桨、固定艏水、减载和试验模型均未混入。详见[来源与软件](config/sources.json)、[附录 43 件](qa/source_files.csv)及[源层与去向](config/layer_map.json)。

全船外形与机电设备取自 3DM。少量部件加非破坏性倒角和着色法线。机舱表达设备外包络，舱室按可用几何边界表达。五舱装货量不变，CH1～3 的展示副本在型深以上限制于围板内口。艉部有一个表列水线点距展示网格 34.752 mm，回查原曲面仍有 35.677 mm，保留原几何。完整数据见[几何核查](qa/hull_review.md)、[配载复核](qa/load_review.md)和[图纸差异](qa/comparison/README.md)。本套素材用于课程展示，净空、稳性与舱容结论仍以原图和计算书为准。

## 复现

从仓库根目录运行，下例适用于本机 Windows CMD。每行是一条独立命令。执行重建会覆盖同名派生文件，先另存手动修改的模型。外部 Python 3.13.0 及 rhino3dm 9.2.0 读取源件。Blender 4.5.3 LTS 使用内置 Python 3.11.11，不读取外部环境。外部依赖见 [requirements.txt](scripts/requirements.txt)。便携版、Python 环境和可重建数组均位于 .cache，交付压缩包不包含它们。

~~~cmd
set "B=outputs\final_design\blender"
set "PY=%B%\.cache\venv\Scripts\python.exe"
set "BL=%B%\.cache\blender-4.5.3-windows-x64\blender.exe"
"%PY%" "%B%\scripts\reproduce.py" --blender "%BL%" --stage data
"%PY%" "%B%\scripts\reproduce.py" --blender "%BL%" --stage check
"%PY%" "%B%\scripts\reproduce.py" --blender "%BL%" --stage final
"%PY%" "%B%\scripts\reproduce.py" --blender "%BL%" --stage verify
"%PY%" "%B%\scripts\reproduce.py" --blender "%BL%" --stage video
"%PY%" "%B%\scripts\reproduce.py" --blender "%BL%" --stage finish
~~~

换电脑时将本目录放回原仓库相同位置，保留 outputs/stage3。在 Python 3.13 环境中按依赖表安装包，把 PY 和 BL 分别设为该环境解释器、Blender 程序路径。图纸及标注脚本使用 Windows 微软雅黑。data 核对源件并提取、切割和制图，check 生成低分辨率全船、纵剖检查图，确认后再执行 final。verify 重开主件、导出和回读 GLB。video 生成短片，finish 从透明图合成白底、标注、总图及清单。默认静态图实测使用 RTX 4060 Laptop 的 OptiX，纯 CPU 渲染可在 final、check 和 verify 命令末尾加 --device CPU。

仅重渲一个已有镜位可用下列命令。若需同步更新白底版与清单，再执行 finish。

~~~cmd
"%BL%" -b --factory-startup "%B%\model\B3_33500_Final.blend" --python-exit-code 1 --python "%B%\scripts\render.py" -- --root "%B%" --quality final --only B01_full_bow
~~~

