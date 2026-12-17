from collect import fetch,BASE,clean
from pathlib import Path
from lxml import html
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor
import re,json
t=html.fromstring(Path('cache/news.html').read_bytes(),parser=html.HTMLParser(encoding='utf-8'))
links={}
for a in t.xpath('//a[contains(@href,"/bai-viet/")]'):
 name=clean(a.text_content())
 if re.search(r'^(Cáo phó|Thông báo|Thư rao).*?(linh mục|phó tế)',name,re.I):
  u=urljoin(BASE,a.get('href'));links[u]=name
Path('cache/notice_index.json').write_text(json.dumps([{'url':u,'title':n} for u,n in links.items()],ensure_ascii=False))
deaths=[(u,n) for u,n in links.items() if re.match(r'^Cáo phó:\s*Linh mục .+ qua đời$',n,re.I)]
def one(a):
 u,n=a; i=re.search(r'-(\d+)$',u)[1]; data=fetch(u,f'cache/obit{i}.html');return i,len(data)
with ThreadPoolExecutor(max_workers=3) as e: print(list(e.map(one,deaths)))
