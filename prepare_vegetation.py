#!/usr/bin/env python3
"""Map 9 reference mask derived from the source PDF's vegetation vector fills.
Color + hatch geometry are matched to the original legend. Identical
or uncertain styles are explicitly represented as candidate lists.
"""
import argparse, collections, hashlib, json, math
from pathlib import Path
import fitz
import numpy as np
from PIL import Image

N='ヤブツバキクラス域 自然植生'
S='ヤブツバキクラス域 代償植生'
W='河辺・湿原・塩沼地・砂丘植生等'
F='植林地、耕作地植生'
O='その他'
T='亜熱帯常緑広葉樹林';L=T+'（隆起石灰岩上）';B='亜熱帯湿性林（マングローブ林）';U='亜熱帯低木群落';E='常緑広葉樹二次林'
# In legend order: RGB, hatch, vegetation division, major division, community.
rows=[
((85,188,121),'',N,'落葉広葉樹林','ハドノキーシマサルスベリ群落'),
((60,151,72),'H',N,'海岸風衝低木群落','アカテツーハマビワ群集'),
((61,156,72),'HV',N,T,'アマミテンナンショウースダジイ群集'),
((61,156,72),'H',N,T,'ケハダルリミノキースダジイ群集'),
((61,156,72),'V',N,T,'アオバナハイノキースダジイ群集'),
((61,156,72),'F',N,T,'オキナワウラジロガシ群集'),
((98,191,124),'',N,T,'タイミンタチバナーミヤマシロバイ群落'),
((67,128,67),'',N,L,'ナガミボチョウジーリュウキュウガキ群落'),
((67,128,67),'F',N,L,'ガジュマルークロヨナ群集'),
((67,128,67),'',N,L,'アマミアラカシ群落'),
((35,81,103),'',N,B,'マングローブ群落'),
((35,81,103),'H',N,B,'ハマボウーサキシマスオウノキ群落'),
((192,46,45),'',N,U,'ソテツ群落'),
((245,156,171),'',N,U,'アダン群団'),
((245,156,171),'H',N,U,'オオハマボウ群集'),
((216,94,128),'',N,U,'モンパノキークサトベラ群集'),
((148,147,60),'',S,E,'ギョクシンカースダジイ群集'),
((148,147,60),'V',S,E,'ボチョウジーイジュ群落'),
((127,195,69),'D',S,E,'ナガミボチョウジーヤブニッケイ群落'),
((194,146,53),'',S,E,'ハドノキーウラジロエノキ群団（二次林）'),
((119,55,56),'',S,E,'リュウキュウマツ群落（VII）'),
((228,203,61),'',S,'タケ・ササ群落','リュウキュウチク群落'),
((234,168,171),'',S,'低木群落','クズ群落'),
((148,210,187),'',S,'二次草原','ダンチク群落'),
((245,191,58),'',S,'二次草原','ナガバカニクサーススキ群団'),
((244,135,149),'',S,'伐採跡地群落','伐採跡地群落（VII）'),
((34,126,192),'',W,'湿原・河川・池植生','ヨシクラス'),
((28,171,212),'F',W,'湿原・河川・池植生','セイタカヨシ群落'),
((47,106,179),'',W,'塩沼地植生','塩沼地植生'),
((237,137,101),'',W,'砂丘植生','砂丘植生'),
((226,229,70),'',W,'海岸断崖地植生','海岸断崖地植生'),
((233,221,67),'',W,'海岸断崖地植生','ハチジョウススキ群落'),
((205,121,178),'',W,'隆起珊瑚礁植生','隆起珊瑚礁植生'),
((216,217,64),'',W,'隆起珊瑚礁植生','コウライシバ群落'),
((170,146,90),'',F,'植林地','スギ・ヒノキ・サワラ植林'),
((189,204,114),'',F,'植林地','ギンネム群落'),
((157,91,74),'F',F,'植林地','モクマオウ類植林'),
((223,228,78),'',F,'牧草地・ゴルフ場・芝地','ゴルフ場・芝地'),
((236,233,79),'',F,'牧草地・ゴルフ場・芝地','牧草地'),
((218,235,195),'',F,'耕作地','路傍・空地雑草群落'),
((251,193,150),'',F,'耕作地','放棄畑雑草群落'),
((221,168,149),'',F,'耕作地','果樹園'),
((221,168,149),'H',F,'耕作地','茶畑'),
((252,220,174),'',F,'耕作地','畑雑草群落'),
((146,162,152),'',O,'市街地等','市街地'),
((171,198,179),'',O,'市街地等','緑の多い住宅地'),
((192,223,171),'',O,'市街地等','残存・植栽樹群を持つ公園、墓地等'),
((171,172,175),'',O,'市街地等','工場地帯'),
((255,255,255),'F',O,'市街地等','造成地'),
((194,230,234),'',O,'市街地等','開放水域'),
((237,171,86),'',O,'市街地等','自然裸地'),
]
parser=argparse.ArgumentParser();parser.add_argument('pdf',type=Path);parser.add_argument('--output',type=Path,default=Path('assets/lookups'));parser.add_argument('--preview',type=Path);args=parser.parse_args()
out=args.output;out.mkdir(parents=True,exist_ok=True)
manifest=json.loads(Path('assets/maps/manifest.json').read_text())[8]
assert hashlib.sha256(args.pdf.read_bytes()).hexdigest()==manifest['sourceSha256']
doc=fitz.open(args.pdf);p=doc[0];w,h=p.rect.width,p.rect.height
ds=p.get_drawings(extended=True)
def rgb(c):return tuple(round(x*255) for x in c) if c else None
swatches=[d for d in ds if d.get('layer')=='凡例' and d.get('fill') and d.get('rect') and 592.5<d['rect'].x0<593.5 and 19<d['rect'].width<22 and 8<d['rect'].height<10]
assert [rgb(d['fill']) for d in swatches]==[r[0] for r in rows], 'Legend swatches mismatch'
by_color=collections.defaultdict(list)
for i,r in enumerate(rows,1):by_color[r[0]].append(i)
classes={str(i):{'color':'#%02x%02x%02x'%r[0],'group':r[2],'name':r[4],'detail':r[3]} for i,r in enumerate(rows,1)}
combined={}
def candidates(ids):
 ids=tuple(sorted(set(ids)))
 if len(ids)==1:return ids[0]
 if ids not in combined:
  n=len(rows)+len(combined)+1
  combined[ids]=n
  classes[str(n)]={'candidates':list(ids)}
 return combined[ids]
def hatch(i):
 d=ds[i];j=i+1
 # Long paths may split outline strokes before the hatch clip.
 while j<len(ds) and ds[j]['level']==4 and ds[j]['type']=='s':j+=1
 if j>=len(ds) or ds[j]['type']!='clip' or ds[j]['level']!=4:return None
 j+=1;ss=set()
 while j<len(ds) and ds[j]['level']>4:
  z=ds[j]
  if z['type']=='s':
   for item in z['items']:
    if item[0]=='l':
     a,b=item[1:];angle=math.degrees(math.atan2(b.y-a.y,b.x-a.x))%180
     ss.add('H' if min(angle,180-angle)<35 else 'V' if abs(angle-90)<35 else 'D')
  if z['type'] in ('f','fs'):ss.add('F')
  j+=1
 return ''.join(sorted(ss)) or None
def classify(i,d):
 ids=by_color[rgb(d['fill'])]
 if len(ids)==1:return ids[0]
 pat=hatch(i)
 if pat:
  matched=[k for k in ids if rows[k-1][1]==pat]
  # A small grid patch can have one direction missing; safely list alternatives.
  if rgb(d['fill'])==(61,156,72) and pat in ('H','V'):
   if (d['rect'].width if pat=='H' else d['rect'].height)<4:
    matched.append(3)
  return candidates(matched or ids)
 if d['type']=='fs':
  return candidates([k for k in ids if rows[k-1][1]] or ids)
 # An f + fragmented outline may be a patterned polygon too small to
 # show its pattern. Keep candidates in that case, rather than guess.
 if i+1<len(ds) and ds[i+1]['level']==4 and ds[i+1]['type']=='s':
  return candidates(ids)
 return candidates([k for k in ids if not rows[k-1][1]] or ids)
ops=['1 g',f'0 0 {w} {h} re f'];counts=collections.Counter()
for i,d in enumerate(ds):
 if d.get('layer')!='植生図' or d.get('level')!=4 or not d.get('fill'):continue
 c=rgb(d['fill']);assert c in by_color,c
 n=classify(i,d);counts[n]+=1
 ops.append(f'{n*3/255:.9f} g');prev=None
 for item in d['items']:
  if item[0]=='re':
   if prev is not None:ops.append('h');prev=None
   r,orient=item[1:];ops.append(f'{r.x0:.5f} {h-r.y1:.5f} {r.width:.5f} {r.height:.5f} re')
   continue
  assert item[0]=='l',item[0];a,b=item[1:]
  if a!=prev:
   if prev is not None:ops.append('h')
   ops.append(f'{a.x:.5f} {h-a.y:.5f} m')
  ops.append(f'{b.x:.5f} {h-b.y:.5f} l');prev=b
 if prev is not None:ops.append('h')
 ops.append('f*' if d['even_odd'] else 'f')
assert max(counts)*3<250
maskdoc=fitz.open();page=maskdoc.new_page(width=w,height=h)
xref=maskdoc.get_new_xref();maskdoc.update_object(xref,'<<>>');maskdoc.update_stream(xref,'\n'.join(ops).encode());page.set_contents(xref)
fitz.TOOLS.set_aa_level(0)
pix=page.get_pixmap(matrix=fitz.Matrix(4200/w,4200/w),colorspace=fitz.csGRAY,alpha=False)
raw=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width).astype(np.int16)
a=np.where(raw>=254,255,np.rint(raw/3)).astype(np.uint8)
assert np.all((raw>=254)|(np.abs(raw-3*a.astype(np.int16))<=1))
assert set(np.unique(a))<=set(counts)|{255}
im=Image.fromarray(a);assert im.size==(4200,2100)
im.save(out/'map09-1.png',optimize=True)
data={'9':{'title':'植生','hint':'地図上をタップすると、群落名・植生区分を表示します（参考）','page':1,'mask':'./assets/lookups/map09-1.png','width':4200,'height':2100,'sourceSha256':manifest['sourceSha256'],'classes':classes}}
(out/'map09.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
(out/'map09.js').write_text('window.AMAMI_ATLAS_LOOKUPS = Object.assign(window.AMAMI_ATLAS_LOOKUPS || {}, '+json.dumps(data,ensure_ascii=False,separators=(',',':'))+');\n')
print('polygons',sum(counts.values()),'classes in mask',len(np.unique(a))-1,'combined',combined,flush=True)
if args.preview:
 ref=np.array(Image.open('assets/maps/map09-1.webp').convert('RGB'));colors=np.zeros_like(ref)
 for k in counts:
  row=rows[(classes[str(k)].get('candidates',[k])[0])-1]
  colors[a==k]=row[0]
 ix=a!=255;ref[ix]=(ref[ix].astype(float)*.35+colors[ix].astype(float)*.65).astype('uint8')
 Image.fromarray(ref).resize((2100,1050)).save(args.preview)
