const BASE='https://tgpsaigon.net', DIR=BASE+'/to-chuc-dieu-hanh/danh-sach-linh-muc', DETAIL=BASE+'/to-chuc-dieu-hanh/chi-tiet-linh-muc', NEWS=BASE+'/diem-tin/thong-bao-43';
const clean=s=>s.replace(/<[^>]*>/g,' ').replace(/&#(x[\da-f]+|\d+);/gi,(_,n)=>{try{return String.fromCodePoint(n[0].toLowerCase()==='x'?parseInt(n.slice(1),16):+n)}catch{return ''}}).replace(/&(?:nbsp|amp|quot|apos|lt|gt);/g,x=>({'&nbsp;':' ','&amp;':'&','&quot;':'"','&apos;':"'",'&lt;':'<','&gt;':'>'}[x])).replace(/\s+/g,' ').trim();
const url=s=>{try{let u=new URL(s,BASE);return u.origin===BASE?u.href:''}catch{return ''}};
const attr=(s,k)=>s.match(new RegExp('\\b'+k+'=["\']([^"\']*)["\']','i'))?.[1]||'';
const pageUrl=n=>DIR+(n===1?'':'?page='+n);
export function parseList(html,n){
 const out=[];
 for(const m of html.matchAll(/<div class="priest-list-content-inner">([\s\S]*?)<div class="priest-list-content-heading">\s*<a([^>]*)>([\s\S]*?)<\/a>/gi)){
  const id=attr(m[2],'data-id'),name=clean(m[3]),image=url(attr(m[1].match(/<img[^>]*>/i)?.[0]||'','src'));
  if(/^\d+$/.test(id)&&name.startsWith('Linh mục '))out.push({id,name,image,source:pageUrl(n),page:n});
 } 
 const last=Math.max(1,...Array.from(html.matchAll(/danh-sach-linh-muc\?page=(\d+)/g),m=>+m[1]));
 if(!out.length||out.length>100||last>100||new Set(out.map(p=>p.id)).size!==out.length)throw Error('Danh sách trang '+n+' không hợp lệ');
 return {out,last};
}
export function parseDetail(html,id){
 const name=clean(html.match(/class="modal-priest-name"[^>]*>\s*<h3[^>]*>([\s\S]*?)<\/h3>/i)?.[1]||'');
 const body=html.split(/class="modal-priest-info"[^>]*>/i)[1];
 if(!name||!body)throw Error('Chi tiết không hợp lệ: '+id);
 const fields={}; let death=false;
 for(const m of body.matchAll(/<p[^>]*>([\s\S]*?)<\/p>/gi)){
  const line=clean(m[1]);if(/^Năm sinh:/i.test(line)){const y=line.match(/\b(?:18|19|20)\d{2}\b/);if(y)fields.birth_year=+y[0]}
  if(/^Năm thụ phong:/i.test(line)){const y=line.match(/\b(?:18|19|20)\d{2}\b/);if(y)fields.ordination_year=+y[0]}
  if(/^Đang mục vụ tại:/i.test(line)){fields.assignment_text=line.split(':').slice(1).join(':').replace(/\(click để xem chi tiết\)/i,'').trim()}
  if(/qua đời|từ trần|về nhà cha|đã mất/i.test(line))death=true;
 }
 return {id,name,fields,death,source:DETAIL+'?id='+id};
}
export function parseNews(html){
 const map=new Map();
 for(const m of html.matchAll(/<a\b([^>]*)>([\s\S]*?)<\/a>/gi)){
  const u=url(attr(m[1],'href')),title=clean(m[2]);if(u.includes('/bai-viet/')&&/^(Cáo phó|Thông báo|Thư rao).*?(linh mục|phó tế)/i.test(title))map.set(u,{url:u,title});
 }
 if(!map.size)throw Error('Không tìm thấy thông báo hợp lệ');
 return [...map.values()];
}
const pause=ms=>new Promise(r=>setTimeout(r,ms));
async function source(u,ajax=false){
 const r=await fetch(u,{headers:{'Accept':'text/html','User-Agent':'Mozilla/5.0 (compatible; ParishDirectorySync/1.0)',...(ajax?{'X-Requested-With':'XMLHttpRequest'}:{})},signal:AbortSignal.timeout(15000),redirect:'manual'});
 if(!r.ok)throw Error('Nguồn HTTP '+r.status);return r.text();
}
function queue(s,q){
 const key=JSON.stringify([q.type,q.id||'',q.source,q.changes||q.title||'']);
 if(s.review.some(x=>x.key===key))return;
 s.review.push({...q,key,created:new Date().toISOString(),status:'pending'});
}
export async function perform(s,mode,fetcher=source){
 const now=new Date().toISOString();let checked=0,updated=0;const byId=new Map(s.data.priests.map(p=>[p.id,p]));
 if(mode==='notices'){
  const fresh=parseNews(await fetcher(NEWS));checked=fresh.length;
  const old=new Map((s.extra.notices||[]).map(x=>[x.url,x]));
  for(const n of fresh){if(!old.has(n.url)||old.get(n.url).title!==n.title){old.set(n.url,n);updated++;if(/cáo phó|bổ nhiệm|thuyên chuyển/i.test(n.title))queue(s,{type:'notice',title:n.title,source:n.url})}}
  s.extra.notices=[...fresh,...[...old.values()].filter(n=>!fresh.some(f=>f.url===n.url))];
 }else if(mode==='directory'){
  const first=parseList(await fetcher(pageUrl(1)),1),last=first.last;
  let scan=s.scan;if(!scan||scan.last!==last||scan.next>last){scan={last,next:1,ids:[],start:now}}
  const end=Math.min(last,scan.next+3);
  for(let i=scan.next;i<=end;i++){
   if(i!==1)await pause(450);
   const data=i===1?first:parseList(await fetcher(pageUrl(i)),i);
   for(const row of data.out){checked++;scan.ids.push(row.id);const p=byId.get(row.id);
    if(!p){
     const dupe=s.data.priests.some(x=>clean(x.name).toLocaleLowerCase('vi')===clean(row.name).toLocaleLowerCase('vi'));
     if(dupe){queue(s,{type:'new',id:row.id,title:row.name,source:DETAIL+'?id='+row.id});continue}
     await pause(450);const d=parseDetail(await fetcher(DETAIL+'?id='+row.id,true),row.id);
     if(d.name!==row.name){queue(s,{type:'new',id:row.id,title:row.name,source:d.source});continue}
     const added={...row,...d.fields,detail_checked:true,detail_source:d.source};s.data.priests.push(added);byId.set(added.id,added);updated++;
     if(d.death)queue(s,{type:'death',id:added.id,title:added.name,source:d.source});
     continue
    }
    if(p.name!==row.name){queue(s,{type:'identity',id:p.id,title:p.name,source:DETAIL+'?id='+p.id,changes:{name:{old:p.name,new:row.name}}});continue}
    if(row.image&&row.image!==p.image&&!row.image.endsWith('overlayphoto.png')){p.image=row.image;updated++}
   }
  }
  scan.next=end+1;
  if(end===last){
   const ids=new Set(scan.ids);if(ids.size===scan.ids.length&&ids.size>=s.data.priests.length*.8){for(const p of s.data.priests){if(!ids.has(p.id))queue(s,{type:'missing',id:p.id,title:p.name,source:DIR})}s.lastFullDirectory=now}
   else queue(s,{type:'warning',title:'Danh sách có ID trùng hoặc giảm bất thường; không xóa hồ sơ',source:DIR});
   s.scan=null;
  }else s.scan=scan;
 }else if(mode==='details'){
  let start=s.cursor||0;const rows=s.data.priests;const n=Math.min(rows.length,12);
  for(let i=0;i<n;i++){
   if(i)await pause(450);const p=rows[(start+i)%rows.length];const d=parseDetail(await fetcher(DETAIL+'?id='+p.id,true),p.id);checked++;
   if(d.name!==p.name){queue(s,{type:'identity',id:p.id,title:p.name,source:d.source,changes:{name:{old:p.name,new:d.name}}});continue}
   const changes={};for(const [k,v] of Object.entries(d.fields)){
    if(!v||v===p[k])continue;
    if((k==='birth_year'||k==='ordination_year')&&!p[k]&&v>=1800&&v<=new Date().getFullYear()&&(!p.birth_year||k!=='ordination_year'||v>=p.birth_year)&&(!p.ordination_year||k!=='birth_year'||v<=p.ordination_year)){p[k]=v;updated++}
    else changes[k]={old:p[k]??null,new:v};
   }
   if(Object.keys(changes).length)queue(s,{type:'detail',id:p.id,title:p.name,source:d.source,changes});
   if(d.death&&!p.deceased&&!p.death_date)queue(s,{type:'death',id:p.id,title:p.name,source:d.source});
  }s.cursor=(start+n)%rows.length;
 }else throw Error('Unknown mode');
 if(updated)s.data.as_of=now;
 return {mode,checked,updated,at:now};
}
