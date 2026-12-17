// Durable first-party photo mirror, source URLs restricted to the official portrait directory.
const PHOTO_PREFIX='portraits/v1/';
function portraitSource(p){
 try{const u=new URL(p.image);return u.origin==='https://tgpsaigon.net'&&/^\/Images\/PriestImages\/[^/]+\.(?:jpe?g|png|webp|gif|bmp)$/i.test(u.pathname)&&!u.pathname.toLowerCase().endsWith('/overlayphoto.png')?u.href:null}catch{return null}
}
function imageMime(a){
 if(a[0]===255&&a[1]===216&&a[2]===255)return 'image/jpeg';
 if(a[0]===137&&a[1]===80&&a[2]===78&&a[3]===71&&a[4]===13&&a[5]===10&&a[6]===26&&a[7]===10)return 'image/png';
 if(a[0]===82&&a[1]===73&&a[2]===70&&a[3]===70&&a[8]===87&&a[9]===69&&a[10]===66&&a[11]===80)return 'image/webp';
 if(a[0]===71&&a[1]===73&&a[2]===70&&a[3]===56)return 'image/gif';
 if(a[0]===66&&a[1]===77)return 'image/bmp';
 return null;
}
async function archiveOne(env,p){
 const src=portraitSource(p);if(!src||!/^\d+$/.test(p.id))return {id:p.id,status:'no_source'};
 const key=PHOTO_PREFIX+p.id, old=await env.BUCKET.head(key);
 if(old?.customMetadata?.source===src)return {id:p.id,status:'saved',bytes:old.size};
 try{
  const r=await fetch(src,{headers:{'Accept':'image/*','User-Agent':'Mozilla/5.0 (compatible; ParishDirectorySync/1.0)'},signal:AbortSignal.timeout(20000),redirect:'manual'});
  if(!r.ok) return {id:p.id,status:'failed',error:'HTTP '+r.status,retained:!!old,stop:r.status===403||r.status===429};
  const max=8*1024*1024;if(Number(r.headers.get('Content-Length'))>max)throw Error('Ảnh quá lớn');
  const reader=r.body.getReader(),chunks=[];let n=0;
  while(true){const {done,value}=await reader.read();if(done)break;n+=value.length;if(n>max){await reader.cancel();throw Error('Ảnh quá lớn')}chunks.push(value)}
  const buf=new Uint8Array(n);let i=0;for(const c of chunks){buf.set(c,i);i+=c.length}
  const mime=imageMime(buf);if(!mime||n<128)throw Error('Không phải ảnh hợp lệ');
  const stored=await env.BUCKET.put(key,buf,{httpMetadata:{contentType:mime},customMetadata:{source:src,savedAt:new Date().toISOString()},onlyIf:old?{etagMatches:old.etag}:{etagDoesNotMatch:'*'}});
  if(!stored)throw Error('Ảnh được tiến trình khác cập nhật');
  return {id:p.id,status:'archived',bytes:n};
 }catch(e){return {id:p.id,status:'failed',error:String(e.message||e).slice(0,100),retained:!!old}}
}
async function archiveRows(env,rows){
 const result=[];
 for(let i=0;i<rows.length;i+=3){
  const batch=await Promise.all(rows.slice(i,i+3).map(p=>archiveOne(env,p).catch(e=>({id:p.id,status:'failed',error:String(e.message||e).slice(0,100)}))));
  result.push(...batch);
  if(batch.some(x=>x.stop))break;
  if(i+3<rows.length)await new Promise(r=>setTimeout(r,200));
 }
 return result;
}
async function photoInventory(env,rows){
 let cursor,objects=[];do{const page=await env.BUCKET.list({prefix:PHOTO_PREFIX,limit:1000,include:['customMetadata'],...(cursor?{cursor}:{})});objects.push(...page.objects);cursor=page.truncated?page.cursor:null}while(cursor);
 const map=new Map(objects.map(o=>[o.key.slice(PHOTO_PREFIX.length),o]));
 const available=rows.filter(p=>portraitSource(p)),stored=rows.filter(p=>map.has(p.id));
 return {profiles:rows.length,sourcePhotos:available.length,archived:stored.length,missingSource:rows.length-available.length,missing:available.filter(p=>!map.has(p.id)).map(p=>p.id),stale:available.filter(p=>map.has(p.id)&&map.get(p.id).customMetadata?.source!==portraitSource(p)).map(p=>p.id),bytes:stored.reduce((n,p)=>n+map.get(p.id).size,0),ids:stored.map(p=>p.id)};
}
