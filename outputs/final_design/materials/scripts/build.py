"""从仓库根目录或任意目录执行。先检查历史摘要，保留已有的手工修改。"""
import sys
sys.dont_write_bytecode=True
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')
from verify import *
import argparse,shutil
from concurrent.futures import ThreadPoolExecutor
state=Q/'generated_sha256.csv'
def generated():
    for x in B.rglob('*'):
        if x.is_file() and x!=state and S not in x.parents and x not in (Q/'version.md',Q/'browser.md',M/'corrections.md'):yield x
def snapshot():
    sha.cache_clear()
    write(state,[dict(file=rel(f),sha256=sha(f)) for f in sorted(generated())])
def protect():
    if not state.exists():return
    backup=B.parent/'materials_history'/datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    for row in read(state):
        f=(B/row['file']).resolve()
        if B not in f.parents:raise ValueError('输出索引路径超出材料库')
        if f.is_file() and sha(f)!=row['sha256']:
            to=backup/rel(f)
            to.parent.mkdir(exist_ok=True,parents=True)
            shutil.copy2(f,to)
            print('已保留上次生成后的修改',rel(to,ROOT))
    sha.cache_clear()
def run(task):
    print('开始',task,flush=True)
    subprocess.run([sys.executable,'-B','-X','utf8',str(S/(task+'.py'))],cwd=ROOT,check=True)
def build():
    arg=argparse.ArgumentParser()
    a=arg.add_mutually_exclusive_group(required=True)
    a.add_argument('--all',action='store_true',help='检查输入并生成全部素材')
    a.add_argument('--refresh',action='store_true',help='更新视图匹配、索引和检查记录')
    a.add_argument('--group',nargs='+',help='只重绘指定 F 或 G 组，并刷新索引')
    arg.add_argument('--remote',action='store_true',help='只读核对最新远端提交')
    args=arg.parse_args()
    for d in (I,M,Q,MODELS):d.mkdir(exist_ok=True,parents=True)
    protect()
    if args.remote:version()
    src=check_sources()
    if any(r['check'] not in ('一致','独立记录') for r in src):raise ValueError('请核对 sources.csv 中的版本差异')
    course()
    if args.all:
        from originals import export
        export()
        with ThreadPoolExecutor(max_workers=2) as ex:list(ex.map(run,['figures','data','drawings']))
    if args.group:
        if not all(re.fullmatch(r'F(0[1-9]|1[0-6])|G0[1-8]',v) for v in args.group):arg.error('图组范围 F01～16、G01～08')
        for g,f,opts in [('F','figures',[]),('G','drawings',['--group'])]:
            flags=[s for s in args.group if s.startswith(g)]
            if flags:subprocess.run([sys.executable,'-B','-X','utf8',str(S/(f+'.py')),*opts,*flags],cwd=ROOT,check=True)
    sha.cache_clear()
    items,pages,missing=inventory()
    directory(items,pages)
    finalize(items,pages,missing,src)
    snapshot()
    print('完成',rel(I/'preview.html',ROOT))
if __name__=='__main__':build()
