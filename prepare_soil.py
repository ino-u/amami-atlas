#!/usr/bin/env python3
"""Derive Map5 soil lookup from the official PDF's color-coded vector regions.
The original map is not changed; output is a separate lossless class mask.
"""
import argparse, collections, hashlib, json
from pathlib import Path
import fitz
import numpy as np
from PIL import Image

# Original legend order and exact RGB fills; names transcribed from the PDF.
rows=[
((195,196,198),'岩屑土（がんせつど）','岩屑性土壌','風化した岩石の破片が主体'),
((192,159,110),'褐色森林土','乾性褐色森林土壌','森林植生のもとで形成'),
((202,117,99),'褐色森林土','乾性褐色森林土壌（赤褐系）','森林植生のもとで形成'),
((99,39,36),'褐色森林土','褐色森林土壌','森林植生のもとで形成'),
((133,36,45),'褐色森林土','褐色森林土壌（赤褐系）','森林植生のもとで形成'),
((202,149,104),'赤黄色土','赤色土壌','赤色の下層土・表土は腐植が少ない'),
((249,160,50),'赤黄色土','黄色土壌','黄色の下層土・表土は腐植が少ない'),
((199,87,95),'赤黄色土','暗赤色土壌','赤黄色土に分類される土壌'),
((126,103,103),'灰色低地土','細粒灰色低地土壌','河川の堆積物から低地に形成'),
((55,95,112),'グライ土','細粒グライ土壌','地下水位が高く排水が悪い'),
((236,179,210),'未熟土壌','砂丘未熟土壌','土層分化が未発達で排水性が良い'),
]
parser=argparse.ArgumentParser();parser.add_argument('pdf',type=Path);parser.add_argument('--output',type=Path,default=Path('assets/lookups'));parser.add_argument('--preview',type=Path);args=parser.parse_args()
out=args.output;out.mkdir(parents=True,exist_ok=True)
manifest=json.loads(Path('assets/maps/manifest.json').read_text())[4]
assert hashlib.sha256(args.pdf.read_bytes()).hexdigest()==manifest['sourceSha256']
source=fitz.open(args.pdf);p=source[0];w,h=p.rect.width,p.rect.height
ds=p.get_drawings(extended=True)
def rgb(c): return tuple(round(x*255) for x in c)
swatches=[d for d in ds if d.get('layer')=='凡例' and d.get('fill') and d.get('level')==4 and d.get('rect') and 100<d['rect'].x0<105 and 15<d['rect'].width<18 and 15<d['rect'].height<18]
swatches.sort(key=lambda d:d['rect'].y0)
assert [rgb(d['fill']) for d in swatches]==[r[0] for r in rows]
palette={row[0]:i for i,row in enumerate(rows,1)}
counts=collections.Counter()
ops=['1 g',f'0 0 {w} {h} re f']
for d in ds:
 if d.get('layer')!='土壌' or d.get('level')!=6 or not d.get('fill'):continue
 n=palette[rgb(d['fill'])];counts[n]+=1
 ops.append(f'{n*5/255:.9f} g');prev=None
 for item in d['items']:
  assert item[0]=='l',item[0]
  a,b=item[1:]
  if a!=prev:
   if prev is not None:ops.append('h')
   ops.append(f'{a.x:.5f} {h-a.y:.5f} m')
  ops.append(f'{b.x:.5f} {h-b.y:.5f} l');prev=b
 if prev is not None:ops.append('h')
 ops.append('f*' if d['even_odd'] else 'f')
doc=fitz.open();page=doc.new_page(width=w,height=h);xref=doc.get_new_xref();doc.update_object(xref,'<<>>');doc.update_stream(xref,'\n'.join(ops).encode());page.set_contents(xref)
fitz.TOOLS.set_aa_level(0)
pix=page.get_pixmap(matrix=fitz.Matrix(4200/w,4200/w),colorspace=fitz.csGRAY,alpha=False)
raw=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width).astype(np.int16)
a=np.where(raw>=254,255,np.rint(raw/5)).astype(np.uint8)
assert np.all((raw>=254)|(np.abs(raw-5*a.astype(np.int16))<=1))
assert set(np.unique(a))<=set(counts)|{255}
assert (pix.width,pix.height)==(4200,2100)
Image.fromarray(a).save(out/'map05-1.png',optimize=True)
classes={str(i):{'color':'#%02x%02x%02x'%r[0],'group':r[1],'name':r[2],'detail':r[3]} for i,r in enumerate(rows,1)}
data={'5':{'title':'土壌','hint':'地図上をタップすると、土壌の種類・特徴を表示します（参考）','page':1,'mask':'./assets/lookups/map05-1.png','width':4200,'height':2100,'sourceSha256':manifest['sourceSha256'],'classes':classes}}
(out/'map05.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
(out/'map05.js').write_text('window.AMAMI_ATLAS_LOOKUPS = Object.assign(window.AMAMI_ATLAS_LOOKUPS || {}, '+json.dumps(data,ensure_ascii=False,separators=(',',':'))+');\n')
print('polygons',sum(counts.values()),'classes in map',sorted(counts))
if args.preview:
 ref=np.array(Image.open('assets/maps/map05-1.webp').convert('RGB'));colors=np.zeros_like(ref)
 for i,r in enumerate(rows,1):colors[a==i]=r[0]
 ix=a!=255;ref[ix]=(ref[ix].astype(float)*.35+colors[ix].astype(float)*.65).astype('uint8')
 Image.fromarray(ref).resize((2100,1050)).save(args.preview)
