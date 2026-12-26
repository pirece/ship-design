"""按任务附录的实际相对路径核验 43 份源件。"""
from pathlib import Path
import csv,hashlib,json,argparse
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True)
b=p.parse_args().root;r=b.parent.parent/'stage3'
index=json.loads((b/'config/index.json').read_text('utf8'))
assert len(set(index))==43
with (r/'文件清单_SHA256.csv').open(encoding='utf-8-sig') as f:
    hashes={a['包内路径'].replace(chr(92),'/'):a['SHA256'].lower() for a in csv.DictReader(f)}
with (b/'qa/source_files.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f);writer.writerow(['相对stage3路径','字节','实测SHA256','交接核验'])
    for rel in index:
        path=r/rel
        val=hashlib.sha256(path.read_bytes()).hexdigest()
        result='清单自身，单列实测值' if rel=='文件清单_SHA256.csv' else ('一致' if val==hashes[rel] else '有变动')
        writer.writerow([rel,path.stat().st_size,val,result])
        assert result!='有变动',rel
print('任务附录 43 项核验完成')
