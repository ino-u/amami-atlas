#!/usr/bin/env python3
"""Render the 24 already downloaded official PDFs for the static atlas viewer.
Use only sources for which publication terms have been confirmed.
No network access or upload is performed.
"""
import argparse, fitz, json, pathlib, hashlib, concurrent.futures
from PIL import Image
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--input', required=True, type=pathlib.Path, help='Folder containing atlas04.pdf through atlas27.pdf')
parser.add_argument('--output', type=pathlib.Path, default=pathlib.Path('assets/maps'))
args=parser.parse_args();out=args.output;src=args.input;out.mkdir(parents=True,exist_ok=True)
missing=[f'atlas{i:02}.pdf' for i in range(4,28) if not (src/f'atlas{i:02}.pdf').is_file()]
if missing:parser.error('Missing files: '+', '.join(missing))
def go(i):
 p=src/f'atlas{i+3:02}.pdf'; pages=[]
 with fitz.open(p) as d:
  for j,page in enumerate(d,1):
   scale=4200/max(page.rect.width,page.rect.height)
   pix=page.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False,colorspace=fitz.csRGB)
   im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
   name=f'map{i:02}-{j}.webp'; dest=out/name
   im.save(dest,'WEBP',quality=90,method=4)
   if j==1:
    thumb=im.copy();thumb.thumbnail((560,300),Image.Resampling.LANCZOS);thumb.save(out/f'map{i:02}-thumb.webp','WEBP',quality=81,method=4)
   pages.append({'url':f'./assets/maps/{name}','width':im.width,'height':im.height,'bytes':dest.stat().st_size})
 r={'id':i,'source':f'https://www.env.go.jp/park/amami/data/pdf/atlas{i+3:02}.pdf','sourceBytes':p.stat().st_size,'sourceSha256':hashlib.sha256(p.read_bytes()).hexdigest(),'thumbnail':f'./assets/maps/map{i:02}-thumb.webp','pages':pages,'bytes':sum(p['bytes'] for p in pages)}
 print(f'Map{i:02}: {len(pages)}ページ {r["bytes"]/1024/1024:.2f}MB',flush=True);return r
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool: data=list(pool.map(go,range(1,25)))
(out/'manifest.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
(out/'manifest.js').write_text('window.AMAMI_ATLAS_MANIFEST = '+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n')
print('Converted',len(data),'maps; bytes',sum(r['bytes'] for r in data),flush=True)
