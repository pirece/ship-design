# 模型视图取材

按基名取用相邻的 Blender 任务输出。外部清单与图像均在位时才接入正式入口。保留原图与标注层分离，图中尺寸应回到工程图核对。临时取材不代表渲染完成。

在仓库根目录运行下列命令，重新匹配清单与视图并更新离线目录。

    python -B outputs/final_design/materials/scripts/build.py --refresh

|视图|用途与留白|使用状态|临时取材|
|---|---|---|---|
|B01_full_bow · P01|航行收臂、关盖，全船含水下部分。船体占右六成，左侧留标题与署名|[已接入](../../blender/renders/B01_full_bow.png) [白底](../../blender/renders/white/B01_full_bow.png)|[R01_1](../05_mapping/media/3fcfedafb8287e6f758f325749b584de3d5b0bb2e09f323b8a1814a6f2038e7c.png)|
|B02_bow_lines · P02|B3 v002 艏部与两条接缝，型线参考另存。右上留接缝引线，禁用虚构旧艏|[已接入](../../blender/renders/B02_bow_lines.png) [白底](../../blender/renders/white/B02_bow_lines.png) [参考_B02](../../blender/renders/overlays/%E5%8F%82%E8%80%83_B02.png) [参考_B02_白底](../../blender/renders/overlays/%E5%8F%82%E8%80%83_B02_%E7%99%BD%E5%BA%95.png)|[G04_body](../02_drawings/G04/G04_body_project.png)|
|B03_hull_dwl · P03|船壳等排水正浮，吃水 10.218 m。沿水线两端留标高，备用图含上建|[已接入](../../blender/renders/B03_hull_dwl.png) [白底](../../blender/renders/white/B03_hull_dwl.png)|[R06_1](../05_mapping/media/ab4ff6f58146aaf096c078edf962e5c986e2885f5a8ec167072875735f044cce.png)|
|B04_deck_top · P04|收臂上甲板、五舱与四个回转中心。保留舱号和回转中心两侧空白|[已接入](../../blender/renders/B04_deck_top.png) [白底](../../blender/renders/white/B04_deck_top.png)|[G01_deck](../02_drawings/G01/G01_deck_project.png)|
|B05a_closed · P04 A02|CH3 关盖，CR2 与 CR3 收存。与开盖图等宽并排，留中缝|[已接入](../../blender/renders/B05a_closed.png) [白底](../../blender/renders/white/B05a_closed.png)|[02C_折叠舱盖与起重机联合复核_V007.pdf](../../../stage3/03_V007%E5%9B%9B%E4%BA%BA%E5%8E%9F%E6%A1%A3/outputs/stage3/lin-senqi/02C_%E6%8A%98%E5%8F%A0%E8%88%B1%E7%9B%96%E4%B8%8E%E8%B5%B7%E9%87%8D%E6%9C%BA%E8%81%94%E5%90%88%E5%A4%8D%E6%A0%B8_V007.pdf)|
|B05b_open · P04 A02|CH3 开盖 89°，双臂抬起 20° 几何试算。与关盖图等比对齐，右侧留角度|[已接入](../../blender/renders/B05b_open.png) [白底](../../blender/renders/white/B05b_open.png)|[02C_舱盖折叠与吊臂净空_V007.html](../../../stage3/03_V007%E5%9B%9B%E4%BA%BA%E5%8E%9F%E6%A1%A3/outputs/stage3/lin-senqi/02C_%E8%88%B1%E7%9B%96%E6%8A%98%E5%8F%A0%E4%B8%8E%E5%90%8A%E8%87%82%E5%87%80%E7%A9%BA_V007.html)|
|B06_engine_cut · P05|主机、锅炉、机组、轴系及服务舱。两侧留出设备引线，框体表示位置|[已接入](../../blender/renders/B06_engine_cut.png) [白底](../../blender/renders/white/B06_engine_cut.png) [B06_engine_cut_标注](../../blender/renders/overlays/B06_engine_cut_%E6%A0%87%E6%B3%A8.png)|[G02_engine](../02_drawings/G02/G02_engine_project.png)|
|B07_cargo_cut · P06|CH5 至 CH1 实装货面、围板和型深线。上方留货面高度，保留空舱原图|[已接入](../../blender/renders/B07_cargo_cut.png) [白底](../../blender/renders/white/B07_cargo_cut.png) [B07_cargo_cut_标注](../../blender/renders/overlays/B07_cargo_cut_%E6%A0%87%E6%B3%A8.png) [参考_B07](../../blender/renders/overlays/%E5%8F%82%E8%80%83_B07.png) [参考_B07_白底](../../blender/renders/overlays/%E5%8F%82%E8%80%83_B07_%E7%99%BD%E5%BA%95.png)|[G05_profile](../02_drawings/G05/G05_profile_project.png)|
|B08a_wbt5_dep · P07|满载出港，WBT5 左右空舱。与抵港等宽，外侧留水量|[已接入](../../blender/renders/B08a_wbt5_dep.png) [白底](../../blender/renders/white/B08a_wbt5_dep.png) [B08a_wbt5_dep_标注](../../blender/renders/overlays/B08a_wbt5_dep_%E6%A0%87%E6%B3%A8.png)|[G06_dep](../02_drawings/G06/G06_dep_project.png)|
|B08b_wbt5_arr · P07|满载抵港，WBT5 左右各 765 t。同出港镜位，勿更改货面|[已接入](../../blender/renders/B08b_wbt5_arr.png) [白底](../../blender/renders/white/B08b_wbt5_arr.png) [B08b_wbt5_arr_标注](../../blender/renders/overlays/B08b_wbt5_arr_%E6%A0%87%E6%B3%A8.png)|[G06_arr](../02_drawings/G06/G06_arr_project.png)|
|B09_prop_stern · P10 A07|原四叶桨直径 5.2298 m、轴和舵。左下留净空说明，备选桨另列|[已接入](../../blender/renders/B09_prop_stern.png) [白底](../../blender/renders/white/B09_prop_stern.png)|[G03_stern](../02_drawings/G03/G03_stern_project.png)|
|B10_profile_dep · P14|满载出港实际水线，左艉右艏。横向通栏，下方留出致谢和异工况说明|[已接入](../../blender/renders/B10_profile_dep.png) [白底](../../blender/renders/white/B10_profile_dep.png) [B10_profile_dep_wide](../../blender/renders/overlays/B10_profile_dep_wide.png) [B10_profile_dep_wide_white](../../blender/renders/overlays/B10_profile_dep_wide_white.png) [B10_profile_dep_标注](../../blender/renders/overlays/B10_profile_dep_%E6%A0%87%E6%B3%A8.png)|[G01_profile](../02_drawings/G01/G01_profile_project.png)|

[交付清单](../../blender/renders/manifest.csv)　[匹配状态与模型哈希](render_links.csv)　[船体模型原件](../../../stage3/03_V007%E5%9B%9B%E4%BA%BA%E5%8E%9F%E6%A1%A3/outputs/stage3/wang-hongyi/12_%E8%AE%A1%E7%AE%97%E6%A8%A1%E5%9E%8B%E4%B8%8E%E5%8E%9F%E7%94%9F%E8%AE%B0%E5%BD%95/02_Rhino%E8%AE%BE%E8%AE%A1%E6%A8%A1%E5%9E%8B/B3_V007_%E8%88%B9%E4%BD%93%E8%88%B1%E5%AE%A4%E5%8F%8A%E6%80%BB%E5%B8%83%E7%BD%AE.3dm)

主图匹配基名、尺寸、PNG 摘要和 3DM 原件摘要，白底版另核摘要。参考图、标注和宽幅版本独立链接，不改写渲染交付。
