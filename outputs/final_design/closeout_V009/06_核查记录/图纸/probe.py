from pathlib import Path
import time,csv,shutil,win32com.client as com,pywintypes
ac=com.GetActiveObject("AutoCAD.Application.25.1")
tmp=Path('tmp/v9cad').resolve()
print(ac.Version,ac.Visible,ac.Documents.Count,flush=True)
with open(tmp/'readback.csv','w',encoding='utf-8-sig',newline='') as fp:
 w=csv.writer(fp)
 w.writerow(['图号','版本','状态','COM返回','模型空间数','布局数','打印设备'])
 for a in csv.DictReader(open('outputs/final_design/materials/02_drawings/originals.csv',encoding='utf-8-sig')):
  for ext in ['dwg','dxf']:
   time.sleep(1.0)
   dst=tmp/(a['sheet']+'.'+ext)
   shutil.copyfile(a[ext],dst)
   try:
    doc=ac.Documents.Open(str(dst),True)
    row=[dst.name,ac.Version,'只读访问成功','',doc.ModelSpace.Count,doc.Layouts.Count,doc.ActiveLayout.ConfigName]
    doc.Close(False)
   except pywintypes.com_error as ex:
    row=[dst.name,ac.Version,'打开失败',str(ex),'','','']
   w.writerow(row)
   print(row,flush=True)
   fp.flush()
time.sleep(1.0)

