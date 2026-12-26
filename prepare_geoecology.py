#!/usr/bin/env python3
"""Map10 geoecology lookup. Derive class mask from PDF paths and map labels.
Colors in the map and legend are not always identical. Match each island's
actual vector palette to the printed a-/t-/k-/o-/y- codes, not a nearest-RGB
match. Yoron y-5 uses the same fill as y-3, but separate explicitly labelled
coastal paths. Do not change the original map or classify the explanation page.
"""
import argparse, collections, hashlib, json
from pathlib import Path
import fitz
import numpy as np
from PIL import Image

# Legend rows transcribed in order, including merged cells.
# The first item is the printed code, then terrain, geology, soil, vegetation.
PALEO='古生代 チャート・混成岩'
SED='中生代 付加体 海成層（砂岩・泥岩等）'
BASALT='中生代 付加体 玄武岩類'
GRANITE='新生代 古第三紀 花崗岩類'
LIMESTONE='新生代 第四紀 石灰岩'
CORAL='新生代 第四紀 隆起サンゴ礁'
YELLOW='赤黄色土（黄色土）'
RED='赤黄色土（赤色土）'
DARK='暗赤色土'
BROWN='褐色森林土（乾性）'
NATURAL='常緑広葉樹自然林（オキナワウラジロガシ林、スダジイ林等）'
COAST='常緑広葉樹海岸林（アカテツ－ハマビワ群集）'
SECOND='常緑広葉樹二次林（ギョクシンカ－スダジイ群集）'
PINE='リュウキュウマツ二次林'
NAGAMI='常緑広葉樹二次林（ナガミボチョウジ－ヤブニッケイ群集）'
GAJU='常緑広葉樹自然林（ガジュマル－クロヨナ群集等）'
ROCK='隆起サンゴ礁植生・コウライシバ群落・自然裸地'
PIONEER='先駆性常緑広葉樹二次林（ハドノキ－ウラジロエノキ群団）'
def urban():return ('X','—','—','—','市街地')
rows={
'a':[
('a-1','中起伏山地',PALEO,YELLOW,NATURAL),
('a-2','小起伏山地',PALEO,RED,COAST),
('a-3','小起伏山地',PALEO,RED,'先駆性常緑広葉樹二次林（ハドノキ－ウラジロエノキ群団・ソテツ群落）'),
('a-4','小起伏山地',PALEO,YELLOW+'・'+BROWN,SECOND),
('a-5','小起伏山地',PALEO,'岩屑土・岩屑性土壌','ソテツ群落・'+PIONEER),
('a-6','小起伏山地',SED,YELLOW,NATURAL),
('a-7','小起伏山地',SED,BROWN,COAST),
('a-8','小起伏山地',SED,YELLOW,SECOND),
('a-9','小起伏山地',SED,BROWN,PINE),
('a-10','大起伏丘陵地',SED,RED,SECOND),
('a-11','大起伏丘陵地',SED,BROWN,PINE),
('a-12','台地',SED,DARK,'農地'),
('a-13','低地','新生代 第四紀 完新世 谷底平野・河川海岸堆積物等','グライ土','マングローブ群落、ハマボウ－サキシマスオウノキ群落等'),
('a-14','低地','新生代 第四紀 堆積物',DARK,'農地'),urban()],
't':[
('t-1','中起伏山地',SED,YELLOW,NATURAL),
('t-2','中起伏山地',SED,RED,COAST),
('t-3','中起伏山地',SED,YELLOW,SECOND),
('t-4','中起伏山地',GRANITE,RED,SECOND),
('t-5','中起伏山地',GRANITE,RED,PINE),
('t-6','中起伏山地',BASALT,'赤黄色土',SECOND),
('t-7','中起伏山地',BASALT,'赤黄色土',PINE),
('t-8','段丘崖',SED,DARK,NAGAMI),
('t-9','台地','第四紀 更新世 段丘堆積物',DARK,'農地'),
('t-10','台地','第四紀 隆起サンゴ礁',DARK,'常緑広葉樹海岸低木林（モンパノキ－クサトベラ群集等）'),
('t-11','台地','第四紀 隆起サンゴ礁',DARK,'ハチジョウススキ群落、隆起サンゴ礁植生'),
('t-12','台地','第四紀 隆起サンゴ礁',DARK,'農地'),urban()],
'k':[
('k-1','岩石台地','新生代 第四紀 更新世 海成層',YELLOW,GAJU),
('k-2','岩石台地',LIMESTONE,DARK,PIONEER),
('k-3','岩石台地',LIMESTONE,DARK,'農地'),
('k-4','岩石台地',LIMESTONE,DARK,'モクマオウ植林'),
('k-5','岩石台地',LIMESTONE,'岩屑土',ROCK),urban()],
'o':[
('o-1','丘陵地',BASALT,'褐色森林土（乾性・赤褐）','段丘崖常緑広葉樹二次林（ボチョウジ－イジュ群集）、リュウキュウマツ二次林'),
('o-2','丘陵地',GRANITE,'褐色森林土（乾性・赤褐）',PINE),
('o-3','台地',CORAL,DARK,'常緑広葉樹二次林（ナガミボチョウジ－ヤブニッケイ群集、ハドノキ－ウラジロエノキ群団）'),
('o-4','台地','新生代 第四紀 非海成層',DARK,'常緑広葉樹自然林（ガジュマル－クロヨナ群集、アカテツ－ハマビワ群集）'),
('o-5','台地',CORAL,DARK,'隆起サンゴ礁植生'),
('o-6','台地',BASALT,DARK,'海岸低木林（アダン群団・オオハマボウ群落）'),
('o-7','台地',CORAL,DARK,ROCK),
('o-8','台地',SED,RED,PINE),
('o-9','台地',CORAL,DARK,'農地'),urban()],
'y':[
('y-1','岩石台地',LIMESTONE,DARK,'断層崖常緑広葉樹自然林（ガジュマル－クロヨナ群集、アカテツ－ハマビワ群集）'),
('y-2','岩石台地',LIMESTONE,DARK,NAGAMI),
('y-3','岩石台地',LIMESTONE,DARK,'農地'),
('y-4','岩石台地','新生代 第四紀 砂丘堆積物',DARK,'モクマオウ植林'),
('y-5','岩石台地',LIMESTONE,'岩屑土',ROCK),urban()],
}
islands={'a':'奄美大島・加計呂麻島・請島・与路島','t':'徳之島','k':'喜界島','o':'沖永良部島','y':'与論島'}

# Actual map vector RGB -> printed legend code, scoped by island. Two
# differently colored t-2 shapes have the same label. A third underlying
# duplicate path is covered by the first and is classified identically.
palette={
'a':{(57,174,73):'a-7',(113,175,68):'a-8',(193,145,49):'a-3',(43,119,120):'a-2',(103,117,59):'a-4',(147,55,44):'a-9',(212,213,214):'X',(49,108,61):'a-6',(57,106,179):'a-13',(244,123,48):'a-5',(238,227,148):'a-14',(173,99,105):'a-11',(189,215,86):'a-10',(236,233,78):'a-12',(44,131,156):'a-1'},
'o':{(238,227,148):'o-9',(246,194,100):'o-7',(217,92,154):'o-5',(212,213,214):'X',(146,201,82):'o-4',(101,76,159):'o-6',(173,99,105):'o-8',(147,55,44):'o-2',(46,95,54):'o-1',(104,189,69):'o-3'},
'y':{(238,227,148):'y-3',(212,213,214):'X',(153,73,156):'y-4',(124,174,66):'y-1',(72,185,112):'y-2'},
't':{(243,235,130):'t-9',(234,224,173):'t-12',(212,213,214):'X',(120,203,189):'t-6',(149,49,47):'t-7',(148,194,113):'t-8',(194,54,148):'t-10',(180,213,105):'t-4',(122,148,64):'t-3',(121,41,36):'t-5',(55,133,176):'t-1',(56,159,139):'t-2',(98,189,90):'t-2',(64,183,93):'t-2',(244,123,48):'t-11'},
'k':{(246,194,100):'k-5',(238,227,148):'k-3',(106,163,71):'k-1',(212,213,214):'X',(153,73,156):'k-4',(183,150,85):'k-2'},
}

parser=argparse.ArgumentParser();parser.add_argument('pdf',type=Path);parser.add_argument('--output',type=Path,default=Path('assets/lookups'));parser.add_argument('--preview',type=Path);args=parser.parse_args()
out=args.output;out.mkdir(parents=True,exist_ok=True)
manifest=json.loads(Path('assets/maps/manifest.json').read_text())[9]
assert hashlib.sha256(args.pdf.read_bytes()).hexdigest()==manifest['sourceSha256']
source=fitz.open(args.pdf);p=source[0];w,h=p.rect.width,p.rect.height
ds=p.get_drawings(extended=True)
def rgb(c):return tuple(round(x*255) for x in c)
swatches=sorted([d for d in ds if d.get('layer')=='凡例' and d.get('level')==4 and d.get('fill') and 579<d['rect'].x0<581 and 20<d['rect'].width<22],key=lambda d:d['rect'].y0)
flat=[(key,row) for key,rs in rows.items() for row in rs]
assert len(swatches)==len(flat)==50
classes={};ids={}
for n,((key,(code,terrain,geology,soil,veg)),sw) in enumerate(zip(flat,swatches),1):
 ids[(key,code)]=n
 classes[str(n)]={'color':'#%02x%02x%02x'%rgb(sw['fill']),'name':code if code!='X' else 'X（市街地）','group':islands[key],
                  'fields':[['地形',terrain],['地質',geology],['土壌',soil],['植生',veg]]}
groups=['a','o','y','t','k'];g=-1;ops=['1 g',f'0 0 {w} {h} re f'];counts=collections.Counter();yoron=[]
for d in ds:
 if d.get('layer')!='地生態学図':continue
 if d['type']=='group' and d.get('level')==4:
  if g>=0:ops.append('Q')
  g+=1;r=d['rect'];ops.extend(['q',f'{r.x0} {h-r.y1} {r.width} {r.height} re W n'])
 if g<0 or d.get('level')!=(6 if g==0 else 7) or not d.get('fill'):continue
 key=groups[g];col=rgb(d['fill']);code=palette[key][col]
 if key=='y' and col==(238,227,148):
  # The main y-3 polygon is broad; the three narrow, separate paths have
  # visible y-5 labels on the west and east shore. Assert their geometry.
  r=d['rect'];bb=tuple(round(x*4200/w,1) for x in r);yoron.append(bb)
  if r.width*4200/w<25:code='y-5'
 n=ids[(key,code)];counts[n]+=1
 ops.append(f'{n*4/255:.9f} g');prev=None
 for i in d['items']:
  if i[0]=='re':
   if prev is not None:ops.append('h');prev=None
   r=i[1];ops.append(f'{r.x0:.5f} {h-r.y1:.5f} {r.width:.5f} {r.height:.5f} re')
  else:
   assert i[0]=='l',i
   a,b=i[1:]
   if a!=prev:
    if prev is not None:ops.append('h')
    ops.append(f'{a.x:.5f} {h-a.y:.5f} m')
   ops.append(f'{b.x:.5f} {h-b.y:.5f} l');prev=b
 if prev is not None:ops.append('h')
 ops.append('f*' if d['even_odd'] else 'f')
ops.append('Q')
assert g==4 and len(yoron)==4 and counts[ids[('y','y-5')]]==3
doc=fitz.open();page=doc.new_page(width=w,height=h);xref=doc.get_new_xref();doc.update_object(xref,'<<>>');doc.update_stream(xref,'\n'.join(ops).encode());page.set_contents(xref)
fitz.TOOLS.set_aa_level(0);pix=page.get_pixmap(matrix=fitz.Matrix(4200/w,4200/w),colorspace=fitz.csGRAY,alpha=False)
raw=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width).astype(np.int16);a=np.where(raw>=254,255,np.rint(raw/4)).astype(np.uint8)
assert np.all((raw>=254)|(np.abs(raw-4*a.astype(np.int16))<=1))
assert set(np.unique(a))==set(counts)|{255}
assert len(counts)==50 and (pix.width,pix.height)==(4200,2100)
Image.fromarray(a).save(out/'map10-1.png',optimize=True)
data={'10':{'title':'地生態学図','hint':'地図上をタップすると、地形・地質・土壌・植生の組み合わせを表示します（参考）','page':1,'mask':'./assets/lookups/map10-1.png','width':4200,'height':2100,'sourceSha256':manifest['sourceSha256'],'classes':classes}}
(out/'map10.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
(out/'map10.js').write_text('window.AMAMI_ATLAS_LOOKUPS = Object.assign(window.AMAMI_ATLAS_LOOKUPS || {}, '+json.dumps(data,ensure_ascii=False,separators=(',',':'))+');\n')
print('polygons',sum(counts.values()),'legend classes',len(counts),'pixels',int((a!=255).sum()))
if args.preview:
 ref=np.array(Image.open('assets/maps/map10-1.webp').convert('RGB'));colors=np.zeros_like(ref)
 for i,c in classes.items():colors[a==int(i)]=tuple(bytes.fromhex(c['color'][1:]))
 ix=a!=255;ref[ix]=(ref[ix].astype(float)*.4+colors[ix].astype(float)*.6).astype('uint8')
 Image.fromarray(ref).resize((2100,1050)).save(args.preview)
