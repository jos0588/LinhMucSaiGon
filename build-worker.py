from pathlib import Path
import json,base64,shutil
root=Path(__file__).parent
assets={'/'+p.name:base64.b64encode(p.read_bytes()).decode() if p.suffix=='.png' else p.read_text() for p in (root/'public').iterdir() if p.is_file()}
out=root/'dist'
shutil.rmtree(out)
(out/'server').mkdir(parents=True)
s=(root/'worker/index.js').read_text().replace("import {perform} from './sync.js';",(root/'worker/sync.js').read_text().replace('export function ','function ').replace('export async function ','async function '))
(out/'server/index.js').write_text('const ASSETS='+json.dumps(assets,ensure_ascii=False,separators=(',',':'))+';\n'+(root/'worker/photos.js').read_text()+';\n'+s)
