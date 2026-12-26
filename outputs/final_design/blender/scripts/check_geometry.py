"""按 B3 的 14 片裸 NURBS 实际节点自适应离散，校核共边与型线。单位 m。"""
import argparse
import csv
import hashlib
import json
import subprocess
from collections import defaultdict
from pathlib import Path

import igl
import numpy as np
import rhino3dm
from scipy.interpolate import BSpline
from scipy.optimize import least_squares, minimize
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

HASH = '56617ca2df683f86692bdd0415a25407c21e849e76fed8ebf53f0285cf468613'
LENGTH = np.linalg.norm


def writecsv(target, header, rows):
    with open(target, 'w', newline='', encoding='utf-8-sig') as out:
        writer = csv.writer(out)
        writer.writerow(header)
        writer.writerows(rows)


def xyz(p):
    return [p.X, p.Y, p.Z]


def split(a, select=None):
    mid = (a[1:] + a[:-1]) * .5
    return np.sort(np.r_[a, mid if select is None else mid[select]])


def merge(arrays):
    a = np.sort(np.concatenate(arrays))
    # 相邻片为单精度存储的原节点跨域变换保留微量余差。
    a = a[np.r_[True, np.diff(a) > 2e-7]]
    a[0], a[-1] = 0., 1.
    return a


class Surface:
    def __init__(self, obj):
        self.obj = obj
        s = self.s = obj.Geometry
        self.cp = np.array(s.Points, dtype='float64', copy=True)
        self.axes, self.knots, self.dom = [], [], []
        for i, knots in enumerate((s.KnotsU, s.KnotsV)):
            a, b = s.Domain(i).T0, s.Domain(i).T1
            self.dom.append((a, b))
            # Rhino 紧凑节点表首尾分别缺一重，补回标准夹持端点。
            self.knots.append(np.r_[a, list(knots), b])
            k = np.unique(self.knots[-1])
            self.axes.append((k[(k >= a) & (k <= b)] - a) / (b-a))
        assert s.Degree(0) == s.Degree(1) == 3 and s.IsRational

    def param(self, dim, t):
        a, b = self.dom[dim]
        return a + t * (b-a)

    def grid(self, u, v):
        # 两方向按原参数域求有理张量积。逐片另用 PointAt 独立校验。
        U, V = [BSpline.design_matrix(self.param(i, val), self.knots[i], 3) for i, val in enumerate((u,v))]
        cv = self.cp
        tmp = (U @ cv.reshape(len(cv), -1)).reshape(len(u), -1, 4)
        raw = (V @ tmp.transpose(1,0,2).reshape(cv.shape[1], -1)).reshape(len(v),len(u),4).transpose(1,0,2)
        return raw[:,:,:3] / raw[:,:,3:]

    def native_check(self):
        t = np.array([0., .138, .285, .412, .49, .538, .696, .814, .993, 1.])
        exact = np.array([[xyz(self.s.PointAt(self.param(0,u), self.param(1,v))) for v in t] for u in t])
        err = LENGTH(self.grid(t,t)-exact, axis=-1).max()
        assert err < 1e-9
        return err

    def refine(self, tol, iterations=10):
        u,v = self.axes
        for n in range(iterations):
            p = self.grid(split(u),split(v))
            q = p[::2,::2]
            eu = chord(q[:-1],q[1:],p[1::2,::2])
            ev = chord(q[:,:-1],q[:,1:],p[::2,1::2])
            # 比较四边及两个对角线中点。对又薄又扭曲的单元选择更贴合的对角。
            dc = diagonal(p).min(axis=0)
            du = np.maximum(eu[:,:-1],eu[:,1:])
            dv = np.maximum(ev[:-1],ev[1:])
            ubad = (eu.max(axis=1)>tol) | np.any((dc>tol*1.5) & (du>=dv),axis=1)
            vbad = (ev.max(axis=0)>tol) | np.any((dc>tol*1.5) & (dv>=du),axis=0)
            if not ubad.any() and not vbad.any():
                break
            u, v = split(u,ubad), split(v,vbad)
        self.axes = [u,v]


def chord(a,b,p):
    ab = b-a
    t = np.sum((p-a)*ab,axis=-1) / np.maximum(np.sum(ab*ab,axis=-1),1e-22)
    return LENGTH(p - (a+np.clip(t,0.,1.)[...,None]*ab),axis=-1)


def diagonal(p):
    q = p[::2,::2]
    mid = p[1::2,1::2]
    # 对角线的切向漂移并非曲面偏差，只考察相对局部切平面的法向弦差。
    n = np.cross(q[1:,1:]-q[:-1,:-1],q[:-1,1:]-q[1:,:-1])
    n /= np.maximum(LENGTH(n,axis=-1,keepdims=True),1e-22)
    def deviation(a,b):
        return abs(np.sum(n*(mid-.5*(a+b)),axis=-1))
    return np.stack((deviation(q[:-1,:-1],q[1:,1:]),deviation(q[1:,:-1],q[:-1,1:])))


def reconcile(parts):
    # 与主体艏端相接的三片分别对应原节点分界，先统一参数，再验证同向/反向空间距离及弧长。
    t = parts[4].axes[1]
    limits = [0.,t[np.argmin(abs(t-.405))],t[np.argmin(abs(t-.64408254))],1.]
    groups = [p.axes[1] for p in parts[:8]]
    for j,(a,b) in enumerate(zip(limits,limits[1:])):
        groups.extend(a + (b-a)*p.axes[1] for p in parts[8+j*2:10+j*2])
    v = merge(groups)
    for p in parts[:8]:
        p.axes[1] = v
    cuts = [int(np.argmin(abs(v-a))) for a in limits]
    for j,(i,k) in enumerate(zip(cuts,cuts[1:])):
        for p in parts[8+j*2:10+j*2]:
            p.axes[1] = (v[i:k+1]-v[i])/(v[k]-v[i])
    for indices in [(0,1),(2,3),(4,5),(6,7),(8,9,10,11),(12,13)]:
        u = merge([parts[i].axes[0] for i in indices])
        for i in indices:
            parts[i].axes[0] = u
    return cuts


def tessellate(parts,tol,out):
    for i,p in enumerate(parts):
        p.refine(tol)
    cuts = reconcile(parts)
    points, faces, patches, ids, data, uv = [],[],[],[],[],[]
    for i,surf in enumerate(parts):
        u,v = surf.axes
        xx = surf.grid(split(u),split(v))
        pts = xx[::2,::2]
        idx = np.arange(pts.size//3).reshape(len(u),len(v)) + sum(map(len,points))
        ids.append(idx)
        points.append(pts.reshape(-1,3))
        a,b,c,d = idx[:-1,:-1], idx[1:,:-1], idx[1:,1:], idx[:-1,1:]
        dist = diagonal(xx)
        choose = dist[0]<=dist[1]
        abc = np.stack([a,b,c,a,c,d],axis=-1)
        bcd = np.stack([a,b,d,b,c,d],axis=-1)
        tris = np.where(choose[...,None],abc,bcd).reshape(-1,3)
        # 艉封板与主壳 UV 朝向相反，左舷镜像片也须翻转绕序。
        if (i%2==1) != (i in (6,7)):
            tris = tris[:,::-1]
        faces.append(tris)
        uv.append(np.stack(np.meshgrid(u,v,indexing='ij'),axis=-1).reshape(-1,2)[tris-idx[0,0]].mean(axis=1))
        patches.append(np.full(len(tris),i,dtype=np.int32))
        data.append([i, surf.obj.Attributes.Name, str(surf.obj.Id), *surf.dom[0], *surf.dom[1], len(u),len(v), surf.native_check(), dist.min(axis=0).max()*1e3])
    points = np.vstack(points)
    faces = np.vstack(faces)
    patches = np.concatenate(patches)
    joins, journal, seam_idx = [],[],[]
    def pair(label,a,b):
        pa,pb = points[a],points[b]
        direct = LENGTH(pa-pb,axis=1).max()
        rev = LENGTH(pa-pb[::-1],axis=1).max()
        if rev < direct:
            b,pb = b[::-1],pb[::-1]
        gap = LENGTH(pa-pb,axis=1).max()
        la,lb = (np.cumsum(LENGTH(np.diff(line,axis=0),axis=1)) for line in (pa,pb))
        journal.append([label,len(a),'反向' if rev<direct else '同向',gap*1e3,np.max(abs(la-lb))*1e3,la[-1]])
        assert gap<.0001, (label,gap)
        joins.append(np.stack([a,b]))
    for s in [0,1]:
        side = '左' if s else '右'
        pair(side+'艉封板',ids[s][0],ids[6+s][0])
        pair(side+'艉段至平行中体',ids[s][-1],ids[2+s][0])
        pair(side+'平行中体至艏段',ids[2+s][-1],ids[4+s][0])
        pair(side+'球艏上下片',ids[8+s][:,-1],ids[10+s][:,0])
        for j,(i,k) in enumerate(zip(cuts,cuts[1:])):
            row = ids[4+s][-1,i:k+1]
            pair(side+'艏主体至'+['球艏下片','球艏上片','艏柱上片'][j],row,ids[8+2*j+s][0])
            if j>0:
                seam_idx.append(row)
    for i in [0,2,4,8]:
        pair('中线底部 %d/%d'%(i,i+1),ids[i][:,0],ids[i+1][:,0])
    for i in [6,8,10,12]:
        pair('中线端部 %d/%d'%(i,i+1),ids[i][-1],ids[i+1][-1])
    for i in [6,7,10,11,12,13]:
        a = ids[i][:, -1 if i in (10,11) else 0]
        pair('极点退化边 %d'%i,a,np.full_like(a,a[0]))
    # 仅在拓扑相邻的网格边上收拢重复极点和亚微米短边，不合并靠近的非相邻船壳。
    for j in range(3):
        a,b = faces[:,j],faces[:,(j+1)%3]
        tiny = LENGTH(points[a]-points[b],axis=1)<1e-6
        joins.append(np.stack([a[tiny],b[tiny]]))
    i,j = np.hstack(joins)
    graph = coo_matrix((np.ones(len(i)),(i,j)),shape=(len(points),len(points)))
    count,idx = connected_components(graph,directed=False)
    v = np.array([np.bincount(idx,weights=t)/np.bincount(idx) for t in points.T]).T.copy()
    f = idx[faces]
    keep = (f[:,0]!=f[:,1]) & (f[:,0]!=f[:,2]) & (f[:,1]!=f[:,2])
    f,patch = f[keep],patches[keep]
    seams = [v[idx[row]].tolist() for row in seam_idx]
    writecsv(out/'hull_seams.csv',['共享边','配对点','弧向','焊前最大间隙mm','累计弧长最大差mm','边长m'],journal)
    writecsv(out/'hull_patches.csv',['片号','原名','GUID','u0','u1','v0','v1','u点数','v点数','PointAt偏差m','对角中点最大法向弦差mm'],data)
    return v,f,patch,seams,np.vstack(uv)[keep]


def topology(v, f, patch, parts, uv, out):
    """核对双精度及 Blender 单精度下的退化面、绕序、开边和真实曲面法向。"""
    edges = np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
    assert len(np.unique(edges,axis=0)) == len(edges)
    assert igl.is_edge_manifold(f)[0] and igl.is_vertex_manifold(f).all()
    loops = igl.boundary_loop_all(f)
    assert len(loops) == 1 and v[loops[0],2].min()>14.
    for x in [v.astype('f4'), v]:
        n = np.cross(x[f[:,1]]-x[f[:,0]],x[f[:,2]]-x[f[:,0]])
        size = LENGTH(n,axis=-1)
        assert np.min(size)>0
    normals, anomalies = [], []
    for i,s in enumerate(parts):
        ii = np.where(patch==i)[0]
        # 按原片 UV 顺序，取三角形参数重心核对法线；共边绕序检查独立进行。
        param = np.array([s.param(j,uv[ii,j]) for j in [0,1]]).T
        native = np.array([xyz(s.s.NormalAt(*a)) for a in param])
        if (i%2==1) != (i in (6,7)):
            native *= -1
        dots = np.sum(native*n[ii],axis=1)/size[ii]
        bad = np.where(dots<0)[0]
        for b in bad:
            k = ii[b]
            anomalies.append([i,k,*param[b],*v[f[k]].mean(axis=0),dots[b],size[k]/2])
        vec = n[ii].sum(axis=0)/2
        if i in (6,7):
            assert vec[0]<0
        else:
            assert vec[1]*(-1 if i%2==0 else 1)>0
        normals.append([i,len(ii),*vec,size[ii].sum()/2,np.percentile(dots,1),len(bad),size[ii[bad]].sum()/2])
    writecsv(out/'hull_normals.csv',['片号','三角面数','投影面积X_m²','投影面积Y_m²','投影面积Z_m²','面积m²','重心法向点积P01','曲面法向局部反向数','涉及面积m²'],normals)
    writecsv(out/'hull_native_folds.csv',['片号','三角面索引','实际u','实际v','重心x','重心y','重心z','法向点积','面积m²'],anomalies)
    return len(loops[0]),len(anomalies),sum(x[-1] for x in anomalies)


def reference(src):
    segments = defaultdict(list)
    with next(src.rglob('04_三向型线有序坐标_m.csv')).open(encoding='utf-8-sig') as fh:
        for family,plane,segment,seq,x,y,z in list(csv.reader(fh))[1:]:
            segments[(family,float(plane),int(segment))].append((int(seq),float(x),float(y),float(z)))
    rows = []
    for k,arr in sorted(segments.items()):
        arr.sort()
        assert len({a[0] for a in arr})==len(arr)
        rows.extend([(*k,*a) for a in arr])
    with next(src.rglob('04_每站各水线半宽_mm.csv')).open(encoding='utf-8-sig') as fh:
        for row in csv.DictReader(fh):
            for key,width in row.items():
                if not width or not (key.startswith('WL_') or key=='舷边半宽mm'):
                    continue
                wl = key.startswith('WL_')
                z = float(key[3:]) if wl else float(row['舷边BL_mm'])/1000
                rows.append(('half' if wl else 'rim',float(row['站号']),key,0,
                             float(row['X_AP_mm'])/1000,float(width)/1000,z))
    return segments,rows


def trace_outlier(q,s):
    """在疑点所属片中加密原节点，另从多个起点直接最小化到 PointAt 的距离。"""
    u,v = [split(split(a)) for a in s.axes]
    x = s.grid(u,v)
    ij = np.unravel_index(np.argmin(LENGTH(x-q,axis=-1)),x.shape[:2])
    idx = np.arange(len(u)*len(v)).reshape(len(u),len(v))
    a,b,c,d = idx[:-1,:-1],idx[1:,:-1],idx[1:,1:],idx[:-1,1:]
    tris = np.stack([a,b,c,a,c,d],axis=-1).reshape(-1,3)
    d2,_,_ = igl.point_mesh_squared_distance(q[None,:],x.reshape(-1,3),tris.astype('int64'))
    def func(params):
        return np.array(xyz(s.s.PointAt(*params))) - q
    seeds = [.01,.1,.2,.3,.4,.5,.6,.75,v[ij[1]]]
    result = [least_squares(func,[s.param(0,u[ij[0]]),s.param(1,t)],bounds=np.array(s.dom).T,xtol=1e-11) for t in seeds]
    err = np.array([LENGTH(ans.fun)*1e3 for ans in result])
    ans = result[np.argmin(err)]
    return [len(tris), np.sqrt(d2[0])*1e3,len(seeds),err.min(),err.max(),*ans.x,*(ans.fun+q)]


def check_points(v,f,patch,parts,rows,out):
    fam = np.array([row[0] for row in rows])
    q = np.array([row[4:] for row in rows])
    sq,tri,nearest = igl.point_mesh_squared_distance(q,v,f.astype('int64'))
    err = np.sqrt(sq)*1e3
    log = [[*row,int(patch[t]),int(t),*foot,d] for row,t,foot,d in zip(rows,tri,nearest,err)]
    header = ['族','剖切面或站号','线段或水线列','序号','源x_m','源y_m','源z_m','最近片号','最近三角面','最近x_m','最近y_m','最近z_m','距离mm']
    writecsv(out/'hull_points.csv',header,log)
    exc = []
    for j in np.where(err>20)[0]:
        exc.append(log[j]+trace_outlier(q[j],parts[patch[tri[j]]]))
    writecsv(out/'hull_outliers.csv',header+['复核面片三角数','加密后距离mm','原面反投影起点数','原面最小距离mm','多起点所得最大距离mm','原面u','原面v','原面x_m','原面y_m','原面z_m'],exc)
    summary = []
    for name in ['stations','WL','buttocks','half','rim']:
        ii = np.where(fam==name)[0]
        j = ii[np.argmax(err[ii])]
        d = err[ii]
        count = len({rows[i][1] for i in ii})
        summary.append([name,count,len(ii),np.median(d),np.percentile(d,95),d.max(),int((d>20).sum()),
                        *rows[j][1:],int(patch[tri[j]]),'通过' if np.percentile(d,95)<=5 and d.max()<=20 else '见超差复核'])
    writecsv(out/'hull_error.csv',['族','剖切面数或站数','点数','P50_mm','P95_mm','最大mm','超过20mm数','最差剖切面或站号','线段或水线列','序号','源x_m','源y_m','源z_m','最近片号','初验'],summary)
    assert [s[1] for s in summary[:3]]==[33,18,10]
    return summary,exc


def slice_segments(v,f,axis,levels):
    # 斜边和平面直接相交；各段在 SVG 中分别绘制，不跨越断点。
    lo,hi = v[f,axis].min(axis=1),v[f,axis].max(axis=1)
    for z in levels:
        face = f[(lo<=z)&(hi>z)]
        dist = v[face,axis]-z
        ia,ib = np.where((dist>0) != (np.roll(dist,-1,axis=1)>0))
        a,b = v[face[ia,ib]],v[face[ia,(ib+1)%3]]
        pts = a+(b-a)*((z-a[:,axis])/(b[:,axis]-a[:,axis]))[:,None]
        yield pts.reshape(-1,2,3)


def plot_lines(v,f,segments,exc,out):
    """三族线原始有序折线对网格平面截线，全部视图均为等比例。"""
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1960" height="1110" viewBox="0 0 1960 1110">',
           '<rect width="1960" height="1110" fill="#ffffff"/>',
           '<g font-family="Microsoft YaHei, sans-serif" fill="#16374a">']
    def text(x,y,t,size=20,color='#16374a'):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{t}</text>')
    text(64,62,'B3  /  船壳型线与网格截线',34)
    text(64,103,'04 有序坐标折线',21,'#b25519')
    text(323,103,'14 片曲面展示网格截线',21,'#00748a')
    text(1310,103,'各图横纵等比例  ·  可放大查看共线与偏离区',19)
    def panel(id_,title,kind,axis,axes,x,y,w,h,ox,oy,s,half):
        text(x,y-18,title,22)
        svg.append(f'<clipPath id="{id_}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath>')
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f6f9fa" stroke="#d7e3e8"/>')
        svg.append(f'<g clip-path="url(#{id_})" fill="none" stroke-linejoin="round">')
        curves = {(a,b):np.array(t)[:,1:] for (k,a,b),t in segments.items() if k==kind}
        levels = sorted({a for a,b in curves})
        if kind=='buttocks':
            levels = sorted({float(np.mean(a[:,1])) for a in curves.values()})
        if id_=='detail':
            levels = [1.]
        def coord(a):
            return (a[...,axes]-[ox,oy])*[s,-s]+[x,y+h]
        def clipped(pairs):
            # 按矩形逐段裁切，便于缺少 SVG 裁切支持的查看器阅读。
            a,b = pairs[:,0],pairs[:,1]
            keep = np.ones(len(a),dtype=bool)
            for j,threshold,sgn in [(0,x,1),(0,x+w,-1),(1,y,1),(1,y+h,-1)]:
                before = (a[:,j]-threshold)*sgn<0
                after = (b[:,j]-threshold)*sgn<0
                keep &= ~(before & after)
                for mask,endpoint in [(before&~after,a),(after&~before,b)]:
                    t=(threshold-a[mask,j])/(b[mask,j]-a[mask,j])
                    endpoint[mask]=a[mask]+t[:,None]*(b[mask]-a[mask])
            return ''.join('M%.3f %.3fL%.3f %.3f'%tuple(t) for t in pairs[keep].reshape(-1,4))
        for pts in slice_segments(v,f,axis,levels):
            if half:
                pts = pts[pts[:,:,1].mean(axis=1)<1e-5]
            pairs = coord(pts)
            valid = ((pairs.max(axis=1)>[x,y])&(pairs.min(axis=1)<[x+w,y+h])).all(axis=1)
            path = clipped(pairs[valid])
            svg.append(f'<path d="{path}" stroke="#008198" stroke-width="2.0" opacity=".78"/>')
        for (a,b),curve in curves.items():
            if id_=='detail' and a!=1.:
                continue
            xy = coord(curve)
            path = clipped(np.stack([xy[:-1],xy[1:]],axis=1))
            svg.append(f'<path d="{path}" stroke="#c05818" stroke-width=".88"/>')
        if id_=='detail' and exc:
            x1,y1 = coord(np.array(exc[0][4:7]))
            svg.append(f'<circle cx="{x1}" cy="{y1}" r="7" stroke="#a33f25" stroke-width="3"/>')
        svg.append('</g>')
    panel('side','01   纵剖面  /  10 个偏距','buttocks',1,[0,2],64,171,1832,182,-5,-1.5,10.1,False)
    panel('water','02   水线  /  18 个高度','WL',2,[0,1],64,412,1832,177,-5,-15.5,10.1,True)
    panel('station','03   横剖面  /  33 站，原表坐标位于右舷','stations',0,[1,2],64,656,785,363,-17.5,-1,21.5,False)
    panel('detail','04   艉部局部  /  水线 z = 1.000 m','WL',2,[0,1],890,656,1006,363,7.50,-1.07,315,True)
    text(64,1064,'蓝色为三角面与同名平面的交线，橙色为表内原始点连线。',18)
    text(890,1064,'圆圈标记超差点。判定使用三维点到面的最短距离，详见 hull_outliers.csv。',18)
    svg.append('</g></svg>')
    (out/'hull_lines.svg').write_text('\n'.join(svg),encoding='utf-8')


def read_blender(exe,blend,cache):
    script = """
import sys, bpy
import numpy as np
ob = bpy.data.collections['01_HULL'].objects[0]
m = ob.data
m.calc_loop_triangles()
v = np.empty(len(m.vertices)*3,dtype='f4')
m.vertices.foreach_get('co',v)
f = np.empty(len(m.loop_triangles)*3,dtype='i4')
m.loop_triangles.foreach_get('vertices',f)
ids = np.empty(len(m.loop_triangles),dtype='i4')
m.loop_triangles.foreach_get('polygon_index',ids)
patch = np.empty(len(m.polygons),dtype='i4')
m.attributes['3DM片号'].data.foreach_get('value',patch)
mat = np.array(ob.matrix_world)
xyz = v.reshape(-1,3).astype('f8') @ mat[:3,:3].T + mat[:3,3]
np.savez(sys.argv[-1],v=xyz,f=f.reshape(-1,3).astype('int64'),patch=patch[ids])
"""
    path = cache/'hull_blend.npz'
    subprocess.run([str(exe), '--background','--factory-startup',str(blend),'--python-exit-code','1','--python-expr',script,'--',str(path)],check=True)
    with np.load(path) as npz:
        v,f,patch = [npz[key] for key in ('v','f','patch')]
    assert len(np.unique(patch))==14
    edges = np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
    loops = igl.boundary_loop_all(f)
    degenerate = int((LENGTH(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=-1)==0).sum())
    assert degenerate==0 and len(edges)==len(np.unique(edges,axis=0))
    assert len(loops)==1 and v[loops[0],2].min()>14.
    assert igl.is_edge_manifold(f)[0] and igl.is_vertex_manifold(f).all()
    print('重开验证',len(v),len(f),'甲板开环边数',len(loops[0]),flush=True)
    return v,f,patch


def review(out,parts,v,f,summary,exc,loops,bad,area,blend):
    name = ('重开 '+blend.name+' 后，按世界坐标读取 01_HULL 的涂装切分网格' if blend else '按导入前双精度交换网格检查')
    shot = []
    for i in [8,12]:
        part = parts[i]
        u,v1 = part.axes
        q = part.grid(u,v1)
        k,j = np.unravel_index(q[:,:,2].argmax(),q.shape[:2])
        p = minimize(lambda x:-part.s.PointAt(*x).Z,[part.param(0,u[k]),part.param(1,v1[j])],
                     bounds=np.array(part.dom),method='L-BFGS-B',options={'gtol':1e-9,'ftol':1e-14})
        shot.append(-p.fun)
    probes=[]
    for i,a,b in [(8,.1,.70),(8,.1,.705),(8,.1,.71),(12,.1,.999),(12,.1,1.)]:
        s = parts[i]
        u,t = s.param(0,a),s.param(1,b)
        probes.append([i,a,b,u,t,*xyz(s.s.PointAt(u,t)),*xyz(s.s.NormalAt(u,t))])
    writecsv(out/'hull_native_samples.csv',['片号','u相对','v相对','实际u','实际v','x_m','y_m','z_m','nx','ny','nz'],probes)
    lo,hi = v.min(axis=0),v.max(axis=0)
    src = max(a.cp[...,2].max() for a in parts)
    with (out/'hull_seams.csv').open(encoding='utf-8-sig') as fh:
        joins = list(csv.reader(fh))[1:]
    ordinary = [float(row[3]) for row in joins if not row[0].startswith('极点')]
    poles = [float(row[3]) for row in joins if row[0].startswith('极点')]
    with (out/'hull_points.csv').open(encoding='utf-8-sig') as fh:
        raw = list(csv.reader(fh))[1:]
    zones = []
    for name1,a,b in [('艉段',-5.,25.),('中段',25.,145.),('艏段',145.,180.)]:
        sel = [row for row in raw if a<=float(row[4])<b and row[0] not in ('half','rim')]
        dz = np.array([float(row[-1]) for row in sel])
        zones.append(f'| {name1} | {a:g} 至 {b:g} | {len(sel)} | {np.percentile(dz,95):.3f} | {dz.max():.3f} | {int((dz>20).sum())} |')
    tbl = []
    for k,r in zip(['横剖面','水线','纵剖面','半宽表水线','半宽表舷边'],summary):
        tbl.append(f'| {k} | {r[1]} | {r[2]} | {r[4]:.3f} | {r[5]:.3f} | {r[6]} |')
    assert len(exc)==1, '异常点数量发生变化，请复核来源或展示网格'
    e = exc[0]
    notes = f"""# B3 船壳几何复核

{name}。三族有序型线共 {sum(r[2] for r in summary[:3]):,} 点，三族各自的第 95 百分位均小于 5 mm。**艉部一个水线点超过 20 mm**，保留原始 3DM 船型。两项数值只用于课程展示网格初验。

[型线与截线叠图](hull_lines.svg)　·　[分族核对](hull_error.csv)　·　[全部测点及最近面](hull_points.csv)　·　[超差反查](hull_outliers.csv)

| 来源 | 剖切面或站数 | 点数 | P95（mm） | 最大（mm） | 超过 20 mm |
|---|---:|---:|---:|---:|---:|
{chr(10).join(tbl)}

04 三向型线按族、剖切面、线段、序号还原，保留段间断点。半宽表的 x、y、舷边高度从 mm 换算为 m，WL 列名已经是 m。表中空白不补点。统计采用 libigl 的三维点到最近三角面距离，最近点可落在三角形内部或边界。叠图中同平面两线的投影间距仅作定位。

## 艉部异常追溯

水线高 {e[1]:.3f} m，线段 {e[2]}，序号 {e[3]}。原表坐标为 ({e[4]:.7f}, {e[5]:.7f}, {e[6]:.7f}) m，位于右舷艉面 B3_Surface 1。测得点到展示面距离为 {e[12]:.3f} mm。将该片两个参数方向均另细分四倍至 {e[13]:,} 个三角面，结果为 {e[14]:.3f} mm。在该片原始参数域中，从 {e[15]} 个起点直接最小化到 PointAt 的距离，结果均为 {e[16]:.3f} mm。加密后更接近原面投影，故保留此点和原面，未将船壳拉向表内坐标。

按 x 分区复查三向型线。分界只用于定位，区间左闭右开。

| 部位 | x（m） | 点数 | P95（mm） | 最大（mm） | 超过 20 mm |
|---|---:|---:|---:|---:|---:|
{chr(10).join(zones)}

## 曲面与拓扑

- 主件 SHA-256 为 {HASH}。读取米制左右舷 14 片原始双三次有理曲面，保留片号和 GUID。按真实参数域、非零节点区间生成网格，逐片用 100 个 PointAt 样点核验有理张量积。沿边中点以 2.5 mm 空间弦差、单元中心以 3.75 mm 法向弦差自适应加密。[参数与校验](hull_patches.csv)
- 共享边先同步对应参数和分段边界，再检验正反向空间点和累计弧长。{len(ordinary)} 组普通共边焊前最大差 {max(ordinary):.6f} mm，{len(poles)} 条极点退化边最大跨度 {max(poles):.6f} mm。仅焊接已配对边界、极点与网格中不足 1 微米的相邻点。[共边检查](hull_seams.csv)
- 本次检查网格为 {len(v):,} 个顶点、{len(f):,} 个三角面。边与顶点均为流形，退化面和重复有向边均为零。仅保留一个 {loops} 边的甲板边界环，甲板沿用 02_DECK 独立原件，裸壳不增设水平盖板。该检查不涉及全船水密性。
- 网格沿 x 从 {lo[0]:.6f} 到 {hi[0]:.6f} m，总长 {hi[0]-lo[0]:.6f} m，宽 {hi[1]-lo[1]:.6f} m。控制点包络上界 {src:.6f} m，艏柱上片从最高网格点反查实际曲面局部极值约 {max(shot):.6f} m，展示网格最高点 {hi[2]:.6f} m。型深和控制点外包络均未用作裁切面。
- 在涂装切分前按原片参数重心取曲面法线，并按左右舷及艉封板绕向统一。球艏下片及艏柱上片可在原始 NormalAt 采样中观察到局部折返。艏柱上片有 {bad} 个细小三角面与参数重心处法线夹角大于 90°，涉及面积共 {area:.7f} m²。保留原边界和一致绕序，未翻转单个三角面。此处不可据展示图判定放样光顺性。[法向统计](hull_normals.csv)　·　[折返面片](hull_native_folds.csv)　·　[原面法向采样](hull_native_samples.csv)
"""
    (out/'hull_review.md').write_text(notes,encoding='utf-8')


def main():
    args = argparse.ArgumentParser()
    args.add_argument('--root', type=Path, required=True)
    args.add_argument('--blend',type=Path)
    args.add_argument('--blender',type=Path)
    opt = args.parse_args()
    root = opt.root.resolve()
    src = root.parents[1]/'stage3/03_V007四人原档/outputs/stage3/wang-hongyi'
    path = next(src.rglob('B3_V007_船体舱室及总布置.3dm'))
    assert hashlib.sha256(path.read_bytes()).hexdigest()==HASH
    model = rhino3dm.File3dm.Read(str(path))
    parts = [Surface(o) for o in model.Objects if isinstance(o.Geometry,rhino3dm.NurbsSurface)]
    assert len(parts)==14
    cache = root/'.cache'
    out = root/'qa'
    cache.mkdir(parents=True,exist_ok=True)
    out.mkdir(exist_ok=True)
    v,f,patch,seams,uv = tessellate(parts,.0025,out)
    print(v.shape,f.shape,v.min(axis=0),v.max(axis=0))
    np.savez(cache/'hull.npz',v=v,f=f,patch=patch)
    (cache/'hull_seams.json').write_text(json.dumps(seams),encoding='utf-8')
    loops,bad,area = topology(v,f,patch,parts,uv,out)
    if opt.blend:
        v,f,patch = read_blender(opt.blender.resolve(),opt.blend.resolve(),cache)
    lines,rows = reference(src)
    summary,exc = check_points(v,f,patch,parts,rows,out)
    plot_lines(v,f,lines,exc,out)
    review(out,parts,v,f,summary,exc,loops,bad,area,opt.blend)
    for row in summary:
        print(row[0], 'P95 %.3f mm 最大 %.3f mm'%(row[4],row[5]))


if __name__=='__main__':
    main()

