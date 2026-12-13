// Build the historical summary using the managed Artifact Tool runtime.
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import {createRequire} from 'node:module';
import {fileURLToPath, pathToFileURL} from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const runtimeModules = process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES ||
  path.join(os.homedir(), '.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules');
const require = createRequire(path.join(path.dirname(runtimeModules), 'artifact-runtime.cjs'));
const {Workbook, SpreadsheetFile} = await import(pathToFileURL(require.resolve('@oai/artifact-tool')).href);
const folder = path.join(root, 'outputs/reporting');
const data = JSON.parse(await fs.readFile(path.join(folder, 'excel_summary_inputs.json'), 'utf8'));
const wb = Workbook.create();
const overview = wb.worksheets.add('Overview');
const renew = wb.worksheets.add('Renewables');
const models = wb.worksheets.add('Models');
const market = wb.worksheets.add('MarketData');
const navy = '#243B53', blue = '#3676A8', orange = '#DE9734', pale = '#F1F5F8';
const money = '#,##0.00;[Red](#,##0.00);0.00';
const integer = '#,##0';
function text(sheet, cell, value) { sheet.getRange(cell).values = [[value]]; }
function formula(sheet, cell, value) { sheet.getRange(cell).formulas = [[value]]; }
function header(sheet, range) {
  sheet.getRange(range).format = {fill: navy, font: {name:'Arial', size:10, bold:true, color:'#FFFFFF'},
    wrapText:true, horizontalAlignment:'center', verticalAlignment:'center', rowHeight:34};
}
function setup(sheet, title, end='S70') {
  sheet.showGridLines = false;
  sheet.getRange(`B2:${end}`).format = {font:{name:'Arial',size:10,color:navy}, rowHeight:22, verticalAlignment:'center'};
  sheet.getRange(`A2:A70`).format.columnWidth=3;
  sheet.getRange(`B2:${end}`).format.columnWidth=14;
  text(sheet,'B2',title); sheet.getRange('B2:S2').format.font={name:'Arial',size:14,bold:true,color:navy};
  sheet.getRange('B3:S3').format.borders={bottom:{style:'thin',color:'#A9B8C6'}};
  sheet.tabColor=navy;
}
function stripe(sheet, first, last, end) {
  for(let row=first;row<=last;row++) if(row%2) sheet.getRange(`B${row}:${end}${row}`).format.fill=pale;
}
function chart(sheet,type,ranges,title,start,end,axisFormat='0.0') {
  const c=sheet.charts.add(type,ranges);c.title=title;c.titleTextStyle.fontSize=12;c.titleTextStyle.typeface='Arial';
  c.legend={position:'bottom',textStyle:{typeface:'Arial',fontSize:10}};
  c.xAxis={axisType:'textAxis',textStyle:{typeface:'Arial',fontSize:10}};
  c.yAxis={numberFormatCode:axisFormat,numberFormatSourceLinked:false,textStyle:{typeface:'Arial',fontSize:10}};
  c.setPosition(start,end);
  c.series.items.forEach((s,i)=>{s.fill=[blue,orange,'#66866E'][i%3];if(type==='line')s.line={fill:[blue,orange,'#66866E'][i%3],style:'solid',width:2};});
  return c;
}

setup(market,'Market source aggregates (VIC1, 2025)','L69');
text(market,'B3','Interval minutes');text(market,'C3',5);
text(market,'B4','Source: AEMO PRICE_AND_DEMAND, 12 monthly CSVs; full price sample.');
text(market,'B5','Monthly totals and weighted calculations');
market.getRange('B6:I6').values=[['Month','Intervals','Sum of RRP','Average RRP','Negative intervals','Negative share','Sum of demand','Average demand']];
header(market,'B6:I6');
for(let i=0;i<data.monthly.length;i++){
  const r=7+i,x=data.monthly[i];
  market.getRange(`B${r}:I${r}`).values=[[new Date(Date.UTC(2025,x.Month-1,1)),x.Intervals,x.PriceSum,null,x.NegativeIntervals,null,x.DemandSum,null]];
  formula(market,`E${r}`,`=D${r}/C${r}`);formula(market,`G${r}`,`=F${r}/C${r}`);formula(market,`I${r}`,`=H${r}/C${r}`);
}
market.getRange('B7:B18').setNumberFormat('mmm yyyy');
market.getRange('C7:D18').setNumberFormat(integer);market.getRange('E7:E18').setNumberFormat(money);
market.getRange('F7:F18').setNumberFormat(integer);market.getRange('G7:G18').setNumberFormat('0.00%');
market.getRange('H7:I18').setNumberFormat('#,##0.0');stripe(market,7,18,'I');
market.getRange('K6:L6').values=[['Month label','Average RRP']];
for(let i=0;i<12;i++){const r=7+i;formula(market,`K${r}`,`=TEXT(B${r},"mmm")`);formula(market,`L${r}`,`=E${r}`);}
text(market,'B24','Hourly totals (interval-start hour, AEST)');
market.getRange('B25:I25').values=[['Hour','Intervals','Sum of RRP','Average RRP','Negative intervals','Negative share','Sum of demand','Average demand']];header(market,'B25:I25');
for(let i=0;i<data.hourly.length;i++){
  const r=26+i,x=data.hourly[i];
  market.getRange(`B${r}:I${r}`).values=[[x.Hour,x.Intervals,x.PriceSum,null,x.NegativeIntervals,null,x.DemandSum,null]];
  formula(market,`E${r}`,`=D${r}/C${r}`);formula(market,`G${r}`,`=F${r}/C${r}`);formula(market,`I${r}`,`=H${r}/C${r}`);
  text(market,`K${r}`,String(x.Hour).padStart(2,'0'));formula(market,`L${r}`,`=E${r}`);
}
market.getRange('K25:L25').values=[['Hour','Average RRP']];
market.getRange('C26:D49').setNumberFormat(integer);market.getRange('E26:E49').setNumberFormat(money);
market.getRange('F26:F49').setNumberFormat(integer);market.getRange('G26:G49').setNumberFormat('0.00%');
market.getRange('H26:I49').setNumberFormat('#,##0.0');stripe(market,26,49,'I');
market.freezePanes.freezeRows(6);

setup(renew,'Wind and utility-scale solar value (VIC1, 2025)','S68');
text(renew,'B4','Source: notebook 02 integrated SCADA, main quality rule; energy and spot-value proxies.');
text(renew,'B5','Annual totals from monthly components');
renew.getRange('B6:K6').values=[['Technology','Intervals','Sum of RRP','Market mean','Energy proxy MWh','Spot value AUD','Negative-price energy MWh','Capture price','Capture rate','Negative-price output share']];header(renew,'B6:K6');
renew.getRange('B17:L17').values=[['Month','Technology','Intervals','Sum of RRP','Energy proxy MWh','Spot value AUD','Negative-price energy MWh','Capture price','Capture rate','Negative-price output share','Market mean']];header(renew,'B17:L17');
for(let i=0;i<data.renewable.length;i++){
  const r=18+i,x=data.renewable[i];
  renew.getRange(`B${r}:L${r}`).values=[[x.Month,x.Technology,x.Intervals,x.PriceSum,x.EnergyProxyMWh,x.SpotValueProxyAUD,x.NegativePriceEnergyProxyMWh,null,null,null,null]];
  formula(renew,`I${r}`,`=G${r}/F${r}`);formula(renew,`L${r}`,`=E${r}/D${r}`);
  formula(renew,`J${r}`,`=I${r}/L${r}`);formula(renew,`K${r}`,`=H${r}/F${r}`);
}
for(const [r,technology] of [[7,'Wind'],[8,'Solar']]){
 text(renew,`B${r}`,technology);
 for(const [target,input] of [['C','D'],['D','E'],['F','F'],['G','G'],['H','H']])
  formula(renew,`${target}${r}`,`=SUMIFS(${input}$18:${input}$41,$C$18:$C$41,$B${r})`);
 formula(renew,`E${r}`,`=D${r}/C${r}`);formula(renew,`I${r}`,`=G${r}/F${r}`);
 formula(renew,`J${r}`,`=I${r}/E${r}`);formula(renew,`K${r}`,`=H${r}/F${r}`);
}
renew.getRange('C7:D8').setNumberFormat(integer);renew.getRange('E7:I8').setNumberFormat(money);renew.getRange('J7:K8').setNumberFormat('0.00%');
renew.getRange('D18:H41').setNumberFormat('#,##0.0');renew.getRange('D18:D41').setNumberFormat(integer);
renew.getRange('I18:I41').setNumberFormat(money);renew.getRange('J18:K41').setNumberFormat('0.00%');renew.getRange('L18:L41').setNumberFormat(money);
stripe(renew,18,41,'L');
text(renew,'B11','Capture price = spot-value proxy / positive-output energy proxy.');
text(renew,'B12','Capture rate compares with the same retained-sample market mean.');
text(renew,'B13','Contracts, costs and settlement quantities are not modelled.');
text(renew,'B45','Solar price-state decomposition (source: notebook 08)');
renew.getRange('B46:G46').values=[['Price state','Energy proxy MWh','Energy share','Spot value AUD','Within-state price','Capture contribution']];header(renew,'B46:G46');
for(let i=0;i<3;i++){
 const r=47+i,x=data.solar_states[i];renew.getRange(`B${r}:G${r}`).values=[[x.PriceState,x.SolarEnergyProxyMWh,null,x.SolarSpotValueProxyAUD,null,null]];
 formula(renew,`D${r}`,`=C${r}/SUM($C$47:$C$49)`);formula(renew,`F${r}`,`=E${r}/C${r}`);formula(renew,`G${r}`,`=E${r}/SUM($C$47:$C$49)`);
}
renew.getRange('C47:C49').setNumberFormat(integer);renew.getRange('D47:D49').setNumberFormat('0.00%');renew.getRange('E47:G49').setNumberFormat(money);
text(renew,'B51','Contributions use the full solar-energy denominator; within-state prices do not.');
text(renew,'B52','SCADA energy and spot-value proxies are not metered energy or realised profit.');
chart(renew,'bar',[renew.getRange('B46:B49'),renew.getRange('G46:G49')],'Solar capture contributions (AUD/MWh)','J45','S61','0.0');
renew.freezePanes.freezeRows(6);

setup(models,'Retrospective negative-price classification','S38');
text(models,'B4','Source: notebook 09 summaries; realised same-interval inputs, common calendar features.');
models.getRange('B6:K6').values=[['Window','Model','Training rows','Evaluation rows','Observed share','ROC-AUC','Average precision','Brier score','Mean prediction','Bias (percentage points)']];header(models,'B6:K6');
const labels={'Demand + calendar':'Demand','Residual proxy + calendar':'Residual proxy','Demand + wind + solar + calendar':'Separate wind and solar'};
for(let i=0;i<data.models.length;i++){
 const r=7+i,x=data.models[i];models.getRange(`B${r}:K${r}`).values=[[x.EvaluationQuarter,labels[x.Model],x.TrainingRows,x.EvaluationRows,x.ObservedNegativeShare,x.ROC_AUC,x.AveragePrecision,x.BrierScore,x.MeanPredictedProbability,null]];
 formula(models,`K${r}`,`=100*(J${r}-F${r})`);
}
models.getRange('C7:C15').format.columnWidth=28;models.getRange('D7:E15').setNumberFormat(integer);
models.getRange('F7:F15').setNumberFormat('0.00%');models.getRange('G7:I15').setNumberFormat('0.0000');models.getRange('J7:J15').setNumberFormat('0.00%');models.getRange('K7:K15').setNumberFormat('0.00');stripe(models,7,15,'K');
text(models,'B18','Each model also includes hour, month sine/cosine and weekend.');
text(models,'B19','Q2 trains on Q1; Q3 on Q1-Q2; Q4 on Q1-Q3.');
text(models,'B20','Higher AUC does not establish calibrated probabilities or an advance forecast.');
models.getRange('B23:E23').values=[['Quarter','Demand','Residual proxy','Separate wind and solar']];header(models,'B23:E23');
for(let i=0;i<3;i++){
 const r=24+i;text(models,`B${r}`,`Q${i+2}`);
 for(const [c,label] of [['C','Demand'],['D','Residual proxy'],['E','Separate wind and solar']])
  formula(models,`${c}${r}`,`=SUMIFS($G$7:$G$15,$B$7:$B$15,$B${r},$C$7:$C$15,"${label}")`);
}
models.getRange('C24:E26').setNumberFormat('0.0000');
chart(models,'line',models.getRange('B23:E26'),'AUC by evaluation window','M5','U23','0.00');

setup(overview,'VIC electricity market 2025','S41');
overview.getRange('B5:D5').values=[['Full price sample','Value','Unit']];header(overview,'B5:D5');
const main=[['Intervals',"=SUM('MarketData'!C7:C18)",'five-minute rows'],
 ['Average price',"=SUM('MarketData'!D7:D18)/C6",'AUD/MWh'],
 ['Negative intervals',"=SUM('MarketData'!F7:F18)",'rows'],
 ['Negative share','=C8/C6','share'],
 ['Negative hours',"=C8*'MarketData'!$C$3/60",'hours'],
 ['Average demand',"=SUM('MarketData'!H7:H18)/C6",'MW']];
for(let i=0;i<main.length;i++){const r=6+i;text(overview,`B${r}`,main[i][0]);formula(overview,`C${r}`,main[i][1]);text(overview,`D${r}`,main[i][2]);}
overview.getRange('C6:C11').setNumberFormat('#,##0.00');overview.getRange('C6').setNumberFormat(integer);overview.getRange('C8').setNumberFormat(integer);overview.getRange('C9').setNumberFormat('0.00%');
overview.getRange('B14:D14').values=[['Generation analysis sample','Value','Unit']];header(overview,'B14:D14');
const gen=[['Retained intervals',"='Renewables'!C7",'rows'],['Excluded intervals','=C6-C15','rows'],
 ['Wind capture price',"='Renewables'!I7",'AUD/MWh'],['Solar capture price',"='Renewables'!I8",'AUD/MWh'],
 ['Solar negative-output exposure',"='Renewables'!K8",'energy-proxy share']];
for(let i=0;i<gen.length;i++){const r=15+i;text(overview,`B${r}`,gen[i][0]);formula(overview,`C${r}`,gen[i][1]);text(overview,`D${r}`,gen[i][2]);}
overview.getRange('C15:C16').setNumberFormat(integer);overview.getRange('C17:C18').setNumberFormat(money);overview.getRange('C19').setNumberFormat('0.00%');
overview.getRange('B5:B27').format.columnWidth=34;overview.getRange('C5:C27').format.columnWidth=18;overview.getRange('D5:D27').format.columnWidth=23;
text(overview,'B23','Generation metrics exclude 1,359 flagged intervals.');
text(overview,'B24','Prices: AUD/MWh. Demand/output: MW. Time: AEST.');
text(overview,'B25','Energy and spot value use SCADA approximations.');
text(overview,'B26','Models are retrospective; SQL live rerun is pending.');
chart(overview,'line',market.getRange('K6:L18'),'Monthly mean price (AUD/MWh)','G5','O21','0');
chart(overview,'line',market.getRange('K25:L49'),'Hourly mean price (AUD/MWh, AEST)','G23','O39','0');

// Terminal reconciliation area: never used by the overview or calculations.
text(market,'B54','Reconciliation to saved analysis controls');
market.getRange('B55:E55').values=[['Metric','Workbook result','Saved control','Difference']];header(market,'B55:E55');
const checks=[['Price intervals',"='Overview'!C6",data.controls.TotalRows],
 ['Average price',"='Overview'!C7",data.controls.AveragePrice],
 ['Negative intervals',"='Overview'!C8",data.controls.NegativeIntervals],
 ['Retained generation rows',"='Overview'!C15",data.generation_intervals],
 ['Solar capture price',"='Renewables'!I8",26.44843741738655]];
for(let i=0;i<checks.length;i++){const r=56+i;text(market,`B${r}`,checks[i][0]);formula(market,`C${r}`,checks[i][1]);text(market,`D${r}`,checks[i][2]);formula(market,`E${r}`,`=C${r}-D${r}`);}
market.getRange('C56:E60').setNumberFormat('0.000000');
market.getRange('E56:E60').conditionalFormats.addCustom('ABS(E56)>0.000001',{fill:'#FCE8E6',font:{color:'#A52A2A',bold:true}});
market.getRange('B6:B60').format.columnWidth=28;market.getRange('C6:I60').format.columnWidth=18;
renew.getRange('B6:L52').format.columnWidth=17;renew.getRange('B17:L17').format.rowHeight=48;
renew.getRange('B6:K6').format.rowHeight=48;
models.getRange('B6:K26').format.rowHeight=24;header(models,'B6:K6');

wb.recalculate();
function near(actual,expected,tol=1e-7){if(Math.abs(Number(actual)-expected)>tol)throw new Error(`Formula mismatch: ${actual} vs ${expected}`);}
near(overview.getRange('C6').values[0][0],105120);near(overview.getRange('C7').values[0][0],77.88594568112633);
near(overview.getRange('C9').values[0][0],25177/105120);near(renew.getRange('I7').values[0][0],47.12527350239408);
near(renew.getRange('I8').values[0][0],26.44843741738655);near(models.getRange('D26').values[0][0],0.9351096468382477);
// Verify formula responsiveness, then restore original source before export.
const original=market.getRange('D7').values[0][0],janRows=market.getRange('C7').values[0][0];
market.getRange('D7').values=[[original+10*janRows]];wb.recalculate();
near(overview.getRange('C7').values[0][0],77.88594568112633+10*janRows/105120);
market.getRange('D7').values=[[original]];wb.recalculate();
near(overview.getRange('C7').values[0][0],77.88594568112633);
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:30},maxChars:1600});
await fs.writeFile(path.join(folder,'excel_formula_scan.json'),JSON.stringify(errors));
await fs.writeFile(path.join(folder,'excel_formula_scan.ndjson'),errors.ndjson);
console.log('Formula error scan:',errors.ndjson);
console.log((await wb.inspect({kind:'table',range:'Overview!B5:D19',include:'values,formulas',tableMaxRows:15,tableMaxCols:3,maxChars:2500})).ndjson);
for(const [name,range] of [['Overview','B2:O39'],['MarketData','B2:L60'],['Renewables','B2:S61'],['Models','B2:U28']]){
 const preview=await wb.render({sheetName:name,range,scale:1,format:'png'});
 await fs.writeFile(path.join(folder,`preview_${name}.png`),new Uint8Array(await preview.arrayBuffer()));
}
const output=await SpreadsheetFile.exportXlsx(wb);
await output.save(path.join(folder,'VIC_Energy_Summary_2025.xlsx'));
await fs.writeFile(path.join(folder,'excel_build_checks.json'),JSON.stringify({artifact_formula_checks:'passed',source_mutation_and_restore:'passed',native_excel_session_verified:false,sheets:4,native_charts:4},null,2)+'\n');
console.log('Excel summary exported with formula checks, restored-input recalculation and four editable charts.');
