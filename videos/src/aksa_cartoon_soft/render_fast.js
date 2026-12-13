const {chromium}=require('playwright');
(async()=>{
 const [,,html,outdir,fps,dur,only]=process.argv;
 const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
 await p.goto('file://'+html);await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(300);
 const times=only?only.split(',').map(Number):[...Array(Math.round(dur*fps)).keys()].map(i=>i/fps);
 for(let i=0;i<times.length;i++){await p.evaluate(t=>{const D=0.30,K=1.042,V=49.56/K;const v=t-D;const vo=v<=V?v*K:v+(49.56-V);render(vo+D)},times[i]);
   await p.screenshot({path:`${outdir}/${String(i).padStart(4,'0')}.png`,omitBackground:true});}
 await b.close();
})();
