"""Trace the kanji reference sheet and compose a curated set of kanji."""
import argparse, hashlib, json
from pathlib import Path
from copy import deepcopy
import cv2, numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from audit_v07 import clean, trace, bounds, combine

# Coordinates on the original photo normalized to 1408 x 1056.
ROWS = [
('一二三十人入八大小中', [(218,239,282,270),(292,234,364,278),(385,219,461,275),(493,199,557,264),(574,197,634,260),(640,192,704,258),(729,195,805,259),(819,185,889,252),(899,186,957,251),(968,176,1030,244)]),
('上下山川田日月火水木', [(228,305,286,367),(317,296,375,365),(396,299,445,362),(455,286,503,361),(520,288,581,357),(592,284,641,351),(643,281,697,356),(701,280,767,348),(774,275,841,349),(842,266,904,335)]),
('土金石口目耳手足心力', [(228,393,289,458),(316,376,383,439),(391,376,461,446),(475,384,535,434),(545,373,592,440),(596,370,643,439),(646,360,702,433),(704,366,768,424),(774,374,831,432),(850,351,893,420)]),
('女子生正文言糸貝車門', [(238,484,298,543),(328,469,384,536),(391,463,470,525),(477,458,527,517),(534,449,589,510),(594,443,646,509),(671,436,731,496),(738,428,788,498),(791,426,850,492),(852,422,911,492)]),
('雨食馬魚鳥米竹草刀弓', [(238,550,300,633),(327,550,387,629),(400,544,460,611),(467,537,525,611),(531,514,589,586),(605,515,663,580),(672,510,728,572),(732,501,789,572),(797,507,852,568),(856,503,894,568)]),
('白王工方寸又止走気', [(329,632,396,705),(443,631,506,690),(516,616,582,673),(590,579,641,670),(654,586,706,649),(715,582,772,649),(778,578,839,650),(843,576,902,639),(902,567,960,638)]),
]
# (character, rectangle x0,y0,x1,y1 in 1000-em coordinates)
L=(90,65,485,815); R=(510,65,910,815); T=(100,465,900,830); B=(100,50,900,440)
def pair(a,b,vertical=False): return [(a,T if vertical else L),(b,B if vertical else R)]
RECIPES={
'林':pair('木','木'),'明':pair('日','月'),'好':pair('女','子'),'岩':pair('山','石',True),'炎':pair('火','火',True),'男':pair('田','力',True),'朋':pair('月','月'),'双':pair('又','又'),'叶':pair('口','十'),'加':pair('力','口'),'吐':pair('口','土'),'思':pair('田','心',True),'星':pair('日','生',True),'杏':pair('木','口',True),'相':pair('木','目'),'村':pair('木','寸'),'鳴':pair('口','鳥'),'姓':pair('女','生'),'泉':pair('白','水',True),'皇':pair('白','王',True),'柏':pair('木','白'),'取':pair('耳','又'),'耿':pair('耳','火'),'訪':pair('言','方'),'討':pair('言','寸'),'計':pair('言','十'),'紅':pair('糸','工'),'紡':pair('糸','方'),'雷':pair('雨','田',True),'呂':pair('口','口',True),'森':[('木',T),('木',(90,50,485,440)),('木',(510,50,910,440))],'品':[('口',T),('口',(90,50,485,440)),('口',(510,50,910,440))],'晶':[('日',T),('日',(90,50,485,440)),('日',(510,50,910,440))],
}

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def extract(photo):
    with Image.open(photo) as im:
        im=ImageOps.exif_transpose(im).convert('RGB')
        if abs(im.width/im.height-4/3)>.02: raise ValueError('Expected original 4:3 photo')
        a=np.asarray(im.resize((1408,1056))).astype(np.float32)
    r,g,b=a.transpose(2,0,1); red=r-(g+b)/2
    signal=np.maximum(0,red-cv2.GaussianBlur(red,(0,0),5)); signal[red<7]=0
    samples={}
    for chars,boxes in ROWS:
        if len(chars)!=len(boxes): raise ValueError('bad mapping')
        for ch,(x0,y0,x1,y1) in zip(chars,boxes):
            crop=signal[y0:y1,x0:x1].copy(); mask=clean(crop)
            if cv2.countNonZero(mask)<100: raise ValueError(f'No ink: {ch}')
            samples[ch]=(mask,[x0,y0,x1,y1])
    if len(samples)!=59: raise ValueError('Expected 59 labelled samples')
    return samples

def fit(g,rect):
    x,y,X,Y=bounds(g); l,b,r,t=rect
    # Use independent axes to model the squeezed forms of component kanji.
    sx=(r-l)/max(1,X-x); sy=(t-b)/max(1,Y-y)
    # Preserve stroke proportions for inherently narrow/flat shapes.
    if X-x>3*(Y-y): sy=min(sy,sx*1.3)
    if Y-y>3*(X-x): sx=min(sx,sy*1.3)
    g=deepcopy(g); g.coordinates=GlyphCoordinates([(round((px-x)*sx+l+(r-l-(X-x)*sx)/2),round((py-y)*sy+b+(t-b-(Y-y)*sy)/2)) for px,py in g.coordinates]); return g

def run(photo,prior,out):
    out=Path(out); out.mkdir(parents=True,exist_ok=True); target=out/'SagaWriting-Regular.ttf'
    if Path(prior).resolve()==target.resolve(): raise ValueError('Separate output required')
    samples=extract(photo); direct={}; updates={}; records={}
    with TTFont(prior) as f:
        cmap=f.getBestCmap()
        if f['head'].unitsPerEm!=1000: raise ValueError('Expected 1000 UPM')
        for ch,(mask,box) in samples.items():
            g,m=trace(mask,1000,780,790,430)
            direct[ch]=g; updates[cmap[ord(ch)]]=(g,m); records[ch]={'kind':'PHOTO_DIRECT','box':box}
        for ch,parts in RECIPES.items():
            gs=[fit(direct[c],rect) for c,rect in parts]; g=gs[0]
            for p in gs[1:]: g=combine(g,p)
            updates[cmap[ord(ch)]]=(g,(1000,bounds(g)[0])); records[ch]={'kind':'COMPONENT_INFERRED','parts':parts}
        for n,(g,m) in updates.items(): f['glyf'][n]=g; f['hmtx'][n]=m
        for rec in f['name'].names:
            if rec.nameID in (3,5): rec.string=('SagaWriting Prototype 0.8' if rec.nameID==3 else 'Version 0.8').encode(rec.getEncoding())
        f['head'].fontRevision=.8; f.recalcTimestamp=False; f.save(target)
    with TTFont(prior) as a, TTFont(target) as b:
        if a.getBestCmap()!=b.getBestCmap(): raise ValueError('cmap changed')
        changed={n for n in a.getGlyphOrder() if a['glyf'][n].compile(a['glyf'])!=b['glyf'][n].compile(b['glyf']) or a['hmtx'][n]!=b['hmtx'][n]}
        if changed!=set(updates): raise ValueError('Unexpected changed glyph set')
        if any(b['glyf'][n].numberOfContours<=0 for n in updates): raise ValueError('Empty glyph')
        count=len(b.getBestCmap())
    report={'version':'0.8','photo_sha256':sha(photo),'prior_sha256':sha(prior),'font_sha256':sha(target),'mapped':count,'direct':len(direct),'component_inferred':len(RECIPES),'changed':len(changed),'excluded':'bottom-left glyph: ambiguous identity','provenance':records,'native_install':'NOT_RUN','joyo':'NOT_CHECKED'}
    (out/'audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    face=ImageFont.truetype(str(target),65); label=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14) if Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf').exists() else ImageFont.load_default()
    im=Image.new('RGB',(1250,960),'white'); d=ImageDraw.Draw(im)
    d.text((20,10),'DIRECT PHOTO',font=label,fill='black')
    for i,(chars,_) in enumerate(ROWS): d.text((20,30+i*90),' '.join(chars),font=face,fill='black')
    d.text((20,575),'INFERRED COMPONENTS',font=label,fill='black')
    chars=list(RECIPES)
    for i in range(0,len(chars),11): d.text((20,600+i//11*90),' '.join(chars[i:i+11]),font=face,fill='black')
    im.save(out/'kanji-preview.png')
    # Source crops and rendered glyphs side-by-side for review.
    grid=Image.new('RGB',(1200,((len(samples)+9)//10)*150),'white'); d=ImageDraw.Draw(grid)
    jp=ImageFont.truetype(str(prior),20)
    for i,(ch,(mask,_)) in enumerate(samples.items()):
        x=i%10*120; y=i//10*150; d.text((x+5,y),ch,font=jp,fill='black')
        tile=Image.fromarray(255-mask); tile.thumbnail((49,90)); grid.paste(tile,(x+3,y+28)); d.text((x+55,y+28),ch,font=face,fill='black')
    grid.save(out/'source-review.png')
    print({k:v for k,v in report.items() if k!='provenance'})
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('photo'); p.add_argument('--prior',required=True); p.add_argument('--out',required=True); a=p.parse_args(); run(a.photo,a.prior,a.out)
