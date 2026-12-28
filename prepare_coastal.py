#!/usr/bin/env python3
"""Map16: preserve survey groups separately in three RGB mask channels.
Only polygons whose exact PDF fill matches a printed legend entry are classified.
Original map images are unchanged.
"""
import argparse, collections, hashlib, json
from pathlib import Path
import fitz
import numpy as np
from PIL import Image

V='沿岸植生・2009年'
C='サンゴ礁・2017〜2021年'
D='深い水深帯・2017〜2021年'
A='藻場・2018〜2020年'
ROWS=[
 ((34,85,49),V,'マングローブ林','海水と淡水が混ざる沿岸の植物群'),
 ((225,238,205),V,'塩沼地植生','波の影響が少ない塩沼地の草本・低木群落'),
 ((132,205,182),V,'砂丘植生','海岸砂丘の矮性低木・草本群落'),
 ((115,163,67),V,'海岸断崖地植生','海岸の断崖に形成される草本群落'),
 ((46,115,81),V,'隆起サンゴ礁植生','隆起サンゴ礁上の草本・低木群落'),
 ((236,179,210),C,'造礁サンゴ群集被度5%未満','浅い水深帯の区分'),
 ((204,123,179),C,'造礁サンゴ群集被度5〜25%','浅い水深帯の区分'),
 ((197,79,157),C,'造礁サンゴ群集被度25〜50%','浅い水深帯の区分'),
 ((155,37,130),C,'造礁サンゴ群集被度50〜100%','浅い水深帯の区分'),
 ((121,76,159),C,'離水サンゴ礁（隆起サンゴ礁）','地盤の隆起により海面上に現れたサンゴ礁'),
 ((241,236,104),D,'造礁サンゴ群集被度5%未満','深い水深帯の区分'),
 ((249,160,50),D,'造礁サンゴ群集被度5〜50%','深い水深帯の区分'),
 ((159,111,53),D,'造礁サンゴ群集被度50〜100%','深い水深帯の区分'),
 ((160,159,58),D,'深いサンゴまたは岩','深い水深帯・サンゴと岩の区別なし'),
 ((51,111,183),A,'アマモ場','内湾や入り江の静かな砂泥底などに形成'),
]
# Nine green shapes on Yoron have no matching swatch in this PDF.
# Never assign them by resemblance. Code 0 reserves the uncertain color.
UNLISTED=(86,192,155)
def rgb(c):return tuple(round(v*255) for v in c)

def path_ops(d,h):
    ops=[];prev=None
    for item in d['items']:
        kind=item[0]
        if kind=='re':
            if prev is not None:ops.append('h');prev=None
            r,orientation=item[1:]
            # Preserve rectangle winding relative to the compound path.
            if orientation==1:
                ops.append(f'{r.x0:.5f} {h-r.y1:.5f} {r.width:.5f} {r.height:.5f} re')
            else:
                ops.append(f'{r.x0:.5f} {h-r.y0:.5f} {r.width:.5f} {-r.height:.5f} re')
        else:
            assert kind=='l',kind
            a,b=item[1:]
            if a!=prev:
                if prev is not None:ops.append('h')
                ops.append(f'{a.x:.5f} {h-a.y:.5f} m')
            ops.append(f'{b.x:.5f} {h-b.y:.5f} l')
            prev=b
    if prev is not None:ops.append('h')
    ops.append('f*' if d.get('even_odd') else 'f')
    return ops

def raster(ops,w,h):
    doc=fitz.open();p=doc.new_page(width=w,height=h);xref=doc.get_new_xref()
    doc.update_object(xref,'<<>>');doc.update_stream(xref,'\n'.join(ops).encode());p.set_contents(xref)
    fitz.TOOLS.set_aa_level(0)
    pix=p.get_pixmap(matrix=fitz.Matrix(4200/w,4200/w),colorspace=fitz.csGRAY,alpha=False)
    raw=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width).astype(np.int16)
    a=np.where(raw>=254,255,np.rint(raw/10)).astype(np.uint8)
    assert np.all((raw>=254)|(np.abs(raw-10*a.astype(np.int16))<=1))
    assert (pix.width,pix.height)==(4200,2100)
    doc.close();return a

def main():
    parser=argparse.ArgumentParser();parser.add_argument('pdf',type=Path)
    parser.add_argument('--output',type=Path,default=Path('assets/lookups'))
    parser.add_argument('--preview',type=Path);args=parser.parse_args()
    manifest=json.loads(Path('assets/maps/manifest.json').read_text())[15]
    assert manifest['id']==16 and hashlib.sha256(args.pdf.read_bytes()).hexdigest()==manifest['sourceSha256']
    src=fitz.open(args.pdf);p=src[0];w,h=p.rect.width,p.rect.height
    ds=p.get_drawings(extended=True)
    swatches=sorted([d for d in ds if d.get('layer')=='凡例' and d.get('fill')
        and 90<d['rect'].x0<91 and 13<d['rect'].width<14 and 12<d['rect'].height<14],key=lambda d:d['rect'].y0)
    assert [rgb(d['fill']) for d in swatches]==[r[0] for r in ROWS]
    palette={r[0]:i for i,r in enumerate(ROWS,1)}
    palette[UNLISTED]=0
    ops=[['1 g',f'0 0 {w} {h} re f'] for _ in range(3)]
    counts=collections.Counter();order=[]
    for d in ds:
        if d.get('layer')!='沿岸域' or d.get('level')!=1 or not d.get('fill'):continue
        c=rgb(d['fill'])
        if c not in palette:
            assert c==(89,55,41),c # summit symbols, not mapped habitat
            continue
        n=palette[c];ch=0 if n<=5 else 1 if n<=14 else 2
        counts[n]+=1;order.append((n,d))
        ops[ch].append(f'{n*10/255:.9f} g')
        ops[ch].extend(path_ops(d,h))
    print('source polygons',sum(counts.values()),'counts',counts,flush=True)
    assert counts[0]==9 and set(counts)==set(range(16))
    # Photo frames are not map locations: clear any coincident data.
    for d in ds:
        if d.get('layer')=='写真' and d['type']=='clip':
            r=d['scissor']
            if r.width<200 and r.height<150:
                for layer in ops:layer.extend(['1 g',f'{r.x0:.5f} {h-r.y1:.5f} {r.width:.5f} {r.height:.5f} re f'])
    a=np.stack([raster(layer,w,h) for layer in ops],axis=-1)
    for ch,allowed in enumerate([set(range(6))|{255},set(range(6,15))|{255},{15,255}]):
        assert set(np.unique(a[:,:,ch]))==allowed,(ch,np.unique(a[:,:,ch]))
    print('overlap pixels',np.count_nonzero(np.sum(a!=255,axis=2)>1), 'counts per class',[(n,int(np.count_nonzero(a==n))) for n in range(16)],flush=True)
    out=args.output;out.mkdir(parents=True,exist_ok=True)
    Image.fromarray(a,'RGB').save(out/'map16-1.png',optimize=True)
    classes={str(i):{'color':'#%02x%02x%02x'%row[0],'group':row[1],'name':row[2],'detail':row[3]} for i,row in enumerate(ROWS,1)}
    data={'16':{'title':'沿岸域','hint':'地図を拡大してタップすると、沿岸植生・サンゴ礁・藻場と調査年を表示（参考）',
        'page':1,'mask':'./assets/lookups/map16-1.png','width':4200,'height':2100,
        'sourceSha256':manifest['sourceSha256'],'classes':classes,'channels':[0,1,2],
        'unlistedCode':0,'noDataMessage':'この図では判定できない地点です。未掲載の生息地もあります。'}}
    (out/'map16.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    (out/'map16.js').write_text('window.AMAMI_ATLAS_LOOKUPS = Object.assign(window.AMAMI_ATLAS_LOOKUPS || {}, '+json.dumps(data,ensure_ascii=False,separators=(',',':'))+');\n')
    if args.preview:
        ref=np.array(Image.open('assets/maps/map16-1.webp').convert('RGB'))
        # composite preview highlights mapped geometry separately, never published
        for ch in [1,0,2]:
            for n,row in enumerate(ROWS,1):
                ix=a[:,:,ch]==n
                ref[ix]=row[0]
        Image.fromarray(ref).resize((2100,1050)).save(args.preview)
if __name__=='__main__':main()
