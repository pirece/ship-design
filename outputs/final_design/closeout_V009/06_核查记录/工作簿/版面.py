"""在独立临时副本输出 Excel 打印区域，检查选页文字和数值是否被截断。"""
from pathlib import Path
from win32com.client import DispatchEx
import shutil,csv,pymupdf
from PIL import Image,ImageOps
QA=Path(__file__).resolve().parent
OUT=QA.parents[1]/'03_总体核算'
TMP=QA.parents[4]/'tmp/v9books'
preview={next(OUT.glob('11_综合*.xlsx')):[('总览','B2:G34'),('组员互评','B2:H16'),('引用与条件','A1:N15'),('配载比选','A1:I37'),('配载比选','A38:I61'),('续航与净空','A1:I38'),('续航与净空','A39:I54'),('核对','B5:G32')],OUT/'design_values.xlsx':[('主案总览','B2:F25'),('航程比较','B2:J9'),('增阻航程','B2:J27')]}
app=DispatchEx('Excel.Application')
try:
    app.Visible=False;app.EnableEvents=False;app.DisplayAlerts=False;app.AutomationSecurity=3;app.ScreenUpdating=False
    j=0;imgs=[];logs=[]
    for f,views in preview.items():
        target=TMP/('排版'+f.name)
        shutil.copyfile(f,target)
        w=app.Workbooks.Open(str(target),0,False,AddToMru=False)
        for name,scope in views:
            j+=1
            s=w.Worksheets(name)
            path=TMP/f'page{j:02}.pdf'
            ps=s.PageSetup;ps.Orientation=2;ps.PaperSize=8
            ps.PrintTitleRows='';ps.PrintArea=scope;ps.Zoom=False;ps.FitToPagesWide=1;ps.FitToPagesTall=1
            s.ExportAsFixedFormat(0,str(path))
            with pymupdf.open(path) as pdf:
                pg=pdf[0]
                txt=pg.get_text()
                print(name,scope,len(txt),txt.count('###'),flush=True)
                logs.append([f.name,name,scope,len(pdf),len(txt),txt.count('###')])
                pix=pg.get_pixmap(matrix=pymupdf.Matrix(1.25,1.25))
                img=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
                img=img.crop(ImageOps.invert(img.convert('L')).getbbox())
                img.save(TMP/f'page{j:02}.png')
                img.thumbnail((950,710))
                imgs.append(img)
        w.Close(False)
finally:app.Quit()
with (QA/'Excel选页渲染记录.csv').open('w',encoding='utf-8-sig',newline='') as f:
    cw=csv.writer(f);cw.writerow(['工作簿','工作表','区域','页数','字符','连续井号段数']);cw.writerows(logs)
rows=[imgs[i:i+2] for i in range(0,len(imgs),2)]
out=Image.new('RGB',(1940,sum(max(i.height for i in row)+20 for row in rows)),'#e3ebef')
y=10
for row in rows:
    for i,img in enumerate(row):out.paste(img,(10+970*i,y))
    y+=max(i.height for i in row)+20
out.save(QA/'Excel选页校样.png')
