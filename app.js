'use strict';
function groupBy(items,key){
 const bins=Object.create(null);
 for(const item of items)(bins[key(item)]??=[]).push(item);
 return bins
}
const $=s=>document.querySelector(s), D=window.BERAU;
const pages=['Ringkasan','Peta interaktif','Analisis waktu','Analisis wilayah','Prediksi hotspot','Kualitas data','Pusat data'];
const routes=['ringkasan','peta','waktu','wilayah','prediksi','kualitas','data'];
const paths=['M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z','M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3z M9 3v15M15 6v15','M3 3v18h18M6 15l5-6 4 3 6-8','M4 20V9h4v11z M11 20V4h4v16z M18 20V12h3v8z','M2 12h5l3-9 4 18 3-9h5','M12 2l9 4v6q-1 7-9 10-8-3-9-10V6z M8 12l3 3 5-6','M3 4h18v16H3z M3 10h18M3 15h18M10 4v16'];
const icon=i=>`<svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"><path d="${paths[i]}"/></svg>`;
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const fmt=n=>n.toLocaleString('id-ID',{maximumFractionDigits:2}), title=s=>s.toLowerCase().replace(/(^|[ -])\w/g,c=>c.toUpperCase());
const date=t=>new Date(t+'T00:00Z').toLocaleDateString('id-ID',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'});
const stamp=t=>t?new Date(t).toLocaleString('id-ID',{timeZone:'Asia/Makassar',dateStyle:'medium',timeStyle:'short'})+' WITA':'Belum tersedia';
const shift=(t,n)=>new Date(Date.parse(t)+86400000*n).toISOString().slice(0,10);
const colors={Rendah:'#1675c7',Sedang:'#f39a24',Tinggi:'#cf3f55'};
const dot=k=>`<span><i class="dot" style="background:${colors[k]}"></i>${k}</span>`;
const stat=(k,v,s,i,first=false)=>`<section class="${first?'primary':''}"><div class="klabel">${k}${icon(i)}</div><div class="value">${v}</div><small>${s}</small></section>`;
const stats=(...a)=>'<div class="stats">'+a.join('')+'</div>';
const pair=(a,b)=>`<div class="grid"><section>${a}</section><section>${b}</section></div>`;
const line=(a,b)=>`<div class="row"><h2>${a}</h2>${b}</div>`;
const empty='<div class="empty">Tidak ada deteksi yang cocok. Coba perluas filter.</div>';
const tally=(rows,key)=>Object.entries(groupBy(rows,r=>r[key])).map(([k,v])=>[k,v.length]).sort((a,b)=>b[1]-a[1]);
const table=(heads,rows)=>`<div class="scroll"><table><thead><tr>${heads.map(x=>'<th>'+x+'</th>').join('')}</tr></thead><tbody>${rows.map(row=>'<tr>'+row.map(v=>'<td>'+esc(v)+'</td>').join('')+'</tr>').join('')}</tbody></table></div>`;
let all,lo,hi,f,page,rows,days,prior,complete,agg='Harian',query='',offset=0,mode='Klaster',layer=0,resize;
function reset(n=30){
 f={a:n? [lo,shift(hi,1-n)].sort()[1]:lo,b:hi,k:'',v:'',s:'',l:''};query='';offset=0;
}
function select(key,name,values){
 return `<label>${name}<select id="${key}"><option value="">Semua</option>${values.map(k=>`<option value="${esc(k)}" ${k===f[key]?'selected':''}>${esc(key==='k'?title(k):k)}</option>`).join('')}</select></label>`
}
function filters(){
 let vs=[...new Set([...D.bounds[1].filter(ft=>!f.k||ft.properties.kecamatan===f.k).map(ft=>ft.properties.desa),...all.filter(r=>!f.k||r.k===f.k).map(r=>r.v)])].sort();
 $('#filters').innerHTML=`<div class="tools filters">${['a','b'].map((k,i)=>`<label>${i?'Sampai':'Mulai'}<input id="${k}" type="date" min="${lo}" max="${hi}" value="${f[k]}"></label>`).join('')}
 ${select('k','Kecamatan',D.areas)}${select('v','Kampung / kel.',vs)}${select('s','Satelit',[...new Set(all.map(r=>r.s))].sort())}${select('l','Kepercayaan',Object.keys(colors))}
 <button id="reset">Atur ulang</button></div><div class="row"><small id="count"></small><div class="tools">${[7,30,0].map(n=>`<button data-range="${n}">${n?n+' hari':'Semua tanggal'}</button>`).join('')}</div></div>`;
 $('#filters').onchange=e=>{
 let {id,value}=e.target;
 if(['a','b'].includes(id)&&(!value||value<lo||value>hi||(id==='a'?value>f.b:value<f.a))){
 e.target.value=f[id];$('#count').textContent='Periksa rentang tanggal '+date(lo)+' – '+date(hi);return}
 f[id]=value;if(id==='k')f.v='';offset=0;render()
 };
 $('#reset').onclick=()=>{reset();render()};
 document.querySelectorAll('[data-range]').forEach(b=>b.onclick=()=>{let old=f;reset(+b.dataset.range);Object.assign(f,{k:old.k,v:old.v,s:old.s,l:old.l});render()});
}
function rank(key,limit=8){
 let list=tally(rows,key);
 return list.slice(0,limit).map(([k,n])=>`<button class="rank" data-key="${key}" data-item="${esc(k)}" title="Filter ${esc(k)} · ${fmt(100*n/rows.length)}%"><span>${esc(key==='k'?title(k):k)}</span><span class="track"><span class="fill" style="width:${n*100/list[0][1]}%"></span></span><b>${fmt(n)}</b></button>`).join('')||empty
}
function trend(unit){
 let grouped=new Map(), counts=new Map(tally(rows,'t'));
 for(let t of days){
 let k=unit==='Bulanan'?t.slice(0,7):unit==='Mingguan'?shift(t,-((new Date(t).getUTCDay()+6)%7)):t;
 if(!grouped.has(k))grouped.set(k,{a:t,b:t,n:0,gap:false});
 let x=grouped.get(k);x.n+=counts.get(t)||0;x.b=t;x.gap||=!D.days.includes(t)||D.q.hari_kosong.includes(t)
 }
 let data=[...grouped.values()], max=Math.max(...data.map(x=>x.n)),ceiling=Math.max(4,4*Math.ceil(max/4)),top=data.find(x=>x.n===max);
 const label=x=>(x.a===x.b?date(x.a):date(x.a)+' – '+date(x.b))+' · '+fmt(x.n)+' deteksi'+(x.gap?' · ada hari tanpa catatan':'');
 return `<div class="note" id="tip">${max?'Puncak '+label(top):'Tidak ada deteksi tercatat'}</div><div class="plot"><div class="ticks">${[4,3,2,1,0].map(i=>'<span>'+fmt(i*ceiling/4)+'</span>').join('')}</div>${data.map(x=>`<button class="${x.gap?'gap':''}" aria-label="${label(x)}" title="${label(x)}" data-a="${x.a}" data-b="${x.b}" style="height:${x.n*100/ceiling}%"></button>`).join('')}</div><div class="row axis"><span>${date(f.a)}</span><span>${date(f.b)}</span></div><small>Pilih batang untuk memfilter periode. Abu-abu menandai periode dengan hari kosong atau tanpa arsip.</small>`
}
function confidence(){
 let list=Object.keys(colors).map(k=>[k,rows.filter(r=>r.l===k).length]);
 return '<h2>Kepercayaan deteksi</h2><small>Komposisi menurut kategori sumber</small>'+(rows.length?`<div class="segments">${list.map(([k,n])=>`<i style="width:${100*n/rows.length}%;background:${colors[k]}"></i>`).join('')}</div>${list.map(([k,n])=>`<button class="rank" data-key="l" data-item="${k}">${dot(k)}<span>${fmt(100*n/rows.length)}%</span><b>${fmt(n)}</b></button>`).join('')}`:empty)
}
function mapHTML(mini=false){
 return line('Sebaran deteksi',mini?'<a href="#peta">Buka peta ↗</a>':`<div class="tools"><select aria-label="Mode peta" id="mode">${['Klaster','Titik','Heatmap'].map(x=>`<option ${x===mode?'selected':''}>${x}</option>`).join('')}</select><select id="layer" aria-label="Batas"><option>Kecamatan</option><option ${layer?'selected':''}>Kampung</option></select></div>`)+
 `<div class="map ${mini?'mini':''}"><canvas aria-label="Peta indikatif Berau. Rincian tersedia di Pusat data."></canvas>${mini?'':'<div class="zoom"><button aria-label="Perbesar">+</button><button aria-label="Perkecil">−</button><button aria-label="Posisi awal">⌂</button></div>'}</div><div class="legend">${!mini&&mode==='Heatmap'?'Kepadatan relatif · kuning (jarang) hingga merah (padat)':Object.keys(colors).map(dot).join('')}${!mini&&mode==='Klaster'?' · Angka = jumlah deteksi':''}</div><small>GADM · Batas indikatif, bukan batas resmi.</small>`
}
function overview(){
 let high=rows.filter(r=>r.l==='Tinggi').length, last=rows.at(-1);
 return stats(stat('Total deteksi',fmt(rows.length),days.length+' hari kalender',4,true),stat('Kepercayaan tinggi',fmt(high),rows.length?fmt(100*high/rows.length)+'% dari deteksi':'Tanpa deteksi',5),stat('Kecamatan terdeteksi',new Set(rows.map(r=>r.k)).size,'Dari '+D.areas.length+' kecamatan',1),stat('Hari dengan deteksi',new Set(rows.map(r=>r.t)).size,last?'Terakhir '+date(last.t):'Tanpa deteksi',2))+
 pair(line('Tren deteksi harian','<a href="#waktu">Analisis waktu ↗</a>')+trend('Harian'),mapHTML(true))+
 pair(line('Kecamatan teratas','<a href="#wilayah">Semua wilayah ↗</a>')+rank('k',5),confidence())
}
function temporal(){
 let prev=complete?fmt(prior.length):'—',diff=rows.length-prior.length;
 return stats(stat('Periode terpilih',fmt(rows.length),days.length+' hari',2,true),stat('Periode sebelumnya',prev,date(shift(f.a,-days.length))+' – '+date(shift(f.a,-1)),2),stat('Selisih deteksi',complete?(diff>0?'+':'')+fmt(diff):'—',complete&&prior.length?fmt(diff*100/prior.length)+'%':'Pembanding terbatas',4),stat('Hari tanpa catatan',days.filter(t=>D.q.hari_kosong.includes(t)||!D.days.includes(t)).length,'Perlu verifikasi sumber',5))+
 `<section class="mt">${line('Jumlah deteksi',`<div class="tools">${['Harian','Mingguan','Bulanan'].map(x=>`<button data-unit="${x}" class="${agg===x?'on':''}">${x}</button>`).join('')}</div>`)}${trend(agg)}<p>Pekan dimulai Senin. Periode tepi mengikuti filter. Selisih memakai dua rentang sama panjang dengan arsip tersedia. Hari kosong dapat memengaruhi perbandingan.</p></section>`+
 pair('<h2>Pola per bulan kalender</h2>'+table(['Bulan','Hari di rentang','Deteksi'],Object.entries(groupBy(days,t=>t.slice(0,7))).map(([m,a])=>[m,a.length,rows.filter(r=>r.t.startsWith(m)).length]))+'<small>Perbandingan musim memerlukan beberapa tahun pengamatan yang sebanding.</small>','<h2>Kontribusi satelit</h2><p>Perubahan cakupan sensor memengaruhi tren.</p>'+rank('s'))
}
function region(){
 const list=tally(rows,'k');
 return pair('<h2>Peringkat kecamatan</h2><small>Menurut label sumber · pilih untuk melihat detail</small>'+rank('k',50),'<h2>Kampung / kelurahan teratas</h2><small>Hasil pemetaan indikatif · maksimal 10</small>'+rank('v',10))+
 `<section class="mt">${line('Perbandingan wilayah','<a href="#data">Lihat catatan ↗</a>')}${table(['Kecamatan','Deteksi','Kontribusi','Tinggi','Hari aktif','Terakhir'],[...list,...D.areas.filter(k=>(!f.k||k===f.k)&&!list.some(x=>x[0]===k)).map(k=>[k,0])].map(([k,n])=>{let a=rows.filter(r=>r.k===k);return [title(k),n,rows.length?fmt(n*100/rows.length)+'%':'—',a.filter(r=>r.l==='Tinggi').length,new Set(a.map(r=>r.t)).size,n?date(a.at(-1).t):'—']}))}</section>`
}
function prediction(){
 let b=D.bench;
 return `<section class="mt primary"><span class="tag warn">Belum layak dipublikasikan</span><h2 class="mt">Perkiraan deteksi untuk tujuh hari ke depan</h2><p>Belum ada hasil validasi model dan interval prediksi yang dapat dipakai untuk keputusan operasional. Gunakan <a style="color:#87eee1" href="#waktu">riwayat pengamatan</a> untuk meninjau perubahan.</p></section>`+
 pair('<h2>Uji pembanding historis</h2><p>Seluruh arsip BMKG · '+b.n+' pasangan kecamatan dan pekan uji.</p>'+(b.n?table(['Metode','MAE (deteksi / 7 hari)'],[['Selalu nol',fmt(b.mae[0])],['Ulangi pekan lalu',fmt(b.mae[1])]]):empty)+'<p>MAE adalah rata-rata selisih absolut antara perkiraan dan jumlah tercatat. Nilai lebih kecil berarti galat lebih rendah.</p><small>Target tujuh hari tidak saling tumpang tindih. Jendela dengan hari tanpa catatan atau hari terakhir yang mungkin parsial dikeluarkan. Seleksi ini dapat menimbulkan bias.</small>','<h2>Syarat rilis model</h2><p>1. Verifikasi kelengkapan harian NASA FIRMS NOAA-20 serta cuaca Open-Meteo.</p><hr><p>2. Uji LightGBM Poisson dengan pemisahan waktu dan jeda tujuh hari. Bandingkan dengan nol, persistensi, dan klimatologi untuk sensor yang sama.</p><hr><p>3. Periksa galat lintas musim dan cakupan interval pada data terpisah sebelum rilis.</p>')+'<section class="mt"><h2>Interpretasi</h2><p>Uji pembanding menggabungkan sensor pada arsip pemantauan. Angkanya tidak mengukur akurasi model NOAA-20 atau peluang kebakaran.</p></section>'
}
function quality(){
 let q=D.q,g=q.batas,missing=all.filter(r=>!r.p).length,mismatch=all.filter(r=>r.p&&r.k!==r.p).length;
 return stats(stat('Hari berarsip',D.days.length+' / '+q.periode.hari,date(lo)+' – '+date(hi),2,true),stat('Baris unik',fmt(all.length),fmt(q.baris.mentah-all.length)+' duplikat disisihkan',6),stat('Terpetakan',fmt((all.length-missing)*100/all.length)+'%',missing+' di luar poligon kampung',1),stat('Kecamatan berbeda',fmt(mismatch),'Sumber dibanding peta',3))+
 pair('<h2>Status pengolahan</h2><p><span class="tag">Lolos validasi saat dibuat</span></p>'+table(['Tahapan','Waktu'],[['Pembaruan sumber',stamp(D.source)],['Pengambilan',stamp(D.updated)]])+'<p>Jadwal target 01.30, 07.30, 13.30 dan 19.30 WITA. Status eksekusi terkini dapat diperiksa di <a href="https://github.com/andrewyasin/hotspot-berau/actions">GitHub Actions ↗</a>.</p><hr><h3>Arsip kosong ('+q.hari_kosong.length+')</h3><p>'+q.hari_kosong.map(date).join(' · ')+'</p><small>Tanpa berkas arsip: '+(q.tanpa_arsip.join(', ')||'tidak ada')+'. Arsip kosong belum membuktikan nihil kejadian.</small>',
 '<h2>Metadata statistik</h2><p><b>Unit observasi</b> · satu deteksi panas satelit dalam umpan <a href="https://kaltim.bmkg.go.id/api/koordinat-hotspot">BMKG Kaltim</a> untuk Berau. Waktu menggunakan WITA sesuai arsip.</p><p><b>Pengolahan</b> · normalisasi nama, gabung arsip, deduplikasi menurut lintang, bujur, tanggal, waktu, dan satelit. Sensor berbeda dapat merekam lokasi yang sama.</p><p><b>Geografi</b> · kecamatan mengikuti sumber. Kampung ditaksir dari '+g.kampung_kelurahan+' poligon GADM yang disederhanakan. Nama induk wilayah dapat berbeda.</p><p><b>Kepercayaan</b> · kategori dari sumber, bukan ukuran luas terbakar. Awan dan waktu lintasan dapat memengaruhi jumlah deteksi.</p>')+
 '<section class="mt"><h2>Cakupan sensor</h2>'+table(['Satelit','Instrumen','Deteksi','Hari aktif','Pertama','Terakhir'],Object.entries(q.satelit).map(([k,x])=>[k,x.instrumen,x.titik,x.hari_aktif,x.pertama,x.terakhir]))+'</section>'
}
function dataPage(){
 return `<section class="mt"><div class="row"><h2>Catatan deteksi</h2><div class="tools"><input type="search" id="search" placeholder="Cari semua kolom…" aria-label="Cari dalam tabel" value="${esc(query)}"><button class="primary" id="csv">Unduh CSV ↓</button></div></div><p class="note">Kecamatan mengikuti sumber. Kampung dan kecamatan peta bersifat indikatif.</p><div id="records"></div></section>`
}
function records(){
 let data=rows.filter(r=>Object.values(r).join(' ').toLowerCase().includes(query.toLowerCase())).reverse();
 let heads=['Tanggal','WITA','Kecamatan','Kampung / kel.','Kec. peta','Satelit','Kepercayaan','Lintang','Bujur','Instrumen','Asal'];
 let values=r=>[r.t,r.h,r.k,r.v,r.p||'—',r.s,r.l,r.y,r.x,r.i,r.o];
 $('#records').innerHTML=(data.length?table(heads,data.slice(offset,offset+15).map(values)):empty)+`<div class="row"><small>${data.length?offset+1:0}–${Math.min(offset+15,data.length)} dari ${fmt(data.length)}</small><div class="tools"><button id="prev" ${offset?'':'disabled'}>Kembali</button><button id="next" ${offset+15<data.length?'':'disabled'}>Lanjut</button></div></div>`;
 $('#prev').onclick=()=>{offset-=15;records()};$('#next').onclick=()=>{offset+=15;records()};
 $('#csv').disabled=!data.length;
 $('#csv').onclick=()=>{
 let cell=x=>'"'+(typeof x==='string'&&/^\s*[=+@-]/.test(x)?"'":'')+String(x).replaceAll('"','""')+'"';
 let csv=[heads,...data.map(values)].map(r=>r.map(cell).join(',')).join('\r\n');
 let a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv;charset=utf-8'}));a.download='berau-'+f.a+'-'+f.b+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
 }
}
function render(){
 resize?.disconnect();
 page=Math.max(0,routes.indexOf(location.hash.slice(1)));
 $('h1').textContent=pages[page];document.title=pages[page]+' · Hotspot Berau';
 $('nav').innerHTML=pages.map((p,i)=>`<a href="#${routes[i]}" ${i===page?'aria-current="page"':''}>${icon(i)}${p}</a>`).join('');
 const nav=$('nav'),active=$('[aria-current]');nav.scrollLeft=active.offsetLeft-nav.offsetLeft-14;
 if([4,5].includes(page))$('#filters').innerHTML='';else filters();
 let match=r=>['k','v','s','l'].every(k=>!f[k]||r[k]===f[k]);
 rows=all.filter(r=>r.t>=f.a&&r.t<=f.b&&match(r));
 days=Array.from({length:1+(Date.parse(f.b)-Date.parse(f.a))/86400000},(_,i)=>shift(f.a,i));
 let start=shift(f.a,-days.length);
 prior=all.filter(r=>r.t>=start&&r.t<f.a&&match(r));
 complete=D.days.filter(t=>t>=start&&t<=f.b).length===days.length*2;
 if($('#count'))$('#count').textContent=fmt(rows.length)+' deteksi · '+days.length+' hari kalender · '+(days.length-D.days.filter(t=>t>=f.a&&t<=f.b).length)+' hari tanpa arsip';
 $('#body').innerHTML=[overview,()=>pair(mapHTML(),'<h2>Detail lokasi</h2><div id="point"></div><hr><h3>Kecamatan teratas</h3>'+rank('k',6)+'<p><a href="#data">Buka tabel deteksi ↗</a></p>'),temporal,region,prediction,quality,dataPage][page]();
 document.querySelectorAll('[data-key]').forEach(b=>b.onclick=()=>{let {key,item}=b.dataset;f[key]=f[key]===item?'':item;if(key==='k')f.v='';offset=0;render()});
 document.querySelectorAll('[data-unit]').forEach(b=>b.onclick=()=>{agg=b.dataset.unit;render()});
 document.querySelectorAll('[data-a]').forEach(b=>{b.onfocus=b.onmouseenter=()=>$('#tip').textContent=b.title;b.onclick=()=>{f.a=b.dataset.a;f.b=b.dataset.b;offset=0;render()}});
 if(page===6){$('#search').oninput=e=>{query=e.target.value;offset=0;records()};records()}
 if(page<2)drawMap(page===0);
 if(page===0||page===2){
 let chart=$('.plot');
 chart.insertAdjacentHTML('afterend','<details><summary>Tabel tren</summary>'+table(['Rentang dan jumlah'],[...chart.querySelectorAll('button')].map(b=>[b.title]))+'</details>');
 chart.parentElement.append(chart.nextElementSibling);
 }
}
function boot(){
 if(!D?.rows?.length)throw Error('Snapshot');
 lo=D.days[0];hi=D.days.at(-1);
 const label=v=>v==='Radak/buyung-buyung'?'Buyung-Buyung':v||'Belum terpetakan';
 for(const f of D.bounds[1])f.properties.desa=label(f.properties.desa);
 all=D.rows.map(([t,h,k,v,p,y,x,s,i,o,l])=>({t,h,k,v:label(v),p,y:+y,x:+x,s,i,o,l}));
 let stale=Date.now()-Date.parse(D.updated)>12*3600000||hi<new Date(Date.now()+28800000).toISOString().slice(0,10);
 $('#status').innerHTML=`<span class="tag ${stale?'warn':''}">${stale?'Periksa keterkinian':'Arsip berkala'} · ${date(hi)}</span><small>Diambil ${stamp(D.updated)}</small>`;
 reset();window.onhashchange=()=>{render();window.scrollTo(0,0)};render()
}
