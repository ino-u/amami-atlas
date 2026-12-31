#!/usr/bin/env python3
"""Map24: exact original vector point symbols and visually checked labels.
Do not assign points to island-wide annotations, photos, or legend entries.
"""
import argparse, collections, hashlib, json
from pathlib import Path
import fitz
import numpy as np
from PIL import Image
from prepare_protection import rgb, path_ops, render

# Legend sequence numbers (shape and color verified in the printed table).
LEGEND={
 'nc':(3836,'国指定 有形文化財','#ef5b9d'),
 'pc':(3846,'県指定 有形文化財','#694d9f'),
 'pd':(3853,'県指定 有形民俗文化財','#694d9f'),
 'np':(3834,'国指定 重要無形民俗文化財','#ef5b9d'),
 'pt':(3840,'県指定 無形民俗文化財','#694d9f'),
 'ns':(3838,'国指定 史跡','#ef5b9d'),
 'ps':(3849,'県指定 史跡','#694d9f'),
 'nn':(3832,'国指定 天然記念物','#ef5b9d'),
 'pn':(3843,'県指定 天然記念物','#694d9f'),
}
# Sequence numbers anchored to the manifest SHA; names read from printed labels
# and leader lines. Repeated symbols with the same label stay separate.
POINTS=[
 (868,'np','与論の十五夜踊'),(870,'np','与論島の芭蕉布製造技術'),
 (908,'pt','上平川の大蛇踊り'),(911,'ps','和泊町の世之主の墓'),
 (914,'pn','昇竜洞'),(917,'pn','永良部島下平川の大型有孔虫化石密集産地'),
 (920,'pn','住吉暗川'),(923,'pn','沖泊海岸の大型有孔虫化石密集層'),
 (926,'pn','大津勘のビーチロック'),(929,'ps','中甫洞穴'),
 (932,'pc','中甫洞穴出土品'),(935,'pc','中甫洞穴出土品'),(938,'ns','住吉貝塚'),
 (1330,'pc','城久遺跡群出土品'),(1333,'ns','城久遺跡'),
 (1335,'nn','喜界島の隆起サンゴ礁上植物群落'),(1338,'pd','喜界島のノロ関係資料'),
 (1432,'pt','徳之島町井之川夏目踊り'),(1435,'pt','目手久立踊（八月踊り）'),
 (1438,'ps','犬田布貝塚'),(1441,'ps','トマチン遺跡'),(1444,'ps','戸森の線刻画'),
 (1447,'pn','犬田布海岸のメランジュ堆積物'),(1450,'pc','面縄貝塚出土品'),
 (1453,'nn','徳之島明眼の森'),(1455,'ns','面縄貝塚'),(1457,'ns','徳之島カムィヤキ陶器窯跡'),
 (1682,'pc','大和浜の群倉'),(1686,'pc','加計呂麻のアシャゲ'),
 (1690,'pd','奄美大島のノロ関係資料'),(1693,'pd','奄美大島のノロ関係資料'),
 (1696,'pd','奄美大島のノロ関係資料'),(1699,'pd','奄美大島のノロ関係資料'),
 (1701,'ns','小湊フワガネク遺跡'),(1703,'ns','奄美大島要塞跡（安脚場砲台跡）'),
 (1705,'ns','奄美大島要塞跡（手安弾薬本庫跡）'),(1707,'ns','奄美大島要塞跡（西古見砲台跡）'),
 (1709,'ns','赤木名城跡'),(1711,'ns','宇宿貝塚'),
 (1713,'nc','鹿児島県小湊フワガネク遺跡出土品'),(1715,'nc','泉家住宅 おもて とおごら くら'),
 (1717,'nn','神屋・湯湾岳'),(1719,'nn','大和浜のオキナワウラジロガシ林'),
 (1721,'np','諸鈍芝居'),(1723,'np','秋名のアラセツ行事'),
 (1725,'pt','油井の豊年踊り'),(1728,'pt','節田マンカイ'),(1731,'pt','佐仁の八月踊り'),
 (1734,'ps','城間トフル墓群'),(1737,'ps','南洲流謫跡'),(1741,'pd','奄美大島のノロ関係資料'),
]
def shape(d):
    # National filled symbols and prefectural outlined shapes. Circle paths
    # are polygonal in the original, with variable vertex counts.
    col=rgb(d.get('fill')) if d['type']=='f' else rgb(d.get('color'))
    if d['type']=='f':assert col==(239,91,157)
    else:assert col==(105,77,159)
    items=d['items']; kinds=''.join(i[0] for i in items)
    sh={'re':'square','qu':'diamond','lll':'triangle','lllll':'pentagon','llllllllll':'star'}.get(kinds)
    if not sh:
        assert len(items)>=23 and all(i[0]=='l' for i in items),kinds
        sh='circle'
    return col,sh

def main():
    ap=argparse.ArgumentParser();ap.add_argument('pdf',type=Path);args=ap.parse_args()
    m=json.loads(Path('assets/maps/manifest.json').read_text())[23]
    assert m['id']==24 and hashlib.sha256(args.pdf.read_bytes()).hexdigest()==m['sourceSha256']
    doc=fitz.open(args.pdf);p=doc[0];w,h=p.rect.width,p.rect.height
    drawings={d['seqno']:d for d in p.get_drawings()};classes={};mask=np.zeros((2100,4200,3),np.uint8)
    counts=collections.Counter()
    for n,(seq,kind,name) in enumerate(POINTS,1):
        d=drawings[seq];legend,title,col=LEGEND[kind]
        assert d['layer']=='文化財' and drawings[legend]['layer']=='表'
        assert shape(d)==shape(drawings[legend]),(seq,kind,shape(d),shape(drawings[legend]))
        assert 623<d['rect'].x0<1655
        # Fill outlined shapes too: the white interior is part of the symbol.
        # Include their colored stroke, but not the external white halo.
        ops=['1 g',f'0 0 {w} {h} re f','0 g','0 G']
        geometry=path_ops(d,h)
        if d['type'] in ('fs','s'):
            ops.extend([f"{d['width']} w",'1 j','1 J'])
            geometry[-1]='B'
        ops.extend(geometry)
        hits=render(ops,w,h)==0
        assert hits.any()
        # Independent IDs for actual overlapping marker shapes.
        for ch in range(3):
            take=hits & (mask[:,:,ch]==0)
            mask[:,:,ch][take]=n
            hits &= ~take
        assert not hits.any(),seq
        classes[str(n)]={'color':col,'name':title,'group':name,'detail':'原図に記載された記号・名称'}
        counts[kind]+=1
    assert set(np.unique(mask))==set(range(len(POINTS)+1))
    out=Path('assets/lookups')
    Image.fromarray(mask).save(out/'map24-1.png',optimize=True)
    conf={'24':{'title':'文化財','hint':'地図を拡大して文化財の記号をタップすると指定区分・名称を表示（参考）','page':1,'mask':'./assets/lookups/map24-1.png','width':4200,'height':2100,'sourceSha256':m['sourceSha256'],'cultureSymbols':classes,'noDataMessage':'原図の文化財記号をタップしてください。記号のない文化財の位置は推定しません。'}}
    (out/'map24.json').write_text(json.dumps(conf,ensure_ascii=False,indent=2)+'\n')
    (out/'map24.js').write_text('window.AMAMI_ATLAS_LOOKUPS = Object.assign(window.AMAMI_ATLAS_LOOKUPS || {}, '+json.dumps(conf,ensure_ascii=False,separators=(',',':'))+');\n')
    print(len(POINTS),'symbols',counts,'overlap pixels',np.count_nonzero(mask[:,:,1]))
if __name__=='__main__':main()
