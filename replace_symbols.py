"""Use the supplied numeral/symbol sheet to update SagaWriting v0.5."""
import argparse, hashlib, json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen

# Reference photograph normalized to 1408 x 1056. Fourth arithmetic
# symbol is deliberately excluded: its intended identity is uncertain.
ROWS = [
    ('0123456789', [301,376,458,540,626,707,795,866,963,1031], 165,260),
    ('。、゛゜ー!?()', [291,373,447,534,598,684,744,811,880], 290,390),
    ('＋−×＝＜＞', [308,391,475,627,700,793], 423,500),
    ('%℃/:;＊＃', [312,371,451,509,550,634,710], 510,605),
    ('→←↑↓', [325,413,487,539], 610,700),
    ('±√≦≧', [322,446,553,670], 705,790),
]
ALIASES = {**{chr(0xff10+i):str(i) for i in range(10)},
           **dict(zip('+-=<>*#','＋−＝＜＞＊＃')),
           **dict(zip('！ ？ （ ） ％ ／ ： ； －'.split(), '!?()%/:;−'))}


def extract(photo):
    with Image.open(photo) as im:
        im=ImageOps.exif_transpose(im).convert('RGB')
        if abs(im.width/im.height-4/3)>.02: raise ValueError('Expected original 4:3 photo')
        a=np.asarray(im.resize((1408,1056))).astype(np.int16)
    r,g,b=a.transpose(2,0,1)
    red=(r-(g+b)/2).astype(np.float32)
    contrast=red-cv2.GaussianBlur(red,(0,0),3)
    mask=((red>10)&(contrast>3)&(r-g>8)).astype(np.uint8)*255
    samples={}
    for chars,centers,y0,y1 in ROWS:
        # Include the omitted ambiguous symbol as a separator, not a sample.
        all_centers=sorted(centers+([545] if chars=='＋−×＝＜＞' else []))
        for ch,cx in zip(chars,centers):
            i=all_centers.index(cx)
            x0=(all_centers[i-1]+cx)//2 if i else cx-38
            x1=(cx+all_centers[i+1])//2 if i+1<len(all_centers) else cx+38
            cell=mask[y0:y1,x0:x1].copy()
            cell=cv2.morphologyEx(cell,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_CROSS,(3,3)))
            n,labels,stats,_=cv2.connectedComponentsWithStats(cell)
            for j in range(1,n):
                if stats[j,cv2.CC_STAT_AREA]<3: cell[labels==j]=0
            pts=cv2.findNonZero(cell)
            if pts is None or cv2.countNonZero(cell)<10: raise ValueError(f'No ink: {ch}')
            x,y,w,h=cv2.boundingRect(pts)
            if x==0 or y==0 or x+w==cell.shape[1] or y+h==cell.shape[0]: raise ValueError(f'Clipped: {ch} {(x,y,w,h)}')
            samples[ch]=(cell[y:y+h,x:x+w],[x0+x,y0+y,x0+x+w,y0+y+h])
    if len(samples)!=40: raise ValueError('Expected 40 unambiguous samples')
    return samples


def glyph(ch,src,mask,upem):
    mask=cv2.resize(np.pad(mask,2),None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC)
    mask=(cv2.GaussianBlur(mask,(0,0),1.6)>105).astype(np.uint8)*255
    x,y,w,h=cv2.boundingRect(cv2.findNonZero(mask)); mask=mask[y:y+h,x:x+w]
    full=ord(ch)>=0xff00 or ch in '。、゛゜ー'
    if src.isascii() and src.isdigit(): height,width,center=690,480,345
    elif src in '。、': height,width,center=185,190,100
    elif src in '゛゜': height,width,center=180,250,750
    elif src=='ー': height,width,center=100,760,420
    elif src in '!?': height,width,center=690,380,345
    elif src in '()': height,width,center=840,340,350
    elif src in ':;': height,width,center=420,170,260
    elif src=='/': height,width,center=760,480,350
    elif src in '%℃': height,width,center=690,790,345
    elif src in '↑↓': height,width,center=700,540,350
    elif src in '→←': height,width,center=460,720,350
    elif src=='√': height,width,center=760,680,350
    elif src=='−': height,width,center=75,510,350
    else: height,width,center=540,560,350
    u=upem/1000; s=min(height/h,width/w)*u
    # Tabular digits, fullwidth forms, and appropriately spaced other symbols.
    aw=round((1000 if full else 600 if src.isascii() and src.isdigit() else max(240,w*s/u+140))*u)
    left=(aw-w*s)/2; bottom=center*u-h*s/2
    if src in '。、': left=130*u
    if src in '゛゜': left=aw-w*s-120*u
    pen=TTGlyphPen(None)
    contours,_=cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    for c in contours:
        if abs(cv2.contourArea(c))<.5: continue
        p=cv2.approxPolyDP(c,.9,True).reshape(-1,2)
        if len(p)<3: continue
        pts=[(round(left+xx*s),round(bottom+(h-1-yy)*s)) for xx,yy in p]
        pen.moveTo(pts[0])
        for pt in pts[1:]: pen.lineTo(pt)
        pen.closePath()
    g=pen.glyph()
    if not g.numberOfContours: raise ValueError(f'Empty glyph {ch}')
    return g,(aw,min(x for x,y in g.coordinates))


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def replace(photo,base,out):
    out=Path(out)
    if Path(base).resolve()==out.resolve(): raise ValueError('Separate output required')
    samples=extract(photo); mapping={**{ch:ch for ch in samples},**ALIASES}
    with TTFont(base) as f:
        cmap=f.getBestCmap(); upem=f['head'].unitsPerEm; order=f.getGlyphOrder()[:]
        names={}; added=[]
        for ch,src in mapping.items():
            cp=ord(ch); name=cmap.get(cp)
            if name is None:
                name=f'uni{cp:04X}'
                if name in order: raise ValueError('Glyph name collision')
                order.append(name); added.append(ch)
                for table in f['cmap'].tables:
                    if table.isUnicode() and table.format in (4,12): table.cmap[cp]=name
            names[ch]=name
            f['glyf'][name],f['hmtx'][name]=glyph(ch,src,samples[src][0],upem)
        if len(set(names.values()))!=len(mapping): raise ValueError('Alias collision')
        f.setGlyphOrder(order)
        for record in f['name'].names:
            if record.nameID in (3,5):
                record.string=('SagaWriting Prototype 0.6' if record.nameID==3 else 'Version 0.6').encode(record.getEncoding())
        f['head'].fontRevision=.6; f.recalcTimestamp=False
        out.parent.mkdir(parents=True,exist_ok=True); f.save(out)
    with TTFont(base) as a, TTFont(out) as b:
        old=a.getBestCmap(); new=b.getBestCmap()
        if any(new.get(cp)!=n for cp,n in old.items()) or set(new)-set(old)!={ord(ch) for ch in added}: raise ValueError('Unexpected cmap changes')
        changed={n for n in a.getGlyphOrder() if a['glyf'][n].compile(a['glyf'])!=b['glyf'][n].compile(b['glyf']) or a['hmtx'][n]!=b['hmtx'][n]}
        if changed!=set(names.values())&set(a.getGlyphOrder()): raise ValueError('Unexpected changed outlines')
        if not all(b['glyf'][n].numberOfContours>0 for n in names.values()): raise ValueError('Empty glyph')
        mapped=len(new)
    report={'version':'0.6','photo_sha256':sha(photo),'base_sha256':sha(base),'font_sha256':sha(out),'mapped':mapped,'direct':{ch:box for ch,(_,box) in samples.items()},'derived_width_variants':ALIASES,'updated_existing':len(changed),'new_codepoints':added,'other_glyphs_unchanged':True,'ambiguous_excluded':'Arithmetic row fourth mark; division sign unchanged','native_install':'NOT_RUN'}
    out.with_suffix('.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    im=Image.new('RGB',(1600,900),'white'); d=ImageDraw.Draw(im); face=ImageFont.truetype(str(out),68)
    for i,line in enumerate(['0123456789　０１２３４５６７８９','。、゛゜ー　!?()　！？（）','＋ − × ＝ ＜ ＞　+ - = < >','% ℃ / : ; ＊ ＃　→ ← ↑ ↓','± √ ≦ ≧　2×3=6　100%','3.14　25℃　√9＝3　x＋2＝5','こんにちは。カタカナ！ SagaWriting','日本語　機械工学　科学技術']): d.text((24,12+i*109),line,font=face,fill='black')
    im.save(out.parent/'symbols-preview.png')
    print(json.dumps({k:v for k,v in report.items() if k not in ('direct','derived_width_variants')},ensure_ascii=False,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('photo'); p.add_argument('--base',required=True); p.add_argument('--out',required=True); a=p.parse_args(); replace(a.photo,a.base,a.out)
