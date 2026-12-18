const {chromium}=require('playwright'),fs=require('node:fs'),assert=require('node:assert');
const assets={'index.html':'text/html','style.css':'text/css','map.js':'text/javascript','app.js':'text/javascript','data/snapshot.js':'text/javascript'};
const server=require('node:http').createServer((req,res)=>{
 const path=req.url.replace('/hotspot-berau/','')||'index.html';
 if(!Object.hasOwn(assets,path)){res.writeHead(404);res.end();return}
 res.writeHead(200,{'Content-Type':assets[path]+';charset=utf-8'});res.end(fs.readFileSync(path))
});
server.listen(0,'127.0.0.1',async()=>{
 let b;
 try{
 b=await chromium.launch({channel:'chrome'});const p=await b.newPage();p.setDefaultTimeout(4000);
 let errors=[];p.on('pageerror',e=>errors.push(String(e)));p.on('console',e=>{if(e.type()==='error')errors.push(e.text())});
 const url='http://127.0.0.1:'+server.address().port+'/hotspot-berau/';
 await p.goto(url);await p.waitForSelector('canvas');
 console.log('HTTP load ms',await p.evaluate(()=>performance.getEntriesByType('navigation')[0].duration));
 await p.click('[data-range="0"]');
 assert.equal(await p.innerText('.value'),'6.067');
 await p.click('.segments + button');assert.equal(await p.innerText('.value'),'282');
 await p.click('#reset');await p.click('canvas');await p.waitForSelector('#mode');
 await p.waitForTimeout(200);
 let cluster=await p.evaluate(()=>{let c=document.querySelector('canvas'),d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;for(let i=0;i<d.length;i+=4)if(d[i]===18&&d[i+1]===63&&d[i+2]===112)return {x:i/4%c.width,y:Math.floor(i/4/c.width)+10}});
 assert.ok(cluster);await p.locator('canvas').click({position:cluster});assert.match(await p.innerText('#point'),/klaster/);
 await p.click('a[href="#waktu"]');await p.click('summary');assert.equal(await p.locator('details tbody tr').count(),30);
 await p.click('nav a[href="#data"]');await p.fill('#search','<b>');assert.equal(await p.locator('#csv').isDisabled(),true);
 if(process.argv[2]){await p.goto(require('url').pathToFileURL(process.argv[2]).href);await p.waitForSelector('canvas');assert.equal(await p.innerText('.value'),'253')}
 assert.deepEqual(errors,[]);
 await p.route('**/snapshot.js',r=>r.abort(),{times:1});await p.goto(url);await p.click('#retry');await p.waitForSelector('canvas');
 console.log('PASS HTTP + error recovery')
 }catch(e){console.error(e);process.exitCode=1}finally{await b?.close();server.close()}
})
