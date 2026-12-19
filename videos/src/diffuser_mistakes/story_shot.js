const {chromium}=require('playwright');
const S=[
 {t:4.6,s:0,pill:'ДИФФУЗОР КЕҢЕСТЕРІ',title:'Иісі сезілмей ме?<br><b>4 қатені</b> тексеріңіз',tip:'Әр қатені келесі статустан қараңыз →',ok:false},
 {t:10.6,s:1,pill:'1-ҚАТЕ',title:'Күн түсетін<br>жерге <b>қою</b>',sub:'Күн сәулесі иісті тез ұшырып жібереді',tip:'Дұрысы: көлеңкелі, салқын жерге қойыңыз'},
 {t:15.9,s:2,pill:'2-ҚАТЕ',title:'Батареяның<br><b>жанына қою</b>',sub:'Жылу иісті тез бітіреді',tip:'Дұрысы: жылу көзінен алыс ұстаңыз'},
 {t:26.2,s:3,pill:'3-ҚАТЕ',title:'Бөлмеге сай емес<br><b>көлем</b>',sub:'Үлкен бөлмеге кішкентай диффузор жеткіліксіз',tip:'Дұрысы: үлкен бөлмеге — 120–125 мл'},
 {t:35.9,s:4,pill:'4-ҚАТЕ',title:'Есік не желдеткіштің<br><b>алдына қою</b>',sub:'Ауа иісті бөлмеде тұрғызбай алып кетеді',tip:'Дұрысы: ауа ағыны жоқ тыныш жерге қойыңыз'},
 {t:43.9,s:5,pill:'НӘТИЖЕ',title:'Иіс <b>ұзаққа</b><br>сақталады',sub:'Осы қателерді қайталамасаңыз жеткілікті',tip:'AKSA диффузорлары · Түркия · Халал',ok:true},
 {t:47.6,s:6,pill:'ZAMZAM × AKSA',title:'Сақтап қойыңыз,<br><b>досыңызға</b> жіберіңіз',sub:'Бағасы мен толық ақпарат — профильдегі сілтеме',tip:'WA',ok:true}];
(async()=>{const [,,html,out]=process.argv;const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
await p.goto('file://'+html);await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(400);
await p.addStyleTag({content:`#caps,#t1,#t2,#t4,#t3a,#h_chip,#b1,#b2,#b3,#b4,#b5{display:none!important}
#panel{position:absolute;left:50px;width:980px;top:1250px;background:#fff;border-radius:44px;box-shadow:0 24px 60px rgba(22,23,70,.14);padding:40px 46px 42px;z-index:50}
#panel .pl{display:inline-block;height:50px;line-height:50px;border-radius:25px;padding:0 24px;background:#161746;color:#fff;font-size:21px;font-weight:800;letter-spacing:.22em}
#panel .pl.r{background:#F0516A}#panel .pl.g{background:#22C55E}
#panel .tt{margin-top:22px;font-size:62px;font-weight:900;line-height:1.12;color:#161746}
#panel .tt b{background:#161746;color:#fff;padding:0 14px 4px;border-radius:14px}
#panel .sb{margin-top:18px;font-size:31px;font-weight:600;color:#4a4c80;line-height:1.35}
#panel .tp{margin-top:24px;display:flex;align-items:center;gap:16px;background:#EEF0FB;border-radius:24px;padding:18px 22px;font-size:29px;font-weight:800;color:#161746}
#panel .tp i{width:46px;height:46px;border-radius:50%;background:#22C55E;color:#fff;display:flex;align-items:center;justify-content:center;font-style:normal;font-size:26px;flex:none}
#panel .wa{margin-top:24px;display:inline-flex;align-items:center;gap:16px;height:96px;border-radius:48px;background:#25D366;color:#fff;font-size:38px;font-weight:800;padding:0 40px}`});
for(let i=0;i<S.length;i++){const s=S[i];
 await p.evaluate(s=>{render(s.t);
  for(let k=0;k<7;k++){const e=document.getElementById('s'+k);e.style.transformOrigin='50% 0';e.style.transform=s.s==5?'translateY(-40px) scale(.82)':(s.s==6?'translateY(60px) scale(.95)':'translateY(-70px) scale(.9)')}
  let pn=document.getElementById('panel');if(!pn){pn=document.createElement('div');pn.id='panel';document.body.appendChild(pn)}
  const cls=s.s==0?'':(s.ok?'g':'r');
  let tip=s.tip=='WA'?`<div class="wa">WhatsApp-қа жазу</div>`:`<div class="tp"><i>${s.s==0?'→':'✓'}</i>${s.tip}</div>`;
  pn.innerHTML=`<span class="pl ${cls}">${s.pill}</span><div class="tt">${s.title}</div>${s.sub?`<div class="sb">${s.sub}</div>`:''}${tip}`;
  pn.style.top=Math.min(1250,1640-pn.offsetHeight)+'px';
 },s);
 await p.waitForTimeout(120);
 await p.screenshot({path:`${out}/story_${String(i+1).padStart(2,'0')}.jpg`,type:'jpeg',quality:93});}
await b.close();})();
