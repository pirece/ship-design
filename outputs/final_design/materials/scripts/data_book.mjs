// 本脚本由 data.py 在临时目录调用，仅使用运行时提供的表格工具。
import fs from 'node:fs/promises';
import assert from 'node:assert/strict';
import { Workbook, SpreadsheetFile, FileBlob } from '@oai/artifact-tool';

const cfg=JSON.parse(await fs.readFile('sheets.json','utf8'));
const family='Helvetica Neue', navy='#183957', red='#A31C35', ink='#172F42', steel='#466577', pale='#E6F0F6';
const wb=Workbook.create({defaultFont:family});
const sheets=cfg.map(t=>wb.worksheets.add(t.name));
const col=i=>String.fromCharCode(i+66);
const amt=f=>f==='%'?'0.00%':f==='e'?'0.00E+00':Number(f)===0?'#,##0':'#,##0.'+'0'.repeat(Number(f));
const length=s=>[...String(s)].reduce((v,c)=>v+(c.charCodeAt(0)>255?2.22:1.05),0);
const font=(color,bold=false,size=10)=>({name:family,size,color,bold});
for (const [id,t] of cfg.entries()){
  const s=sheets[id], end=t.rows.length+6, n=t.headers.length, last=col(n-1);
  const r=a=>s.getRange(a), rng=(a,b)=>s.getRange('B'+a+':'+last+b);
  s.showGridLines=false;
  s.tabColor=id===0?red:id<12?navy:id===cfg.length-1?steel:'#93ACBF';
  if(end>24){s.freezePanes.freezeRows(6);s.freezePanes.freezeColumns(2);}
  r('A1:A'+end).format.columnWidth=2;
  r('A1').format.rowHeight=6;
  rng(2,end).format.font=font(ink);
  rng(2,end).format.verticalAlignment='center';
  r('A6').values=[['x']];
  r('A6').format.font=font('#BAC9D5');
  r('B2').values=[[t.title]];
  r('B2').format.font=font(navy,true,14);
  rng(2,2).format.rowHeight=30;
  rng(2,2).format.borders={bottom:{style:'thin',color:'#A9BDC9'}};
  r('B3').values=[[t.name]];
  r('B3').format.font=font(red,true);
  rng(3,3).format.rowHeight=20;
  rng(4,4).format.rowHeight=6;
  r('B5').values=[[t.note]];
  r('B5').format.font=font(steel);
  rng(5,5).format.rowHeight=25;
  rng(6,6).values=[t.headers];
  rng(7,end).values=t.rows.map(row=>row.map(value=>value==='True'?'是':value==='False'?'否':value));
  const native=t.rows.length>20 && !Object.keys(t.formulas).length;
  if(native){
    const table=s.tables.add('B6:'+last+end,true,'ShipRecords'+String(id+1));
    table.showFilterButton=true;
    table.style='TableStyleLight1';
  }
  rng(6,6).format.fill=navy;
  rng(6,6).format.font=font('#FFFFFF',true);
  rng(6,6).format.wrapText=true;
  rng(6,6).format.horizontalAlignment='center';
  rng(6,6).format.rowHeight=30;
  rng(6,6).format.borders={insideVertical:{style:'thin',color:'#FFFFFF'}};
  rng(7,end).format.rowHeight=20;
  const widths=[];
  for (let j=0;j<n;j++){
    const f=t.formats[j];
    const width=t.widths?.[j]??Math.max(j===0?17:12,length(t.headers[j])+(native?6:3),f==='-'?Math.min(66,Math.max(...t.rows.map(row=>length(row[j]??'')))+4):Math.max(15,10+Number(f==='%'?2:f==='e'?6:f)));
    widths.push(width);
    const block=r(col(j)+'7:'+col(j)+end);
    block.format.columnWidth=width;
    const central=['单位','源行','稳性源行','六项均达到','最低功率初筛','结果','控制开口','风口','复核意见'].includes(t.headers[j]);
    block.format.horizontalAlignment=central?'center':f==='-'?'left':'right';
    if(f!=='-')block.setNumberFormat(amt(f));
    if(f==='-'&&t.rows.some(row=>length(row[j]??'')>width-3))block.format.wrapText=true;
  }
  for(const [i,row] of t.rows.entries()){
    const pos=i+7;
    const lines=Math.max(...row.map((x,k)=>t.formats[k]==='-'?Math.ceil(length(x??'')/(widths[k]-3)):1));
    if(lines>1)rng(pos,pos).format.rowHeight=lines*18;
    if(!native && i%2===1)rng(pos,pos).format.fill='#F2F7FA';
  }
  if(id===0){
    r('C7:C25').format.font=font(navy,true);
    for(const k of [9,15,18,24]){
      r('C'+k).format.font=font(red,true);
    }
    for(const k of [7,13,17,22,24]){
      rng(k,k).format.borders={top:{style:'thin',color:'#BBCCDA'}};
    }
  }
  if(t.name==='船型参数'){
    r('C7').setNumberFormat('#,##0.0');
    r('C8').setNumberFormat('#,##0');
    r('C10:C12').setNumberFormat('#,##0.0000');
    r('C13').setNumberFormat('#,##0.000');
    r('C19:C22').setNumberFormat('#,##0.00');
  }
  if(t.name==='航程比较')r('H7:H9').format.horizontalAlignment='center';
  if(t.name==='五舱配货'){
    rng(12,12).format.fill=pale;
    rng(12,12).format.font=font(navy,true);
    r('I7:J11').format.fill='#FFF5DB';
  }
  if(t.name==='造价估算'){
    rng(23,25).format.fill=pale;
    rng(23,25).format.font=font(navy,true);
    r('E8:E20').setNumberFormat('#,##0');
    r('E21:E22').setNumberFormat('0.0%');
    r('G25').setNumberFormat('#,##0');
    r('G6').values=[['金额或折算值']];
  }
  if(t.name==='能效计算'){
    r('C7').setNumberFormat('#,##0');
    r('C8:C9').setNumberFormat('0.00');
    r('C10:C11').setNumberFormat('#,##0.0');
    r('C12:C13').setNumberFormat('0.000');
    r('C14').setNumberFormat('#,##0');
    r('C16').setNumberFormat('#,##0.00');
    r('C17').setNumberFormat('0.000');
    r('C18').setNumberFormat('0.00');
    rng(21,23).format.fill=pale;
    rng(21,23).format.font=font(navy,true);
  }
  if(t.name==='数值复核'){
    r('H7:H'+end).conditionalFormats.addCustom('=H7="差异"',{fill:'#FEE2E2',font:{bold:true,color:'#991B1B'}});
  }
}
for (const [i,t] of cfg.entries()){
  for(const [addr,[formula,dp]] of Object.entries(t.formulas)){
    const r=sheets[i].getRange(addr);
    r.formulas=[[formula]];
    r.setNumberFormat(amt(dp));
  }
}
wb.recalculate();
const report=await wb.inspect({kind:'table',range:'主案总览!B6:F11',include:'values,formulas',tableMaxRows:6,tableMaxCols:5,maxChars:1800});
console.log(report.ndjson);
const errs=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:10},summary:'公式错误核对'});
console.log(errs.ndjson);
const file=await SpreadsheetFile.exportXlsx(wb);
await file.save('design_values.xlsx');
console.log('已导出工作簿');
const book=await SpreadsheetFile.importXlsx(await FileBlob.load('design_values.xlsx'));
const close=(x,y)=>typeof x==='number'&&Math.abs(x-y)<=Math.max(1e-8,Math.abs(y)*1e-12);
for(const t of cfg){
  const sheet=book.worksheets.getItem(t.name);
  assert.equal(sheet.getRange('B2').values[0][0],t.title);
  for(const [addr,[expr]] of Object.entries(t.formulas)){
    const v=sheet.getRange(addr), ref=t.rows[Number(addr.slice(1))-7][addr.charCodeAt(0)-66];
    assert.ok(v.formulas[0][0],'缺公式 '+t.name+' '+addr);
    assert.ok(close(v.values[0][0],ref),[t.name,addr,expr,v.values[0][0],ref].join(' '));
  }
}
console.log('已回读所有工作表与公式');
await fs.mkdir('views',{recursive:true});
for(const [id,t] of cfg.entries()){
  const end=id===0?25:['能效计算','造价估算','船型参数'].includes(t.name)?6+t.rows.length:Math.min(12,6+t.rows.length);
  const blob=await wb.render({sheetName:t.name,range:'A1:'+col(t.headers.length-1)+end,scale:id===0?1:0.7,format:'png'});
  await fs.writeFile('views/'+String(id).padStart(2,'0')+'.png',new Uint8Array(await blob.arrayBuffer()));
}
// 在回读副本中改变一个扣除率，验证总览对分表公式的引用，再丢弃副本。
book.worksheets.getItem('五舱配货').getRange('I7').values=[[0]];
book.recalculate();
const ch=cfg.find(x=>x.name==='五舱配货').rows[0];
assert.ok(close(book.worksheets.getItem('主案总览').getRange('C10').values[0][0],ch[6]-ch[2]),'货舱扣除率变化未传到总览');
console.log('回读、重算和图面输出结束');

