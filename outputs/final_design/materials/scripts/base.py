"""相对路径、文件清单和课程成果。仅在明确运行时写入素材库。"""
from pathlib import Path
from collections import Counter
import csv, os, io, json, re, hashlib, posixpath, subprocess, sys
from functools import lru_cache
from datetime import datetime
from zipfile import ZipFile
from xml.etree import ElementTree as ET

S=Path(__file__).resolve().parent
B=S.parent
ROOT=B.parents[2]
R=ROOT/'outputs/stage3'
I=B/'00_index'
M=B/'05_mapping'
Q=B/'06_qa'
cfg=json.loads((S/'inputs.json').read_text('utf8'))
main=R/'01_十项课程主件'
book={p.name.split('_')[0]:p for p in sorted(main.iterdir()) if p.name[:2].isdigit()}
sources=[s for a in cfg.values() for s in a]
def source(prefix):
    return next(p for p in sources if Path(p).name.startswith(prefix))
def rel(p,start=B):
    return Path(os.path.relpath(p,start)).as_posix()
def read(p):
    with Path(p).open('r',encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(p,rows,keys=None):
    p=Path(p)
    p.parent.mkdir(exist_ok=True,parents=True)
    rows=list(rows)
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys or list(rows[0]),extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)
def md(p,content):
    Path(p).write_text(content.strip()+'\n','utf8')
def digest(data):return hashlib.sha256(data).hexdigest()
@lru_cache(None)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def group(p):
    n=Path(p).name
    if p in cfg['旧稿']+cfg['对比'] or '旧载况' in n:return '历史参考'
    if n.startswith(('03D','09B','09C','01B','08D','02B','08E')) or any(w in n for w in ['备选','取舍','不计型深','冬季减载','常开','谷物','隔舱']):return '专项与备选'
    if n.startswith(('08C','02C','09E','08B')) or any(w in n for w in ['对照','复核','比较','一致性','核对','干涉']):return '同船对照'
    if n.startswith(('《','B组','文件清单','00_','10_','10B')):return '课程与交接'
    return '主案与原始数据'
def check_sources():
    ref={r['包内路径']:r for r in read(R/'文件清单_SHA256.csv')}
    out=[]
    for key,paths in cfg.items():
        for s in paths:
            p=ROOT/s
            r=ref.get(s.removeprefix('outputs/stage3/'),{})
            expect=r.get('SHA256','').lower()
            h,sz='',''
            if not p.is_file():status='缺失'
            else:
                h=sha(p);sz=p.stat().st_size
                with p.open('rb') as f:first=f.read(132)
                status=('一致' if expect==h and sz==int(r['字节数']) else '不一致') if expect else '独立记录'
                if first.startswith(b'version https://git-lfs.github.com/spec/'):status='LFS 指针'
                elif p.suffix in ('.csv','.md'):
                    if '\ufffd' in p.read_text(encoding='utf-8-sig',errors='replace'):status='疑似乱码'
                elif p.suffix in ('.xlsx','.docx','.pptx'):
                    with ZipFile(p) as z:
                        if z.testzip():status='包内损坏'
                        if any(b'\xef\xbf\xbd' in z.read(n) for n in z.namelist() if n.endswith('.xml')):status='疑似乱码'
            v='V008' if ('V008' in p.stem or '/02_林' in s) else ('V007' if '/stage3/' in s and p.name!='文件清单_SHA256.csv' else '原件')
            out.append(dict(source_path=s,entry=rel(p,I),scope=key,category=group(s),revision=v,bytes=sz,sha256=h,expected_sha256=expect,check=status,origin=r.get('来源','清单本身或清单外资料')))
    write(I/'sources.csv',out)
    print('原件',Counter(r['check'] for r in out))
    bad=[(r['source_path'],r['check']) for r in out if r['check'] not in ('一致','独立记录')]
    if bad:print('请核实',bad)
    return out
def course():
    names=['设计报告','技术规格书','总布置图','型线图','舱容图','静水力计算书','舱容计算书','完整稳性计算书','快速性计算书','船型设计答辩底稿']
    authors=['董昱彤','林森崎','林森崎','王弘毅','孟也然','王弘毅','孟也然','孟也然','董昱彤','董昱彤']
    uses=['P01～03、P06～14','P04～05、A02～03','P04、P05、P10、A02、A03、A05、A07','P02、A01','P05～07、P09','P02～03、A01','P06、P09、A04','P07～09、A05～06','P10～11、A07','旧页备注与图表入口']
    out=[]
    for k,p in book.items():
        j=int(k[:2])-1
        out.append(dict(item=k[:2],part=k,title=names[j],reference_score=[15,5,10,10,5,5,5,10,10,25][j],author=authors[j],revision=p.stem[-4:],scenario={'03D':'常开风筒独立备选','10':'19 页历史底稿'}.get(k,'B3 v002 原配货、原桨'),use=uses[j],source_path=rel(p,ROOT),entry=rel(p,M),sha256=sha(p)))
    write(M/'course_outputs.csv',out)
def version(initial=False):
    def git(*a):
        return subprocess.check_output(['git','-c','core.quotePath=false',*a],cwd=ROOT,encoding='utf8').strip()
    head=git('rev-parse','HEAD');branch=git('branch','--show-current')
    ref='47a83a518949a981dd189240b7d00ced73bec76b'
    remote=git('ls-remote','origin','refs/heads/work/dong-yutong-stage3').split()[0]
    changed=[x for x in git('status','--short').splitlines() if not re.match(r'^\?\? (tmp/final_|outputs/final_design/)',x)]
    note='本地和远端与指定提交一致。' if head==remote==ref else '版本已变化，请对照清单摘要复核。'
    f=Q/'version.md'
    txt=f'''# 版本核对

{datetime.now().astimezone().isoformat(timespec="seconds")}　{note}

- 整合分支 {branch}
- 本地 HEAD　{head}
- 远端 work/dong-yutong-stage3　{remote}
- 规划指定　{ref}

## 原工作区状态

仅列任务输出和本轮临时目录以外的修改。未切换分支、提交或推送。

'''
    md(f if not f.exists() else Q/'version_latest.md',txt+'\n'.join('    '+l for l in changed))
if __name__=='__main__':
    if '--remote' in sys.argv:version()
    check_sources()
    course()
