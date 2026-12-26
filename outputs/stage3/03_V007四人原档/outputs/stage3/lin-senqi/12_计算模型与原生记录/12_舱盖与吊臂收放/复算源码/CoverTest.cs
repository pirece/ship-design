using System;
using System.IO;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
// B3 V007, fixed-moment intact hull. Port attitude sensitivity. Source: independent publicwet.cs
class CoverTest{
 static double F(string s){return double.Parse(s,CultureInfo.InvariantCulture);}
 static void Main(string[] a){
  System.Threading.Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
  var shell=Space.Load(Path.Combine(a[0],"hull"+a[2]+".dat"))["hull"];
  var spaces=new Dictionary<string,Space>();
  var ss=new Vessel(Path.Combine(a[1],"ref.bin"),shell,spaces);
  ss.mode=0;
  int num=0;double maxErr=0;
  using(var f=new StreamWriter(Path.Combine(a[1],"sol"+a[2]+".csv"),false,new UTF8Encoding(false))){
   f.WriteLine("id,step,gm,heel,AP,FP,trim,mid,gz,res_m,res_x,f0,kb,v_mid,v_trim,vAP,vFP");
   foreach(var line in File.ReadAllLines(Path.Combine(a[1],"input.txt"))){
    string[] vals=line.Split(' ');
    ss.wt=F(vals[1]);ss.G0=new V(F(vals[2]),F(vals[3]),F(vals[4]));ss.stat=F(vals[5]);
    double m=F(vals[6]),t=F(vals[7]);
    ss.Solve(0,m,t);double g0=ss.gz,mid=ss.mid,t0=ss.trim;
    if(Math.Abs(g0-ss.G0.y)>1e-8)throw new Exception("sign");
    ss.Solve(.25,mid,t0);double gm=(ss.gz-g0)/(.25*Math.PI/180.0);
    if(gm<=1e-6)throw new Exception("no gm");
    double k=-g0/gm*180/Math.PI;
    int i=0;
    for(i=0;i<12;++i){
       ss.Solve(k,ss.mid,ss.trim);
       if(Math.Abs(ss.gz)<1e-9)break;
       k-=ss.gz/gm*180/Math.PI;
       if(Math.Abs(k)>6)throw new Exception("heel "+k);
    }
    if(i>=12||double.IsNaN(k)||Math.Abs(ss.gz)>1e-8)throw new Exception("Heel failed");
    maxErr=Math.Max(maxErr,Math.Abs(ss.gz));num++;
    f.Write(vals[0]+","+(i+1));
    foreach(double x in new double[]{gm,k,ss.mid+ss.trim/2,ss.mid-ss.trim/2,ss.trim,ss.mid,ss.gz,ss.resid_mass,ss.resid_BG,g0,ss.Bc.z,mid,t0,mid+t0/2,mid-t0/2})
       f.Write(","+x.ToString("R"));
    f.WriteLine();
   }
  }
  Console.WriteLine("grid {0} cases {1} max GZ {2}",a[2],num,maxErr);
 }
}