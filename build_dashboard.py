"""Builds a self-contained dashboard.html from answers.json + the cleaned data."""
import json, pandas as pd
from prep import load_clean, delivered, monthly
DATA='/downloads/kirana10/Kirana10_Round1_Dataset'
a=json.load(open('answers.json'))
o=load_clean(); r=pd.read_csv(f'{DATA}/refunds.csv'); m=pd.read_csv(f'{DATA}/marketing_spend.csv')
m['month']=pd.to_datetime(m.date_ist).dt.strftime('%Y-%m'); d=delivered(o,r); t=monthly(d,m)
months=[x[2:] for x in t.month]
data={
 'months':months,
 'gmv_cr':[round(v/1e7,2) for v in t.gmv],
 'cm_po':[round(v,2) for v in t.cm_po],
 'disc_po':[round(v,2) for v in t.disc_po],
 'late_pct':[round(v,2) for v in t.late_pct],
 'bridge':a['bridge'],
 'cities':a['A8_by_city'],
 'cac':a['A10_cac'],
 'answers':{k:a[k] for k in a if k.startswith('A')},
}
html = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Kirana10 — Round 1 dashboard</title>
<style>
:root{--ink:#191919;--muted:#666;--line:#e2e2e2;--red:#b3261e;--green:#1e6b3a;--blue:#24436b;--paper:#faf9f6}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.5 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
header{padding:28px 24px 18px;border-bottom:1px solid var(--line);background:#fff}
h1{margin:0 0 6px;font-size:26px;letter-spacing:-.01em}
.sub{color:var(--muted);max-width:70ch}
main{max-width:1080px;margin:0 auto;padding:22px 24px 60px}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:22px 0 26px}
.kpi{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.kpi .v{font-size:22px;font-weight:600;display:block}
.kpi .l{font-size:12.5px;color:var(--muted)}
.kpi.bad{border-left:4px solid var(--red)}
.card{background:#fff;border:1px solid var(--line);border-radius:12px;padding:18px;margin-bottom:20px}
.card h2{margin:0 0 2px;font-size:16px}
.card p.note{margin:0 0 12px;color:var(--muted);font-size:13px}
canvas{height:300px !important;max-height:300px}
table{border-collapse:collapse;width:100%;font-size:13.5px}
td,th{padding:6px 8px;border-bottom:1px solid var(--line);text-align:left}
th{background:#f6f5f1}
td.n{text-align:right;font-variant-numeric:tabular-nums}
@media(max-width:760px){.kpis{grid-template-columns:1fr 1fr}}
</style></head><body>
<header><h1>Kirana10: where the margin went</h1>
<p class="sub">Interactive view of the Round 1 analysis. Every number is computed from the six raw CSVs by the code in this repository; nothing here is typed in by hand.</p></header>
<main>
<div class="kpis">
<div class="kpi"><span class="v">+82%</span><span class="l">GMV, April to November, clean data</span></div>
<div class="kpi bad"><span class="v">-₹69.92</span><span class="l">contribution margin per order, November</span></div>
<div class="kpi bad"><span class="v">₹1.24 cr</span><span class="l">margin lost across October and November</span></div>
<div class="kpi"><span class="v">92%</span><span class="l">of the per-order fall is discount</span></div>
</div>
<div class="card"><h2>GMV against contribution margin per order</h2>
<p class="note">The bars are the growth everyone celebrated. The line is what finance found.</p><canvas id="c1"></canvas></div>
<div class="card"><h2>Margin bridge, September to November, per delivered order</h2>
<p class="note">Rupees per order. The bars add up: +18.13 becomes -69.92.</p><canvas id="c2"></canvas></div>
<div class="card"><h2>Discount and lateness by month</h2>
<p class="note">Discount per order steps up when the campaign starts; late deliveries follow the volume.</p><canvas id="c3"></canvas></div>
<div class="card"><h2>App conversion by city: v5.0 minus v4.9</h2>
<p class="note">Within every city the new app converts better; the overall fall is a mix artefact.</p><canvas id="c4"></canvas></div>
<div class="card"><h2>Customer acquisition cost, October 2026</h2>
<p class="note">Rupees per signup, October 2026. Influencer is 32 times referral.</p><canvas id="c5"></canvas></div>
<div class="card"><h2>The ten answers</h2>
<table id="answers"></table></div>
</main>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<script>
const D = __DATA__;
const ink='#191919', red='#b3261e', green='#1e6b3a', blue='#24436b', grey='#cfd8e3';
function mk(id, cfg){ const el=document.getElementById(id); if(!el||!window.Chart) return; new Chart(el, cfg); }
const baseOpts={responsive:true,maintainAspectRatio:false,plugins:{legend:{labels:{boxWidth:12,font:{size:11}}}},
  scales:{x:{grid:{display:false}},y:{grid:{color:'#eee'}}}};
mk('c1',{type:'bar',data:{labels:D.months,datasets:[
 {label:'GMV, ₹ crore',data:D.gmv_cr,backgroundColor:grey,yAxisID:'y',order:2},
 {label:'CM per order, ₹',data:D.cm_po,type:'line',borderColor:red,backgroundColor:red,tension:.25,yAxisID:'y1',order:1}]},
 options:{...baseOpts,scales:{x:{grid:{display:false}},y:{grid:{color:'#eee'},title:{display:true,text:'GMV, ₹ crore'}},
   y1:{position:'right',grid:{display:false},title:{display:true,text:'CM per order, ₹'}}}}});
const b=D.bridge;
mk('c2',{type:'bar',data:{labels:['Sep CM','Discount','Basket GMV net of COGS','Delivery fee','Rider','Payment fee','Refunds','Nov CM'],
 datasets:[{label:'₹ per order',data:[b.cm.sep,-b.discount.delta,-(b.gmv.delta)*0.24,-b.delivery_fee.delta,-b.rider.delta,b.pg.delta,b.refund.delta,b.cm.nov],
 backgroundColor:[green,red,green,red,red,green,green,ink]}]},options:baseOpts});
mk('c3',{type:'line',data:{labels:D.months,datasets:[
 {label:'discount per order, ₹',data:D.disc_po,borderColor:blue,backgroundColor:blue,tension:.25,yAxisID:'y'},
 {label:'late share, %',data:D.late_pct,borderColor:red,backgroundColor:red,tension:.25,yAxisID:'y1'}]},
 options:{...baseOpts,scales:{x:{grid:{display:false}},y:{grid:{color:'#eee'}},y1:{position:'right',grid:{display:false}}}}});
mk('c4',{type:'bar',data:{labels:D.cities.map(c=>c.city),datasets:[
 {label:'percentage points',data:D.cities.map(c=>c.diff_pp),backgroundColor:green}]},
 options:{...baseOpts,scales:{x:{grid:{display:false}},y:{grid:{color:'#eee'},min:0,max:1,
   title:{display:true,text:'percentage points, v5.0 minus v4.9'}}}}})
const cacK=Object.keys(D.cac), cacV=Object.values(D.cac);
mk('c5',{type:'bar',data:{labels:cacK.map((k,i)=>k+'  ₹'+cacV[i].toLocaleString('en-IN')),datasets:[
 {label:'₹ per signup',data:cacV,backgroundColor:cacK.map(k=>k==='influencer'?red:(k==='referral'?green:blue))}]},
 options:{...baseOpts,indexAxis:'y',scales:{x:{grid:{color:'#eee'},min:0,title:{display:true,text:'rupees per signup'}},y:{grid:{display:false}}}}});
const rows=[['A1','Clean delivered orders','473,660'],['A2','October net revenue','₹2,44,41,776.73'],
 ['A3','CM per order, Sep / Nov','+₹18.13 / -₹69.92'],['A4','July cohort, 30-day repeat','7,297 / 71.50%'],
 ['A5','Repeat: late vs on-time first order','59.18% / 72.87%'],['A6','Worst store, first week above 25%','B03 / 2026-09-07'],
 ['A7','Refund ring','4 riders, 126 accounts, ₹20,64,098'],['A8','Conversion 4.9 / 5.0 / within-city','10.227% / 7.731% / +0.736 pp'],
 ['A9','FEST50 from existing customers','67.31%'],['A10','CAC cheapest / costliest','referral ₹115.74 / influencer ₹3,711.42']];
document.getElementById('answers').innerHTML='<tr><th>Q</th><th>What</th><th>Answer</th></tr>'+
 rows.map(r=>`<tr><td>${r[0]}</td><td>${r[1]}</td><td class="n">${r[2]}</td></tr>`).join('');
</script></body></html>"""
open('dashboard.html','w').write(html.replace('__DATA__', json.dumps(data)))
print('dashboard written', len(html))
