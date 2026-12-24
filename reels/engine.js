// Minimal "space" motion-graphics engine for 9:16 reels.
// Usage: const R=Reel(canvas); R.load(script,timings); R.draw(t)
function Reel(cv){
const cx=cv.getContext('2d'),W=1080,H=1920,F='Montserrat,system-ui,sans-serif',F2='Unbounded,Montserrat,sans-serif';
const GOLD='#f6b93b',GRAYF='#5d606b',WHITE='#ffffff';
let S=null,TM=null,SC=1,t=0;
const cl=(v,a=0,b=1)=>Math.max(a,Math.min(b,v)),lerp=(a,b,k)=>a+(b-a)*k,sm=k=>k*k*(3-2*k),ease=k=>1-Math.pow(1-cl(k),3);
const rnd=(i)=>{const x=Math.sin(i*127.1+311.7)*43758.5453;return x-Math.floor(x)};
const stars=Array.from({length:150},(_,i)=>[rnd(i)*W,rnd(i+500)*H,rnd(i+900)*1.8+.4,rnd(i+1300)*6]);
const dust=Array.from({length:40},(_,i)=>[rnd(i+2000)*W,rnd(i+2500)*H,rnd(i+3000)*.6+.2]);

function txt(s,x,y,size,o={}){cx.save();cx.font=`${o.w||800} ${size}px ${o.f||F}`;cx.textAlign=o.al||'center';cx.textBaseline='middle';cx.letterSpacing=(o.ls||0)+'px';cx.globalAlpha*=o.a??1;
  if(o.glow){cx.shadowColor=o.glow;cx.shadowBlur=o.gb||28}cx.fillStyle=o.c||WHITE;cx.fillText(s,x,y);cx.restore()}
function fit(s,size,maxW,w=800,ls=0,f=F){cx.font=`${w} ${size}px ${f}`;cx.letterSpacing=ls+'px';const m=cx.measureText(s).width;cx.letterSpacing='0px';return m>maxW?size*maxW/m:size}
function lab(s,x,y,o={}){if(!s)return;const sz=fit(s,o.size||28,o.max||420,700,7);txt(s,x,y,sz,{w:700,ls:7,c:o.c||'#c9ccd6',a:o.a??1,glow:o.glow})}
function halo(x,y,r,col,a){if(a<=0)return;const g=cx.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,col.replace('A',a));g.addColorStop(1,col.replace('A',0));cx.save();cx.globalCompositeOperation='lighter';cx.fillStyle=g;cx.fillRect(x-r,y-r,2*r,2*r);cx.restore()}
// pill person, (x,y)=feet
function fig(x,y,s=1,k='gray',a=1){
  if(a<=0)return;cx.save();cx.globalAlpha*=a;
  const q=.85*s,col=k==='gold'?GOLD:k==='white'?'#f4f4f4':'#71737e';
  if(k==='gold')halo(x,y-80*q,200*s,'rgba(246,185,59,A)',.3);
  if(k==='white')halo(x,y-80*q,140*s,'rgba(255,240,210,A)',.1);
  cx.lineWidth=Math.max(2.2,3.4*s);cx.strokeStyle=col;cx.lineJoin=cx.lineCap='round';
  if(k!=='gray'){cx.shadowColor=k==='gold'?GOLD:'rgba(255,255,255,.6)';cx.shadowBlur=k==='gold'?18:8}
  cx.fillStyle='#050505';
  const cap=(x0,y0,w,h)=>{cx.beginPath();cx.roundRect(x0-w/2,y0,w,h,w/2);cx.fill();cx.stroke()};
  cap(x-11*q,y-76*q,17*q,76*q);cap(x+11*q,y-76*q,17*q,76*q);
  cx.beginPath();cx.roundRect(x-26*q,y-146*q,52*q,74*q,[18*q,18*q,10*q,10*q]);cx.fill();cx.stroke();
  cap(x-33*q,y-142*q,13*q,70*q);cap(x+33*q,y-142*q,13*q,70*q);
  cx.beginPath();cx.moveTo(x,y-146*q);cx.lineTo(x,y-156*q);cx.stroke();
  cx.beginPath();cx.arc(x,y-176*q,20*q,0,7);cx.fill();cx.stroke();
  cx.restore()}
function dash(x1,y1,x2,y2,col,p=1,a=1,w=3){if(p<=0||a<=0)return;cx.save();cx.globalAlpha*=a;cx.setLineDash([12,10]);cx.lineWidth=w;cx.strokeStyle=col;cx.beginPath();cx.moveTo(x1,y1);cx.lineTo(lerp(x1,x2,p),lerp(y1,y2,p));cx.stroke();cx.restore()}

function bg(){
  cx.fillStyle='#040406';cx.fillRect(0,0,W,H);
  let g=cx.createRadialGradient(W/2,380,0,W/2,380,700);g.addColorStop(0,'rgba(120,85,25,.35)');g.addColorStop(1,'rgba(0,0,0,0)');cx.fillStyle=g;cx.fillRect(0,0,W,H);
  g=cx.createRadialGradient(W/2,1150,0,W/2,1150,650);g.addColorStop(0,'rgba(70,52,20,.3)');g.addColorStop(1,'rgba(0,0,0,0)');cx.fillStyle=g;cx.fillRect(0,0,W,H);
  for(const[x,y,r,p]of stars){cx.globalAlpha=.12+.18*(.5+.5*Math.sin(t*1.3+p));cx.fillStyle='#e8d2a0';cx.fillRect(x,y,r,r)}
  for(const[x,y,sp]of dust){const yy=((y-t*20*sp)%H+H)%H;cx.globalAlpha=.4;cx.fillStyle=GOLD;cx.fillRect(x+Math.sin(t*.5+x)*10,yy,2.2,2.2)}
  cx.globalAlpha=1;
}
const B={};
B.lone=(b,u,T)=>{const e=ease(T/.6),y=1300;cx.save();cx.globalAlpha=e;cx.strokeStyle='rgba(255,255,255,.5)';cx.lineWidth=2;cx.beginPath();cx.moveTo(540,640);cx.lineTo(540,760);cx.stroke();cx.fillStyle=GOLD;cx.beginPath();cx.moveTo(500,790);cx.lineTo(580,790);cx.lineTo(560,760);cx.lineTo(520,760);cx.fill();
  const fl=.85+.15*Math.sin(T*9)*Math.sin(T*3.3);const g=cx.createLinearGradient(0,790,0,y);g.addColorStop(0,`rgba(246,185,59,${.28*fl})`);g.addColorStop(1,'rgba(246,185,59,0)');cx.fillStyle=g;cx.beginPath();cx.moveTo(505,790);cx.lineTo(575,790);cx.lineTo(760,y);cx.lineTo(320,y);cx.fill();cx.restore();
  halo(540,y,260,'rgba(246,185,59,A)',.25*e);dash(140,y+3,940,y+3,'rgba(255,255,255,.3)',1,e,2);fig(540,y,1.25,'white',e)};
B.text=(b,u,T)=>{const n=b.lines.length;b.lines.forEach((l,i)=>{const e=ease((T-.12*i)/.5),gold=i===b.gold,sz=fit(l,i===0&&n>1?70:90,900,800,2,F2);
  txt(l,W/2,1000+(i-(n-1)/2)*120+(1-e)*30,sz,{a:e,c:gold?GOLD:WHITE,glow:gold?'rgba(246,185,59,.7)':null,ls:2,f:F2})});
  if(b.gold===-1){}};
B.choice=(b,u,T)=>{const e=ease(T/.6),y=1010,L=230,R=850;let cxp=540,ck='white';
  const go=b.focus==='go'?ease((T-.4)/1.4):0;cxp=lerp(540,R,go);
  dash(0,y+4,W,y+4,'rgba(255,255,255,.25)',1,e,2);
  dash(540-40,y-40,L+50,y-40,'rgba(200,200,210,.6)',e);dash(540+40,y-40,R-60,y-40,GOLD,e);
  const lf=b.focus==='left'?1:b.focus==='go'?.4:.75;
  fig(L,y,1,'gray',e*lf);lab(b.left,L,y-170,{a:e*lf});lab(b.leftSub,L,y+60,{a:e*lf,size:26});
  const rp=b.focus==='go'?1:b.focus==='left'?.5:.85;
  halo(R,y-60,190+(b.focus==='go'?60*Math.sin(T*3):0),'rgba(246,185,59,A)',.22*e*rp);
  fig(R,y,1,'gold',e*rp);lab(b.right,R,y-170,{c:GOLD,a:e*rp,glow:'rgba(246,185,59,.6)'});lab(b.rightSub,R,y+60,{a:e*rp,size:26,c:'#e9d3a2'});
  fig(cxp,y,1.15,go>.95?'gold':ck,e);if(go<.5)lab(b.center,540,y+60,{a:e*(1-go*2),c:'#fff'});};
B.crowd=(b,u,T)=>{const e=ease(T/.6),y0=1060;
  for(let r=0;r<4;r++)for(let i=0;i<10;i++){const x=((i*130+r*55-T*70)%1400+1400)%1400-160,y=y0-60+r*48,s=.55+r*.06;fig(x,y,s,'gray',e*(.35+r*.15))}
  lab(b.label,300,820,{a:e});
  const mx=b.opp?lerp(540,700,ease(T/3)):540;
  fig(mx,y0+150,1.1,b.gold?'gold':'white',e);
  lab(b.me,mx,y0+215,{a:e,c:b.gold?GOLD:'#fff',glow:b.gold?'rgba(246,185,59,.6)':null});
  if(b.opp){cx.save();cx.globalAlpha=e*.8;txt('→',mx+120,y0+100,50,{c:b.gold?GOLD:'#fff'});txt('←',200,y0-150,44,{c:'#888'});cx.restore()}};
B.graph=(b,u,T)=>{const e=ease(T/.5),x0=140,x1=940,mid=960,yUp=620,yDn=1300,sh=b.show;
  cx.save();cx.globalAlpha=e;cx.strokeStyle='rgba(255,255,255,.25)';cx.lineWidth=2;cx.beginPath();cx.moveTo(x0,560);cx.lineTo(x0,1340);cx.lineTo(x1+40,1340);cx.stroke();cx.restore();
  const draw=(fn,col,p,w=5,gl)=>{cx.save();cx.globalAlpha=e;cx.lineWidth=w;cx.strokeStyle=col;if(gl){cx.shadowColor=col;cx.shadowBlur=20}cx.beginPath();for(let i=0;i<=200*p;i++){const k=i/200;cx[i?'lineTo':'moveTo'](lerp(x0,x1,k),fn(k))}cx.stroke();cx.restore();return[lerp(x0,x1,p),fn(p)]};
  const up=k=>mid-(Math.log(Math.pow(1.01,365*k))/Math.log(37.8))*(mid-yUp),dn=k=>mid+(-Math.log(Math.pow(.99,365*k))/Math.log(1/0.0255))*(yDn-mid);
  if(sh==='up'||sh==='both'||sh==='start'){const p=sh==='up'?ease(T/2.2):1,[ex,ey]=draw(up,GOLD,p,6,1);fig(ex,ey,.55,'gold');if(p>.9||sh!=='up'){lab('×37,8',ex-20,ey-110,{c:GOLD,size:40});}lab('+1% КҮН САЙЫН',300,yUp-20,{c:GOLD,size:24})}
  if(sh==='both'||sh==='start'){const p=sh==='both'?ease(T/2.2):1,[ex,ey]=draw(dn,'#8a8d99',p,5);fig(ex,ey,.55,'gray');if(p>.9||sh==='start')lab('×0,03',ex-20,ey+60,{size:40});lab('−1% КҮН САЙЫН',300,yDn+10,{size:24})}
  if(sh==='start'){const z=ease(T/1);cx.save();cx.globalAlpha=z;cx.strokeStyle='#fff';cx.lineWidth=3;cx.setLineDash([8,8]);cx.strokeRect(x0+5,mid-40,170,80);cx.restore();lab('1 АЙ: АЙЫРМАШЫЛЫҚ ЖОҚ',540,mid+170,{a:z,size:30,c:'#fff'})}
  lab('1 ЖЫЛ',x1,1380,{a:e,size:24});
  if(sh==='wave1'||sh==='wave2'){const wv=k=>mid+60-Math.sin(k*18)*170*(1-k*.3);draw(wv,'#8a8d99',sh==='wave1'?ease(T/2.5):1,5);lab('МОТИВАЦИЯ',300,700,{size:26});
    if(sh==='wave2'){const[ex,ey]=draw(k=>mid+150-k*480,GOLD,ease(T/2.5),6,1);fig(ex,ey,.55,'gold');lab('ТӘРТІП',ex-40,ey-110,{c:GOLD,size:34})}}
  if(sh==='spike'||sh==='slow'){const sp=k=>k<.35?mid+200-Math.pow(k/.35,3)*600:mid-400+Math.min(1,(k-.35)/.12)*620;draw(sp,'#8a8d99',sh==='spike'?ease(T/2.2):1,5);lab('ЖЫЛДАМ',380,560,{size:26});
    if(sh==='slow'){const[ex,ey]=draw(k=>mid+200-Math.pow(k,2.2)*650,GOLD,ease(T/2.5),6,1);fig(ex,ey,.55,'gold');lab('ТҰРАҚТЫ',ex-60,ey-110,{c:GOLD,size:34})}}};
B.clock=(b,u,T)=>{const e=ease(T/.5),cx0=540,cy0=960,r=250,tot=b.segs.reduce((a,s)=>a+s[1],0),p=ease(T/1.6);let a0=-Math.PI/2;
  b.segs.forEach(([n,v],i)=>{const a1=a0+v/tot*Math.PI*2,hl=i===b.hl,gold=hl||(b.hl===-1&&i===b.segs.length-1);const end=Math.min(a1,-Math.PI/2+p*Math.PI*2);
    if(end>a0){cx.save();cx.globalAlpha=e;cx.lineWidth=hl?70:54;cx.strokeStyle=gold?GOLD:['#4b4e5a','#5f6270','#3e414c','#6b6e7c','#555865'][i%5];if(gold){cx.shadowColor=GOLD;cx.shadowBlur=25}cx.beginPath();cx.arc(cx0,cy0,r,a0+.015,end-.015);cx.stroke();cx.restore()}
    const am=(a0+a1)/2;if(p*Math.PI*2-Math.PI/2>am)lab(n,cx0+Math.cos(am)*(r+120),cy0+Math.sin(am)*(r+100),{size:24,c:gold?GOLD:'#c9ccd6',max:300});a0=a1});
  txt(b.center,cx0,cy0,fit(b.center,64,360),{a:e,c:b.hl>=0?GOLD:'#fff'})};
B.wall=(b,u,T)=>{const e=ease(T/.5),y=1150;dash(0,y+4,W,y+4,'rgba(255,255,255,.25)',1,e,2);
  let h=560,mx=220,brk=0;if(b.phase==='shrink'){mx=lerp(220,470,ease(T/2.5));h=lerp(560,170,ease(T/2.5))}if(b.phase==='break'){mx=lerp(470,620,ease(T/1.5));h=170;brk=ease((T-.6)/1.2)}
  fig(900,y,1,'gold',e);lab(b.goal,900,y-180,{c:GOLD,a:e});
  if(brk<1){for(let i=0;i<6;i++){const fx=600+(i%2)*45,fy=y-h+Math.floor(i/2)*h/3,dx=brk*(i%2?260:-220)*(1+i*.2),dy=brk*(-120+i*90);cx.save();cx.globalAlpha=e*(1-brk);cx.translate(fx+dx,fy+dy);cx.rotate(brk*(i-2.5)*.6);cx.fillStyle='#2a2c35';cx.strokeStyle='#6b6e7c';cx.lineWidth=2;cx.fillRect(0,0,45,h/3);cx.strokeRect(0,0,45,h/3);cx.restore()}
    lab(b.label,622,y-h-50,{a:e*(1-brk),size:30,c:'#fff'})}
  fig(mx,y,1.1,brk>.5?'gold':'white',e)};
B.orbit=(b,u,T)=>{const e=ease(T/.5),c0=[540,960],n=b.items.length,brk=b.brk?ease((T-.5)/1.5):0;
  b.items.forEach((s,i)=>{const a=i/n*Math.PI*2+T*.35-Math.PI/2,r=lerp(310,560,brk),x=c0[0]+Math.cos(a)*r,y=c0[1]+Math.sin(a)*r*1.15;
    const pl=b.pull&&!b.brk?Math.sin(T*4+i)*.5+.5:0;
    dash(c0[0],c0[1]-40,x,y-30,`rgba(200,200,210,${.5+pl*.4})`,1,e*(1-brk));
    fig(x,y,.6,'gray',e*(1-brk*.7));lab(s,x,y+40,{size:22,a:e*(1-brk),max:260})});
  const jit=b.pull&&!b.brk?Math.sin(T*23)*4:0;fig(c0[0]+jit,c0[1]+40,1.1,brk>.4?'gold':'white',e);lab(b.center,c0[0],c0[1]+110,{a:e,c:brk>.4?GOLD:'#fff'})};
B.mirror=(b,u,T)=>{const e=ease(T/.5),y=1060,L=260,R=820,small=b.mode==='small';const go=b.go?ease((T-.3)/2):0;
  dash(0,y+4,W,y+4,'rgba(255,255,255,.25)',1,e,2);
  fig(lerp(L,R-140,go*.55),y,small?.7:1,'white',e);lab(b.now,L,small?y-140:y-180,{a:e,size:24});
  fig(R,y,small?1.7:1.1,'gold',e);lab(b.future,R,small?y-320:y-190,{c:GOLD,a:e,glow:'rgba(246,185,59,.6)',size:24});
  dash(L+60,y-50,R-70,y-50,GOLD,ease((T-.3)/1),e*.8);if(b.gap)lab(b.gap,540,y-100,{a:ease((T-.5)/.6),c:'#fff',size:26})};
B.stairs=(b,u,T)=>{const e=ease(T/.5),n=b.steps.length,sw=160,sh=110,x0=540-(n*sw)/2-20,y0=1300;
  cx.save();cx.globalAlpha=e;cx.strokeStyle='rgba(255,255,255,.55)';cx.lineWidth=3;cx.beginPath();cx.moveTo(x0-80,y0);for(let i=0;i<n;i++){cx.lineTo(x0+i*sw,y0-i*sh);cx.lineTo(x0+i*sw,y0-(i+1)*sh);cx.lineTo(x0+(i+1)*sw,y0-(i+1)*sh)}cx.stroke();cx.restore();
  b.steps.forEach((s,i)=>lab(s,x0+i*sw+sw/2,y0-i*sh-(i+1)*0+40-sh,{size:21,a:e,c:i<b.to?'#fff':'#8a8d99',max:sw-10}));
  const topX=x0+n*sw-20,topY=y0-n*sh;fig(topX,topY,1,'gold',e);lab(b.top,topX,topY-170,{c:GOLD,a:e});
  const k=b.to===0?0:Math.min(n,b.to)*ease((T-.3)/2.2),st=Math.min(n-1,Math.floor(k)),f=k-st;
  let px,py;if(b.to===0){px=x0-50;py=y0}else{px=x0+lerp(st*sw,(st+1)*sw,f)-sw/2+20;py=y0-(st+1)*sh+(f<.3?0:0)}fig(px,py,.9,'white',e);};
B.grow=(b,u,T)=>{const e=ease(T/.5),y=1100;dash(0,y,W,y,'rgba(255,255,255,.35)',1,e,2);
  cx.fillStyle='rgba(30,30,38,.8)';cx.globalAlpha=e;cx.fillRect(0,y+2,W,500);cx.globalAlpha=1;
  const rp=b.roots*ease(T/2.5);
  const root=(x,yy,a,len,d,p)=>{if(d>5||p<=0)return;const l=len*Math.min(1,p*1.4),ex=x+Math.sin(a)*l,ey=yy+Math.cos(a)*l;cx.beginPath();cx.moveTo(x,yy);cx.lineTo(ex,ey);cx.stroke();if(p>.35){root(ex,ey,a-.45,len*.72,d+1,p-.2);root(ex,ey,a+.4,len*.7,d+1,p-.25)}};
  cx.save();cx.strokeStyle=GOLD;cx.lineWidth=3;cx.shadowColor=GOLD;cx.shadowBlur=12;cx.globalAlpha=e;root(540,y+4,0,120,0,rp);cx.restore();
  cx.save();cx.globalAlpha=e;cx.fillStyle=GOLD;cx.beginPath();cx.ellipse(540,y-2,12,8,0,0,7);cx.fill();cx.restore();
  if(b.sprout){const s=ease((T-.2)/2.5);cx.save();cx.strokeStyle='#fff';cx.lineWidth=5;cx.shadowColor='#fff';cx.shadowBlur=14;cx.beginPath();cx.moveTo(540,y);cx.lineTo(540,y-420*s);cx.stroke();
    for(let i=1;i<=4;i++)if(s>i/5){const yy=y-i*90,l=70*Math.min(1,(s-i/5)*4);cx.beginPath();cx.moveTo(540,yy);cx.quadraticCurveTo(540+(i%2?1:-1)*l,yy-50,540+(i%2?1:-1)*l*1.4,yy-30);cx.stroke()}cx.restore();
    if(s>.8)halo(540,y-430,160,'rgba(246,185,59,A)',.35)}
  lab(b.label,540,b.sprout?560:y-160,{a:e,c:b.sprout?GOLD:'#fff',size:32})};
B.counter=(b,u,T)=>{const e=ease(T/.4),k=ease((T-.2)/1.8),v=Math.round(lerp(b.from,b.to,k));const s=v.toLocaleString('ru-RU').replace(/\u00a0/g,' ')+(b.suffix||'');
  halo(540,930,420,'rgba(246,185,59,A)',.18*e);txt(s,540,930,fit(s,150,960),{a:e,c:k>.98?GOLD:'#fff',glow:k>.98?'rgba(246,185,59,.7)':null});lab(b.label,540,1080,{a:e,size:30})};
B.circle=(b,u,T)=>{const e=ease(T/.5),c0=[540,1000],n=b.items.length;
  b.items.forEach((s,i)=>{const a=i/n*Math.PI*2-Math.PI/2,x=c0[0]+Math.cos(a)*320,y=c0[1]+Math.sin(a)*300;const g=b.gold&&ease((T-.3-i*.25)/.5)>.5;
    dash(c0[0],c0[1]-40,x,y-35,g?GOLD:'rgba(200,200,210,.5)',ease((T-i*.1)/.6),e);fig(x,y,.7,g?'gold':'gray',e);lab(s,x,y+42,{size:22,c:g?GOLD:'#c9ccd6',a:e})});
  fig(c0[0],c0[1],1.1,'white',e);lab(b.center,c0[0],c0[1]+60,{a:e,c:'#fff'})};
B.path=(b,u,T)=>{const e=ease(T/.5),y=1060,x0=120,x1=960;dash(x0,y+4,x1,y+4,'rgba(255,255,255,.4)',1,e,2);
  b.labels.forEach((s,i)=>{const x=lerp(x0+120,x1-80,i/(b.labels.length-1));cx.save();cx.globalAlpha=e;cx.fillStyle='rgba(255,255,255,.5)';cx.fillRect(x-1,y-6,3,20);cx.restore();lab(s,x,y+60,{size:22,a:e,c:s==='ЖЕҢІС'||i===b.labels.length-1&&s?GOLD:'#c9ccd6',max:200})});
  fig(x1,y,1,'gold',e);lab(b.goal,x1-40,y-180,{c:GOLD,a:e,glow:'rgba(246,185,59,.6)'});
  const dropAt=b.drop?.35:2,tt=ease((T-.2)/2.6);const p=lerp(b.from,b.to,b.drop?(tt<dropAt?tt*.4/dropAt:.4+(tt-dropAt)/(1-dropAt)*.6):tt);
  const x=lerp(x0,x1,p),bob=Math.abs(Math.sin(T*8))*6*(b.from!==b.to?1:0);
  if(b.carry){const dropped=b.drop&&tt>dropAt;const bx=dropped?lerp(x0,x1,lerp(b.from,b.to,.4))-40:x-55,by=dropped?y-30:y-110-bob;cx.save();cx.globalAlpha=e;cx.fillStyle='#3a3c46';cx.strokeStyle='#8a8d99';cx.lineWidth=3;cx.beginPath();cx.arc(bx,by,48,0,7);cx.fill();cx.stroke();cx.restore();lab(b.carry,bx,by-80,{size:22,a:e})}
  fig(x,y-bob,1,p>.84?'gold':'white',e)};
B.cta=(b,u,T)=>{const e=ease(T/.5),pu=1+Math.sin(T*5)*.04;
  txt('ЖАЗЫЛЫП ҚОЙ',540,800,fit('ЖАЗЫЛЫП ҚОЙ',96,940),{a:e,ls:2});
  cx.save();cx.globalAlpha=e;cx.translate(540,960);cx.scale(pu,pu);cx.fillStyle=GOLD;cx.shadowColor=GOLD;cx.shadowBlur=40;cx.beginPath();cx.roundRect(-210,-55,420,110,55);cx.fill();cx.restore();
  txt('+ ЖАЗЫЛУ',540,962,46,{a:e,c:'#141008'});lab(b.sub,540,1110,{a:e,c:GOLD,size:30})};

function caption(text,u,a){if(a<=0||!text)return;const words=text.split(' '),maxW=920,sz=50;cx.font=`700 ${sz}px ${F}`;cx.letterSpacing='0px';
  const lines=[];let cur=[];for(const w of words){const tr=[...cur,w].join(' ');if(cx.measureText(tr).width>maxW&&cur.length){lines.push(cur);cur=[w]}else cur.push(w)}lines.push(cur);
  const total=text.length;let acc=0;const y0=1620-(lines.length-1)*34;
  lines.forEach((ln,li)=>{const full=ln.join(' ');let x=540-cx.measureText(full).width/2;
    ln.forEach(w=>{acc+=w.length+1;const on=acc/total<=u+.02;cx.save();cx.globalAlpha=a*(on?1:.38);cx.font=`700 ${sz}px ${F}`;cx.textBaseline='middle';cx.fillStyle='#fff';cx.shadowColor='rgba(0,0,0,.8)';cx.shadowBlur=8;cx.fillText(w,x,y0+li*68);cx.restore();x+=cx.measureText(w+' ').width})})}

function load(s,tm){S=s;TM=tm}
function draw(time){t=time;SC=cv.width/W;cx.setTransform(SC,0,0,SC,0,0);bg();if(!S)return;
  let i=TM.findIndex(m=>time>=m.s&&time<m.e);if(i<0)i=time<TM[0].s?0:TM.length-1;const m=TM[i],b=S.beats[i],T=time-m.s,d=m.e-m.s;
  const out=i<TM.length-1?cl((m.e-time)/.22):1;cx.save();cx.globalAlpha=out;cx.translate(540,1110);cx.scale(1.15,1.15);cx.translate(-540,-1040);(B[i===0&&b.type==='text'?'lone':b.type]||B.text)(b,T/d,T);cx.restore();
  const tl=S.beats[0].lines,gi=S.beats[0].gold;tl.forEach((l,j)=>{const sz=fit(l,j===gi?96:80,960,800,3,F2);txt(l,540,400+j*112-(tl.length-1)*56,sz,{f:F2,ls:3,c:j===gi?GOLD:WHITE,glow:j===gi?'rgba(246,185,59,.55)':'rgba(255,255,255,.25)',gb:22})});
  const vu=cl((time-m.s)/m.v);caption(b.say,vu,out*cl(T/.2));
  lab('30 КҮН · 30 САБАҚ  —  '+S.day+' / 30',540,170,{size:22,c:'#a08a5c'});
  const pr=cl(time/TM[TM.length-1].e);cx.fillStyle='rgba(255,255,255,.15)';cx.fillRect(140,208,800,3);cx.fillStyle=GOLD;cx.fillRect(140,208,800*pr,3);
  const v=cx.createRadialGradient(W/2,H/2,H*.35,W/2,H/2,H*.8);v.addColorStop(0,'rgba(0,0,0,0)');v.addColorStop(1,'rgba(0,0,0,.6)');cx.fillStyle=v;cx.fillRect(0,0,W,H);
  if(time<.12){cx.fillStyle=`rgba(0,0,0,${1-time/.12})`;cx.fillRect(0,0,W,H)}}
return{load,draw};
}
