const {chromium}=require('playwright'),assert=require('node:assert'),fs=require('fs');
(async()=>{
 const b=await chromium.launch({channel:'chrome'});
 try{
 const p=await b.newPage({locale:'id-ID',timezoneId:'Asia/Makassar'});p.setDefaultTimeout(4000);
 const errors=[];p.on('pageerror',e=>errors.push(String(e)));p.on('console',e=>{if(e.type()==='error')errors.push(e.text())});
 const out=process.env.SHOTS||'screenshots';fs.mkdirSync(out,{recursive:true});const url=process.argv[2]||require('url').pathToFileURL(process.cwd()+'/index.html').href;
 await p.goto(url);console.log(b.version(),await p.title(),errors,await p.evaluate(()=>performance.now()));
 for(let [width,height] of [[1440,1024],[390,844],[820,1060]]){
 await p.setViewportSize({width,height});
 for(let i=0;i<7;i++){
 await p.locator('nav a').nth(i).click();await p.waitForFunction(i=>document.querySelector('h1').innerText===document.querySelectorAll('nav a')[i].innerText,i);
 await p.waitForTimeout(100);
 let overflow=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
 console.log(width,i,overflow,errors);if(overflow) errors.push([width,i,overflow]);
 if(!process.env.FAST)await p.screenshot({path:out+'/'+width+'-'+(i+1)+'.png',fullPage:true})
 }}
 await p.click('[data-range="0"]');await p.waitForSelector('#records');assert.match(await p.innerText('#count'),/6.067/);
 await p.click('#next');await p.click('#prev');await p.selectOption('#k','SEGAH');await p.fill('#search','SEGAH');
 assert.match(await p.innerText('#records'),/1.144/);
 let dl=p.waitForEvent('download');await p.click('#csv');let csv=fs.readFileSync(await (await dl).path(),'utf8');assert.equal(csv.split('\r\n').length,1145);
 await p.click('#reset');await p.click('a[href="#peta"]');await p.selectOption('#mode','Heatmap');await p.selectOption('#layer',{index:1});await p.selectOption('#mode','Titik');for(let i=0;i<3;i++)await p.locator('.zoom button').nth(i).click();
 await p.fill('#a','2026-12-17');await p.waitForTimeout(150);
 let hit=await p.evaluate(()=>{let c=document.querySelector('canvas'),d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;for(let i=0;i<d.length;i+=4)if(d[i]===243&&d[i+1]===154)return {x:i/4%c.width,y:Math.floor(i/4/c.width)+3}});
 await p.locator('canvas').click({position:hit});assert.match(await p.innerText('#point'),/NOAA20/);
 for(let [id,value] of [['k','SAMBALIUNG'],['v','Tanjung Perangat'],['l','Sedang'],['s','NOAA20']])await p.selectOption('#'+id,value);
 assert.match(await p.innerText('#count'),/^1 deteksi/);await p.selectOption('#l','Tinggi');assert.match(await p.innerText('#count'),/^0 deteksi/);
 await p.click('#reset');await p.click('a[href="#waktu"]');for(let x of ['Mingguan','Bulanan','Harian'])await p.click('[data-unit="'+x+'"]');
 await p.locator('.plot button').first().click();assert.match(await p.innerText('#count'),/1 hari kalender/);
 await p.click('[data-range="7"]');await p.click('a[href="#wilayah"]');await p.locator('.rank').first().click();await p.click('nav a[href="#ringkasan"]');assert.equal(await p.locator('.stats .value').nth(2).textContent(),'1');
 assert.deepEqual(errors,[]);console.log('PASS')
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
