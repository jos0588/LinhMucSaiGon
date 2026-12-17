from pathlib import Path
import json, hashlib, shutil, re
root=Path(__file__).resolve().parents[1]
out=root/'_site'
if out.exists():shutil.rmtree(out)
shutil.copytree(root/'public',out)
d=json.loads((out/'data.json').read_text())
ids={str(p['id']) for p in d['priests']}
assert len(ids)==len(d['priests']) and len(ids)>=689
assert all(re.fullmatch(r'\d+',i) for i in ids)
ext={'image/webp':'webp','image/png':'png','image/jpeg':'jpg','image/gif':'gif','image/bmp':'bmp'}
manifest=json.loads((root/'snapshot/portrait-manifest.json').read_text())
assert len(manifest)>=646 and len({str(r[0]) for r in manifest})==len(manifest)
(out/'portraits').mkdir()
mapping={}
for i,m,h,n in manifest:
 i=str(i); assert i in ids and m in ext
 p=root/'snapshot/portraits'/i; b=p.read_bytes()
 assert len(b)==n and hashlib.sha256(b).hexdigest()==h, i
 name=i+'.'+ext[m];shutil.copyfile(p,out/'portraits'/name);mapping[i]='portraits/'+name
(out/'portraits.json').write_text(json.dumps(mapping,ensure_ascii=False))
shutil.copyfile(root/'snapshot/sync-status.json',out/'sync-status.json')
(out/'.nojekyll').touch()
print('PASS static Pages:',len(ids),'profiles;',len(mapping),'verified original portraits')
