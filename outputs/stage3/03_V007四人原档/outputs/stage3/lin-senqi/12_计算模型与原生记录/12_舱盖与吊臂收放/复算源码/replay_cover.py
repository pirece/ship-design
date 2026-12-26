"""V007 02C & 08H. Offline classroom calculation, independent of Maxsurf.
python replay_cover.py --hull .../data/hull128.dat --data .../11_数据与核算依据 --out CHK
Use the 128-subdivision hull from either V007 replay archive. Requires Python 3.9+ and the .NET Framework 4 x64 compiler on Windows.
No precompiled executables, no external network and no modification of input data.
"""
from pathlib import Path
import argparse,struct,hashlib,csv,json,sys,subprocess,math,os
B=Path(__file__).resolve().parent
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def read(f):
    with f.open(encoding='utf-8-sig',newline='')as z:return list(csv.DictReader(z))
def run():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--hull',type=Path,required=True)
    p.add_argument('--data',type=Path,default=B.parents[2]/'11_数据与核算依据')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--scope',choices=['all','cover','loads'],default='all')
    a=p.parse_args();z=a.out.resolve();root=a.data.resolve();hull=a.hull.resolve()
    if hull.name!='hull128.dat'or sha(hull)!='94132d0a1afbf2bf82b7f2ffe6d182f17170fb8f8cbf401ff57a217b69d0c16a':raise ValueError('Use the original V007 hull128.dat')
    def table(tag):
        paths=list(root.glob(tag+'*.csv'))
        if len(paths)!=1:raise ValueError(tag)
        return read(paths[0])
    if not root.is_dir():raise ValueError('provide --data')
    if z.exists():raise FileExistsError('Use a new output directory '+str(z))
    compiler=Path(os.environ.get('SystemRoot',r'C:\Windows'))/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    if not compiler.is_file():raise OSError('x64 .NET Framework compiler not found')
    z.mkdir(parents=True)
    audit=dict(hull_sha256=sha(hull),scope=a.scope)
    def execute(main,params):
        with (z/(main+'.log')).open('wb')as log:
            exe=z/(main+'.exe')
            subprocess.run([str(compiler),'/nologo','/platform:x64','/optimize+','/main:'+main,'/out:'+str(exe),str(B/'publicwet.cs'),str(B/(main+'.cs'))],stdout=log,stderr=subprocess.STDOUT,check=True)
            subprocess.run([str(exe),str(hull.parent),str(z),'128',*params],stdout=log,stderr=subprocess.STDOUT,check=True)
    L=169.72101317678408;F=float
    if a.scope in ['cover','all']:
        a0=table('02C_开盖港内分项移矩输入');a1=table('02C_计自重开盖分项移矩输入');inp=a0+a1
        (z/'ref.bin').write_bytes(struct.pack('<7dii',40000.,L,L*.5,80.,0.,9.,1000.,0,0))
        (z/'input.txt').write_text('\n'.join(' '.join(str(k)for k in [s['id'],*[s[x]for x in ['mass','x','y','z','fsm']],(F(s['seed_AP'])+F(s['seed_FP']))*.5,F(s['seed_AP'])-F(s['seed_FP'])])for s in inp)+'\n','ascii')
        execute('CoverTest',[])
        test=read(z/'sol128.csv')
        u=table('02C_开盖起吊及单端收放浮态');diff=table('02C_港内三网格差')
        v=table('02C_计自重开盖起吊及单端收放浮态');delta=table('02C_计自重开盖两网格差')
        if not len(test)==4732 or not len(a0)==len(u)==len(diff)==2768 or not len(a1)==len(v)==len(delta)==1964:raise ValueError('input sizes for 02C')
        for name,xx,rr,sol,ref in [('cover',a0,u,test[:2768],diff),('dead',a1,v,test[2768:],delta)]:
            errors={}
            if len(set(i['id']for i in xx))!=len(rr):raise ValueError('nonunique '+name)
            for row,x,y,t in zip(xx,sol,rr,ref):
                if not row['id']==x['id']==y['id']==t['id']:raise ValueError(row)
                for key in ['gm','AP','FP','trim','heel']:
                    error=F(x[key])-F(y['tm'if key=='trim'and name=='cover'else key])-F(t[key+'_128_192'])
                    if not math.isfinite(error)or abs(error)>1e-7:raise ValueError((row['id'],key,error))
                    errors[key]=max(abs(error),errors.get(key,0.))
            audit[name]=dict(n=len(sol),max_abs_error=errors)
            print('02C',name,audit[name],flush=True)
    if a.scope in ['loads','all']:
        xx=table('08H_载荷合计')
        ref=table('08H_逐项与合量固定矩曲线')
        if len(ref)!=15267 or len(xx)!=21:raise ValueError('input sizes for 08H')
        loop={}
        for v in ref:loop.setdefault(v['code'],{})[F(v['stbd_deg'])]=v
        # Initial planes come from the first case for all load conditions.
        # This file has no GZ or other precomputed result column.
        init=read(B/'seed_planes.csv')
        seed=struct.pack('<i',len(init))+b''.join(struct.pack('<4d',F(row['angle']),F(row['mid0']),F(row['trim0']),0)for row in init)
        cases=[]
        for j in [100,200]:
            keys=['mass','xAP','y_stbd','z_KG','FSM']if j==100 else['mH','xH','yH','zH','fsmH']
            for v in xx:
                mass,x,y,kg,fsm=[F(v[k])for k in keys]
                tag=str(j+int(v['ix']))
                (z/('case'+tag+'.dat')).write_bytes(struct.pack('<7di',mass,L,L*.5,x,-y,kg,fsm,0)+seed)
                cases.append((tag,v['code'],''if j==100 else'hml_'))
        execute('HF',[q[0]for q in cases])
        count=0;errors={}
        for tag,code,pr in cases:
            rr=read(z/('gz'+tag+'m128.csv'))
            if len(rr)!=727 or {F(t['angle'])for t in rr}!=set(loop[code]):raise ValueError(tag)
            for line in rr:
                count+=1
                for key in ['GZ','mid','trim']:
                    v=F(line[key])-F(loop[code][F(line['angle'])][pr+key])
                    if not math.isfinite(v)or abs(v)>1e-7:raise ValueError((tag,key,v))
                    errors[key]=max(abs(v),errors.get(key,0))
        audit['loads']=dict(n=count,max_abs_error=errors)
        print('08H',audit['loads'],flush=True)
    (z/'check.json').write_text(json.dumps(audit,indent=2),encoding='utf8')
if __name__=='__main__':run()
