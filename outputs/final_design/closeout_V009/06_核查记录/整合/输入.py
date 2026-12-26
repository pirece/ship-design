from 共同 import *
from lxml import etree as et
import openpyxl
git=lambda *args:subprocess.check_output(['git',*args]).decode('utf8')
head=git('rev-parse','HEAD').strip()
assert head=='fdcaa2fec1b3048a1601e35c08530fc69307d4d4'
inp=rd(m/'00_index/sources.csv')
assert all(sha(root/r['source_path'])==r['sha256'] for r in inp)
assert all(r['status']=='通过' for r in rd(m/'06_qa/data_checks.csv'))
tracked={line.split('\t',1)[1]:line.split(' ')[1] for line in git('ls-files','-s','-z').split('\0') if line}
scope={r['source_path']:r['origin'] for r in inp}
for name in tracked:
 if name.startswith('outputs/stage3/'):scope.setdefault(name,'整合主件及来源对照')
 if name.startswith('outputs/final_design/materials/'):scope.setdefault(name,'上轮取材和交叉核对')
 if name.startswith('outputs/final_design/blender/'):scope.setdefault(name,'现有模型、展示图和原核查记录')
out=[]
for name,purpose in sorted(scope.items()):
 f=root/name
 if not f.is_file():continue
 rev=re.search('V00[0-9]',f.name)
 out.append([name,rev[0] if rev else head[:7],purpose,f.stat().st_size,sha(f),tracked.get(name,'本地')])
wr(q/'输入清单.csv',out,'仓库内路径 版本或快照 用途 字节 SHA256 索引对象'.split())
assert all(sha(x)==sha(arc/'dong-yutong'/x.name) for x in (s/'01_十项课程主件').rglob('*.docx') if x.name.startswith(('01_','09_')))
w=openpyxl.load_workbook(book_11(),read_only=True,data_only=True)
v=openpyxl.load_workbook(m/'01_data/design_values.xlsx',read_only=True,data_only=True)
assert all(w['组员互评'].cell(r,c).value is None for r in range(8,12) for c in [5,6])
assert abs(w['总览']['C8'].value-v['主案总览']['C9'].value)<1e-7 and abs(w['总览']['C10'].value-33500)<1e-6
for j,num in enumerate([42143.169,42078.364,22063.908,20050.110]):
 assert abs(v['四况主表'].cell(7+j,3).value-num)<.0005
wr(q/'模型存档索引.csv',[[rel(f),f.stat().st_size,sha(f),'完整展示场景，图示依原表解释' if f.suffix=='.blend' else '外观交流，载况见原表'] for f in bl.rglob('B3_33500_*') if f.suffix in ('.blend','.glb')],['原路径','字节','SHA256','用途'])
pat=re.compile('互评|成员排名|组员排名|互相评分|投票|成员名次|组内排序|贡献排序')
hits=[];count=0
def look(name,text):
 t=re.sub(r'\s+',' ',text)
 for it in list(pat.finditer(t))[:2]:hits.append((name,t[max(0,it.start()-35):it.end()+75]))
for f in root.rglob('*'):
 if not f.is_file() or f.is_relative_to(b) or f.is_relative_to(tmp) or f.parts[len(root.parts)] in ('.git','tmp','0000DMAU软件2026') or f.name.startswith('~$'):continue
 name=rel(f)
 if pat.search(f.name):look(name,f.name)
 if f.suffix.lower() in ['.docx','.xlsx','.pptx'] and zipfile.is_zipfile(f):
  with zipfile.ZipFile(f) as z:
   count+=1
   for part in z.namelist():
    if re.match('word/document.xml|xl/(sharedStrings|workbook).xml|xl/worksheets/sheet[0-9]+.xml|ppt/(slides|notesSlides)/[^/]+.xml',part):
     t=z.read(part)
     if any(key.encode('utf-8') in t for key in ('互','排名','名次','投票','排序')):look(name+' · '+part,''.join(et.fromstring(t,et.XMLParser(huge_tree=True)).itertext()))
 elif f.suffix.lower() in ['.csv','.md','.txt','.html'] and f.stat().st_size<12000000:
  count+=1;look(name,f.read_text(encoding='utf-8-sig',errors='ignore'))
 elif f.suffix.lower()=='.pdf' and (f.is_relative_to(s) or len(f.relative_to(root).parts)==1):
  import fitz
  with fitz.open(f) as doc:
   count+=1
   for j,p in enumerate(doc):look(name+' 第%d页'%(j+1),p.get_text())
wr(q/'互评检索.csv',hits,['资料及部位','关键词上下文'])
put(q/'主案与版本.md',f"""# B 组整合定版 V009

起始提交 {head}，分支 {git('branch','--show-current').strip()}。输入清单收录 {len(out)} 个文件。原取材索引的 {len(inp)} 项 SHA-256 均一致。01、09 编辑母本与组长原档同名件逐字节一致。445 条历史检查全为通过，V009 的独立核算另见工作簿记录。指导书表 1-2、3-1～3-3 和技术任务书用于核对项目，01 占 15 分，09 占 10 分，11 为核算依据。旧 00、10、10B 只作历史对照。

主案使用 B3 v002、V007 配货和原机原桨、WBT5 按里程对称补水及 66 点关闭条件。x 自 AP 向艏，y 向左舷，z 自 BL 向上，艉倾取艉减艏。01、09 以十项主件为编辑母本，02、03 系列取 V008，04～08 取 V007。11 总览与设计簿均给出 33,500 t 载重量和 31,465.17 t 货量。四态排水量按 08 原表校核。静水力、浮态、舱室、稳性、推进均使用已提交结果，只对现有表做回代和交叉检查。

分开记载 08D 固定艏水 220 / 680 t，冬季 01 与 07 两种补水，09 增供 59.18 t，09B 新桨，09C 联合 B，02B 锚链舱 B，03D 常开改型 96 点。03D 空船增重 10 t，以 CH3 减货 10 t 补偿。

排查了 {count} 件现有 Office 文件、文本与有关 PDF 的可提取内容以及文件名。检索词和上下文见互评检索.csv。11 原表 E8:F11 全空。按分工录入贡献事实，不推定名次和确认。""")
print(len(out),count,len(hits))
