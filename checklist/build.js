const {chromium}=require('playwright');const fs=require('fs');
const items=[
["Есептердің бәрі тапсырылды ма?","Салық төлеуші кабинетінде жыл бойғы есептер тізімін ашыңыз. Әр есептің қабылданғанын көріңіз.","Есепті жібердім деп ойлайды, ал жүйе оны қабылдамаған болып шығады.","Тапсырылмаған есепті хабарлама күтпей, қазір тапсырыңыз."],
["Есептегі табыс нақты түсіммен бірдей ме?","Банк көшірмесі мен касса түсімін есептегі табыспен салыстырыңыз.","Картамен төлем кассада да, банкте де тұрады. Оны екі рет қоспаңыз. Қарыз бен өз салған ақшаңыз табыс емес.","Айырманың себебін табыңыз. Табыс кем көрсетілсе, қосымша есеп тапсырыңыз."],
["ЭСФ пен актілер толық па?","Жыл бойғы сатуларды ЭСФ жүйесіндегі шоттармен бір-бірлеп салыстырыңыз. Келген шоттарды да қараңыз.","Жұмыс бітті, ақша түсті, бірақ акт қол қойылмай қалды. Немесе жеткізуші шотын кері қайтарып алған.","Серіктесіңізге бүгін жазып, жетпеген құжатты сұраңыз."],
["Шығындардың құжаты бар ма?","Әр ірі шығынға төртеуін тексеріңіз: келісімшарт, акт немесе накладная, ЭСФ немесе чек, төлем құжаты.","Тек аударым түбіртегі бар, ал не үшін төленгені көрінбейді. Немесе үйге алған зат бизнес шығынына кіріп кеткен.","Құжатын жинаңыз. Табылмаса, ол шығынды шегерімге қоспаңыз."],
["Жалақы салықтары толық төленді ме?","Үш санды салыстырыңыз: есептелген жалақы, 200.00 есебіндегі сома, нақты төлем.","Төлем басқа айға немесе қате КБК-ға кеткен. ИП иесі өзі үшін төлемді ұмытып кеткен.","Жетпегенін төлеңіз. Қате кеткен төлемді түзетуге өтініш беріңіз."],
["Салық алдында қарызыңыз жоқ па?","Кабинеттен дербес шот үзіндісін алыңыз. Әр салықты бөлек қараңыз. Хабарламалар бөлімін де ашыңыз.","Бір салықтан артық төлем, екіншісінен қарыз тұр. Жалпы сомаға қарасаңыз, байқалмайды.","Қарызды жабыңыз. Камералдық хабарлама келсе, жауап беруге 30 жұмыс күні бар."],
["Режиміңіз келесі жылға сай ма?","Жылдық табысыңызды, қызмет түріңізді (ОКЭД) және жоспарыңызды қараңыз.","Жаңа қызмет түрін қосады, ал ол упрощёнкаға рұқсат етілмеген болып шығады.","Режимді ауыстырмай тұрып екі нұсқаның салығын есептеп, салыстырыңыз."]];
items[5][0]="Салықтан қарызыңыз жоғын тексердіңіз бе?";
const brand=`<div class=brand><b>MOLDIR BOLEBAY</b><span>САЛЫҚ БОЙЫНША КЕҢЕСШІ</span></div>`;
const card=(i)=>{const t=items[i];return `<div class=card><div class=h><div class=n>${i+1}</div><h2>${t[0]}</h2></div>
<div class=r><i>Қалай тексеремін</i><p>${t[1]}</p></div><div class=r><i>Жиі қате</i><p>${t[2]}</p></div><div class="r fix"><i>Не істеймін</i><p>${t[3]}</p></div>
<div class=ans><span>Иә</span><span>Жоқ</span><span>Білмеймін</span></div></div>`};
const P=[];
P.push(`<div class=cover><div class=k>ИП мен ТОО иелеріне</div><h1>Жылды<br>дұрыс жабу</h1><div class=big>7 тексеріс</div><p class=lead>Хабарлама келмей тұрып, қатені өзіңіз табыңыз.</p>
<div class=how><h3>Қалай қолдану керек</h3><p><b>1.</b> Әр сұраққа шынайы жауап беріңіз.</p><p><b>2.</b> «Жоқ» пен «Білмеймін» жауаптарын санаңыз.</p><p><b>3.</b> Соңғы беттен нәтижеңізді қараңыз.</p></div></div>`);
P.push(card(0)+card(1),card(2)+card(3),card(4)+card(5));
P.push(card(6)+`<div class=card><h2 class=dt>Ұмытпайтын күндер · 2027</h2>
<div class=d><b>15 ақпан</b><p>910.00 (2026 жылдың 2-жартысы), 200.00 және 300.00 (4-тоқсан) есептерін тапсыру</p></div>
<div class=d><b>25 ақпан</b><p>Осы есептер бойынша салықты төлеу</p></div>
<div class=d><b>31 наурыз</b><p>Жылдық есеп: ОУР-дағы ИП 220.00, ТОО 100.00</p></div>
<div class=d><b>12 сәуір</b><p>Жылдық есеп бойынша салықты төлеу</p></div></div>`);
P.push(`<h1 class=res>Нәтижеңіз</h1><p class=sub>Неше рет «Жоқ» немесе «Білмеймін» дедіңіз?</p>
<div class=s><b>0</b><div><h3>Жылды тыныш жабасыз</h3><p>Құжаттарды бір папкаға жинап, есеп күндерін күнтізбеге белгілеңіз.</p></div></div>
<div class=s><b>1–2</b><div><h3>Өзіңіз түзете аласыз</h3><p>Сол тармақтың «Не істеймін» бөлігінен бастаңыз. Есеп тапсырғанша уақыт бар.</p></div></div>
<div class=s><b>3+</b><div><h3>Маманмен бірге қараңыз</h3><p>Қателер бір-бірімен байланысты болуы мүмкін. Алдымен қайсысын түзету керегін анықтап алған дұрыс.</p></div></div>
<div class=cta><h3>Сұрағыңыз қалды ма?</h3><p>Direct-ке жазыңыз</p><div class=at>@moldir_bolebay</div><p class=who>Бөлебай Мөлдір · 1-санаттағы салық кеңесшісі<br>15 жыл салық органында жұмыс істеген</p></div>
<p class=note>Чек-лист 2026 жылғы желтоқсанда жасалды. Есеп тапсырар алдында мерзімді kgd.gov.kz сайтынан нақтылаңыз.</p>`);
const css=`@page{size:1080px 1350px;margin:0}*{box-sizing:border-box;margin:0;padding:0}body{font-family:Inter;color:#fff;background:#0B1A30}
.p{width:1080px;height:1350px;padding:52px 56px 46px;background:linear-gradient(160deg,#152A4C,#0B1A30 60%);display:flex;flex-direction:column;gap:26px;position:relative;page-break-after:always;overflow:hidden}
.p:last-child{page-break-after:auto}
.brand{display:flex;justify-content:space-between;align-items:center;font-size:22px;color:#DEC188}.brand b{font-weight:800}.brand span{color:#B2BED2}
.card{flex:1;background:#13294A;border-radius:24px;padding:28px 34px;display:flex;flex-direction:column;justify-content:space-between}
.h{display:flex;gap:20px;align-items:center}.n{flex:none;width:62px;height:62px;border-radius:50%;background:#C4A062;color:#0B1A30;font-weight:800;font-size:36px;display:flex;align-items:center;justify-content:center}
h2{font-family:"Inter Display";font-size:40px;line-height:1.15;font-weight:800}
.r{display:grid;grid-template-columns:200px 1fr;gap:18px}.r i{font-style:normal;color:#B2BED2;font-size:25px;line-height:1.35}.r p{font-size:28px;line-height:1.35}.fix i,.fix p{color:#DEC188;font-weight:600}
.ans{display:flex;gap:40px;font-size:28px;font-weight:600}.ans span::before{content:"";display:inline-block;width:32px;height:32px;border:3px solid #C4A062;border-radius:8px;margin-right:14px;vertical-align:-6px}
.cover{flex:1;display:flex;flex-direction:column;justify-content:center}.k{font-size:32px;color:#B2BED2;margin-bottom:22px}h1{font-family:"Inter Display";font-size:136px;line-height:1.02;font-weight:800}
.big{align-self:flex-start;background:#C4A062;color:#0B1A30;font-weight:800;font-size:64px;border-radius:20px;padding:12px 34px;margin:36px 0}.lead{font-size:42px;line-height:1.35;max-width:850px}
.how{margin-top:64px;border-top:2px solid #C4A062;padding-top:32px}h3{font-size:36px;font-weight:800;margin-bottom:10px}.how p{font-size:32px;line-height:1.6}.how b{color:#DEC188}
.dt{color:#DEC188}.d{display:grid;grid-template-columns:220px 1fr;gap:18px;font-size:28px;line-height:1.35}.d b{font-size:34px;font-weight:800}
.res{font-size:84px}.sub{font-size:34px;color:#B2BED2;margin-top:-10px}.s{display:grid;grid-template-columns:150px 1fr;gap:26px;align-items:center;background:#13294A;border-radius:24px;padding:24px 32px}.s>b{font-family:"Inter Display";font-size:68px;color:#DEC188;font-weight:800}.s p{font-size:28px;line-height:1.35}.s h3{font-size:34px}
.cta{flex:1;background:#C4A062;color:#0B1A30;border-radius:24px;padding:26px;text-align:center;display:flex;flex-direction:column;justify-content:center}.cta p{font-size:28px;line-height:1.35}.at{font-size:58px;font-weight:800;margin:4px 0 14px}.cta .who{font-weight:600}.note{font-size:22px;line-height:1.35;color:#B2BED2}`;
const html=`<!DOCTYPE html><html lang=kk><meta charset=utf-8><style>${css}</style><body>${P.map(x=>`<section class=p>${brand}${x}</section>`).join('')}</body></html>`;
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1350},deviceScaleFactor:2});await p.setContent(html);await p.evaluate(()=>document.fonts.ready);
console.log(await p.evaluate(()=>[...document.querySelectorAll('.p')].map(s=>{const l=s.lastElementChild.getBoundingClientRect(),q=s.getBoundingClientRect();return [Math.round(q.bottom-l.bottom),...[...s.querySelectorAll('.card,.cta')].map(c=>c.scrollHeight-c.clientHeight)].join('/')})));
await p.pdf({path:'zhyldy-zhabu-cheklist.pdf',width:'1080px',height:'1350px',printBackground:true});
let i=0;for(const s of await p.$$('.p'))await s.screenshot({path:`bet-${++i}.png`});await b.close()})();
