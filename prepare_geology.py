#!/usr/bin/env python3
"""Build Map 4's reference lookup from official PDF vector fills, not WebP colors.
Run with atlas07.pdf matching the bundled manifest. No source PDF is uploaded.
"""
import argparse, hashlib, json
from pathlib import Path
import fitz
from PIL import Image
import numpy as np

# Legend order, checked against the printed Map 4 legend (RGB, group, name, period).
S='堆積岩'; A='付加体'; I='火成岩'; O='その他'
H='新生代 第四紀 完新世'; P='新生代 第四紀 更新世'; E='新生代 古第三紀 始新世'
MJ='中生代 中期ジュラ紀'; LJ='中生代 後期ジュラ紀'; EP='古生代 ペルム紀'
EC='中生代 前期白亜紀'; LC='中生代 後期白亜紀'; PG='新生代 古第三紀'
rows=[
((220,241,243),S,'谷底平野・山間盆地・河川・海岸平野堆積物',H),
((177,199,231),S,'自然堤防堆積物',H),
((241,240,154),S,'海岸・砂丘堆積物',H),
((189,221,164),S,'段丘堆積物',P),
((249,249,213),S,'非海成層',P),
((218,235,201),S,'海成層',P),
((246,149,117),S,'海成層 礫岩',E),
((178,219,182),S,'海成層 砂岩泥岩互層',E),
((137,194,226),S,'海成層 泥岩',E),
((128,188,230),S,'海成層 石灰岩','新生代 第四紀 更新世〜完新世'),
((122,136,137),A,'混在岩 付加体','中生代 前期〜中期ジュラ紀'),
((228,143,48),A,'チャート 付加体','古生代 石炭紀'),
((223,214,76),A,'海成層 砂岩 付加体',MJ),
((135,145,144),A,'混在岩 付加体',MJ),
((243,144,47),A,'チャート 付加体',EP),
((38,134,199),A,'海成層 石灰岩 付加体',EP),
((61,181,73),A,'玄武岩 海洋 付加体',EP),
((225,216,81),A,'海成層 砂岩 付加体',EC),
((183,206,85),A,'砂がち砂岩泥岩互層 付加体',EC),
((128,178,147),A,'泥がち砂岩泥岩互層 付加体',EC),
((113,182,183),A,'海成層 泥岩 付加体',EC),
((141,149,147),A,'混在岩 付加体',EC),
((227,154,180),A,'デイサイト・流紋岩・粗面岩 海洋 付加体',EC),
((111,74,40),A,'多色泥岩 付加体',LJ),
((247,144,49),A,'チャート 付加体',LJ),
((36,143,206),A,'海成層 石灰岩 付加体',LJ),
((65,182,73),A,'玄武岩 海洋 付加体',LJ),
((227,218,88),A,'海成層 砂岩 付加体',LC),
((182,212,93),A,'砂がち砂岩泥岩互層 付加体',LC),
((119,185,186),A,'海成層 泥岩 付加体',LC),
((148,152,150),A,'混在岩 付加体',LC),
((233,164,185),A,'デイサイト・流紋岩・粗面岩 海洋 付加体',LC),
((129,75,43),A,'多色泥岩 付加体',LJ),
((70,183,73),A,'玄武岩 海洋 付加体',LJ),
((236,228,113),A,'海成層 砂岩 付加体',PG),
((177,214,125),A,'砂がち砂岩泥岩互層 付加体',PG),
((142,201,200),A,'海成層 泥岩 付加体',PG),
((198,113,46),I,'安山岩・玄武岩質安山岩 溶岩・火砕岩',H),
((142,201,200),I,'超苦鉄質岩類 島弧・大陸',LC),
((148,63,152),I,'閃緑岩・石英閃緑岩 島弧・大陸',PG),
((239,73,96),I,'花崗閃緑岩・トーナル岩 塊状 島弧・大陸',PG),
((209,157,177),I,'花崗岩 塊状 島弧・大陸',PG),
((238,213,194),O,'盛り土・埋立地・干拓地','新生代 第四紀'),
]
parser=argparse.ArgumentParser();parser.add_argument('pdf',type=Path);parser.add_argument('--output',type=Path,default=Path('assets/lookups'));parser.add_argument('--preview',type=Path);args=parser.parse_args()
out=args.output;out.mkdir(parents=True,exist_ok=True)
manifest=json.loads(Path('assets/maps/manifest.json').read_text())[3]
assert hashlib.sha256(args.pdf.read_bytes()).hexdigest()==manifest['sourceSha256'], 'Mismatch against bundled source'
p=fitz.open(args.pdf)[0]; w,h=p.rect.width,p.rect.height
ds=p.get_drawings(extended=True)
palette={r[0]:i for i,r in enumerate(rows,1)}
# Identical turquoise legend fills, but only the crosshatched volcanic unit
# occurs in this PDF: the geology polygon at seqno 9287 has its own
# matching hatch clip at a later drawing operation. Preserve that evidence.
dupe=[d for d in ds if d.get('layer')=='地質' and d.get('fill') and tuple(round(x*255) for x in d['fill'])==(142,201,200)]
assert len(dupe)==1 and dupe[0]['seqno']==9287
assert any(d['type']=='clip' and d.get('scissor')==dupe[0]['rect'] for d in ds)
# White background is code 255. Black/low gray code is the legend ID.
# Draw original filled compound paths, retaining nonzero winding/holes.
ops=['1 g',f'0 0 {w} {h} re f']
counts={}
for d in ds:
 if d.get('layer')!='地質' or not d.get('fill'): continue
 rgb=tuple(round(x*255) for x in d['fill'])
 if rgb not in palette:
  assert rgb==(89,55,41),rgb # brown peak labels, not a legend class
  continue
 n=palette[rgb];counts[n]=counts.get(n,0)+1
 ops.append(f'{(n*5)/255:.9f} g')
 prev=None
 for item in d['items']:
  assert item[0]=='l',item[0]
  a,b=item[1:]
  if a!=prev:
   if prev is not None:ops.append('h')
   ops.append(f'{a.x:.5f} {h-a.y:.5f} m')
  ops.append(f'{b.x:.5f} {h-b.y:.5f} l');prev=b
 ops.append('h');ops.append('f*' if d['even_odd'] else 'f')
doc=fitz.open(); page=doc.new_page(width=w,height=h)
xref=doc.get_new_xref();doc.update_object(xref,'<<>>');doc.update_stream(xref,'\n'.join(ops).encode());page.set_contents(xref)
fitz.TOOLS.set_aa_level(0)
pix=page.get_pixmap(matrix=fitz.Matrix(4200/w,4200/w),colorspace=fitz.csGRAY,alpha=False)
im=Image.frombytes('L',(pix.width,pix.height),pix.samples)
raw=np.asarray(im).astype(np.int16)
a=np.where(raw>=254,255,np.rint(raw/5)).astype(np.uint8)
assert np.all((raw>=254)|(np.abs(raw-5*a.astype(np.int16))<=1))
im=Image.fromarray(a)
print('mask size',im.size,'values',np.unique(a), 'drawn ids',sorted(counts))
assert set(np.unique(a))<=set(counts)|{255}
assert im.size==(4200,2100)
im.save(out/'map04-1.png',optimize=True)
classes={str(i):{'color':'#%02x%02x%02x'%r[0],'group':r[1],'name':r[2],'period':r[3]} for i,r in enumerate(rows,1)}
data={'4':{'title':'地質','page':1,'mask':'./assets/lookups/map04-1.png','width':4200,'height':2100,'sourceSha256':manifest['sourceSha256'],'classes':classes}}
(out/'map04.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
(out/'map04.js').write_text('window.AMAMI_ATLAS_LOOKUPS = '+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n')
# Optional local visual diagnostic, never required for publication.
if args.preview:
 ref=np.array(Image.open('assets/maps/map04-1.webp').convert('RGB'))
 color=np.zeros_like(ref)
 for i,r in enumerate(rows,1):color[a==i]=r[0]
 mask=a!=255
 ref[mask]=(ref[mask].astype(float)*.35+color[mask].astype(float)*.65).astype('uint8')
 Image.fromarray(ref).resize((2100,1050)).save(args.preview)
