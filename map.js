function drawMap(mini){
 const canvas=$('canvas'),c=canvas.getContext('2d'), info=$('#point');
 let z=1,dx=0,dy=0,drag,points=[],w,h;
 const type=mini?'Titik':mode, geo=D.bounds[mini?0:layer];
 const polys=geo.map(ft=>[ft.properties,ft.geometry.type==='Polygon'?[ft.geometry.coordinates]:ft.geometry.coordinates]);
 const coords=polys.flatMap(([,ps])=>ps.flat(2)).concat(rows.map(r=>[r.x,r.y]));
 const xs=coords.map(p=>p[0]),ys=coords.map(p=>p[1]);
 const west=Math.min(...xs),east=Math.max(...xs),north=Math.max(...ys),south=Math.min(...ys);
 function draw(){
 w=canvas.clientWidth;h=canvas.clientHeight;let ratio=Math.min(devicePixelRatio,2);
 canvas.width=w*ratio;canvas.height=h*ratio;c.scale(ratio,ratio);
 let scale=Math.min((w-32)/(east-west),(h-32)/(north-south))*z;
 const xy=(x,y)=>[w/2+dx+(x-(west+east)/2)*scale,h/2+dy-(y-(north+south)/2)*scale];
 c.lineWidth=1;c.textAlign='center';c.textBaseline='middle';
 for(let [p,parts] of polys){
 c.beginPath();for(let poly of parts)for(let ring of poly){ring.forEach(([x,y],i)=>c[i?'lineTo':'moveTo'](...xy(x,y)));c.closePath()}
 c.fillStyle=f.k===p.kecamatan||p.desa&&f.v===p.desa?'#b5e3cf':'#fafbf3';c.fill('evenodd');c.strokeStyle='#86a9ad';c.stroke()
 }
 let labels=[];
 c.font='600 '+(mini?10:12)+'px Segoe UI';
 for(let [p] of polys){
 let [x,y]=xy(p.lon,p.lat),name=p.desa||title(p.kecamatan),width=c.measureText(name).width;
 if(labels.some(([a,b,v])=>Math.abs(x-a)<(width+v)/2+6&&Math.abs(y-b)<16)||x<width/2||x>w-width/2)continue;
 labels.push([x,y,width]);c.fillStyle='#486276';c.fillText(name,x,y)
 }
 const bins=new Map();
 for(let r of rows){
 let [x,y]=xy(r.x,r.y);
 if(x<-30||y<-30||x>w+30||y>h+30)continue;
 let key=type==='Klaster'?Math.floor(x/40)+','+Math.floor(y/40):r;
 if(!bins.has(key))bins.set(key,{x:0,y:0,a:[]});
 let b=bins.get(key);b.x+=x;b.y+=y;b.a.push(r)
 }
 points=[...bins.values()];c.font='bold 12px Segoe UI';
 for(let b of points){
 let n=b.a.length,x=b.x/=n,y=b.y/=n;
 if(type==='Heatmap'){
 let g=c.createRadialGradient(x,y,0,x,y,25);g.addColorStop(0,'#ef251447');g.addColorStop(.6,'#ffac002b');g.addColorStop(1,'#ffcd0000');c.fillStyle=g;c.fillRect(x-25,y-25,50,50);continue
 }
 c.beginPath();c.arc(x,y,n>1?14:mini?3:5,0,Math.PI*2);c.fillStyle=n>1?'#123f70':colors[b.a[0].l];c.fill();c.strokeStyle='white';c.stroke();
 if(n>1){c.fillStyle='white';c.fillText(n,x,y)}
 }
 c.fillStyle='#18354d';c.fillText('↑ U',20,16)
 }
 resize=new ResizeObserver(draw);resize.observe(canvas);
 if(mini){canvas.onclick=()=>location.hash='peta';return}
 info.innerHTML=rows.length?'<p>Geser peta dan pilih titik untuk melihat tanggal, sensor, serta koordinat. Pilih klaster untuk memperbesar.</p>':empty;
 $('#mode').onchange=e=>{mode=e.target.value;render()};$('#layer').onchange=e=>{layer=e.target.selectedIndex;render()};
 function zoom(factor,x=w/2,y=h/2){
 let next=Math.min(64,Math.max(1,z*factor)),s=next/z;
 dx=next===1?0:dx*s+(x-w/2)*(1-s);dy=next===1?0:dy*s+(y-h/2)*(1-s);z=next;draw()
 }
 document.querySelectorAll('.zoom button').forEach((b,i)=>b.onclick=()=>zoom([2,.5,0][i]));
 canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);drag=[e.offsetX,e.offsetY,dx,dy]};
 canvas.onpointermove=e=>{if(drag){dx=drag[2]+e.offsetX-drag[0];dy=drag[3]+e.offsetY-drag[1];draw()}};
 canvas.onpointercancel=()=>drag=null;
 canvas.onpointerup=e=>{
 if(!drag)return;
 let x=e.offsetX,y=e.offsetY,moved=Math.hypot(x-drag[0],y-drag[1]);drag=null;if(moved>5)return;
 let dist=b=>Math.hypot(x-b.x,y-b.y);
 let b=points.filter(b=>dist(b)<(b.a.length>1?17:10)).sort((a,b)=>dist(a)-dist(b))[0];
 if(!b)return;
 if(b.a.length>1){zoom(2,b.x,b.y);info.textContent=b.a.length+' deteksi di klaster. Perbesar untuk memisahkan titik.';return}
 let r=b.a[0];info.innerHTML=`<p class="big">${esc(r.v)}</p>${dot(r.l)}<p>${date(r.t)} · ${esc(r.h)} WITA · ${esc(r.s)}</p><p>Kecamatan sumber · ${esc(title(r.k))}<br>Kecamatan peta · ${esc(r.p||'—')}</p><small>${r.y}, ${r.x}</small>`
 }
}
try{boot()}catch(error){
 console.error(error);$('h1').textContent='Data tidak dapat dimuat';
 $('#body').innerHTML='<section>Periksa berkas data/snapshot.js dan koneksi Anda. <button id="retry">Coba lagi</button></section>';$('#retry').onclick=()=>location.reload()
}
