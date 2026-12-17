"""Generate reviewable candidate snapshot. Never overwrites the released data."""
from pathlib import Path
import sys,subprocess,shutil,json,datetime
root=Path(__file__).resolve().parent
stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
stage=root/'staging'/stamp
stage.mkdir(parents=True)
(stage/'dist').mkdir()
for name in ['collect.py','collect_parish.py','extra_fetch.sh','finalize.py','collect_notices.py']:
 shutil.copy2(root/name,stage/name)
try:
 for args in [[sys.executable,'collect.py'],['bash','extra_fetch.sh'],[sys.executable,'collect_parish.py'],[sys.executable,'collect_notices.py'],[sys.executable,'finalize.py']]:
  subprocess.run(args,cwd=stage,check=True)
except subprocess.CalledProcessError as e:
 sys.exit(f'Đồng bộ gián đoạn; giữ nguyên bản phát hành. Staging: {stage}. Lỗi {e.returncode}')
old=json.loads((root/'dist/data.json').read_text())['priests']
new=json.loads((stage/'dist/data.json').read_text())['priests']
before={p['id']:p for p in old};after={p['id']:p for p in new}
fields=['name','image','birth_year','birth_date','ordination_year','ordination_date','death_date','deceased','parish','deanery','role']
changes=[]
for i in before.keys()&after.keys():
 diff={k:{'old':before[i].get(k),'new':after[i].get(k)} for k in fields if before[i].get(k)!=after[i].get(k)}
 if diff:changes.append({'id':i,'name':after[i]['name'],'changes':diff})
report={'snapshot':stamp,'old_count':len(old),'new_count':len(new),'new_detail_count':sum(bool(p.get('detail_checked')) for p in new),'added':[after[i] for i in sorted(after.keys()-before.keys())],'missing':[before[i] for i in sorted(before.keys()-after.keys())],'changed':changes,'requires_review':True,'published':False}
(stage/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print('Candidate saved:',stage,'; changes:',len(changes),'; live snapshot unchanged.')
