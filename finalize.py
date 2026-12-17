import re,json,datetime,unicodedata,os,sqlite3,collections
from lxml import html
from urllib.parse import urljoin
from pathlib import Path
from collect import BASE, DIR, DETAIL, clean
def parse(path):
 return html.fromstring(Path(path).read_bytes(),parser=html.HTMLParser(encoding='utf-8'))
def norm(s):
 s=unicodedata.normalize('NFD',s or '').lower().replace('đ','d')
 return ' '.join(re.sub('[^a-z0-9 ]',' ',''.join(c for c in s if unicodedata.category(c)!='Mn')).split())
def cname(s):
 s=norm(re.sub(r'^(Linh mục|Cha|Lm\.)\s*','',s,flags=re.I))
 for a,b in [('da minh','daminh'),('gioan baotixita','gioan b'),('gioan bao ti xi ta','gioan b'),('gioan baot','gioan b'),('phanxico x ','phanxico xavie '),('giuse m ','giuse maria '),(' anphong ',' alphong ')]:
  s=re.sub(r'^'+re.escape(a)+r'(?= |$)',b,s)
 return s
def parse_date(s):
 m=re.search(r'(?i)(\d{1,2})\s*tháng\s*(\d{1,2})\s*năm\s*((?:18|19|20)\d{2})',s)
 if not m:m=re.search(r'(?<!\d)(\d{1,2})[./-](\d{1,2})[./-]((?:18|19|20)\d{2})(?!\d)',s)
 if m:
  try:return datetime.date(int(m[3]),int(m[2]),int(m[1])).isoformat()
  except ValueError:pass
 return None
def get_year(s):
 m=re.search(r'\b(18|19|20)\d{2}\b',s)
 return int(m.group()) if m else None
rows=[]
page_files=sorted(Path("cache").glob("page*.html"),key=lambda p:int(re.search(r"page(\d+)\.html",p.name).group(1)))
for i in [int(re.search(r"page(\d+)\.html",p.name).group(1)) for p in page_files]:
 pth=f'cache/page{i}.html'
 if not Path(pth).exists():continue
 t=parse(pth)
 for e in t.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," priest-list-content ")]'):
  a=e.xpath('.//*[contains(@class,"priest-list-content-heading")]/a'); imgs=e.xpath('.//img/@src')
  if not a:continue
  p=dict(id=a[0].get('data-id'),name=clean(a[0].text_content()),image=urljoin(BASE,imgs[0]) if imgs else '',page=i,source=DIR+('' if i==1 else '?page='+str(i)))
  ma=re.search(r'[, ]([A-Za-z]{2,8}(?:\.[A-Za-z]{1,4})?)[.]?$',p['name'])
  if ma and ma[1].upper()==ma[1] and len(ma[1])>1:p['order']=ma[1]
  # Common mixed-case religious initials kept as source suffix only
  m=re.search(r',\s*([A-Za-z.]{2,10})\s*$',p['name'])
  if m:p['order']=m[1].rstrip('.')
  rows.append(p)
assert rows and len(set(p['id'] for p in rows))==len(rows), 'Danh bạ thiếu / trùng ID'
names=collections.defaultdict(list)
for p in rows:names[unicodedata.normalize('NFC',p['name']).casefold()].append(p)
for ps in names.values():
 if len(ps)>1:
  for p in ps:p['duplicate']=True
similar=collections.defaultdict(list)
for p in rows:similar[cname(re.sub(r',.*$','',p['name']))].append(p)
for group in similar.values():
 if len(group)>1 and len({p['name'] for p in group})>1:
  for p in group:p['similar']=True
for p in rows:
 path=f'cache/detail{p["id"]}.html'
 if not Path(path).exists():continue
 t=parse(path); match=t.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," modal-priest-info ")]')
 if not match:continue
 # Verify payload name matches listing, not merely HTTP OK.
 n=t.xpath('//*[contains(@class,"modal-priest-name")]/h3')
 if not n or clean(n[0].text_content())!=p['name']:
  p['detail_name_conflict']=True
  continue
 p['detail_checked']=True;p['detail_source']=DETAIL+'?id='+p['id'];info=match[0]
 ps=[clean(e.text_content()) for e in info.xpath('.//p|.//li') if clean(e.text_content())]
 for s in ps:
  low=norm(s)
  if low.startswith('nam sinh'):p['birth_year']=get_year(s)
  if low.startswith('nam thu phong'):p['ordination_year']=get_year(s)
  if low.startswith('dang muc vu tai'):p['assignment_text']=clean(re.split(':',s,maxsplit=1)[-1].replace('(click để xem chi tiết)',''))
  if low.startswith(('sinh ngay','ngay sinh')):
   d=parse_date(s)
   if d:p['birth_date']=d;p['birth_year']=int(d[:4])
  if low.startswith(('chiu chuc linh muc','thu phong linh muc','ngay thu phong','thu phong ngay')):
   d=parse_date(s)
   if d:p['ordination_date']=d;p['ordination_year']=int(d[:4])
  if low.startswith(('da qua doi','qua doi ngay','tu tran ngay','da tu tran','da ve nha cha','ve nha cha ngay','chet ngay')):
   p['deceased']=True
   d=parse_date(s)
   if d:p['death_date']=d
  # retain concise factual chronological entries, omit health/medical information and personal contacts
  if re.match(r'^\s*(18|19|20)\d{2}\s*[-–—:]',s) and len(s)<=210 and not any(x in low for x in ['benh','ung thu','dien thoai','email','@','chan doan']):
   p.setdefault('history',[]).append(s)
 links=info.xpath('.//a[contains(@href,"gioi-thieu-giao-xu")]')
 if links:
  p['parish']=clean(links[0].text_content().replace('(click để xem chi tiết)',''));p['parish_url']=urljoin(BASE,links[0].get('href'))
 # remove misleading empty/filler
 for k in ['parish','assignment_text']:
  if p.get(k) in ('','Giáo xứ','-'):p.pop(k,None)
# official obituary facts from source, explicit match by IDs already checked against names
obits={
 '131':('Giuse Lê Hoàng','1967-11-17','2005-06-24','2026-08-12',BASE+'/bai-viet/cao-pho-linh-muc-giuse-le-hoang-qua-doi-90865'),
 '659':('Gioan Nguyễn Như Yêng','1942-04-05','1968-05-15','2026-10-23',BASE+'/bai-viet/cao-pho-linh-muc-gioan-nguyen-nhu-yeng-qua-doi-93709'),
 '665':('Đa Minh Trương Kim Hương','1941-05-01','1967-05-26','2026-10-26',BASE+'/bai-viet/cao-pho-linh-muc-daminh-truong-kim-huong-qua-doi-93747')}
for p in rows:
 if p['id'] in obits:
  name,b,o,d,u=obits[p['id']]
  if cname(p['name'])==cname(name):p.update(birth_date=b,birth_year=int(b[:4]),ordination_date=o,ordination_year=int(o[:4]),death_date=d,deceased=True,obituary=u)
# Verify latest notice subjects separately; only exact normalized unique directory matches
notice_index=json.loads(Path('cache/notice_index.json').read_text()) if Path('cache/notice_index.json').exists() else []
obituary_review=[]
for n in notice_index:
 m=re.match(r'^Cáo phó:\s*Linh mục (.+) qua đời$',n['title'],flags=re.I)
 if not m:continue
 candidates=[p for p in rows if cname(p['name'])==cname(m[1])]
 fm=re.search(r'-(\d+)$',n['url'])
 fp=Path('cache/obit'+fm[1]+'.html') if fm else None
 if len(candidates)!=1 or not fp or not fp.exists():
  obituary_review.append(dict(n,candidates=[p['id'] for p in candidates]));continue
 t=parse(fp)
 paragraphs='\n'.join(clean(p.text_content()) for p in t.xpath('//p') if clean(p.text_content()))
 # Find dates immediately after explicitly labelled event, not funeral/publication date.
 def event_date(pattern):
  match=re.search(pattern,paragraphs,re.I)
  if not match:return None
  return parse_date(paragraphs[match.end():match.end()+170])
 d=event_date(r'đã\s+(?:trở\s+về\s+Nhà\s+Cha|về\s+Nhà\s+Cha|qua\s+đời|từ\s+trần)')
 if not d:
  obituary_review.append(dict(n,candidates=[p['id'] for p in candidates]));continue
 p=candidates[0];p.update(deceased=True,death_date=d,obituary=n['url'])
 b=event_date(r'sinh\s+ngày');o=event_date(r'chịu\s+chức\s+linh\s+mục\s+ngày')
 if b:p.update(birth_date=b,birth_year=int(b[:4]))
 if o:p.update(ordination_date=o,ordination_year=int(o[:4]))
# deanery/parish tables
deaneries=[];parishes=[]
t=parse('cache/parish.html')
for a in t.xpath('//a[@id="deaneryName"]'):
 tr=a.getparent().getparent();vals=[clean(x.text_content()) for x in tr.xpath('./td')]
 if len(vals)<4:continue
 d=dict(id=a.get('data-id'),name=clean(a.text_content()),head=vals[2],count=int(vals[3]))
 deaneries.append(d);path=f'cache/deanery{d["id"]}.html'
 if not Path(path).exists():continue
 dt=parse(path)
 for link in dt.xpath('//td[contains(@class,"parishname")]/a'):
  cells=link.getparent().getparent().xpath('./td')
  parishes.append(dict(id=re.search(r'-(\d+)$',link.get('href') or '').group(1) if re.search(r'-(\d+)$',link.get('href') or '') else '',name=clean(link.text_content()),deanery=d['name'],address=clean(cells[-1].text_content()),url=urljoin(BASE,link.get('href'))))
byurl={p['url']:p for p in parishes}; byid={p['id']:p for p in parishes if p['id']}; byname=collections.defaultdict(list)
for p in parishes:byname[norm(p['name'])].append(p)
for p in rows:
 loc=byurl.get(p.get('parish_url'))
 if not loc and p.get('parish_url'):
  m=re.search(r'-(\d+)$',p['parish_url']);loc=byid.get(m[1]) if m else None
 if not loc and p.get('parish'):
  matches=byname[norm(re.sub(r'^Giáo xứ\s*','',p['parish'],flags=re.I))]
  if len(matches)==1:loc=matches[0]
 if loc:p['deanery']=loc['deanery'];p['parish_id']=loc['id'];p['parish']=loc['name']
# verified factual assignment events, only unique full normalized name matches
assign_sources={2024:BASE+'/bai-viet/danh-sach-linh-muc-duoc-thuyen-chuyen-va-bo-nhiem-nam-2024-75254',2025:BASE+'/bai-viet/danh-sach-linh-muc-duoc-thuyen-chuyen-va-bo-nhiem-nam-2025-81636',2026:BASE+'/bai-viet/thuyen-chuyen-va-bo-nhiem-linh-muc-nam-2026-90775'}
role_groups={2024:['Tĩnh dưỡng','Chánh xứ','Quản nhiệm','Phó xứ','Tân linh mục','Nhiệm vụ chuyên biệt'],2025:['Tĩnh dưỡng','Chánh xứ','Quản nhiệm','Phó xứ','Tân linh mục','Đào tạo chủng sinh'],2026:['Tĩnh dưỡng','Chánh xứ','Quản nhiệm','Phó xứ','Tân linh mục','Nhiệm vụ chuyên biệt']}
nm=collections.defaultdict(list)
for p in rows:nm[cname(p['name'])].append(p)
unmatched=[];events=[]
for y,url in assign_sources.items():
 if not Path(f'cache/assignment{y}.html').exists():continue
 t=parse(f'cache/assignment{y}.html')
 for idx,table in enumerate(t.xpath('//table')[:6]):
  role=role_groups[y][idx]
  for tr in table.xpath('.//tr'):
   a=[clean(c.text_content()) for c in tr.xpath('./td')]
   if not a or not a[0].isdigit():continue
   if y==2026:
    if len(a)<4:continue
    name=' '.join(a[1:3]);values=a[3:]
   else:
    if len(a)<3:continue
    name=a[1];values=a[2:]
   matches=nm[cname(name)]
   event={'name':name,'year':y,'role':role,'source':url,'old':'','new':'','new_deanery':''}
   if role=='Tĩnh dưỡng':event.update(old=values[0],new='Tĩnh dưỡng')
   elif role=='Tân linh mục':
    if len(values)>=2:event.update(new=values[0],new_deanery=values[1])
   elif len(values)>=4:event.update(old=values[0],new=values[2],new_deanery=values[3])
   elif len(values)>=2:event.update(old=values[0],new=values[-1])
   if len(matches)==1:
    p=matches[0];p.setdefault('assignments',[]).append(event);events.append(dict(event,id=p['id']))
   else:unmatched.append(dict(event,candidate_ids=[p['id'] for p in matches]))
for p in rows:
 if p.get('assignments'):
  p['assignments'].sort(key=lambda x:x['year'],reverse=True)
  a=p['assignments'][0]
  # Never label old assignments as current if details do not confirm, or if deceased.
  if not p.get('deceased') and a['new'] and p.get('parish') and norm(a['new'])==norm(p['parish']):
   p['role']=a['role'] if a['role']!='Tân linh mục' else None
   if not p.get('deanery') and a['new_deanery']:p['deanery']=a['new_deanery']
  elif not p.get('deceased') and p.get('parish') and a['year']==2026 and a['role']!='Tĩnh dưỡng' and a['new'] and norm(a['new'])!=norm(p['parish']):
   p['conflict']=True
  if a['year']==2026 and a['role']=='Tĩnh dưỡng' and not p.get('deceased'):p['role']='Tĩnh dưỡng (văn thư 2026)'
  if not p.get('ordination_year'):
   years=[x['year'] for x in p['assignments'] if x['role']=='Tân linh mục']
   if len(set(years))==1:p['ordination_year']=years[0]
# final data
asof=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).isoformat(timespec='seconds')
obj={'as_of':asof,'source':DIR,'priests':rows}
extra={'deaneries':deaneries,'parishes':parishes,'assignment_sources':[{'year':y,'url':url} for y,url in assign_sources.items() if Path(f'cache/assignment{y}.html').exists()],'unmatched_assignments':unmatched,'matched_assignments_count':len(events),'notices':notice_index,'obituary_review':obituary_review,'source_notes':'Chỉ đối chiếu duy nhất theo tên chuẩn hóa; hồ sơ trùng tên và khác nguồn cần duyệt. Không coi nhiệm sở cũ là hiện tại.'}
for name,d in [('data',obj),('extra',extra)]:
 Path('dist/'+name+'.json').write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
# SQLite data artifact: snapshot and relational records with provenance.
db=sqlite3.connect('directory.sqlite');db.executescript('DROP TABLE IF EXISTS assignments; DROP TABLE IF EXISTS priests; DROP TABLE IF EXISTS parishes; DROP TABLE IF EXISTS deaneries; CREATE TABLE priests(id TEXT PRIMARY KEY,name TEXT NOT NULL,birth_year INT,birth_date TEXT,ordination_year INT,ordination_date TEXT,death_date TEXT,deceased INT,parish TEXT,deanery TEXT,role TEXT,photo_url TEXT,source TEXT,detail_source TEXT,detail_checked INT,record_json TEXT); CREATE TABLE assignments(priest_id TEXT NOT NULL,year INT,role TEXT,old_place TEXT,new_place TEXT,new_deanery TEXT,source TEXT,FOREIGN KEY(priest_id) REFERENCES priests(id)); CREATE TABLE deaneries(id TEXT PRIMARY KEY,name TEXT,head TEXT,parish_count INT); CREATE TABLE parishes(id TEXT,name TEXT,deanery TEXT,address TEXT,url TEXT);')
for p in rows:
 db.execute('INSERT INTO priests VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',[p.get(k) if k not in ('deceased','detail_checked','record_json','photo_url') else (int(bool(p.get(k))) if k in ('deceased','detail_checked') else p.get('image') if k=='photo_url' else json.dumps(p,ensure_ascii=False)) for k in ['id','name','birth_year','birth_date','ordination_year','ordination_date','death_date','deceased','parish','deanery','role','photo_url','source','detail_source','detail_checked','record_json']])
for x in events:db.execute('INSERT INTO assignments VALUES(?,?,?,?,?,?,?)',[x[k] for k in ['id','year','role','old','new','new_deanery','source']])
for d in deaneries:db.execute('INSERT INTO deaneries VALUES(?,?,?,?)',[d[k] for k in ['id','name','head','count']])
for p in parishes:db.execute('INSERT INTO parishes VALUES(?,?,?,?,?)',[p[k] for k in ['id','name','deanery','address','url']])
db.commit();db.close()
print(json.dumps({'total':len(rows),'details':sum(bool(p.get('detail_checked')) for p in rows),'birth_year':sum(bool(p.get('birth_year')) for p in rows),'ordination_year':sum(bool(p.get('ordination_year')) for p in rows),'birth_date':sum(bool(p.get('birth_date')) for p in rows),'ordination_date':sum(bool(p.get('ordination_date')) for p in rows),'death_date':sum(bool(p.get('death_date')) for p in rows),'deceased':sum(bool(p.get('deceased')) for p in rows),'parish':sum(bool(p.get('parish')) for p in rows),'deaneries':len(deaneries),'parishes':len(parishes),'events':len(events),'unmatched':len(unmatched)},ensure_ascii=False))
