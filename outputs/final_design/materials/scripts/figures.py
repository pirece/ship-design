"""重绘 B 组计算图。例如 python figures.py F06 F07 F11，可按编号选择。"""
from pathlib import Path
from functools import lru_cache
import sys, hashlib, csv, argparse
sys.dont_write_bytecode=True
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt, ticker, font_manager
from matplotlib.patches import Rectangle

M=Path(__file__).resolve().parents[1]
ROOT=M.parents[2]
O=M/'03_figures'
R=ROOT/'outputs/stage3'
SRC=[*R.glob('03_V007*/outputs/stage3/*/11_数据与核算依据/*.csv'), *R.glob('02_林森崎复核资料/*.csv')]
BLUE,RED,AMBER,WATER,GOLD,INK,NOTE,GRID,PALE='#123D63','#AE1732','#B66938','#117FA3','#CB9134','#142F48','#4D6579','#CFDBE4','#E9F2F7'
COL=[BLUE,AMBER,WATER,'#644479',RED,'#198271']
MARK=['o','s','^','D','v','P']
LS=['-','--','-.',(0,(5,2,1,2,1,2)),(0,(2,1)),(0,(6,1))]
CASES=['满载出港','满载抵港','压载出港','压载抵港']
ROWS=[]
MODE=''
font_manager.findfont("Microsoft YaHei",fallback_to_default=False)
plt.rcParams.update({'font.family':['Microsoft YaHei','DejaVu Sans'],'svg.fonttype':'none','svg.hashsalt':'33500DWT-B',
    'figure.facecolor':'white','axes.labelcolor':INK,'xtick.color':NOTE,'ytick.color':NOTE,'text.color':INK,
    'axes.spines.right':False,'axes.spines.top':False,'axes.edgecolor':GRID,'axes.linewidth':1.2,
    'xtick.major.size':0,'ytick.major.size':0,'xtick.major.pad':8,'ytick.major.pad':8,
    'legend.frameon':False,'axes.axisbelow':True,'grid.color':GRID,'grid.linewidth':0.75,'axes.labelpad':10})
@lru_cache(None)
def src(k):
    paths=[p for p in SRC if p.name.startswith(k)]
    if len(paths)!=1: raise ValueError((k,paths))
    return paths[0]

@lru_cache(None)
def hash_source(k):
    return hashlib.sha256(src(k).read_bytes()).hexdigest()
@lru_cache(None)
def read(k):
    d=pd.read_csv(src(k),encoding='utf-8-sig',float_precision='round_trip')
    d.columns=d.columns.str.strip()
    return d
def get(k):
    return read(k).copy()

def save(code,caption,page,ref,keys,loc,condition,data,draw):
    global MODE
    out=O/code[:3]
    out.mkdir(exist_ok=True,parents=True)
    def rel(name):return (out/name).relative_to(M).as_posix()
    for MODE in ['投影','报告']:
        plt.rcParams.update({'font.size':14 if MODE=='投影' else 13,
                             'axes.labelsize':15 if MODE=='投影' else 14})
        f=draw()
        # 两种图幅分别排字，报告图按约 160 mm 版心压印。
        f.savefig(out/(code+('_report' if MODE=='报告' else '')+'.png'),dpi=240,facecolor='white')
        if MODE=='投影':
            f.savefig(out/(code+'.svg'),metadata={'Date':None})
        plt.close(f)
    data.to_csv(out/(code+'.csv'),index=False,encoding='utf-8-sig')
    keys=keys.split()
    ROWS.append(dict(asset_id=code,file=rel(code+'.png'),source_path='|'.join(src(k).relative_to(ROOT).as_posix() for k in keys),
        source_hash='|'.join(hash_source(k) for k in keys),source_locator=loc,crop_or_camera='全图，投影与报告独立排版',
        condition=condition,caption=caption,ppt_page=page,report_section=ref,status='已按原表重绘',
        report=rel(code+'_report.png'),vector=rel(code+'.svg'),data=rel(code+'.csv')))
    print(code,caption,flush=True)

def chart(x='',y='',box=(.136,.19,.824,.66),grid='y',note='',h=6.4):
    f=plt.figure(figsize=(11.4,h if MODE=='投影' else h*1.11),dpi=100)
    a=f.add_axes(box)
    a.set(xlabel=x,ylabel=y)
    if grid:a.grid(axis=grid)
    if note:f.text(.5,.028,note,ha='center',va='bottom',fontsize=12.2,color=NOTE)
    return f,a

def txt(a,x,y,t,color=INK,size=15,ha='center',b=False,**kw):
    return a.text(x,y,t,color=color,fontsize=size,ha=ha,va='center',weight='bold' if b else 'normal',**kw)
def leg(a,n=4,y=1.04,size=13):
    a.legend(ncol=n,loc='lower center',bbox_to_anchor=(.5,y),borderaxespad=0,fontsize=size,handlelength=2.25,handletextpad=.55,columnspacing=1.35)
def line(a,x,y,i,name,every=0,lw=2.9):
    a.plot(x,y,ls=LS[i],color=COL[i],lw=lw,label=name,marker=MARK[i] if every else None,
           markevery=every or None,ms=5.4,mfc='white',mew=1.65)
def zero(a):
    a.axhline(0,color=NOTE,lw=1.4,zorder=1)
def thousands(ax):
    ax.set_major_formatter(ticker.StrMethodFormatter('{x:,.0f}'))
def table(headers,rows,widths,note='',highlight=(),fs=16):
    n=len(rows)
    f,a=chart(box=(.026,.155,.948,.79),grid=None,note=note,h=min(6.4,2.3+n*.87))
    a.set_axis_off();a.set_xlim(0,1);a.set_ylim(n+1,0)
    for i,row in enumerate([headers]+rows):
        bg=BLUE if i==0 else PALE if i in highlight else '#F5F8FB' if i%2==0 else 'white'
        a.add_patch(Rectangle((0,i),1,1,color=bg,zorder=-1))
        for j,t in enumerate(row):
            c=sum(widths[:j])+widths[j]/2
            txt(a,c,i+.5,str(t),'white' if not i else RED if i in highlight else INK,
                fs if i else min(fs,14.6),b=(i==0 or i in highlight or j==0))
    a.axhline(n+1,color=BLUE,lw=2)
    return f
def main():
    parser=argparse.ArgumentParser(description='由四人原档与 V008 复核表生成计算图，省略编号则更新全部。')
    parser.add_argument('groups',nargs='*')
    args=parser.parse_args()
    from figures_first import f06,f07,f11
    funcs={'F06':f06,'F07':f07,'F11':f11}
    if not args.groups or set(args.groups)-funcs.keys():
        from figures_main import others
        funcs.update(others)
    chosen=args.groups or list(funcs)
    for g in chosen:funcs[g]()
    idx=O/'index.csv'
    prev=[]
    if idx.exists() and args.groups:
        with idx.open(encoding='utf-8-sig',newline='') as f:
            prev=[r for r in csv.DictReader(f) if r['asset_id'][:3] not in chosen]
    with idx.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(ROWS[0]))
        w.writeheader()
        w.writerows(sorted(prev+ROWS,key=lambda r:r['asset_id']))
    for g in chosen:
        body=[f'# {g} 计算图\n',f'在仓库根目录执行 `python -B outputs/final_design/materials/scripts/figures.py {g}`。\n',
            '[绘图脚本](../../scripts/figures.py)只重绘选中的计算图组并更新本级索引。手工编辑的图件请另存，组内共用素材的刷新方法见[总说明](../../00_index/README.md)。\n',
            '不带后缀的 PNG 用于投影，_report.png 用于白底报告。SVG 文字可编辑，建议安装微软雅黑。CSV 使用 UTF-8 BOM，字段单位按原表及下文。图题用于索引，不写入图内。\n']
        for r in ROWS:
            if not r['asset_id'].startswith(g):continue
            code=r['asset_id']
            body.extend([f"## {r['caption']}\n",f"[投影]({code}.png)　[报告]({code}_report.png)　[矢量]({code}.svg)　[绘图数据]({code}.csv)\n",
                f"{r['source_locator']}。{r['condition']}。\n", '原表为 '+'、'.join(Path(k).name for k in r['source_path'].split('|'))+'。\n'])
        (O/g/'README.md').write_text('\n'.join(body),encoding='utf-8')

if __name__=='__main__':
    sys.modules['figures']=sys.modules[__name__]
    main()
