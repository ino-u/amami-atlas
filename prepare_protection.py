#!/usr/bin/env python3
"""Map19 independent area membership bits and exact original monument symbols."""
import argparse, collections, hashlib, json
from pathlib import Path
import fitz
import numpy as np
from PIL import Image

# Source legend colors; each area retains its own bit so overlaps are preserved.
AREAS=[
 ((15,84,116),'s',4,'国立公園','自然公園法','国が指定し、保護・管理する自然公園。'),
 ((61,114,62),'s',2,'国指定鳥獣保護区','鳥獣保護管理法','国が指定する鳥獣保護区。'),
 ((125,194,66),'s',2,'都道府県指定鳥獣保護区','鳥獣保護管理法','県が指定する鳥獣保護区。'),
 ((238,52,65),'f',4,'森林生態系保護地域（保存地区）','保護林','原生的な天然林を主体とし、厳正な維持を図る地区。'),
 ((244,187,57),'f',4,'森林生態系保護地域（保全利用地区）','保護林','保存地区に外部の影響が及ばないようにする緩衝エリア。'),
 ((241,103,146),'f',4,'希少個体群保護林','保護林','希少な野生生物の生育・生息に必要な森林を保護・管理する区域。'),
]
# Point identities are checked against the printed label and leader, not inferred
# from location. The 請島 label has no identifiable symbol in the rendered PDF.
POINTS=[
 ((1013.36,380.17),'神屋・湯湾岳',True),
 ((1134.08,293.88),'大和浜のオキナワウラジロガシ林',True),
 ((1442.18,733.89),'徳之島明眼の森',True),
 ((1151.61,756.55),'喜界島の隆起珊瑚礁上植物群落',True),
 ((1418.21,744.20),'大田海岸のメランジュ堆積物',False),
 ((903.46,100.29),'沖泊海岸の大型有孔虫化石密集層',False),
 ((878.20,157.60),'住吉暗川',False),
 ((902.70,155.15),'昇竜洞',False),
 ((883.71,187.08),'大津勘のビーチロック',False),
 ((977.03,161.44),'沖永良部島下平川の大型有孔虫化石密集産地',False),
]
def rgb(c):return tuple(round(v*255) for v in c) if c else None
def path_ops(d,h,stroke=False):
    out=[];prev=first=None
    def pt(p):return f'{p.x:.6f} {h-p.y:.6f}'
    def close():
        nonlocal prev,first
        if prev is not None:
            if stroke:assert abs(prev-first)<.01,(prev,first)
            out.append('h');prev=first=None
    for item in d['items']:
        kind=item[0]
        if kind=='re':
            close();r,ori=item[1:]
            out.append(f'{r.x0:.6f} {h-(r.y1 if ori==1 else r.y0):.6f} {r.width:.6f} {r.height*ori:.6f} re')
        elif kind=='qu':
            close();q=item[1];out.append(pt(q.ul)+' m');out.extend(pt(v)+' l' for v in (q.ur,q.lr,q.ll));out.append('h')
        else:
            assert kind=='l',kind
            a,b=item[1:]
            if prev is None or abs(a-prev)>.001:
                close();out.append(pt(a)+' m');first=a
            out.append(pt(b)+' l');prev=b
    close()
    # Closed outline subpaths use even-odd so enclosed holes are excluded.
    out.append('f*' if stroke or d.get('even_odd') else 'f')
    return out
def render(ops,w,h):
    doc=fitz.open();p=doc.new_page(width=w,height=h);xref=doc.get_new_xref();doc.update_object(xref,'<<>>');doc.update_stream(xref,'\n'.join(ops).encode());p.set_contents(xref)
    fitz.TOOLS.set_aa_level(0)
    pix=p.get_pixmap(matrix=fitz.Matrix(4200/w,4200/w),colorspace=fitz.csGRAY,alpha=False)
    assert (pix.width,pix.height)==(4200,2100)
    a=np.frombuffer(pix.samples,dtype=np.uint8).reshape(2100,4200).copy()
    doc.close();return a
def main():
    ap=argparse.ArgumentParser();ap.add_argument('pdf',type=Path);ap.add_argument('--preview',type=Path);args=ap.parse_args()
    manifest=json.loads(Path('assets/maps/manifest.json').read_text())[18]
    assert manifest['id']==19 and hashlib.sha256(args.pdf.read_bytes()).hexdigest()==manifest['sourceSha256']
    src=fitz.open(args.pdf);p=src[0];w,h=p.rect.width,p.rect.height
    ds=p.get_drawings(extended=True);active={};counts=collections.Counter();hits={}
    area_ops=[['1 g',f'0 0 {w} {h} re f','0 g'] for _ in AREAS]
    point_ops=['1 g',f'0 0 {w} {h} re f']
    legend={(rgb(d.get('fill')),rgb(d.get('color'))) for d in ds if d.get('layer')=='凡例'}
    for n,(col,typ,lev,*_) in enumerate(AREAS):
        assert (col,None) in legend if typ=='f' else (None,col) in legend
    for d in ds:
        lev=d['level'];active={k:v for k,v in active.items() if k<lev}
        if d['type'] in ('clip','group'):active[lev]=d
        if d.get('layer')!='マップ':continue
        f=rgb(d.get('fill'));s=rgb(d.get('color'))
        for n,(col,typ,level,*_) in enumerate(AREAS):
            if (d['type'],lev,f if typ=='f' else s)!=(typ,level,col):continue
            for clip in active.values():
                if clip['type']=='clip':
                    assert len(clip['items'])==1 and clip['items'][0][0]=='re'
                    assert (clip['scissor']+(-.1,-.1,.1,.1)).contains(d['rect'])
            area_ops[n].extend(path_ops(d,h,typ=='s'));counts[n]+=1
        if d['type']=='fs' and lev==2 and f in ((239,61,42),(244,123,52)):
            center=(d['rect'].tl+d['rect'].br)/2
            match=[i for i,(xy,name,national) in enumerate(POINTS,1) if abs(center-fitz.Point(*xy))<.15 and national==(f==(239,61,42))]
            assert len(match)==1,(center,match)
            n=match[0];assert n not in hits;hits[n]=d
            point_ops.append(f'{n*10/255:.9f} g');point_ops.extend(path_ops(d,h))
    assert counts=={0:27,1:2,2:23,3:13,4:38,5:22},counts
    assert len(hits)==10
    bits=np.zeros((2100,4200),np.uint8)
    for n,ops in enumerate(area_ops):
        a=render(ops,w,h);assert set(np.unique(a))=={0,255}
        bits[a==0]|=1<<n
    raw=render(point_ops,w,h).astype(np.int16);points=np.where(raw>=254,0,np.rint(raw/10)).astype(np.uint8)
    assert np.all((raw>=254)|(np.abs(raw-10*points.astype(np.int16))<=1))
    assert set(np.unique(points))==set(range(11))
    rgbmask=np.stack([bits,points,np.zeros_like(bits)],axis=-1)
    out=Path('assets/lookups')
    Image.fromarray(rgbmask).save(out/'map19-1.png',optimize=True)
    areas=[{'bit':1<<i,'color':'#%02x%02x%02x'%r[0],'name':r[3],'group':r[4],'detail':r[5]} for i,r in enumerate(AREAS)]
    symbols={str(i):{'color':'#ef3d2a' if national else '#f47b34','name':name,'group':'国指定天然記念物' if national else '都道府県指定天然記念物','detail':'原図の記号の位置（指定範囲を示すものではありません）'} for i,(_,name,national) in enumerate(POINTS,1)}
    config={'19':{'title':'保護地域制度','hint':'地図を拡大してタップすると保護地域・天然記念物を表示（参考）','page':1,'mask':'./assets/lookups/map19-1.png','width':4200,'height':2100,'sourceSha256':manifest['sourceSha256'],'areaBits':areas,'pointSymbols':symbols,'noDataMessage':'原図で参照できる区域・記号がありません。未掲載の保護制度もあります。'}}
    (out/'map19.json').write_text(json.dumps(config,ensure_ascii=False,indent=2)+'\n')
    (out/'map19.js').write_text('window.AMAMI_ATLAS_LOOKUPS = Object.assign(window.AMAMI_ATLAS_LOOKUPS || {}, '+json.dumps(config,ensure_ascii=False,separators=(',',':'))+');\n')
    print('areas',counts,'points',len(hits),'overlap pixels',np.count_nonzero(bits&(bits-1)))
    # Compare outline interpretation to an independent source: Map1 mask.
    m1=np.array(Image.open(out/'map01-1.png'))!=255; park=(bits&1)!=0
    print('park comparison IoU',np.count_nonzero(park&m1)/np.count_nonzero(park|m1))
    if args.preview:
        im=np.array(Image.open('assets/maps/map19-1.webp').convert('RGB'))
        for i,r in enumerate(AREAS):
            ix=bits&(1<<i)!=0
            im[ix]=(im[ix].astype(float)*.55+np.array(r[0])*.45).astype('uint8')
        Image.fromarray(im).resize((2100,1050)).save(args.preview)
if __name__=='__main__':main()
