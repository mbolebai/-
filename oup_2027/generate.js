const { chromium } = require('playwright');
const path = require('path');
const font = 'data:font/ttf;base64,'+require('fs').readFileSync(path.resolve(__dirname,'../fonts/GreatVibes.ttf')).toString('base64');
const cards = [
 { file:'oup_2027_ozi_ushin.png',
   sub:'Өзі үшін төленетін<br>салықтар мен төлемдер', icon:'doc',
   base:'ЕТЖ (МЗП) — <b>110 000 ₸</b> · 1 ЕТЖ-дан есептелген',
   rows:[['ЗҚЖ (ОПВ)','10% ЕТЖ-дан','11 000','2 500'],['ӘУ (СО)','5% ЕТЖ-дан','5 500','1 250'],
         ['МЗҚЖ (ОПВР)','2027: 4,5%','4 950','1 975'],['МӘМСЖ (ВОСМС)','5% × 1,4 ЕТЖ','7 700','1 750'],
         ['Әлеуметтік салық','2 АЕК × 4 693','9 386','736']],
   total:['38 536','8 211'],
   note:'2027 жылғы 1 қаңтардан бастап ОУР-дағы ЖК өзі үшін төлейтін төлемдер мөлшері артады.'},
 { file:'oup_2027_qyzmetker_ushin.png',
   sub:'Қызметкер үшін төленетін<br>салықтар мен төлемдер', icon:'people',
   base:'Қызметкердің жалақысынан · мысалы, <b>110 000 ₸</b> ЕТЖ бойынша',
   rows:[['ЗҚЖ (ОПВ)','10% жалақыдан','11 000','2 500'],['ӘУ (СО)','5% жалақыдан','5 500','1 250'],
         ['МЗҚЖ (ОПВР)','2027: 4,5%','4 950','1 975'],['МӘМСЖ (ВОСМС)','2% жалақыдан','2 200','500'],
         ['МӘМС (ОСМС)','3% жалақыдан (жұмыс беруші)','3 300','750'],['Әлеуметтік салық','1 АЕК × 4 693','4 693','368']],
   total:['31 643','7 343'],
   note:'2027 жылғы 1 қаңтардан бастап ОУР-дағы ЖК қызметкер үшін төлейтін төлемдер мөлшері де артады.'}
];
const G='#C4A062', LG='#DEC188';
const icons={
 doc:`<svg viewBox="0 0 64 64" fill="none" stroke="${G}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 6h22l10 10v34H22z"/><path d="M44 6v10h10"/><path d="M29 24h18M29 31h18M29 38h12"/><rect x="8" y="28" width="22" height="30" rx="3" fill="#0B1A30"/><rect x="12" y="32" width="14" height="6" rx="1"/><path d="M13 44h2M19 44h2M25 44h0M13 50h2M19 50h2M13 54h2M19 54h2"/></svg>`,
 people:`<svg viewBox="0 0 64 64" fill="none" stroke="${G}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="20" cy="18" r="7"/><path d="M7 46c0-9 6-14 13-14s13 5 13 14"/><circle cx="40" cy="15" r="8"/><path d="M25 50c0-11 7-17 15-17s15 6 15 17"/><path d="M40 33l-2 6 2 8 2-8z"/></svg>`
};
const logo=`<div class="logo"><div class="script">Moldir Bolebay</div>
 <div class="tag"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#6650b4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16.5 3.5l4 4L8 20H4v-4z"/><path d="M14 6l4 4"/></svg>САЛЫҚ БОЙЫНША КЕҢЕСШІ</div></div>`;
const html=c=>`<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face{font-family:GV;src:url('${font}')}
*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1350px;font-family:Inter,sans-serif;color:#fff;overflow:hidden;
 background:radial-gradient(900px 600px at 85% 0%,#1E3862 0%,transparent 60%),radial-gradient(700px 500px at 0% 100%,#152A4C 0%,transparent 60%),linear-gradient(160deg,#10223F,#0B1A30 55%,#081426)}
.frame{position:absolute;inset:28px;border:1.5px solid rgba(196,160,98,.55);border-radius:28px}
.frame:after{content:'';position:absolute;inset:8px;border:1px solid rgba(196,160,98,.18);border-radius:22px}
.diag{position:absolute;width:900px;height:2px;background:linear-gradient(90deg,transparent,rgba(196,160,98,.35),transparent);transform:rotate(-38deg)}
.wrap{position:absolute;inset:28px;padding:34px 58px 0;display:flex;flex-direction:column}
.logo{align-self:center;background:linear-gradient(135deg,#fdfbff,#f5f1fa);border-radius:22px;padding:6px 44px 14px;text-align:center;
 box-shadow:0 10px 30px rgba(0,0,0,.35),0 0 0 2px rgba(196,160,98,.7)}
.script{font-family:GV;font-size:76px;line-height:1.2;background:linear-gradient(90deg,#4f9fb8,#7b6cc8,#c06aae);-webkit-background-clip:text;color:transparent;padding:0 10px}
.tag{display:flex;align-items:center;justify-content:center;gap:8px;font-size:15px;font-weight:700;letter-spacing:3.5px;color:#262238;margin-top:-4px}
.kicker{margin-top:30px;font-size:17px;font-weight:700;letter-spacing:3px;color:${G};text-transform:uppercase}
.kicker:after{content:'';display:block;width:64px;height:2px;background:${G};margin-top:10px}
.head{display:flex;justify-content:space-between;align-items:center;margin-top:16px}
h1{font-family:'Inter Display',Inter;font-weight:800;font-size:66px;line-height:1;letter-spacing:-1px}
h2{font-family:'Inter Display',Inter;font-weight:700;font-size:36px;line-height:1.15;color:${LG};margin-top:12px;text-transform:uppercase}
.ic{width:120px;height:120px;border:1.5px solid rgba(196,160,98,.5);border-radius:26px;padding:18px;background:rgba(30,56,98,.5)}
.base{margin-top:24px;text-align:center;font-size:22px;color:#B2BED2;padding:14px 20px;border-radius:40px;border:1.5px solid rgba(196,160,98,.6);background:rgba(21,42,76,.8)}
.base b{color:#fff}
table{width:100%;border-collapse:separate;border-spacing:0 ${c.rows.length>5?8:10}px;margin-top:14px}
th{font-size:15px;font-weight:600;color:#B2BED2;text-align:left;padding:0 22px 2px;letter-spacing:1px;text-transform:uppercase}
th:not(:first-child){text-align:center}
td{background:linear-gradient(90deg,rgba(30,56,98,.75),rgba(21,42,76,.75));padding:${c.rows.length>5?11:15}px 22px}
td:first-child{border-radius:16px 0 0 16px;border-left:3px solid ${G}}td:last-child{border-radius:0 16px 16px 0}
.n{font-size:24px;font-weight:700}.d{font-size:16px;color:#B2BED2;margin-top:3px}
.s{text-align:center;font-size:30px;font-weight:800;width:230px}
.p{text-align:center;width:230px}.p span{font-size:26px;font-weight:800;color:${LG}}
.tot td{background:linear-gradient(90deg,#152A4C,#1E3862);border-top:1.5px solid ${G};border-bottom:1.5px solid ${G};padding:18px 22px}
.tot td:first-child{border-left:1.5px solid ${G}}.tot td:last-child{border-right:1.5px solid ${G}}
.tot .n{font-size:28px;font-weight:800;letter-spacing:.5px}
.pill{display:inline-block;background:linear-gradient(135deg,${LG},${G});color:#0B1A30;font-weight:800;font-size:29px;padding:8px 18px;border-radius:30px;white-space:nowrap}
.note{text-align:center;font-size:20px;line-height:1.4;color:#B2BED2;margin-top:auto;margin-bottom:46px;padding:0 120px}
.note b{color:${LG}}
</style></head><body>
<div class="diag" style="top:70px;right:-560px"></div><div class="diag" style="bottom:70px;left:-600px"></div>
<div class="frame"></div><div class="wrap">${logo}
<div class="kicker">Жалпыға бірдей белгіленген режим (ОУР)</div>
<div class="head"><div><h1>ИП НА ОУР: 2027 ЖЫЛ</h1><h2>${c.sub}</h2></div><div class="ic">${icons[c.icon]}</div></div>
<div class="base">${c.base}</div>
<table><tr><th>Төлем түрі</th><th>Сомасы, ₸</th><th>Өсім, ₸</th></tr>
${c.rows.map(r=>`<tr><td><div class="n">${r[0]}</div><div class="d">${r[1]}</div></td><td class="s">${r[2]}</td><td class="p"><span>+ ${r[3]}</span></td></tr>`).join('')}
<tr class="tot"><td><div class="n">ЖИНАҒЫ (ИТОГО)</div></td><td class="s"><span class="pill">${c.total[0]} ₸</span></td><td class="p"><span style="font-size:29px">+ ${c.total[1]} ₸</span></td></tr></table>
<div class="note">${c.note.replace('1 қаңтардан','<b>1 қаңтардан</b>')}</div>
</div></body></html>`;
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1350},deviceScaleFactor:2});
for(const c of cards){await p.setContent(html(c),{waitUntil:'networkidle'});await p.evaluate(()=>document.fonts.ready);
 await p.screenshot({path:'/home/user/-/oup_2027/'+c.file});
 const ov=await p.evaluate(()=>{const n=document.querySelector('.note').getBoundingClientRect(),t=document.querySelector('table').getBoundingClientRect();return [t.bottom,n.top]});console.log(c.file,ov);}
await b.close();})();
