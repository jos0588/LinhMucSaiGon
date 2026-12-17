import json, re, subprocess, time, threading, concurrent.futures, pathlib, io, sys, os
from PIL import Image, ImageOps
ROOT=pathlib.Path(__file__).parent
directory=ROOT/'cache'/'portraits';directory.mkdir(parents=True,exist_ok=True)
rows=[p for p in json.loads((ROOT/'public/data.json').read_text())['priests'] if re.match(r'^https://tgpsaigon\.net/Images/PriestImages/[^/]+\.(?:jpe?g|png|webp|gif|bmp)$',p.get('image',''),re.I) and not p['image'].lower().endswith('overlayphoto.png')]
lock=threading.Lock(); next_time=0; stopped=False
def fetch(p):
 global next_time,stopped
 path=directory/(p['id']+'.webp')
 if path.exists():return p['id'],'cached',path.stat().st_size
 with lock:
  if stopped:return p['id'],'stopped',0
  now=time.monotonic(); wait=max(0,next_time-now);next_time=max(now,next_time)+0.45
 time.sleep(wait)
 try:
  if stopped:return p['id'],'stopped',0
  r=subprocess.run(['curl','-sS','--max-time','30','--max-filesize','15000000','-A','Mozilla/5.0 (compatible; ParishDirectorySync/1.0)','--write-out','%{http_code}',p['image']],capture_output=True)
  code=r.stdout[-3:];data=r.stdout[:-3]
  if code in (b'403',b'429'):
   stopped=True;return p['id'],'blocked-'+code.decode(),0
  if r.returncode or code!=b'200':return p['id'],'http-'+code.decode(errors='replace'),0
  im=ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert('RGB')
  im.thumbnail((600,800),Image.Resampling.LANCZOS)
  tmp=path.with_suffix('.tmp');im.save(tmp,format='WEBP',quality=86,method=4);os.replace(tmp,path)
  return p['id'],'ok',path.stat().st_size
 except Exception as e:return p['id'],type(e).__name__,0
if __name__=='__main__':
 n=0;fail=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
  for f in concurrent.futures.as_completed([pool.submit(fetch,p) for p in rows]):
   id,status,size=f.result();n+=1
   if status not in ('ok','cached'):fail.append((id,status))
   if n%20==0 or n==len(rows): print(n,'/',len(rows),'success',n-len(fail),'failed',len(fail),flush=True)
   if status.startswith('blocked'):print('STOP source',id,status,flush=True)
 (directory/'failures.json').write_text(json.dumps(fail))
