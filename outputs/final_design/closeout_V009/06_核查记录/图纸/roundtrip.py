from pathlib import Path
import win32com.client as com,time
tmp=Path('tmp/v9cad').resolve()
ac=com.DispatchEx('AutoCAD.Application.25.1')
print(ac.Version,ac.Visible,ac.Documents.Count,flush=True)
out=tmp/'03A_roundtrip.dwg'
assert not out.exists()
with open(tmp/'roundtrip.txt','w',encoding='utf8') as fp:
 def log(*v):
  print(*v,flush=True)
  print(*v,file=fp,flush=True)
 def stat(d):
  log(d.Name,d.ModelSpace.Count,d.Layouts.Count,d.Blocks.Count,d.Layers.Count,d.ActiveLayout.ConfigName,d.ActiveLayout.CanonicalMediaName)
 source=ac.Documents.Open(str(tmp/'03A.dxf'),False)
 time.sleep(2)
 stat(source)
 source.SaveAs(str(out))
 time.sleep(2)
 source.Close(False)
 time.sleep(2)
 log(out.name,out.stat().st_size,str(out.read_bytes()[:6]))
 read=ac.Documents.Open(str(out),True)
 time.sleep(2)
 stat(read)
 read.Close(False)
 time.sleep(2)
 if not ac.Visible and ac.Documents.Count==0: ac.Quit()
