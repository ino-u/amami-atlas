#!/usr/bin/env python3
"""Build Map18's point reference from the original World Heritage conservation regions."""
import argparse
import collections
import hashlib
import json
from pathlib import Path

import fitz
import numpy as np
from PIL import Image
from prepare_coastal import path_ops

# Exact original PDF legend fills, large/small classifications, and short
# reading aids. The rendered legend is lighter because of transparency.
ROWS = [
    ((61,114,62), '世界自然遺産', '世界自然遺産地域', '原図：遺産価値を有し、法令等に基づく厳格な保護管理を行う地域'),
    ((159,208,124), '世界自然遺産', '緩衝地帯', '原図：遺産の保護と住民生活との共存を図る地域'),
    ((254,208,127), '世界自然遺産', '周辺管理地域', '原図：外来種対策のほか、遺産価値の維持に必要な取組・管理を行う地域'),
]

def rgb(c):
    return tuple(round(v*255) for v in c)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('pdf',type=Path)
    parser.add_argument('--output',type=Path,default=Path('assets/lookups'))
    parser.add_argument('--preview',type=Path)
    args=parser.parse_args()
    manifest=json.loads(Path('assets/maps/manifest.json').read_text())[17]
    assert manifest['id']==18 and hashlib.sha256(args.pdf.read_bytes()).hexdigest()==manifest['sourceSha256']
    source=fitz.open(args.pdf)
    p=source[0]
    w,h=p.rect.width,p.rect.height
    drawings=p.get_drawings(extended=True)
    swatches=sorted([d for d in drawings if d.get('layer')=='凡例' and d.get('fill')
                     and 73<d['rect'].x0<74 and 17<d['rect'].width<18
                     and 17<d['rect'].height<18],key=lambda d:d['rect'].y0)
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
    # Select only the three conservation-region fills, not the national park
    # boundary or schematic overview maps. Active clips are rectangles.
    active={}
    for d in drawings:
        level=d['level']
        active={k:v for k,v in active.items() if k<level}
        if d['type'] in ('clip','group'):
            active[level]=d
        if d.get('layer')!='保全地域（世界自然遺産）' or level!=6 or not d.get('fill'):
            continue
        for clip in active.values():
            if clip['type']=='clip':
                assert len(clip['items'])==1 and clip['items'][0][0]=='re'
                assert (clip['scissor']+(-.1,-.1,.1,.1)).contains(d['rect'])
        n=palette[rgb(d['fill'])]
        counts[n]+=1
        ops.append(f'{n*5/255:.9f} g')
        ops.extend(path_ops(d,h))
    assert counts=={1:11,2:30,3:292},counts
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
    Image.fromarray(a).save(out/'map18-1.png',optimize=True)
    classes={str(i):{'color':'#%02x%02x%02x'%legend_colors[i-1],
                    'group':row[1],'name':row[2],'detail':row[3]+'。アトラス2023時点の参考情報。最新の区域・規制は公式資料で確認。'}
             for i,row in enumerate(ROWS,1)}
    data={'18':{'title':'世界自然遺産の保護管理','hint':'地図上をタップすると、遺産地域・緩衝地帯・周辺管理地域を表示（参考）',
               'page':1,'mask':'./assets/lookups/map18-1.png','width':4200,'height':2100,
               'sourceSha256':manifest['sourceSha256'],'classes':classes,
               'noDataMessage':'原図の世界自然遺産の保護管理区域色がない位置です。最新の区域は公式資料で確認してください。'}}
    (out/'map18.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    (out/'map18.js').write_text('window.AMAMI_ATLAS_LOOKUPS = Object.assign(window.AMAMI_ATLAS_LOOKUPS || {}, '+json.dumps(data,ensure_ascii=False,separators=(',',':'))+');\n')
    print('polygons',sum(counts.values()),'classes',counts,'colors',legend_colors)
    if args.preview:
        ref=np.array(Image.open('assets/maps/map18-1.webp').convert('RGB'))
        colors=np.zeros_like(ref)
        for i,c in enumerate(legend_colors,1):colors[a==i]=c
        ix=a!=255
        ref[ix]=(ref[ix].astype(float)*.35+colors[ix].astype(float)*.65).astype('uint8')
        Image.fromarray(ref).resize((2100,1050)).save(args.preview)

if __name__=='__main__':
    main()
