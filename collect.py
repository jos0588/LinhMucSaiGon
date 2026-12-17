import json, re, time, os, sys, concurrent.futures, datetime, threading
from urllib.parse import urljoin
import subprocess
from lxml import html
BASE="https://tgpsaigon.net"
DIR=BASE+"/to-chuc-dieu-hanh/danh-sach-linh-muc"
DETAIL=BASE+"/to-chuc-dieu-hanh/chi-tiet-linh-muc"
os.makedirs('cache',exist_ok=True)
lock=threading.Lock(); next_time=0; stopped=False
def fetch(url,path,ajax=False):
 global next_time, stopped
 if stopped:return b""
 if os.path.exists(path) and os.path.getsize(path)>100: return open(path,'rb').read()
 with lock:
  now=time.monotonic(); wait=max(0,next_time-now); next_time=max(now,next_time)+0.45
 if wait: time.sleep(wait)
 try:
  args=['curl','-sSL','--max-time','25','--write-out','%{http_code}','-A','Mozilla/5.0 (compatible; DirectoryResearch/1.0)']
  if ajax:args+=['-H','X-Requested-With: XMLHttpRequest']
  output=subprocess.check_output(args+[url]); code=int(output[-3:]); data=output[:-3]
  if code in (403,429): stopped=True; print('STOP',code,url,flush=True);return b''
  if code!=200: print('HTTP',code,url,flush=True);return b''
  if len(data)>100: open(path,'wb').write(data)
  return data
 except Exception as e: print('Error',url,str(e)[:130],flush=True);return b''
def clean(s): return re.sub(r'\s+',' ',s).strip()
def listing(n):
 data=fetch(DIR+('' if n==1 else '?page='+str(n)),f'cache/page{n}.html')
 if not data:return []
 t=html.fromstring(data,parser=html.HTMLParser(encoding="utf-8")); found=[]
 for e in t.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," priest-list-content ")]'):
  a=e.xpath('.//*[contains(@class,"priest-list-content-heading")]/a'); imgs=e.xpath('.//img/@src')
  if not a: continue
  found.append(dict(id=a[0].get('data-id'),name=clean(a[0].text_content()),image=urljoin(BASE,imgs[0]) if imgs else '',page=n,source=DIR+('' if n==1 else '?page='+str(n))))
 return found
def details(p):
 d=fetch(DETAIL+'?id='+p['id'],f'cache/detail{p["id"]}.html',True)
 if not d:return p
 t=html.fromstring(d,parser=html.HTMLParser(encoding="utf-8")); match=t.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," modal-priest-info ")]')
 if not match: return p
 info=match[0]; ps=[clean(e.text_content()) for e in info.xpath('.//p')]; ps=[s for s in ps if s]
 p['detail_checked']=True;p['detail_source']=DETAIL+'?id='+p['id'];p['lines']=ps
 for s in ps:
  if s.lower().startswith('năm sinh:'):
   y=re.search(r'\b(18|19|20)\d{2}\b',s); p['birth_year']=int(y.group()) if y else None
  if s.lower().startswith('năm thụ phong:'):
   y=re.search(r'\b(18|19|20)\d{2}\b',s); p['ordination_year']=int(y.group()) if y else None
  if s.lower().startswith('đang mục vụ tại:'):p['assignment_text']=clean(s.split(':',1)[-1].replace('(click để xem chi tiết)',''))
  if re.search(r'qua đời|đã mất|từ trần|về nhà cha',s,re.I):p['status_candidate']='review'
 links=info.xpath('.//a[contains(@href,"gioi-thieu-giao-xu")]')
 if links:
  p['parish']=clean(links[0].text_content().replace('(click để xem chi tiết)',''));p['parish_url']=urljoin(BASE,links[0].get('href'))
 return p
def save(rows):
 path='cache/raw.json'; obj={'as_of':datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).isoformat(timespec='seconds'),'source':DIR,'priests':rows}
 tmp=path+'.tmp';open(tmp,'w').write(json.dumps(obj,ensure_ascii=False,separators=(',',':')));os.replace(tmp,path)
if __name__=='__main__':
 first=listing(1)
 if not first:sys.exit('Missing first page')
 t=html.fromstring(open('cache/page1.html','rb').read(),parser=html.HTMLParser(encoding='utf-8'))
 nums=[int(x) for href in t.xpath('//a/@href') for x in re.findall(r'danh-sach-linh-muc\?page=(\d+)',href)]
 last=max(nums or [1])
 if last>100:sys.exit('Unexpected page count')
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex: pages=[first]+list(ex.map(listing,range(2,last+1)))
 rows=[p for page in pages for p in page];print('LIST',len(rows),'unique',len({p['id'] for p in rows}),'pages',[len(p) for p in pages],flush=True)
 if not rows or any(not pg for pg in pages) or len(set(p['id'] for p in rows))!=len(rows): sys.exit('incomplete list; not overwriting')
 save(rows)
 if '--list-only' in sys.argv: sys.exit(0)
 with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
  futures={ex.submit(details,p.copy()):i for i,p in enumerate(rows)}
  for j,f in enumerate(concurrent.futures.as_completed(futures)):
   try: rows[futures[f]]=f.result()
   except Exception as e: print('Detail parse failure',str(e),flush=True)
   if j%20==0 or j==len(rows)-1:save(rows);print('DETAIL',j+1,'/',len(rows),'OK',sum(p.get('detail_checked',False) for p in rows),flush=True)
