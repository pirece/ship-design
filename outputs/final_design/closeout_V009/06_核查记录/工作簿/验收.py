"""在 Excel 独立实例中重算并关闭重开测试副本。正式簿仅写入实际新增或修改公式的重算缓存。"""
from pathlib import Path
from win32com.client import DispatchEx
import shutil,zipfile,csv,math,re,time,json,hashlib
from lxml import etree as ET
import openpyxl as ox
QA=Path(__file__).resolve().parent
OUT=QA.parents[1]/'03_总体核算'
ROOT=QA.parents[4];TMP=ROOT/'tmp/v9books'
X=next((ROOT/'outputs/stage3').glob('03_*/outputs/stage3/dong-yutong/11_综合核算*.xlsx'))
Y=ROOT/'outputs/final_design/materials/01_data/design_values.xlsx'
A=OUT/'11_综合核算与四工况逐舱表_V009.xlsx';B=OUT/'design_values.xlsx'
def save(p,h,rs):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(h);w.writerows(rs)
def scan(p):
    vals={}
    with zipfile.ZipFile(p) as z:
        assert not z.testzip()
        assert not any('externalLinks' in n for n in z.namelist())
        wb=ET.fromstring(z.read('xl/workbook.xml'))
        sheets=wb.findall('.//{*}sheet')
        for j,s in enumerate(sheets,1):
            xml=ET.fromstring(z.read('xl/worksheets/sheet%d.xml'%j))
            for c in xml.findall('.//{*}c'):
                f=c.find('{*}f')
                if f is not None:
                    vals[s.get('name'),c.get('r')]=(f.text,c.findtext('{*}v'),c.get('t','n'))
    return vals
def near(a,b):
    if isinstance(b,str):return a==b
    return math.isclose(float(a),b,abs_tol=1e-7)
def openfile(p,ro=False):return app.Workbooks.Open(str(p),0,ro,IgnoreReadOnlyRecommended=True,AddToMru=False)
def touch(w,s,a,v):
    r=w.Worksheets(s).Range(a)
    if v is None:r.ClearContents()
    else:r.Value2=v
def record(w,targets):
    return [w.Worksheets(s).Range(a).Value2 for s,a in targets]
def exercise(fn,tag,changes,targets,expected):
    p=TMP/(tag+'.xlsx');shutil.copyfile(TMP/fn.name,p)
    w=openfile(p)
    app.CalculateFullRebuild()
    before=record(w,targets)
    saved=[w.Worksheets(s).Range(a).Formula for s,a,v in changes]
    for s,a,v in changes:touch(w,s,a,v)
    app.CalculateFullRebuild()
    after=record(w,targets)
    print(tag,before,after,flush=True)
    w.Save();w.Close(False)
    xml=scan(p)
    w=openfile(p)
    reread=record(w,targets)
    for (s,a,v),orig in zip(changes,saved):
        if orig is None or orig=='':touch(w,s,a,None)
        else:w.Worksheets(s).Range(a).Formula=orig
    app.CalculateFullRebuild()
    restored=record(w,targets)
    w.Save();w.Close(False)
    xml2=scan(p)
    w=openfile(p,True)
    again=record(w,targets)
    w.Close(False)
    for i,(s,a) in enumerate(targets):
        res=after[i]
        ok=near(res,expected[i]) and near(reread[i],res) and near(restored[i],before[i]) and near(again[i],before[i])
        if (s,a) in xml:
            ok=ok and near(xml[s,a][1],res) and near(xml2[s,a][1],before[i]) and xml[s,a][0]==xml2[s,a][0]
        out.append([tag,' '.join(str(c) for c in changes),s,a,before[i],after[i],expected[i],reread[i],restored[i],again[i],xml.get((s,a),('原值',))[0],'通过' if ok else '复查'])
def publish(src,dst):
    before=scan(src);pre=TMP/dst.name
    after=scan(pre)
    compare=[(k,before.get(k,('',''))[0],after.get(k,('',''))[0]) for k in sorted(set(before)|set(after)) if before.get(k,('',''))[0]!=after.get(k,('',''))[0]]
    assert set(before)<=set(after)
    print(src.name,'原版',len(before),'定稿',len(after),'修改和新增',len(compare),flush=True)
    assert len(before)==(1770 if dst==A else 102)
    p=TMP/('重算'+dst.name)
    shutil.copyfile(pre,p)
    w=openfile(p)
    app.CalculateFullRebuild()
    assert w.Worksheets.Count==(18 if dst==A else 44)
    print('重算',w.Name,flush=True)
    w.Save();w.Close(False)
    fresh=scan(p)
    assert len(fresh)==len(after),(len(fresh),len(after))
    changes={k for k,_,_ in compare}
    for k,f,g in compare:
        assert fresh[k][2]!='e' and fresh[k][1] not in [None,''],(k,fresh[k])
        diffs.append([dst.name,*k,'新增' if not f else '修改',f,g,fresh[k][1]])
    with zipfile.ZipFile(pre) as z,zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED) as outz:
        sheets=[s.get('name') for s in ET.fromstring(z.read('xl/workbook.xml')).findall('.//{*}sheet')]
        for path in z.namelist():
            raw=z.read(path)
            m=re.fullmatch(r'xl/worksheets/sheet(\d+).xml',path)
            if m and sheets[int(m.group(1))-1] in [k[0] for k in changes]:
                name=sheets[int(m.group(1))-1]
                tree=ET.fromstring(raw)
                for c in tree.findall('.//{*}c'):
                    key=(name,c.get('r'))
                    if key not in changes:continue
                    f,v,typ=fresh[key]
                    c.set('t',typ)
                    val=c.find('{*}v')
                    assert val is not None
                    val.text=v
                raw=ET.tostring(tree,encoding='UTF-8',xml_declaration=True)
            outz.writestr(path,raw)
    final=scan(dst)
    for key,(expr,v,t) in final.items():
        assert expr==after[key][0]
        assert t!='e' and fresh[key][2]!='e',(key,v,fresh[key])
        if key not in changes:assert before[key]==final[key]
        ok=near(v,float(fresh[key][1])) if t=='n' and v else (v or "")==(fresh[key][1] or "")
        cache.append([dst.name,*key,expr,v,fresh[key][1],'公式返回空值' if not v and ok else '一致' if ok else '差异'])
    print('缓存差异',sum(i[-1]=='差异' for i in cache),[r for r in cache if r[-1]=='差异'][:2],flush=True)
    w=openfile(dst,True)
    app.CalculateFullRebuild()
    if dst==A:
        print('成品',record(w,[('组员互评','C13'),('配载比选','G10'),('配载比选','E27'),('续航与净空','D13'),('续航与净空','G37'),('续航与净空','B54')]))
    w.Close(False)
out=[];diffs=[];cache=[]
app=DispatchEx('Excel.Application')
try:
    app.Visible=False;app.EnableEvents=False;app.DisplayAlerts=False;app.AutomationSecurity=3;app.ScreenUpdating=False
    print('Excel',app.Version,app.Build,flush=True)
    for src,dst in [(X,A),(Y,B)]:publish(src,dst)
    save(QA/'公式地址及差异.csv',['工作簿','页名','地址','类型','修订前','修订后','重算缓存'],diffs)
    save(QA/'全量缓存回读.csv',['工作簿','页名','地址','公式','成品缓存','Excel 重算值','核对'],cache)
    exercise(B,'最低工况切换',[('四况主表','G8',3.)],[('主案总览','C16'),('主案总览','E16')],[3.,'满载抵港。沿程最低值查移液满载'])
    exercise(A,'载荷加一吨',[('逐项载荷','F8',ox.load_workbook(X,data_only=True)['逐项载荷']['F8'].value+1)],[('核对','C8'),('核对','C16'),('浮态原值','C8')],[1.,'核对重算',42143.16944468903])
    exercise(A,'同况重号',[('逐项载荷','D9','HFSP')],[('核对','C14'),('核对','C16'),('浮态原值','C8')],[2.,'核对重算',42143.16944468903])
    exercise(A,'CH1扣除率',[('五舱配货','D19',.07)],[('五舱配货','H8'),('五舱配货','K8'),('五舱配货','H13')],[6302.766463847145*.93-5890.5,'不足',3334.8580823-.02*6302.766463847145])
    exercise(A,'恒速积分',[('续航与净空',f'C{i}',13.45) for i in range(17,38)],[('续航与净空','G37'),('续航与净空','B37')],[16000.,16000.])
    save(QA/'Excel扰动重开记录.csv',['测试','操作','工作表','地址','原值','扰动','预期','扰动重开','撤回','恢复重开','公式','结论'],out)
    assert all(r[-1]=='通过' for r in out),[r for r in out if r[-1]!='通过']
finally:app.Quit()
