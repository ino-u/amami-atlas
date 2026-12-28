#!/usr/bin/env python3
"""Build Map6's point reference from the original warmth-index mesh layer."""
import argparse
import collections
import hashlib
import json
from pathlib import Path

import fitz
import numpy as np
from PIL import Image

# Exact original PDF legend fills, large/small classifications, and short
# reading aids. The rendered legend is lighter because of transparency.
ROWS = [
    ((87,169,130), '暖温帯', '160未満'),
    ((147,201,72), '暖温帯', '160〜170'),
    ((236,233,79), '暖温帯', '170〜180'),
    ((248,165,51), '亜熱帯', '180〜190'),
    ((242,106,45), '亜熱帯', '190〜200'),
    ((238,44,42), '亜熱帯', '200〜210'),
    ((154,40,45), '亜熱帯', '210以上'),
]

def rgb(c):
    return tuple(round(v*255) for v in c)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('pdf',type=Path)
    parser.add_argument('--output',type=Path,default=Path('assets/lookups'))
    parser.add_argument('--preview',type=Path)
    args=parser.parse_args()
    manifest=json.loads(Path('assets/maps/manifest.json').read_text())[5]
    assert manifest['id']==6 and hashlib.sha256(args.pdf.read_bytes()).hexdigest()==manifest['sourceSha256']
    source=fitz.open(args.pdf)
    p=source[0]
    w,h=p.rect.width,p.rect.height
    drawings=p.get_drawings(extended=True)
    swatches=sorted([d for d in drawings if d.get('layer')=='凡例' and d.get('fill')
                     and 16<d['rect'].width<18 and 16<d['rect'].height<18
                     and 640<d['rect'].y0<736
                     and (88<d['rect'].x0<89 or 209<d['rect'].x0<210)],
                    key=lambda d:(d['rect'].x0,d['rect'].y0))
    assert [rgb(d['fill']) for d in swatches]==[row[0] for row in ROWS]
    # Sample the printed legend's rendered colors for the UI only.
    legend_colors=[]
    for d in swatches:
        c=(d['rect'].tl+d['rect'].br)/2
        sample=p.get_pixmap(clip=fitz.Rect(c.x-1,c.y-1,c.x+1,c.y+1),alpha=False)
        legend_colors.append(tuple(sample.samples[:3]))
    palette={row[0]:i for i,row in enumerate(ROWS,1)}
    counts=collections.Counter()
    ops=['1 g',f'0 0 {w} {h} re f']
    # Use filled mesh cells only, not outline strokes, labels or legend.
    # Coastal cells can extend into the adjacent sea, as on the source map.
    for d in drawings:
        if d.get('layer')!='暖かさの指数' or d.get('level')!=4 or not d.get('fill'):
            continue
        n=palette[rgb(d['fill'])]
        counts[n]+=1
        ops.append(f'{n*5/255:.9f} g')
        prev=None
        for item in d['items']:
            if item[0]=='re':
                assert prev is None and len(d['items'])==1
                r=item[1]
                ops.append(f'{r.x0:.5f} {h-r.y1:.5f} {r.width:.5f} {r.height:.5f} re')
                continue
            assert item[0]=='l',item[0]
            a,b=item[1:]
            if a!=prev:
                if prev is not None:ops.append('h')
                ops.append(f'{a.x:.5f} {h-a.y:.5f} m')
            ops.append(f'{b.x:.5f} {h-b.y:.5f} l')
            prev=b
        if prev is not None:ops.append('h')
        ops.append('f*' if d['even_odd'] else 'f')
    assert counts=={1:1,2:9,3:116,4:292,5:640,6:327,7:70}
    doc=fitz.open();page=doc.new_page(width=w,height=h)
    xref=doc.get_new_xref();doc.update_object(xref,'<<>>')
    doc.update_stream(xref,'\n'.join(ops).encode());page.set_contents(xref)
    fitz.TOOLS.set_aa_level(0)
    pix=page.get_pixmap(matrix=fitz.Matrix(4200/w,4200/w),colorspace=fitz.csGRAY,alpha=False)
    raw=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width).astype(np.int16)
    a=np.where(raw>=254,255,np.rint(raw/5)).astype(np.uint8)
    assert np.all((raw>=254)|(np.abs(raw-5*a.astype(np.int16))<=1))
    assert set(np.unique(a))==set(counts)|{255}
    assert (pix.width,pix.height)==(4200,2100)
    out=args.output;out.mkdir(parents=True,exist_ok=True)
    Image.fromarray(a).save(out/'map06-1.png',optimize=True)
    classes={str(i):{'color':'#%02x%02x%02x'%legend_colors[i-1],
                    'group':row[1],'name':row[2],'detail':'1991〜2020年・約1kmメッシュ'}
             for i,row in enumerate(ROWS,1)}
    data={'6':{'title':'暖かさの指数','hint':'色付きメッシュをタップすると、指数の範囲・気候帯を表示します（1991〜2020年の平年値・参考）',
               'page':1,'mask':'./assets/lookups/map06-1.png','width':4200,'height':2100,
               'sourceSha256':manifest['sourceSha256'],'classes':classes}}
    (out/'map06.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    (out/'map06.js').write_text('window.AMAMI_ATLAS_LOOKUPS = Object.assign(window.AMAMI_ATLAS_LOOKUPS || {}, '+json.dumps(data,ensure_ascii=False,separators=(',',':'))+');\n')
    print('polygons',sum(counts.values()),'classes',counts,'colors',legend_colors)
    if args.preview:
        ref=np.array(Image.open('assets/maps/map06-1.webp').convert('RGB'))
        colors=np.zeros_like(ref)
        for i,c in enumerate(legend_colors,1):colors[a==i]=c
        ix=a!=255
        ref[ix]=(ref[ix].astype(float)*.35+colors[ix].astype(float)*.65).astype('uint8')
        Image.fromarray(ref).resize((2100,1050)).save(args.preview)

if __name__=='__main__':
    main()
