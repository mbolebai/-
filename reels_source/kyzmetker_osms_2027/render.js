const {chromium}=require('playwright');const {spawn}=require('child_process');
(async()=>{const [html,audio,out]=process.argv.slice(2);const FPS=30,DUR=49.0,N=Math.round(FPS*DUR);
const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate',''+FPS,'-i','-','-i',audio,
 '-map','0:v','-map','1:a','-c:v','libx264','-preset','slow','-crf','16','-pix_fmt','yuv420p','-profile:v','high',
 '-c:a','aac','-b:a','192k','-af','apad','-t',''+DUR,'-movflags','+faststart',out],{stdio:['pipe','inherit','inherit']});
const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
await p.goto('file://'+html);await p.evaluate(()=>document.fonts.ready);
for(let i=0;i<N;i++){await p.evaluate(t=>render(t),i/FPS);const buf=await p.screenshot({type:'png'});
 if(!ff.stdin.write(buf))await new Promise(r=>ff.stdin.once('drain',r));if(i%300==0)console.log('frame',i,'/',N);}
ff.stdin.end();await b.close();await new Promise(r=>ff.on('close',r));console.log('done');})();
