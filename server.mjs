import {createServer} from 'node:http';
import {readFile,writeFile,rename,mkdir,readdir} from 'node:fs/promises';
import {createHash,timingSafeEqual,randomUUID} from 'node:crypto';
import {resolve,join,dirname} from 'node:path';
import worker from './dist/server/index.js';
const root=resolve(process.env.DATA_DIR||'runtime-data');
const digest=b=>createHash('sha256').update(b).digest('hex');
const snap=async n=>JSON.parse(await readFile(new URL('./snapshot/'+n,import.meta.url),'utf8'));
const data=await snap('data.json'),extra=await snap('extra.json'),status=await snap('sync-status.json');
const rows=new Map(data.priests.map(p=>[p.id,p]));
const inventory=await snap('photos-status.json');
const ids=new Set(inventory.ids.map(String));
const photoMimes=new Map((await snap('portrait-manifest.json')).map(([id,mime])=>[String(id),mime]));
const file=key=>join(root,Buffer.from(key).toString('hex')+'.json');
const lock=new Map();
const metadata=(key,b,httpMetadata,customMetadata)=>({key,size:b.length,etag:digest(b),httpEtag:'"'+digest(b)+'"',httpMetadata,customMetadata});
async function read(key){
 try{const raw=JSON.parse(await readFile(file(key),'utf8'));const b=Buffer.from(raw.bytes,'base64');return {...raw.meta,body:b,json:async()=>JSON.parse(b.toString())}}
 catch(e){if(e.code!=='ENOENT')throw e}
 if(key==='smart-sync-v1.json'){
  const s={data,extra,review:status.review||[],journal:status.journal||[],cursor:status.cursor||0,scan:null,version:status.version||0,last:status.last||{},lastFullDirectory:status.lastFullDirectory||null};
  const b=Buffer.from(JSON.stringify(s));return {...metadata(key,b,{contentType:'application/json'},{}),body:b,json:async()=>JSON.parse(b.toString())}
 }
 const id=key.match(/^portraits\/v1\/(\d+)$/)?.[1];
 if(!id||!ids.has(id))return null;
 const b=await readFile(new URL('./snapshot/portraits/'+id,import.meta.url));
 return {...metadata(key,b,{contentType:photoMimes.get(id)},{source:rows.get(id)?.image}),body:b};
}
const BUCKET={
 get:read,head:read,
 async put(key,value,opts={}){
  const previous=lock.get(key)||Promise.resolve();let release;const next=new Promise(r=>release=r);lock.set(key,next);await previous;
  try{
   const old=await read(key),c=opts.onlyIf;
   if(c?.etagMatches&&old?.etag!==c.etagMatches||c?.etagDoesNotMatch==='*'&&old)return null;
   const b=typeof value==='string'?Buffer.from(value):Buffer.from(value);
   const meta=metadata(key,b,opts.httpMetadata,opts.customMetadata);
   await mkdir(root,{recursive:true});
   const tmp=file(key)+'.'+randomUUID()+'.tmp';await writeFile(tmp,JSON.stringify({meta,bytes:b.toString('base64')}));await rename(tmp,file(key));return meta;
  }finally{release();if(lock.get(key)===next)lock.delete(key)}
 },
 async list({prefix='',limit=1000,cursor}={}){
  const keys=new Set([...ids].map(id=>'portraits/v1/'+id));
  try{for(const name of await readdir(root)){if(/^[0-9a-f]+\.json$/.test(name))keys.add(Buffer.from(name.slice(0,-5),'hex').toString())}}catch(e){if(e.code!=='ENOENT')throw e}
  const all=[...keys].filter(k=>k.startsWith(prefix)).sort();const start=Number(cursor)||0,end=Math.min(start+limit,all.length);
  const objects=await Promise.all(all.slice(start,end).map(read));return {objects:objects.filter(Boolean).map(({body,json,...m})=>m),truncated:end<all.length,cursor:String(end)};
 }
};
const user=process.env.APP_USER||'cha',pass=process.env.APP_PASSWORD,port=Number(process.env.PORT||3000),host=process.env.HOST||'127.0.0.1';
if(!pass||pass.length<16)throw Error('Set APP_PASSWORD (at least 16 characters). Do not commit credentials.');
const compare=(a,b)=>timingSafeEqual(Buffer.from(digest(a)),Buffer.from(digest(b)));
const server=createServer(async(req,res)=>{
 try{
  const secret='Basic '+Buffer.from(user+':'+pass).toString('base64');
  if(!compare(req.headers.authorization||'',secret)){
   res.writeHead(401,{'WWW-Authenticate':'Basic realm="Linh muc Sai Gon", charset="UTF-8"','Cache-Control':'no-store'});res.end('Authentication required');return;
  }
  const chunks=[];let count=0;for await(const chunk of req){count+=chunk.length;if(count>5*1024*1024){res.writeHead(413);res.end();return;}chunks.push(chunk)}
  const origin=process.env.APP_ORIGIN||'http://'+(req.headers.host||host+':'+port);
  const headers=new Headers();for(const [k,v] of Object.entries(req.headers))if(v!==undefined&&k!=='authorization')headers.set(k,Array.isArray(v)?v.join(', '):v);
  const options={method:req.method,headers};if(!['GET','HEAD'].includes(req.method))options.body=Buffer.concat(chunks);
  const r=await worker.fetch(new Request(new URL(req.url,origin),options),{BUCKET});
  const h=Object.fromEntries(r.headers);h['X-Content-Type-Options']='nosniff';h['Referrer-Policy']='no-referrer';res.writeHead(r.status,h);res.end(req.method==='HEAD'?undefined:Buffer.from(await r.arrayBuffer()));
 }catch(e){res.writeHead(500,{'Content-Type':'application/json','Cache-Control':'no-store'});res.end(JSON.stringify({error:'Server error'}))}
});
server.listen(port,host,()=>console.log('Directory server listening on '+host+':'+port));
