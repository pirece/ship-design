from 共同 import *
from urllib.parse import unquote,urlsplit
from lxml import etree as etree,html as ht
from PIL import Image
import fitz,tempfile,posixpath
def check_local(f,rootpath):
 rawtxt=f.read_text(encoding='utf-8-sig')
 if f.suffix=='.html':
  tree=ht.fromstring(rawtxt);links=tree.xpath('//@src|//@href')
 else:links=re.findall(r'\]\(([^)]+)\)',rawtxt)
 for ref in links:
  url=urlsplit(ref)
  assert not url.scheme and not url.netloc and not ref.startswith('/'),(f,ref)
  target=(f.parent/unquote(url.path)).resolve() if url.path else f
  assert target.is_relative_to(rootpath) and target.exists(),(f,ref)
  if url.fragment and target.suffix=='.html':assert unquote(url.fragment) in ht.fromstring(target.read_text('utf8')).xpath('//@id')
 return len(links)
def validate_office(f):
 with zipfile.ZipFile(f) as pack:
  assert not pack.testzip()
  names=set(pack.namelist());total=0;external=0
  for fn in names:
   if not fn.endswith(('.xml','.rels')):continue
   doc=etree.fromstring(pack.read(fn),etree.XMLParser(huge_tree=True,resolve_entities=False))
   if fn.endswith('.rels'):
    for rel0 in doc:
     tgt=rel0.get('Target','')
     if rel0.get('TargetMode')=='External':
      assert rel0.get('Type').endswith('hyperlink') and tgt.startswith(('http://','https://','mailto:')),(f,tgt)
      external+=1;continue
     part=posixpath.normpath(posixpath.join(posixpath.dirname(posixpath.dirname(fn)),unquote(tgt))).lstrip('/')
     assert part in names,(f,fn,part)
     total+=1
   if fn=='word/document.xml':
    assert not doc.xpath('//*[local-name()="del" or local-name()="ins"]')
    assert doc.xpath('//*[local-name()="p"]')
   if fn.startswith('xl/worksheets/sheet'):
    assert not doc.xpath('//*[local-name()="c" and @t="e"]'),(f,fn)
    assert not any('#REF!' in (n.text or '') for n in doc.xpath('//*[local-name()="f"]'))
 return total,external
def check_tables(home):
 nn=0
 for name,keys in [('01_逐页定稿.csv','主图相对路径 辅图相对路径 备查相对路径 可编辑数表 本页索引'),('05_资产索引.csv','首选图 无标注原图 数据 矢量 缩略图'),('06_原ID与定稿对应.csv','成品路径'),('公共素材/船模状态.csv','原视图 默认图')]:
  for r in rd(home/name):
   for key in keys.split():
    for path in r[key].split('|'):
     if path:
      file=(home/path).resolve()
      assert file.is_relative_to(home) and file.is_file(),(name,path)
      nn+=1
   if 'SHA256' in r:assert sha(home/r['首选图'])==r['SHA256']
   if '原图SHA256' in r:assert sha(home/r['原视图'])==r['原图SHA256']
 pp=rd(home/'01_逐页定稿.csv')
 assert [v['页码']for v in pp]==['P%02d'%i for i in range(1,15)]+['A%02d'%i for i in range(1,9)]
 assert sum(int(v['秒数'])for v in pp[:14])==540 and not any(int(v['秒数']) for v in pp[14:])
 assert pp[6]['标题']=='左右对称补水使满载抵港保持小幅艉倾'
 return nn
def integrity(home,j):
 web=local=rels=book=doc=pdf=pg=png=svg=media=0
 enum=files(home)
 for f in enum:
  ext=f.suffix.lower()
  assert f.stat().st_size and ext not in ('.pptx','.ppt','.pptm','.tmp','.pyc','.bak','.zip','.blend','.glb') and not f.name.startswith('~'),f
  if ext in ('.html','.md'):local+=check_local(f,home)
  if ext in ('.docx','.xlsx'):
   n,x=validate_office(f);web+=x;rels+=n;book+=int(ext=='.xlsx');doc+=int(ext=='.docx')
  if ext=='.pdf':
   with fitz.open(f) as pdfdoc:
    assert len(pdfdoc)>0 and not pdfdoc.needs_pass
    for page in pdfdoc:
     assert page.get_contents(),(f,page.number)
     for r in page.get_links():
      if r['kind']==1:assert 0<=r['page']<len(pdfdoc)
     pg+=1
    pdf+=1
  if ext in ('.png','.jpg'):
   with Image.open(f) as im:im.load();assert im.width>60 and im.height>50
   png+=1
  if ext=='.svg':
   etree.parse(str(f),etree.XMLParser(resolve_entities=False));svg+=1
  if ext=='.dwg':assert f.read_bytes()[:6]==b'AC1015'
  if ext=='.dxf':assert b'EOF' in f.read_bytes()[-120:]
  if ext=='.mp4':
   meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_entries','format=duration:stream=codec_name,width,height,nb_frames',str(f)]))
   assert abs(float(meta['format']['duration'])-9)<.06
   subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(f),'-f','null','-'],check=True)
   put(q/'绕视解码记录.json',json.dumps(meta,ensure_ascii=False,indent=2));media+=1
 if j==1:
  assert doc==6 and pdf==14 and len(list(home.rglob('*.dwg')))==len(list(home.rglob('*.dxf')))==7
  for r in rd(q/'修改前后对照.csv'):
   assert sha(home/r['唯一主件'])==r['主件SHA256'] and sha(home/r['阅读件'])==r['阅读件SHA256']
 if j==2:
  assert book==7 and doc==13
  for r in rd(home/k.name/'计算原表索引.csv'):
   assert sha(home/k.name/r['包内路径（相对本目录）'])==r['SHA256'];local+=1
  for r in rd(home/a.name/'专项来源.csv'):
   assert sha(home/a.name/r['相对路径'])==r['SHA256'];local+=1
 if j==3:
  local+=check_tables(home)
  assert media==1
  for f in enum:
   if f.suffix in ['.md','.csv','.html','.txt']:
    assert not re.search(r'(?i)([A-Z]:[\\/]|https?://|file://)',f.read_text('utf-8-sig')),(f,'非本地依赖')
 return [local,rels,web,doc,book,pdf,pg,png,svg,media]
def release(name,src,j):
 target=pub/name
 manifest='文件清单_SHA256.csv'
 assert manifest not in src and len(src)==len(set(n.casefold()for n in src))
 ss=io.StringIO(newline='');write=csv.writer(ss);write.writerow(['相对路径','字节','SHA256'])
 with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
  for path,f in sorted(src.items()):
   assert not P(path).is_absolute() and '..' not in P(path).parts and not (f.name.startswith('~') or f.suffix in ('.tmp','.bak','.py','.ps1','.pptx'))
   write.writerow([path,f.stat().st_size,sha(f)])
   z.write(f,path)
  z.writestr(manifest,ss.getvalue().encode('utf-8-sig'))
 directory=P(tempfile.mkdtemp(prefix='核验'+str(j)+'_',dir=tmp))
 assert not list(directory.iterdir())
 with zipfile.ZipFile(target) as z:
  assert len(z.infolist())==len(src)+1 and not z.testzip()
  assert all((directory/i).resolve().is_relative_to(directory) for i in z.namelist())
  z.extractall(directory)
 paths=rd(directory/manifest)
 assert {rel(f,directory) for f in files(directory)}==set(src)|{manifest}
 for r in paths:
  f=directory/r['相对路径']
  assert f.is_file() and int(r['字节'])==f.stat().st_size and sha(f)==r['SHA256']
 audit=integrity(directory,j)
 print(j,name,len(paths),audit,flush=True)
 return [name,len(paths),target.stat().st_size,sha(target),'全部一致','无','无']+audit
def collect():
 result=[]
 content={rel(f,b):f for parent in [c,d] for f in files(parent)}
 result.append(release('B组_01-09_课程主件.zip',content,1))
 support={rel(f,b):f for parent in [k,a] for f in files(parent)}
 support.update({rel(f,b):f for f in (q/'工作簿').glob('*.csv')})
 support['00_核算包首页.md']=b/'00_核算包首页.md'
 result.append(release('B组_总体核算与专项依据.zip',support,2))
 result.append(release('B组_最终PPT取材.zip',{rel(f,g):f for f in files(g)},3))
 wr(q/'发布验收.csv',result,'压缩包 摘要条目不含清单 压缩后字节 SHA256 文件摘要 断链 空文件 本地链接及路径 Office内部关系 Office文献链接 DOCX XLSX PDF PDF页 PNG或JPG SVG 视频'.split())
 assert len(files(pub))==3
if __name__=='__main__':collect()
