// 33,500 DWT course exercise. Exact surface integrals below an inclined liquid plane.
// Positive trim by stern, y to port. Separate tanks. No operating or approval data.
using System;
using System.IO;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using System.Diagnostics;

struct V {
    public double x,y,z;
    public V(double a,double b,double c){x=a;y=b;z=c;}
    public V(BinaryReader f){x=f.ReadDouble();y=f.ReadDouble();z=f.ReadDouble();}
    public double Get(int i){return i==0?x:i==1?y:z;}
    public double Dot(V r){return x*r.x+y*r.y+z*r.z;}
    public V Cross(V r){return new V(y*r.z-z*r.y,z*r.x-x*r.z,x*r.y-y*r.x);}
    public static V operator +(V a,V b){return new V(a.x+b.x,a.y+b.y,a.z+b.z);}
    public static V operator -(V a,V b){return new V(a.x-b.x,a.y-b.y,a.z-b.z);}
    public static V operator *(V a,double q){return new V(a.x*q,a.y*q,a.z*q);}
    public V Mirror(){return new V(x,-y,z);}
    public override string ToString(){return x.ToString("R")+","+y.ToString("R")+","+z.ToString("R");}
}
struct Ext {
    public V lo,hi;
    public Ext(V p){lo=hi=p;}
    public void Add(V p){
        lo.x=Math.Min(p.x,lo.x);lo.y=Math.Min(p.y,lo.y);lo.z=Math.Min(p.z,lo.z);
        hi.x=Math.Max(p.x,hi.x);hi.y=Math.Max(p.y,hi.y);hi.z=Math.Max(p.z,hi.z);
    }
    public void Range(V n,out double a,out double b){
        a=(n.x>=0?lo.x:hi.x)*n.x+(n.y>=0?lo.y:hi.y)*n.y+(n.z>=0?lo.z:hi.z)*n.z;
        b=(n.x>=0?hi.x:lo.x)*n.x+(n.y>=0?hi.y:lo.y)*n.y+(n.z>=0?hi.z:lo.z)*n.z;
    }
}
struct Tri {
    public V a,b,c;
    public Tri(BinaryReader f){a=new V(f);b=new V(f);c=new V(f);}
    public double Key(int i){return a.Get(i)+b.Get(i)+c.Get(i);}
    public void Shift(V z){a-=z;b-=z;c-=z;}
}
struct Value {
    public double v,dv;
    public V m;
    public V Centre(){return m*(1/v);}
    public void Add(Value b){m+=b.m;v+=b.v;dv+=b.dv;}
    // Divergence theorem with W=(0,sin,cos), p=n.r-h, n.W=1.
    // V=int p W.dA, M=int (r p-W p^2/2) W.dA. p=0 on surface.
    public void Face(V a,V b,V c,double da,double db,double dc,V W,double sign){
        V norm=(b-a).Cross(c-a);
        double S=norm.Dot(W)*.5*sign;
        double psum=da+db+dc;
        v+=S*psum/3;dv-=S;
        m+=((a+b+c)*psum+(a*da+b*db+c*dc)-W*((psum*psum+da*da+db*db+dc*dc)*.5))*(S/12);
    }
    public void Clip(ref Tri u,V n,V W,double h){
        double da=n.Dot(u.a)-h, db=n.Dot(u.b)-h, dc=n.Dot(u.c)-h;
        int k=(da<=0?1:0)+(db<=0?1:0)+(dc<=0?1:0);
        if(k==0)return;
        if(k>=2)Face(u.a,u.b,u.c,da,db,dc,W,1);
        if(k==3)return;
        V a,b,c;
        double xa,xb,xc;
        bool inOne=k==1;
        if((da<=0)==inOne){a=u.a;b=u.b;c=u.c;xa=da;xb=db;xc=dc;}
        else if((db<=0)==inOne){a=u.b;b=u.c;c=u.a;xa=db;xb=dc;xc=da;}
        else{a=u.c;b=u.a;c=u.b;xa=dc;xb=da;xc=db;}
        V g=a+(b-a)*(xa/(xa-xb)),j=a+(c-a)*(xa/(xa-xc));
        Face(a,g,j,xa,0,0,W,inOne?1:-1);
    }
}
// Integrated moments up to order two for a subtree entirely below the liquid plane.
struct Integral {
    public double ar;
    public V sum,rx,ry,rz;
    public void Add(Integral r){ar+=r.ar;sum+=r.sum;rx+=r.rx;ry+=r.ry;rz+=r.rz;}
    public void Acc(double k,V a,V b,V c){
        V s=a+b+c;
        ar+=k;sum+=s*(k/3);
        rx+=(s*s.x+a*a.x+b*b.x+c*c.x)*(k/12);
        ry+=(s*s.y+a*a.y+b*b.y+c*c.y)*(k/12);
        rz+=(s*s.z+a*a.z+b*b.z+c*c.z)*(k/12);
    }
    public void Total(ref Value x,V n,V W,double h,double k){
        if(k==0)return;
        double u=sum.Dot(n)-ar*h;
        V t=rx*n.x+ry*n.y+rz*n.z-sum*h;
        x.v+=u*k;x.dv-=ar*k;
        x.m+=(t-W*(.5*(t.Dot(n)-h*u)))*k;
    }
}
class Node {
    int first,last;
    Node left,right;
    Integral y,z;
    public Ext box;
    public Node(Tri[] list,int a,int b,int depth){
        first=a;last=b;box=new Ext(list[a].a);
        for(int i=a;i<b;++i){box.Add(list[i].a);box.Add(list[i].b);box.Add(list[i].c);}
        if(b-a>30 && depth<36){
            V r=box.hi-box.lo;
            int axis=(r.x>=r.y && r.x>=r.z)?0:r.y>=r.z?1:2;
            double g=(box.lo.Get(axis)+box.hi.Get(axis))*1.5;
            int cut=a;
            for(int k=a;k<b;k++)if(list[k].Key(axis)<g){
                if(cut!=k){Tri sw=list[k];list[k]=list[cut];list[cut]=sw;}cut++;
            }
            if(cut==a || cut==b)cut=a+(b-a)/2;
            left=new Node(list,a,cut,depth+1);right=new Node(list,cut,b,depth+1);
            y=left.y; y.Add(right.y);z=left.z;z.Add(right.z);
        }else{
            for(int k=a;k<b;++k){
                Tri t=list[k];
                V w=(t.b-t.a).Cross(t.c-t.a)*.5;
                y.Acc(w.y,t.a,t.b,t.c);z.Acc(w.z,t.a,t.b,t.c);
            }
        }
    }
    public void Sub(ref Value value,Tri[] list,V n,V W,double h){
        double a,b;box.Range(n,out a,out b);
        if(h<a)return;
        if(h>=b){
            y.Total(ref value,n,W,h,W.y);
            z.Total(ref value,n,W,h,W.z);
        }else if(left!=null){
            left.Sub(ref value,list,n,W,h);right.Sub(ref value,list,n,W,h);
        }else{
            for(int k=first;k<last;++k)value.Clip(ref list[k],n,W,h);
        }
    }
}
class Space {
    public string id;
    public bool mirror;
    public V origin;
    public Tri[] faces;
    public Node root;
    public static string Str(BinaryReader f){return Encoding.ASCII.GetString(f.ReadBytes(f.ReadInt32()));}
    public static Dictionary<string,Space> Load(string file){
        Dictionary<string,Space> res=new Dictionary<string,Space>();
        using(BinaryReader r=new BinaryReader(File.OpenRead(file))){
            int count=r.ReadInt32();
            for(int j=0;j<count;++j){Space a=new Space(r);res.Add(a.id,a);}
            if(r.BaseStream.Position!=r.BaseStream.Length)throw new Exception("length");
        }
        return res;
    }
    public Space(BinaryReader f){
        id=Str(f);mirror=f.ReadInt32()==1;
        int nt=f.ReadInt32();
        faces=new Tri[nt];Ext ext=new Ext();
        for(int i=0;i<nt;++i){
            faces[i]=new Tri(f);
            if(i==0)ext=new Ext(faces[i].a);
            ext.Add(faces[i].a);ext.Add(faces[i].b);ext.Add(faces[i].c);
        }
        origin=(ext.lo+ext.hi)*.5;
        if(mirror)origin.y=0;
        for(int i=0;i<nt;++i)faces[i].Shift(origin);
        root=new Node(faces,0,nt,0);
    }
    public Value At(V n,V W,double h){
        Value a=new Value();
        root.Sub(ref a,faces,n,W,h);
        if(mirror){
            Value b=new Value();root.Sub(ref b,faces,n.Mirror(),W.Mirror(),h);
            b.m.y=-b.m.y;a.Add(b);
        }
        a.m+=origin*a.v;
        return a;
    }
    public Value Solve(V n,V W,double target,ref double h,out int its){
        double lo,hi;root.box.Range(n,out lo,out hi);
        if(mirror){
            double l,r;root.box.Range(n.Mirror(),out l,out r);lo=Math.Min(lo,l);hi=Math.Max(hi,r);
        }
        if(!(h>lo && h<hi))h=(lo+hi)/2;
        Value area=new Value();
        for(its=0;its<54;++its){
            area=At(n,W,h);
            double d=area.v-target;
            if(Math.Abs(d)<Math.Max(target*2e-11,1e-9))return area;
            if(d>0)hi=h;else lo=h;
            double fresh=h-d/area.dv;
            h=(area.dv>1e-10 && fresh>lo && fresh<hi)?fresh:(lo+hi)*.5;
        }
        throw new Exception(id+" volume failed at "+h+" -> "+area.v+" vs "+target);
    }
}

class Tank {
 public Space shape;
 public double mass,gross,physical,fsm,rest,level;
 public V home,p;
 public int iterations;
 public double err,aw;
 public Tank(BinaryReader r,Dictionary<string,Space> spaces){
    shape=spaces[Space.Str(r)];mass=r.ReadDouble();gross=r.ReadDouble();physical=r.ReadDouble();home=new V(r);fsm=r.ReadDouble();
    rest=r.ReadDouble();level=rest-shape.origin.z;
 }
 public V Update(V n,V w,int mode){
    double target=mode==2?physical:gross;
    Value q=shape.Solve(n,w,target,ref level,out iterations);
    p=q.Centre();err=q.v-target;aw=q.dv;return (p-home)*mass;
 }
}
class Vessel {
 public static double water=1.025; // external density only, t/m3
 public Space shell;
 public Tank[] tanks;
 public double wt,L,MID,stat,deg,cos,sin,trim,mid,resid_mass,resid_BG,gz,AWP,vcg,surfErr;
 public int mode,calls;
 public V G0,G,Bc;
 public double[,] seeds;
 public double lastTrim;
 public Vessel(string file,Space hull,Dictionary<string,Space> rooms){
    shell=hull;
    using(BinaryReader r=new BinaryReader(File.OpenRead(file))){
        wt=r.ReadDouble();L=r.ReadDouble();MID=r.ReadDouble();G0=new V(r);stat=r.ReadDouble();
        tanks=new Tank[r.ReadInt32()];
        for(int i=0;i<tanks.Length;i++)tanks[i]=new Tank(r,rooms);
        int count=r.ReadInt32();seeds=new double[count,4];
        for(int i=0;i<count;i++)for(int j=0;j<4;j++)seeds[i,j]=r.ReadDouble();
        if(r.BaseStream.Length!=r.BaseStream.Position)throw new Exception("Extra data");
    }
 }
 public double Balance(double t){
    ++calls;
    V n=new V(t/L,sin,cos),w=new V(0,sin,cos);
    double h=mid+(MID-shell.origin.x)*n.x-shell.origin.z*cos;
    int it;Value m=shell.Solve(n,w,wt/Vessel.water,ref h,out it);
    mid=h-(MID-shell.origin.x)*n.x+shell.origin.z*cos;
    resid_mass=m.v*Vessel.water-wt;
    Bc=m.Centre();AWP=m.dv;trim=t;surfErr=0;
    V diff=new V();
    if(mode!=0){
        for(int i=0;i<tanks.Length;i++){
            diff+=tanks[i].Update(n,w,mode);
            surfErr=Math.Max(surfErr,Math.Abs(tanks[i].err));
        }
    }
    G=G0+diff*(1/wt);
    vcg=G.Dot(w);
    resid_BG=Bc.x-G.x-n.x*(Bc.Dot(w)-vcg);
    gz=(G.y-Bc.y)*cos-(G.z-Bc.z+(mode==0?stat/wt:0))*sin;
    return resid_BG;
 }
 public void Solve(double q,double initial,double t){
    deg=q;
    cos=Math.Cos(Math.PI*q/180);sin=Math.Sin(Math.PI*q/180);
    mid=initial;calls=0;
    double old=Balance(t);
    if(Math.Abs(old)>1.0e-8){
        double t2=t+.002;
        double val=Balance(t2);
        for(int j=0;j<25 && Math.Abs(val)>1.0e-8;j++){
            double step=-(t2-t)*val/(val-old);
            if(Double.IsNaN(step)||Double.IsInfinity(step))throw new Exception("trim step");
            old=val;t=t2;t2+=Math.Max(-1.0,Math.Min(1.0,step));
            val=Balance(t2);
        }
    }
    if(Math.Abs(resid_BG)>1.0e-7 || Math.Abs(resid_mass)>1.0e-5 || double.IsNaN(gz))throw new Exception("Floating equilibrium failed: "+q+" "+resid_BG+" "+resid_mass);
    lastTrim=trim;
 }
 public void Run(string folder,string label,int method,int skip,int trace){
    mode=method;
    using(StreamWriter f=new StreamWriter(Path.Combine(folder,label+".csv"),false,new UTF8Encoding(false)))
    using(StreamWriter t=new StreamWriter(Path.Combine(folder,label+"_tanks.csv"),false,new UTF8Encoding(false))){
        f.WriteLine("angle,mid,trim,AP,FP,GZ,res_mass,res_BG,LCG,TCG,KG,LCB,TCB,KB,aw,iter,gz_orig,max_vol_error");
        t.WriteLine("angle,name,mass,plane_constant,mx,my,mz,dmx,dmy,dmz,relief_tm,waterplane,vol_error");
        int count=0;
        for(int i=0;i<seeds.GetLength(0);i++){
            double a=seeds[i,0];
            if(skip!=0 && Math.Abs(a)>.5001 && Math.Abs(a)%skip!=0)continue;
            Solve(a,seeds[i,1],seeds[i,2]);
            f.WriteLine("{0:R},{1:R},{2:R},{3:R},{4:R},{5:R},{6:R},{7:R},{8},{9},{10:R},{11},{12:R},{13:R}",a,mid,trim,mid+trim/2,mid-trim/2,gz,resid_mass,resid_BG,G,Bc,AWP,calls,seeds[i,3],surfErr);
            if(mode!=0 && (trace==1 || Math.Abs(a)%10==0 || Math.Abs(a)<=.251)){
                V n=new V(trim/L,sin,cos);
                foreach(Tank tk in tanks){
                    V dm=(tk.p-tk.home)*tk.mass;
                    t.WriteLine("{0:R},{1},{2:R},{3:R},{4},{5},{6:R},{7:R},{8:R}",a,tk.shape.id,tk.mass,tk.level+n.Dot(tk.shape.origin),tk.p,dm,dm.z*sin-dm.y*cos,tk.aw,tk.err);
                }
            }
            if((count++%25)==0){
                Console.WriteLine("{0} {1}  T={2:F5} trim={3:F5}  GZ={4:F6}  iter={5}",label,deg,mid,trim,gz,calls);f.Flush();t.Flush();
            }
        }
    }
 }
 static void Main(string[] args){
    System.Threading.Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
    string p=args[0];
    Stopwatch sw=Stopwatch.StartNew();
    var spaces=Space.Load(Path.Combine(p,"tanks.dat"));
    var hull=Space.Load(Path.Combine(p,"hull"+args[1]+".dat"))["hull"];
    Console.WriteLine("Prepared {0} tanks and {1} triangles of hull in {2:F2} s",spaces.Count,hull.faces.Length,sw.Elapsed.TotalSeconds);
    int mode=int.Parse(args[2]),skip=int.Parse(args[3]),trace=int.Parse(args[4]);
    for(int i=5;i<args.Length;i++){
        Vessel b=new Vessel(Path.Combine(p,"case"+args[i]+".dat"),hull,spaces);
        string prefix="n"+args[1]+"m"+mode+"c"+args[i]+"s"+skip;
        b.Run(p,prefix,mode,skip,trace);
        Console.WriteLine("Complete {0} at {1:F2} s",prefix,sw.Elapsed.TotalSeconds);
    }
 }
}
