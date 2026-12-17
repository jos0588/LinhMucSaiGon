import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {perform} from '../worker/sync.js';
const read=async p=>JSON.parse(await readFile(p,'utf8'));
const write=(p,x)=>writeFile(p,JSON.stringify(x,null,2)+'\n');
const data=await read('public/data.json'),extra=await read('public/extra.json'),status=await read('snapshot/sync-status.json');
const oldIds=new Set(data.priests.map(p=>p.id));
const oldPhotos=new Map(data.priests.map(p=>[p.id,p.image]));
const s={data,extra,review:status.review||[],journal:status.journal||[],last:status.last||{},cursor:status.cursor||0,scan:null,lastFullDirectory:status.lastFullDirectory||null};
const note=(mode,r)=>{s.last[mode]={...r,ok:true};s.journal.push({...r,ok:true})};
const notice=await perform(s,'notices');note('notices',notice);
let checked=0,updated=0,loops=0;
do{const r=await perform(s,'directory');checked+=r.checked;updated+=r.updated;if(++loops>26)throw Error('Directory scan exceeded limit')}while(s.scan);
note('directory',{mode:'directory',checked,updated,at:new Date().toISOString()});
note('details',await perform(s,'details'));
// A newly discovered death must be manually verified before entering the active directory.
s.data.priests=s.data.priests.filter(p=>oldIds.has(p.id)||!s.review.some(q=>q.id===p.id&&q.type==='death'));
const manifest=await read('snapshot/portrait-manifest.json'),map=new Map(manifest.map(x=>[String(x[0]),x]));
const pending=[];
function mime(b){if(b[0]===255&&b[1]===216&&b[2]===255)return 'image/jpeg';if(b.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10])))return 'image/png';if(b.toString('ascii',0,4)==='RIFF'&&b.toString('ascii',8,12)==='WEBP')return 'image/webp';if(b.toString('ascii',0,3)==='GIF')return 'image/gif';if(b.toString('ascii',0,2)==='BM')return 'image/bmp';return null}
for(const p of s.data.priests){
 if(!/^https:\/\/tgpsaigon\.net\/Images\/PriestImages\/[^/]+\.(jpe?g|png|webp|gif|bmp)$/i.test(p.image||'')||/overlayphoto\.png$/i.test(p.image))continue;
 if(map.has(p.id)&&oldPhotos.get(p.id)===p.image)continue;
 if(!/^\d+$/.test(p.id))throw Error('Invalid profile ID');
 await new Promise(r=>setTimeout(r,500));
 const r=await fetch(p.image,{redirect:'error',signal:AbortSignal.timeout(20000),headers:{'User-Agent':'Mozilla/5.0 (compatible; ParishDirectorySync/1.0)'}});
 if(!r.ok)throw Error('Photo source HTTP '+r.status);
 const b=Buffer.from(await r.arrayBuffer());const m=mime(b);if(!m||b.length<128||b.length>8*1024*1024)throw Error('Invalid portrait');
 pending.push([p.id,b]);map.set(p.id,[p.id,m,createHash('sha256').update(b).digest('hex'),b.length]);
}
if(s.data.priests.length<oldIds.size||new Set(s.data.priests.map(p=>p.id)).size!==s.data.priests.length)throw Error('Unexpected profile count');
for(const [id,b] of pending)await writeFile('snapshot/portraits/'+id,b);
await write('snapshot/portrait-manifest.json',[...map.values()]);
await write('public/data.json',s.data);await write('public/extra.json',s.extra);
await write('snapshot/sync-status.json',{version:(status.version||0)+1,last:s.last,cursor:s.cursor,lastFullDirectory:s.lastFullDirectory,scan:null,review:s.review,journal:s.journal.slice(-60),profiles:s.data.priests.length});
console.log('SYNC completed',s.data.priests.length,'profiles',map.size,'portraits');
