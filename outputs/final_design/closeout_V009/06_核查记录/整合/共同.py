from pathlib import Path as P
import csv,io,hashlib,subprocess,json,re,sys,shutil,os,zipfile,collections,math,html
q=P(__file__).resolve().parents[1]
b=q.parent
root=b.parents[2]
os.chdir(root)
s=root/'outputs/stage3'
arc=s/'03_V007四人原档/outputs/stage3'
m=b.parent/'materials'
bl=b.parent/'blender'
c=b/'01_课程主件'
d=b/'02_阅读版'
k=b/'03_总体核算'
a=b/'04_专项附件'
g=b/'05_汇报取材'
pub=b/'07_独立发布'
tmp=root/'tmp/v9root'
for home in (c,d,k,a,g,q,pub,tmp):home.mkdir(exist_ok=True,parents=True)
def rel(f,par=root):return f.relative_to(par).as_posix()
def rd(f):
 with f.open(encoding='utf-8-sig',newline='') as inp:return list(csv.DictReader(inp))
def wr(f,rows,header=None):
 rows=list(rows)
 f.parent.mkdir(exist_ok=True,parents=True)
 with f.open('w',encoding='utf-8-sig',newline='') as out:
  w=csv.writer(out)
  if header is None: header=list(rows[0])
  w.writerow(header)
  for row in rows:w.writerow([row.get(i,'') for i in header] if isinstance(row,dict) else row)
def put(f,t):
 f.parent.mkdir(exist_ok=True,parents=True)
 f.write_text(t.strip()+'\n',encoding='utf-8')
def cp(f,t):
 t.parent.mkdir(exist_ok=True,parents=True)
 shutil.copyfile(f,t)
def sha(f):
 with f.open('rb') as a:return hashlib.file_digest(a,'sha256').hexdigest()
def raw(name):
 fs=list(arc.glob('*/11_数据与核算依据/'+name+'.csv'))
 assert len(fs)==1,fs
 return fs[0]
def ff(n):return m/'03_figures'/n[:3]/(n+'.csv')
def book_11():return next(arc.glob('dong-yutong/11_综合核算*.xlsx'))
def files(p):return sorted(f for f in p.rglob('*') if f.is_file() and not f.name.startswith(('~$','.~')) and '__pycache__' not in f.parts)
def digest(t):return hashlib.sha256(t.encode('utf8')).hexdigest()
