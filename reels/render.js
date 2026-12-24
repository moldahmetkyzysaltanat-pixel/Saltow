// usage: node render.js WORKDIR OUTDIR [days...]   (needs playwright + ffmpeg)
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');const {spawn}=require('child_process');
const [WORK,OUT,...only]=process.argv.slice(2);const FPS=30;
const scripts=JSON.parse(fs.readFileSync(path.join(__dirname,'scripts.json')));
(async()=>{fs.mkdirSync(OUT,{recursive:true});
const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+path.join(__dirname,'render.html'));
await p.evaluate(async()=>{await document.fonts.load('800 40px Montserrat');await document.fonts.load('700 40px Montserrat');await document.fonts.load('800 40px Unbounded');await document.fonts.ready});
for(const s of scripts){if(only.length&&!only.includes(String(s.day)))continue;
  const id=String(s.day).padStart(2,'0'),tm=JSON.parse(fs.readFileSync(`${WORK}/day${id}.json`));const dur=tm[tm.length-1].e,N=Math.ceil(dur*FPS);
  await p.evaluate(([s,tm])=>__load(s,tm),[s,tm]);
  const ff=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate',String(FPS),'-c:v','mjpeg','-i','-','-i',`${WORK}/day${id}.wav`,'-c:v','libx264','-preset','veryfast','-crf','21','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',`${OUT}/day${id}.mp4`]);
  for(let i=0;i<N;i++){const d=await p.evaluate(t=>{__draw(t);return document.getElementById('cv').toDataURL('image/jpeg',.92)},i/FPS);
    if(!ff.stdin.write(Buffer.from(d.split(',')[1],'base64')))await new Promise(r=>ff.stdin.once('drain',r))}
  ff.stdin.end();await new Promise(r=>ff.on('close',r));console.log('day',id,dur.toFixed(1)+'s');}
if(errs.length)console.log('ERR',errs.slice(0,5));await b.close()})();
