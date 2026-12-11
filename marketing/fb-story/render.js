const { chromium } = require('playwright'); const fs=require('fs'), path=require('path');
(async()=>{const dir=process.argv[2], v=process.argv[3]||'a', fps=30, dur=16.5;
 fs.mkdirSync(dir,{recursive:true}); const b=await chromium.launch();
 const p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
 await p.goto('file://'+path.resolve('story.html')+'?v='+v); await p.evaluate(()=>document.fonts.ready);
 const only=process.argv[4]?process.argv[4].split(',').map(Number):null; const n=Math.round(fps*dur);
 for(let f=0;f<n;f++){const t=f/fps; if(only&&!only.some(x=>Math.abs(x-t)<1/fps/2+1e-6))continue;
  await p.evaluate(t=>window.render(t),t); await p.screenshot({path:path.join(dir,`f${String(f).padStart(4,'0')}.png`)});}
 await b.close();})();
