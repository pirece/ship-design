"""检查本地引用与清单，生成只含交付件的 ZIP，并回读全部条目。"""
from pathlib import Path
import argparse,csv,json,hashlib,re,zipfile
from PIL import Image
parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,required=True)
B=parser.parse_args().root.resolve()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(rel):return json.loads((B/rel).read_text('utf8'))
def rows(rel):return list(csv.DictReader((B/rel).open(encoding='utf-8-sig')))
for table,count in [('qa/source_files.csv',43),('qa/inventory.csv',2464),('qa/opening_check.csv',66),('qa/volume_check.csv',51),('qa/state_check.csv',204),('qa/png_check.csv',12),('renders/manifest.csv',12),('qa/liquid_levels.csv',411)]:
    assert len(rows(table))==count,table
assert read('qa/blend_check.json')['SHA256']==sha(B/'model/B3_33500_Final.blend')
assert read('qa/glb_check.json')['GLB_SHA256']==sha(B/'model/B3_33500_Exterior.glb')
for a in rows('renders/manifest.csv'):
    for name,digest in [('relative_path','png_sha256'),('white_path','white_sha256')]:
        path=B/'renders'/a[name]
        assert sha(path)==a[digest]
        with Image.open(path) as img:img.verify()
files=[B/'README.md']
for d in ['scripts','config','model','renders','qa']:
    files+=sorted(f for f in (B/d).rglob('*') if f.is_file() and '__pycache__' not in f.parts and f.suffix not in ('.pyc','.blend1') and f.name!='checksums.csv')
assert all(f.stat().st_size>0 for f in files)
for f in files:
    if f.suffix=='.md':
        for rel in re.findall(r'\]\(([^)]+)\)',f.read_text('utf8')):
            target=(f.parent/rel).resolve()
            assert target in files or any(target in q.parents for q in files),(f,rel)
sums=B/'qa/checksums.csv'
with sums.open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['相对路径','字节数','SHA256'])
    for q in files:w.writerow([q.relative_to(B).as_posix(),q.stat().st_size,sha(q)])
files.append(sums)
out=B/'B3_33500_Blender.zip'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
    for f in files:
        z.write(f,'blender/'+f.relative_to(B).as_posix(),compress_type=zipfile.ZIP_STORED if f.suffix in ('.blend','.png','.jpg','.mp4') else zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None and len(z.namelist())==len(files)
    print('归档回读通过',len(files),'个文件',out.stat().st_size,'字节',sha(out))
