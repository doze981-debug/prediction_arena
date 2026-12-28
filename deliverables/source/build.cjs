const fs = require('fs');
const path = require('path');
const D = require('C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/docx');
const {Document, Packer, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell,
  WidthType, ShadingType, Footer, PageNumber, AlignmentType, PageBreak, ExternalHyperlink} = D;
const content = JSON.parse(fs.readFileSync(path.join(__dirname, 'content.json'), 'utf8'));
const metrics = JSON.parse(fs.readFileSync(path.join(__dirname, 'metrics.json'), 'utf8'));
const out = path.resolve('deliverables/Script_YouTube_Prediction_Arena.docx');
const children = [];
const p = (text, options={}) => new Paragraph({children:[new TextRun(text)], ...options});
const h1 = text => p(text, {heading:HeadingLevel.HEADING_1});
const h2 = text => p(text, {heading:HeadingLevel.HEADING_2});
const note = text => new Paragraph({children:[new TextRun({text, color:'37565D', italics:true, size:20})],
  spacing:{before:60, after:140, line:260}, shading:{type:ShadingType.CLEAR, fill:'F0F4F5'},
  keepNext:true});
const page = () => p('', {children:[new PageBreak()], spacing:{before:0, after:0}});
const pct = value => (100*Number(value)).toFixed(2).replace('.', ',')+'%';
const signed = value => (Number(value)>0?'+':'')+pct(value);
const names = {random_walk:'Random walk',historical_drift:'Historical drift',ridge:'Ridge',
  random_forest:'Random Forest',xgboost:'XGBoost',lightgbm:'LightGBM',timestral_28m:'Timestral 28M',
  timestral_209m:'Timestral 209M',timesfm_3:'TimesFM 3.0',chronos_2:'Chronos-2',buy_hold_spy:'Buy and hold SPY'};
const width = 9500;
function table(headers, rows, widths) {
  return new Table({width:{size:width,type:WidthType.DXA},columnWidths:widths,
    rows:[headers,...rows].map((r,i)=>new TableRow({tableHeader:i===0,cantSplit:true,
      children:r.map((t,j)=>new TableCell({width:{size:widths[j],type:WidthType.DXA},
        margins:{top:85,bottom:85,left:110,right:110},
        shading:{type:ShadingType.CLEAR,fill:i===0?'E6ECEE':i%2===0?'F6F8F8':'FFFFFF'},
        children:[new Paragraph({spacing:{after:0,line:240},children:[new TextRun({text:String(t),
          bold:i===0,size:19,color:'111111'})]})]}))}))});
}
let elapsed = 0;
const timeline = content.chapters.map((c,i)=>{
  const words=c.paragraphs.join(' ').split(/\s+/).length;
  const seconds=Math.max(45,Math.round((words/135*60+(i===9?20:10))/15)*15);
  const fmt=s=>String(Math.floor(s/60)).padStart(2,'0')+':'+String(s%60).padStart(2,'0');
  const result={start:fmt(elapsed),end:fmt(elapsed+seconds),...c,words}; elapsed+=seconds; return result;
});
children.push(p(content.title,{heading:HeadingLevel.TITLE}));
children.push(p(content.subtitle,{style:'Subtitle'}));
children.push(p('25 novembre 2026   |   Durata indicativa 15-17 minuti   |   Circa 1850 parole da leggere',
  {style:'Metadata'}));
children.push(p('Il video presenta il confronto tra dieci configurazioni sull’S&P 500 e una strategia '
  +'simulata su SPY. Il messaggio centrale è distinguere la qualità delle previsioni dai risultati '
  +'economici, senza attribuire un vincitore che i dati non sostengono.'));
children.push(note('COME USARE IL DOCUMENTO  Leggere i paragrafi neri dello script. I riquadri REGIA e '
  +'SOVRAIMPRESSIONE sono indicazioni di produzione e non vanno letti. I tempi sono orientativi e includono pause sulle schermate.'));
children.push(h1('Scaletta del video'));
children.push(table(['Tempo','Capitolo','Schermata principale'], timeline.map((c,i)=>[
  c.start+' - '+c.end,String(i+1).padStart(2,'0')+' '+c.title,
  ['Dashboard e volto in camera','Elenco dei dieci concorrenti','Timeline training validation test',
   'MAE skill e grafico dei rendimenti','Classifica predittiva a cinque sedute',
   'Direzione contro il riferimento sempre rialzo','Verdetto e intervalli di confidenza',
   'Coverage degli intervalli nominali 80%','Regole operative e costi',
   'Equity drawdown e rendimenti netti','Limiti metodologici e verifiche',
   'Due valutazioni e possibili approfondimenti'][i]
]),[1550,3600,4350]));
children.push(p('Le tabelle numeriche e le fonti per la grafica sono nell’appendice. Prima di pubblicare '
  +'un video monetizzato chiarire le condizioni d’uso dei pesi TimesFM 3.0, distribuiti con restrizioni non commerciali.',
  {style:'SmallNote'}));
children.push(page());
children.push(h1('Script da leggere'));
for (let i=0;i<timeline.length;i++) {
  const c=timeline[i];
  if (i===11) children.push(page());
  children.push(h2(String(i+1).padStart(2,'0')+' '+c.title));
  children.push(p(c.start+' - '+c.end,{style:'Metadata',keepNext:true}));
  children.push(note('REGIA  '+c.screen));
  children.push(note('SOVRAIMPRESSIONE  '+c.overlay));
  for (const paragraph of c.paragraphs) children.push(p(paragraph));
}
children.push(page());
children.push(h1('Numeri per la grafica'));
children.push(p('Questa appendice è di supporto al montaggio. Tutte le percentuali di skill '
  +'sono variazioni relative del MAE rispetto a random walk; i rendimenti sono complessivi del periodo '
  +'e includono soltanto i costi simulati previsti dal protocollo.'));
children.push(h2('Qualità predittiva a cinque sedute'));
children.push(table(['Modello','MAE skill vs random walk'], metrics.point.filter(r=>r.horizon==='5')
  .sort((a,b)=>Number(a.mae)-Number(b.mae)).map(r=>[names[r.model_id],signed(r.mae_skill)]),[6500,3000]));
children.push(p('Confronto principale su 1728 origini. Miglior MAE osservato Random Forest; nessun '
  +'vincitore unico supportato dal riesame. Bootstrap a blocchi di 20 sedute, 100000 repliche per '
  +'il confronto principale, correzione Bonferroni sull’insieme di 135 confronti.',{style:'SmallNote'}));
children.push(h2('I foundation model sui tre orizzonti'));
const fm=['timestral_28m','timestral_209m','timesfm_3','chronos_2'];
children.push(table(['Modello','1 seduta','5 sedute','10 sedute'], fm.map(id=>[names[id],
  ...[1,5,10].map(h=>signed(metrics.point.find(r=>r.model_id===id&&r.horizon===String(h)).mae_skill))]),
  [4100,1800,1800,1800]));
children.push(h2('Qualità probabilistica a cinque sedute'));
children.push(table(['Modello','Coverage osservata','Coverage nominale'],fm.map(id=>[
  names[id],pct(metrics.probability.find(r=>r.model_id===id&&r.horizon==='5').coverage_80),'80,00%']),[4100,2700,2700]));
children.push(p('La coverage aggregata non certifica calibrazione condizionale o capacità di trading. '
  +'Leggere anche ampiezza, pinball loss e interval score. Nessun quantile mancante o incrociato nelle '
  +'20732 righe probabilistiche di test.',{style:'SmallNote'}));
children.push(h2('Trading operativo simulato'));
children.push(p('Periodo operativo dal 2 gennaio 2020 al 20 novembre 2026, fino all’ultimo blocco '
  +'completo. Forecast sul prezzo dell’indice, trading su SPY adjusted open. Buy and hold valutato sulle stesse date.'));
const tradeOrder=['timestral_28m','timestral_209m','timesfm_3','chronos_2','random_forest','xgboost','buy_hold_spy'];
children.push(table(['Strategia','Rendimento totale','CAGR','Drawdown'],tradeOrder.map(id=>{
  const r=metrics.trading.find(r=>r.model_id===id);return[names[id],signed(r.total_return),pct(r.cagr),pct(r.max_drawdown)];
}),[3500,2400,1800,1800]));
children.push(p('Il drawdown è misurato alle aperture. Costi per lato 1 bp di commissione e 2 bp di '
  +'slippage. Liquidità allo 0%, fiscalità esclusa. Esposizione diversa tra strategie. '
  +'L’ordine per rendimento netto è descrittivo e non costituisce un test di superiorità del P&L.',{style:'SmallNote'}));
children.push(h2('Accuratezza direzionale a cinque sedute'));
children.push(table(['Metodo','Direzioni corrette'],[
  ['Timestral 28M','55,96%'],['Previsione sempre rialzo','58,97%']],[6500,3000]));
children.push(page());
children.push(h1('Controlli prima della pubblicazione'));
const checks=[
  'Dichiarare il perimetro del confronto: un mercato, log-close, contesto 512, nessun fine-tuning dei foundation model e configurazioni prefissate.',
  'Usare “foundation model per serie temporali” come denominazione dei quattro modelli specializzati.',
  'Dire “miglior punteggio osservato” quando si parla dell’ordine per MAE. L’evidenza insufficiente non dimostra equivalenza.',
  'Tenere separati i due riepiloghi: forecasting sull’indice e trading simulato sul proxy SPY. Nessuno score combinato.',
  'Specificare che 51830 previsioni includono modelli e orizzonti ripetuti sugli stessi giorni e non sono osservazioni indipendenti.',
  'Mostrare rendimenti totali insieme a CAGR, rischio e riferimento. Non chiamare “annuo” un rendimento complessivo.',
  'Presentare i 74 controlli come verifiche automatiche interne. L’audit è separato dal runner ma non è una certificazione di un revisore esterno.',
  'Dichiarare che il test non garantisce assenza di overlap con il pretraining, senza affermare una contaminazione che non abbiamo dimostrato.',
  'Verificare condizioni d’uso dei dati e licenza TimesFM 3.0 per il contesto di pubblicazione, in particolare se il video è monetizzato.',
  'Tenere visibili data finale, ipotesi sui costi e natura simulata. Non formulare promesse sui risultati futuri.'
];
checks.forEach((t,i)=>children.push(p(String(i+1)+'. '+t,{style:'Checklist'})));
children.push(h2('Tracciabilità dei risultati'));
children.push(p('Run di riferimento real-b2460616732e1c76. Audit degli artefatti superato con '
  +'74 controlli. Il riesame statistico conserva l’hash SHA256 delle previsioni utilizzate. '
  +'Le modifiche successive alla presentazione non hanno modificato i forecast o le soglie.'));
const files=[
  'reports/real-b2460616732e1c76/benchmark_report.html',
  'reports/real-b2460616732e1c76/integrity_audit.json',
  'reports/real-b2460616732e1c76/statistical_review.json',
  'results/real-b2460616732e1c76/point_metrics.csv',
  'results/real-b2460616732e1c76/probabilistic_metrics.csv',
  'results/real-b2460616732e1c76/trading_metrics.csv',
  'results/real-b2460616732e1c76/frozen_protocol.json'
];
files.forEach(f=>children.push(p(f,{style:'SmallNote'})));
children.push(h2('Riferimenti ufficiali dei modelli'));
const urls=[
  ['Timestral','https://github.com/mistralai/timestral'],
  ['TimesFM e avviso sulle licenze','https://github.com/google-research/timesfm#license-notice-for-pretrained-weights'],
  ['Chronos-2','https://huggingface.co/amazon/chronos-2']
];
urls.forEach(([label,link])=>children.push(new Paragraph({style:'SmallNote',children:[
  new TextRun(label+'  '),new ExternalHyperlink({link,children:[new TextRun({text:link,color:'1E5963',underline:{}})]})
]})));
const doc = new Document({creator:'MDQuantLab',title:content.title,subject:'Script e scaletta video del benchmark Prediction Arena',
  description:'Testo per lettura e indicazioni di produzione con risultati predittivi e trading simulato separati.',
  styles:{default:{document:{run:{font:'Arial',size:24,color:'000000'},
    paragraph:{spacing:{line:290,after:100},widowControl:true}}},paragraphStyles:[
    {id:'Title',name:'Title',basedOn:'Normal',next:'Normal',run:{font:'Arial',size:46,bold:true,color:'000000'},
      paragraph:{spacing:{before:0,after:180},keepNext:true}},
    {id:'Subtitle',name:'Subtitle',basedOn:'Normal',next:'Normal',run:{size:27,color:'333333'},
      paragraph:{spacing:{after:160},keepNext:true}},
    {id:'Heading1',name:'heading 1',basedOn:'Normal',next:'Normal',quickFormat:true,
      run:{size:32,bold:true,color:'000000'},paragraph:{spacing:{before:260,after:140},keepNext:true,outlineLevel:0}},
    {id:'Heading2',name:'heading 2',basedOn:'Normal',next:'Normal',quickFormat:true,
      run:{size:28,bold:true,color:'000000'},paragraph:{spacing:{before:260,after:120},keepNext:true,outlineLevel:1}},
    {id:'Metadata',name:'Metadata',basedOn:'Normal',run:{size:19,color:'555555'},
      paragraph:{spacing:{after:140,line:240}}},
    {id:'SmallNote',name:'Small Note',basedOn:'Normal',run:{size:20,color:'444444'},
      paragraph:{spacing:{before:80,after:120,line:260}}},
    {id:'Checklist',name:'Checklist',basedOn:'Normal',run:{size:21,color:'111111'},
      paragraph:{spacing:{before:0,after:110,line:260}}}
  ]},sections:[{properties:{page:{size:{width:11906,height:16838},
    margin:{top:1050,bottom:1050,left:1203,right:1203,header:400,footer:450}}},
    footers:{default:new Footer({children:[new Paragraph({alignment:AlignmentType.RIGHT,
      children:[new TextRun({text:'MDQuantLab  |  ',size:18,color:'555555'}),
        new TextRun({children:[PageNumber.CURRENT],size:18,color:'555555'})]})]})},children}]});
fs.mkdirSync(path.dirname(out),{recursive:true});
Packer.toBuffer(doc).then(b=>{fs.writeFileSync(out,b); console.log(JSON.stringify({output:out,
  spokenWords:timeline.reduce((s,c)=>s+c.words,0),timelineSeconds:elapsed,bytes:b.length}));});
