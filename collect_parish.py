from collect import fetch,BASE
from lxml import html
from concurrent.futures import ThreadPoolExecutor
t=html.fromstring(open('cache/parish.html','rb').read(),parser=html.HTMLParser(encoding='utf-8'))
ids=[a.get('data-id') for a in t.xpath('//a[@id="deaneryName"]')]
def one(id):
 data=fetch(BASE+'/ArchDiocese/LoadParish?id='+id,'cache/deanery'+id+'.html',True)
 return id,len(data)
with ThreadPoolExecutor(max_workers=3) as e: print(list(e.map(one,ids)))
