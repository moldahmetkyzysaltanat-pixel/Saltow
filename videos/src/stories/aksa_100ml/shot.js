const {chromium}=require('playwright');
(async()=>{const N=+process.argv[2]||8;const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
await p.goto('file://'+__dirname+'/story.html');await p.evaluate(()=>document.fonts.ready);
for(let i=0;i<N;i++){await p.evaluate(i=>show(i),i);await p.waitForTimeout(400);
await p.screenshot({path:`out/story_0${i+1}.jpg`,type:'jpeg',quality:93});}
await b.close();})();
