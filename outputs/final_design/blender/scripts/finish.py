"""同源白底合成、图录、带注释对照图与发布检查。英文基名固定供汇报引用。"""
from pathlib import Path
import csv,json,hashlib,argparse
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageChops
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True)
B=p.parse_args().root;R=B/'renders';O=R/'overlays'
def read(n):return json.loads((B/n).read_text('utf8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def white(img,c='white'):
    back=Image.new('RGB',img.size,c);back.paste(img,mask=img.getchannel('A'))
    return back
def font(size,bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',size)
def fit(img,w,h):
    img.thumbnail((w,h),Image.Resampling.LANCZOS);return img
cfg=read('config/cameras.json');ld=read('config/loads.json')
sources=read('config/sources.json')['模型']
model_hash=sources['B3']['SHA256']
titles=[
('全船艏侧视图','P01','01 图 1','航行收存状态，五舱四吊，保留水下船体。'),
('球鼻艏与曲面共边','P02','06','金色线沿原始曲面共边绘制，另附同机位三向型线。'),
('等排水正浮水线','P03','06','纯船壳，等吃水 10.218 m。'),
('上甲板布置','P04','02','艉部在左，左舷在上，五个舱口和四台起重机。'),
('第三舱关盖收臂','P04 / A02','02 附录','CH3 关盖，CR2、CR3 收存。'),
('第三舱开盖抬臂','P04 / A02','02 附录','CH3 开盖 89°，吊臂仰角 20°。离散姿态不能证明全程无干涉。'),
('艉机舱与轴系','P05','02 / 07','主机、发电机、锅炉均为设备外包络，保留轴系及部分服务舱。'),
('五舱实装纵剖','P06','07','按 07 计算书等效货面展示，型深以上限于围板内壁，货量不变。'),
('满载出港 · WBT5 空舱','P07','01 / 08','从艉向艏看第五货舱，两侧边压载舱为空。'),
('满载抵港 · 两舷各 765 t','P07','01 / 08','按表列液位示意，两舷 WBT5 液面高 7.048295 m。'),
('四叶桨与舵','P10 / A07','09 图 4','原桨直径 5.2298 m，净空以 03C 和 09B 为准。'),
('满载出港右舷正侧视','P14','01 结论','青色为中线纵倾水线，艉 10.386 m、艏 10.043 m。涂装分界独立。')]
names=[n for n in cfg if n.startswith('B')]
assert len(names)==len(titles)==12
ink='#112F46';accent='#087D7B';muted='#50677A';line='#C9D6DB'
items=[];qa=[];thumbs=[];dark=Image.new('RGB',(1800,4*340),'#142333')
for i,(n,(title,pg,rep,caption)) in enumerate(zip(names,titles)):
    c=cfg[n];rel=n+'.png';im=Image.open(R/rel);im.load()
    assert im.mode=='RGBA' and im.size==(c['width'],c['height'])
    alpha=im.getchannel('A');assert alpha.getextrema()==(0,255)
    x,y,u,v=alpha.getbbox()
    if i not in [1,4,5,10]:assert x>1 and y>1 and u<im.width-1 and v<im.height-1,(n,x,y,u,v)
    wp='white/'+rel
    wi=white(im);wi.save(R/wp,compress_level=5)
    chk=Image.open(R/wp);assert not ImageChops.difference(wi,chk).getbbox()
    thumbs.append(fit(wi.copy(),2320,750))
    di=fit(white(im,'#142333'),580,300)
    dark.paste(di,(600*(i%3)+(600-di.width)//2,340*(i//3)+30+(300-di.height)//2))
    ImageDraw.Draw(dark).text((600*(i%3)+18,340*(i//3)+5),n,font=font(19),fill='#A3C9D2')
    items.append(dict(asset_id=n,relative_path=rel,white_path=wp,source_hash=model_hash,condition=c['condition'] or '不指定载况',hatch_state=c['hatch_state'] or '不显示',camera=c['camera'],section=c['section'],visible_sets='|'.join(c['visible_sets']),width=im.width,height=im.height,ppt_page=pg,report_section=rep,caption=caption,status='已生成并核对',png_sha256=sha(R/rel),white_sha256=sha(R/wp)))
    qa.append(dict(基名=n,左边距=x,上边距=y,右边距=im.width-u,下边距=im.height-v,像素宽=im.width,像素高=im.height,透明='RGBA 0–255',白底='同源 RGB，逐像素一致'))
    if i==11:
        crop=im.crop((x-16,y-16,u+16,v+16));crop.save(O/'B10_profile_dep_wide.png')
        white(crop).save(O/'B10_profile_dep_wide_white.png')
    print(n,im.size,flush=True)
dark.save(B/'qa/dark_sheet.jpg',quality=94,subsampling=0)
def csv_out(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
csv_out(R/'manifest.csv',items);csv_out(B/'qa/png_check.csv',qa)
# 样张保留长船型的横向比例，小幅局部图按同组比较。
W=2460
rows=[([0,1],[1480,820],685),([2,3],[1150,1150],260),([4,5,6],[750,750,750],510),([7],[2350],636),([8,9,10],[750,750,750],530),([11],[2350],600)]
H=sum(h+99 for ids,ws,h in rows)+282
sheet=Image.new('RGB',(W,H),'white');d=ImageDraw.Draw(sheet)
d.rectangle((0,0,W,14),fill=accent)
d.text((58,36),'33,500 DWT  双舷侧散货船',fill=ink,font=font(67,True))
d.text((60,139),'船舶设计Ⅱ    /    B 组    /    B3 v002 原船型    ·    V007 配载    ·    V008 布置复核',fill=muted,font=font(31))
d.text((W-60,85),'展示视图    01–10',anchor='rm',fill=accent,font=font(41,True))
top=220
for ids,ws,hh in rows:
    x=55
    for i,w in zip(ids,ws):
        d.line((x,top,x+w,top),fill=line,width=3)
        d.text((x+4,top+16),names[i].split('_')[0],fill=accent,font=font(32,True))
        d.text((x+136,top+16),titles[i][0],fill=ink,font=font(32,True))
        img=fit(thumbs[i],w-8,hh-4)
        sheet.paste(img,(x+(w-img.width)//2,top+70+(hh-img.height)//2))
        x+=w+50
    top+=hh+99
d.text((58,H-60),'船体坐标以米计    /    设备为布置包络    /    液位及货面由计算表生成    /    各图比例独立，成对图同机位',fill=muted,font=font(27))
sheet.save(R/'contact_sheet.jpg',quality=95,subsampling=0)
fit(sheet,1250,2050).save(B/'.cache/contact_small.jpg',quality=94)
# 图外标题与标注只进入 overlays。锚点按相机矩阵投影。
def annotate(i,notes,labels):
    n=names[i];c=cfg[n];base=Image.open(R/'white'/(n+'.png'));w,h=base.size
    k=w/3000;pad=int(148*k);foot=int(135*k)
    paper=Image.new('RGB',(w,h+pad+foot),'white');paper.paste(base,(0,pad));d=ImageDraw.Draw(paper)
    d.line((0,0,w,0),fill=accent,width=int(k*22))
    d.text((int(60*k),pad/2),n.split('_')[0]+'    '+titles[i][0],font=font(int(64*k),True),fill=ink,anchor='lm')
    d.text((w-int(60*k),pad/2),'B3     /     33,500 DWT',font=font(int(41*k),True),fill=accent,anchor='rm')
    d.line((int(60*k),h+pad,w-int(60*k),h+pad),fill=line,width=3)
    d.text((int(60*k),h+pad+foot/2),notes,font=font(int(39*k)),fill=muted,anchor='lm')
    mat=np.array(c['matrix'])
    def proj(point):
        xx,yy,_=(np.array(point)-mat[:3,3])@mat[:3,:3]
        return (w*.5+xx*w/c['ortho_scale'],pad+h*.5-yy*w/c['ortho_scale'])
    for point,label,dx,dy in labels:
        x,y=proj(point);tx=x+dx*k;ty=y+dy*k
        if dx or dy:
            d.line([(x,y),(tx,ty)],fill='white',width=int(11*k));d.line([(x,y),(tx,ty)],fill=ink,width=int(5*k))
            d.ellipse((x-11*k,y-11*k,x+11*k,y+11*k),fill=ink,outline='white',width=int(4*k))
        ft=font(int(38*k),True);rect=d.textbbox((tx,ty),label,font=ft,anchor='mm')
        d.rounded_rectangle((rect[0]-21*k,rect[1]-14*k,rect[2]+21*k,rect[3]+15*k),radius=int(12*k),fill=ink)
        d.text((tx,ty),label,font=ft,anchor='mm',fill='white')
    paper.save(O/(n+'_标注.png'))
    fit(paper,1050,860).save(B/'.cache'/('label'+str(i)+'.jpg'),quality=93)
annotate(6,'设备外包络    /    ME 6,950 kW    ·    DG1–3 主发电机    ·    EDG 应急机组    ·    MS 循环油舱',[
((19,-1.675,7.2),'ME',0,0),((8.3,-.93,7),'DG3',0,0),((13.6,-2.38,7),'DG2',0,0),((13.5,1.45,8.3),'DG1',-130,-170),((8.3,-.93,19.2),'EDG',0,0),((23,-1.2,12.6),'锅炉',175,-160),((19,-1.2,1.22),'MS',0,0)])
cargo={q['tank']:q for q in ld['meshes'] if q['condition']=='CARGO'}
annotate(7,'按 07 计算书等效货面展示    /    货面高度从基线起算    /    蓝线为型深 14.4066 m',[
((px,.035,7.6),f"CH{i}    {cargo['CH'+str(i)]['z']:.4f} m",0,0) for i,px in enumerate([151,124,95.3,67,39],1)])
for i in (8,9):
    label='空舱' if i==8 else '765 t'
    annotate(i,'从艉向艏看    /    第五货舱与左右边压载舱    /    '+('满载出港，两舷无压载水' if i==8 else '按表列液位示意，液面距基线 7.048295 m'),[
        ((34.2,0,7.3),'CH5     5,190.17 t',0,0),((34.2,10,3.2),'WBT5P   '+label,220,210),((34.2,-10,3.2),'WBT5S   '+label,-220,210)])
annotate(11,'中线纵倾示意    /    艉倾 0.343 m    /    青色线为海面与船壳交线，红蓝涂装分界独立',[
    ((0,0,10.38556),'AP   10.386 m',190,190),((169.721,0,10.04293),'FP   10.043 m',-190,190)])
for r in ('参考_B02','参考_B07'):
    im=Image.open(O/(r+'.png'));white(im).save(O/(r+'_白底.png'))
# 对照清样采用原像素局部截取，供 1∶1 复核。
for i,x,y in [(0,.17,.24),(1,.64,.35),(5,.31,.60),(7,.72,.66),(9,.84,.66),(10,.54,.54)]:
    im=Image.open(R/'white'/(names[i]+'.png'));a,b=int(x*im.width),int(y*im.height)
    im.crop((a-340,b-220,a+340,b+220)).save(B/'qa'/('detail_'+names[i]+'.png'))
print('生成 12 组图、同源白底、标注、总览与检查清单')
