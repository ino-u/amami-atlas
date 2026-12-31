#!/usr/bin/env python3
"""Map8: independent original basin, river-stroke and lake layers."""
import argparse,collections,hashlib,json
from pathlib import Path
import fitz,numpy as np
from PIL import Image
from prepare_protection import path_ops,render,rgb

# Verified original labelled reaches only, not the closest river to a tap.
# Indexes are pinned to the SHA-256 of the original PDF.
NAMED={
 4:('余多川',[692]),
 5:('奥川',[693]),
 6:('石橋川',[694]),
 7:('住用川',[1832,1842,1843,1841,1840,1839,1844,1865,1915,1925,1926,1924,1923,1922,1927,1948,1379,1382]),
 8:('役勝川',[1845,1846,1847,1848,1849,1928,1929,1930,1931,1932,1380,1850,1933]),
 9:('山間川',[1833,1857,1916,1940]),
}
RIVER_COLORS={(45,167,223),(37,151,197),(19,191,240)}
LAKE_COLORS={(53,99,151),(51,111,183)}
def gray(code):return f'{(code+.01)/255:.9f} g'
def strokes(d,h):
    out=[f'{d["width"]:.5f} w','1 J','1 j'];prev=None
    for k,a,b in d['items']:
        assert k=='l'
        if prev is None or abs(a-prev)>.001:out.append(f'{a.x:.5f} {h-a.y:.5f} m')
        out.append(f'{b.x:.5f} {h-b.y:.5f} l');prev=b
    return out+['S']
def main():
    ap=argparse.ArgumentParser();ap.add_argument('pdf',type=Path);ap.add_argument('--preview',type=Path);args=ap.parse_args()
    manifest=json.loads(Path('assets/maps/manifest.json').read_text())[7]
    assert manifest['id']==8 and hashlib.sha256(args.pdf.read_bytes()).hexdigest()==manifest['sourceSha256']
    p=fitz.open(args.pdf)[0];w,h=p.rect.width,p.rect.height
    ds=p.get_drawings(extended=True);active={};counts=collections.Counter();basin_colors={}
    def ops():return ['0 g',f'0 0 {w} {h} re f']
    bs=ops();lake=ops();lines={n:ops() for n in range(1,10)}
    named={i:n for n,(_,ids) in NAMED.items() for i in ids};seen=set()
    photos=[]
    for i,d in enumerate(ds):
        lev=d['level'];active={k:v for k,v in active.items() if k<lev}
        if d['type'] in ('clip','group'):active[lev]=d
        if d.get('layer')=='写真' and d['type']=='clip' and d['scissor'].width<200:photos.append(d['scissor'])
        if d.get('layer')!='河川・流域':continue
        fill,stroke=rgb(d.get('fill')),rgb(d.get('color'))
        if lev==6 and d['type']=='fs' and stroke==(143,116,180):
            counts['basin']+=1;n=counts['basin'];basin_colors[n]=fill
            bs.append(gray(n));bs.extend(path_ops(d,h))
        elif lev==1 and d['type'] in ('f','fs') and fill in LAKE_COLORS:
            counts['lake']+=1;lake.append(gray(1));lake.extend(path_ops(d,h))
        elif lev==1 and d['type']=='s' and stroke in RIVER_COLORS:
            wd=round(d['width'],2);assert wd in (.48,.5,.72,1.2)
            # .72 width not in legend; keep as river with unconfirmed class.
            n=1 if wd==1.2 else 2 if wd<=.5 else 3
            if i in named:
                assert n==1; n=named[i];seen.add(i)
            counts['river'+str(n)]+=1
            lines[n].append('1 G');lines[n].extend(strokes(d,h))
        else:continue
        for clip in active.values():
            if clip['type']=='clip':
                assert len(clip['items'])==1 and clip['items'][0][0]=='re'
                assert (clip['scissor']+(-.1,-.1,.1,.1)).contains(d['rect'])
    assert counts['basin']==148 and counts['lake']==441 and seen==set(named),(counts,seen^set(named))
    # Clear any PDF content that is visually obscured by photographs.
    for r in photos:
        for o in [bs,lake,*lines.values()]:o.extend(['0 g',f'{r.x0} {h-r.y1} {r.width} {r.height} re f'])
    basin=render(bs,w,h);lakes=render(lake,w,h);assert set(np.unique(basin))<=set(range(149)) and set(np.unique(lakes))=={0,1}
    rc=np.zeros_like(basin);named_hits=np.zeros_like(basin)
    for n in range(1,10):
        a=render(lines[n],w,h);assert set(np.unique(a))=={0,255}
        hit=a==255
        if n>=4:
            # Ambiguous overlap between different named river strokes is
            # represented by code 1 (class only), rather than a wrong name.
            conflict=hit&(named_hits!=0)&(named_hits!=n)
            rc[hit&(named_hits==0)]=n;rc[conflict]=1
            named_hits[hit]=n
        elif n==1:rc[hit]=1
        else:rc[hit&(rc==0)]=n
    out=Path('assets/lookups');Image.fromarray(np.stack([basin,rc,lakes],axis=-1)).save(out/'map08-1.png',optimize=True)
    def ent(color,name,group,detail):return dict(color=color,name=name,group=group,detail=detail)
    rivers={str(1):ent('#2da7df','河川（二級河川区間）','原図の河川線','河川名は未照合。'),
            str(2):ent('#2da7df','それ以外の河川','原図の河川線','河川名は未照合。'),
            str(3):ent('#2da7df','河川（区分未特定）','原図の河川線','凡例と線幅が異なるため区分は断定しません。')}
    for n,(name,_) in NAMED.items():rivers[str(n)]=ent('#2da7df',name,'河川（二級河川区間）','原図で名称を照合した区間。')
    cfg={'8':{'title':'河川・流域','hint':'川の線や流域を拡大してタップすると、原図の河川・流域を表示（参考）','page':1,'mask':'./assets/lookups/map08-1.png','width':4200,'height':2100,'sourceSha256':manifest['sourceSha256'],'hydrology':True,'basins':{str(n):'#%02x%02x%02x'%c for n,c in basin_colors.items()},'rivers':rivers,'lake':ent('#356397','湖沼','原図の湖沼','地図に示された湖沼の位置。')}}
    (out/'map08.json').write_text(json.dumps(cfg,ensure_ascii=False,indent=2)+'\n');(out/'map08.js').write_text('window.AMAMI_ATLAS_LOOKUPS = Object.assign(window.AMAMI_ATLAS_LOOKUPS || {}, '+json.dumps(cfg,ensure_ascii=False,separators=(',',':'))+');\n')
    print(counts,'basins present',len(np.unique(basin))-1,'river pixels',collections.Counter(rc[rc!=0]),'lake pixels',np.count_nonzero(lakes))
    if args.preview:
        im=np.array(Image.open('assets/maps/map08-1.webp').convert('RGB'))
        for n,c in basin_colors.items():im[basin==n]=(im[basin==n]*.45+np.array(c)*.55).astype('uint8')
        im[lakes!=0]=[0,0,120]
        for n in range(1,10):im[rc==n]=[40,180,255] if n<4 else [255,40,20]
        Image.fromarray(im).resize((2100,1050)).save(args.preview)
        Image.fromarray(im).crop((2500,990,3000,1300)).save(args.preview.with_name('sumiyo-check.png'))
if __name__=='__main__':main()
