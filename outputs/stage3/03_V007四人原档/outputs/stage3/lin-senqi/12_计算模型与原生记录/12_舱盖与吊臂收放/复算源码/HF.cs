using System;
using System.IO;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using System.Diagnostics;
class HF {
 static void Main(string[] a){
   System.Threading.Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
   var spaces=new Dictionary<string,Space>();
   var hull=Space.Load(Path.Combine(a[0],"hull"+a[2]+".dat"))["hull"];
   var timer=Stopwatch.StartNew();
   for(int j=3;j<a.Length;j++){
      var b=new Vessel(Path.Combine(a[1],"case"+a[j]+".dat"),hull,spaces);
      var label="gz"+a[j]+"m"+a[2];
      b.Run(a[1],label,0,0,0);
      Console.WriteLine("Finished {0} in {1:F1}",a[j],timer.Elapsed.TotalSeconds);
   }
 }
}