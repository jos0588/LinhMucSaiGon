import json,re,sqlite3,datetime, pathlib
root=pathlib.Path(__file__).resolve().parents[1]
d=json.loads((root/'snapshot/data.json').read_text());e=json.loads((root/'snapshot/extra.json').read_text())
p=d['priests'];assert len(p)==689,'Expected initial snapshot of 689'
assert len({x['id'] for x in p})==len(p)
assert all(x['id'].isdigit() and x['name'].startswith('Linh mục ') and x['source'].startswith('https://tgpsaigon.net/') for x in p)
assert len(e['deaneries'])==14 and len(e['parishes'])==207
assert sum(x['count'] for x in e['deaneries'])==201
assert len({x['url'] for x in e['parishes']})==len(e['parishes'])
for x in p:
 for k in ('birth_date','ordination_date','death_date'):
  if x.get(k):datetime.date.fromisoformat(x[k])
 if x.get('birth_date'):assert x['birth_year']==int(x['birth_date'][:4])
 if x.get('ordination_date'):assert x['ordination_year']==int(x['ordination_date'][:4])
 if x.get('death_date'):assert x.get('deceased')
 if x.get('detail_checked'):assert x['detail_source'].endswith('id='+x['id'])
 if x.get('parish_id'):assert x['parish_id'] in {z['id'] for z in e['parishes']}
 assert not re.search(r'\bNÄ|GiÃ¡o|Má»¥c',json.dumps(x,ensure_ascii=False))
db=sqlite3.connect(root/'directory.sqlite')
assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
assert db.execute('SELECT COUNT(*) FROM priests').fetchone()[0]==len(p)
assert db.execute('SELECT COUNT(*) FROM parishes').fetchone()[0]==len(e['parishes'])
assert not db.execute('SELECT priest_id FROM assignments WHERE priest_id NOT IN (SELECT id FROM priests)').fetchall()
assert all((root/'public'/f).exists() for f in ['index.html','app.js','style.css','manifest.webmanifest','sw.js','icon-192.png','icon-512.png','data.json','extra.json'])
count={k:sum(bool(x.get(k)) for x in p) for k in ['detail_checked','birth_year','birth_date','ordination_year','ordination_date','deceased','death_date','parish','deanery','duplicate','similar','obituary']}
count['photo_url']=sum(bool(x.get('image')) and not x['image'].endswith('overlayphoto.png') for x in p)
print('PASS SQLite integrity, source IDs, date consistency, file completeness, parishes. Coverage:',count)
