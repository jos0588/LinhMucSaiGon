import {perform} from './sync.js';
const jq=(x,status=200)=>new Response(JSON.stringify(x),{status,headers:{'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store'}});
const KEY='smart-sync-v1.json';
function initial(){return {data:JSON.parse(ASSETS['/data.json']),extra:JSON.parse(ASSETS['/extra.json']),review:[],journal:[],cursor:0,scan:null,version:0,last:{}}}
async function read(env){const o=await env.BUCKET.get(KEY);return {s:o?await o.json():initial(),etag:o?.etag}}
async function save(env,s,etag){s.version++;const r=await env.BUCKET.put(KEY,JSON.stringify(s),{onlyIf:etag?{etagMatches:etag}:{etagDoesNotMatch:'*'},httpMetadata:{contentType:'application/json'}});if(!r)throw Error('Có tiến trình khác đang cập nhật; thử lại sau.')}
const status=s=>({version:s.version,last:s.last,cursor:s.cursor,lastFullDirectory:s.lastFullDirectory||null,scan:s.scan&&{next:s.scan.next,last:s.scan.last},review:s.review.filter(x=>x.status==='pending'),journal:s.journal.slice(-15),profiles:s.data.priests.length});
export default {async fetch(req,env){
 const u=new URL(req.url),p=u.pathname;
 try{
 if(/^\/portraits\/\d+$/.test(p)){
  if(req.method!=='GET'&&req.method!=='HEAD')return jq({error:'Method'},405);
  const id=p.split('/').pop(),obj=await env.BUCKET.get(PHOTO_PREFIX+id);
  if(!obj)return new Response(null,{status:404,headers:{'Cache-Control':'no-store'}});
  const headers=new Headers({'Content-Type':obj.httpMetadata?.contentType||'application/octet-stream','Cache-Control':'private, max-age=86400','ETag':obj.httpEtag,'X-Content-Type-Options':'nosniff'});
  if(req.headers.get('If-None-Match')===obj.httpEtag)return new Response(null,{status:304,headers});
  return new Response(req.method==='HEAD'?null:obj.body,{headers});
 }
 if(p==='/api/photos/status'){
  if(req.method!=='GET')return jq({error:'Method'},405);
  return jq(await photoInventory(env,(await read(env)).s.data.priests));
 }
 if(p==='/api/photos/import'){
  if(req.method!=='POST'||!req.headers.get('Content-Type')?.startsWith('multipart/form-data')||(req.headers.get('Origin')&&req.headers.get('Origin')!==u.origin))return jq({error:'Invalid request'},403);
  if(Number(req.headers.get('Content-Length'))>5*1024*1024)return jq({error:'Too large'},413);
  const form=await req.formData(),manifest=JSON.parse(String(form.get('manifest')||'{}')), rows=new Map((await read(env)).s.data.priests.map(p=>[p.id,p]));
  const files=[...form.entries()].filter(([k])=>k!=='manifest');if(files.length>16)return jq({error:'Too many files'},400);
  const results=[];
  for(const [id,file] of files){
   const src=portraitSource(rows.get(id)||{});if(!src||manifest[id]!==src||!file||typeof file.arrayBuffer!=='function'||file.size>400000||file.size<128){results.push({id,status:'invalid'});continue}
   const a=new Uint8Array(await file.arrayBuffer()),mime=imageMime(a);if(mime!=='image/webp'){results.push({id,status:'invalid'});continue}
   const key=PHOTO_PREFIX+id, old=await env.BUCKET.head(key);if(old?.customMetadata?.source===src){results.push({id,status:'saved'});continue}
   const put=await env.BUCKET.put(key,a,{httpMetadata:{contentType:mime},customMetadata:{source:src,savedAt:new Date().toISOString()},onlyIf:old?{etagMatches:old.etag}:{etagDoesNotMatch:'*'}});
   results.push({id,status:put?'archived':'conflict'});
  }return jq({ok:true,results});
 }
 if(p==='/api/photos/archive'){
  if(req.method!=='POST'||!req.headers.get('Content-Type')?.startsWith('application/json')||(req.headers.get('Origin')&&req.headers.get('Origin')!==u.origin))return jq({error:'Invalid request'},403);
  const {offset=0,ids}=await req.json();const rows=(await read(env)).s.data.priests;
  const selected=Array.isArray(ids)?rows.filter(p=>ids.slice(0,16).includes(p.id)):rows.filter(p=>portraitSource(p)).slice(Math.max(0,Number(offset)||0),Math.max(0,Number(offset)||0)+16);
  const results=await archiveRows(env,selected);
  return jq({ok:true,attempted:results.length,results,stopped:results.some(x=>x.stop)});
 }
 if(p==='/api/sync/status'){if(req.method!=='GET')return jq({error:'Method'},405);return jq(status((await read(env)).s));}
 if(p==='/api/sync/review'){
  if(req.method!=='POST'||!req.headers.get('Content-Type')?.startsWith('application/json')||(req.headers.get('Origin')&&req.headers.get('Origin')!==u.origin))return jq({error:'Invalid request'},403);
  const {key}=await req.json();const {s,etag}=await read(env);const q=s.review.find(x=>x.key===key&&x.status==='pending');if(!q)return jq({error:'Not found'},404);
  q.status='reviewed';q.reviewedAt=new Date().toISOString();await save(env,s,etag);return jq({ok:true});
 }
 if(p==='/api/sync'){
  if(req.method!=='POST')return jq({error:'Method'},405);
  if(req.headers.get('Origin')&&req.headers.get('Origin')!==u.origin)return jq({error:'Origin'},403);
  if(!req.headers.get('Content-Type')?.startsWith('application/json'))return jq({error:'Content type'},415);
  const {mode}=await req.json();if(!['notices','directory','details'].includes(mode))return jq({error:'Mode'},400);
  let {s,etag}=await read(env);const snapshot=JSON.stringify(s);
  try{const result=await perform(s,mode);s.last[mode]={...result,ok:true};s.journal.push({...result,ok:true});s.journal=s.journal.slice(-60);await save(env,s,etag);
   if(mode==='notices'){try{const inventory=await photoInventory(env,s.data.priests);const candidates=[...inventory.stale,...inventory.missing];const pivot=candidates.length?Math.floor(Date.now()/86400000)%candidates.length:0;const todo=new Set([...candidates.slice(pivot),...candidates.slice(0,pivot)].slice(0,3));const photos=await archiveRows(env,s.data.priests.filter(p=>todo.has(p.id)));result.photos={attempted:photos.length,archived:photos.filter(x=>x.status==='archived').length,failed:photos.filter(x=>x.status==='failed').length};}catch(e){result.photos={error:String(e.message||e).slice(0,100)}}}
   return jq({ok:true,...result,version:s.version});}
  catch(err){s=JSON.parse(snapshot);const result={mode,at:new Date().toISOString(),ok:false,error:String(err.message||err).slice(0,240)};s.last[mode]={...result,lastSuccess:s.last[mode]?.ok?s.last[mode].at:s.last[mode]?.lastSuccess};s.journal.push(result);s.journal=s.journal.slice(-60);try{await save(env,s,etag)}catch{}return jq(result,502);}
 }
 if(p==='/data.json'||p==='/extra.json'){let {s}=await read(env);return jq(p==='/data.json'?s.data:s.extra)}
 if(req.method!=='GET'&&req.method!=='HEAD')return jq({error:'Method'},405);
 const key=p==='/'?'/index.html':p;const value=ASSETS[key];if(value===undefined)return new Response('Not found',{status:404});
 const ext=key.split('.').pop(),mime={html:'text/html; charset=utf-8',js:'text/javascript; charset=utf-8',css:'text/css; charset=utf-8',json:'application/json',webmanifest:'application/manifest+json',png:'image/png'}[ext]||'text/plain';
 return new Response(req.method==='HEAD'?null:ext==='png'?Uint8Array.from(atob(value),c=>c.charCodeAt(0)):value,{headers:{'Content-Type':mime,'Cache-Control':'no-cache'}});
 }catch(e){return jq({error:String(e.message||e).slice(0,200)},500)}
}};
