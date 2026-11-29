"""Replace 46 katakana from the reference photo and derive 40 related forms."""
import argparse, json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from replace_hiragana import draw_glyph, derived, sha

# Normalized 1408 x 1056 photo coordinates, one box per glyph.
COLS = [(270,350),(350,440),(440,550),(550,640),(640,725)]
ROWS = [
 ('アイウエオ',range(5),72,132),
 ('カキクケコ',range(5),132,216),
 ('サシスセソ',range(5),216,285),
 ('タチツテト',range(5),285,350),
 ('ナニヌネノ',range(5),350,420),
 ('ハヒフヘホ',range(5),420,483),
 ('マミムメモ',range(5),483,552),
 ('ヤユヨ',(0,2,4),552,640),
 ('ラリルレロ',range(5),640,730),
 ('ワヲ',(0,4),710,800),
 ('ン',(0,),800,865),
]
VOICED = dict(zip('ガギグゲゴザジズゼゾダヂヅデドバビブベボヴヷヺ','カキクケコサシスセソタチツテトハヒフヘホウワヲ'))
SEMI = dict(zip('パピプペポ','ハヒフヘホ'))
SMALL = dict(zip('ァィゥェォッャュョヮヵヶ','アイウエオツヤユヨワカケ'))


def extract(photo):
    with Image.open(photo) as im:
        im = ImageOps.exif_transpose(im).convert('RGB')
        if abs(im.width / im.height - 4/3) > .02:
            raise ValueError('Use the original 4:3 reference photo')
        a = np.asarray(im.resize((1408,1056))).astype(np.int16)
    r,g,b = a.transpose(2,0,1)
    red = (r-(g+b)/2).astype(np.float32)
    contrast = red-cv2.GaussianBlur(red,(0,0),3)
    mask = ((red>10)&(contrast>3)&(r-g>8)).astype(np.uint8)*255
    samples = {}
    for letters,cols,y0,y1 in ROWS:
        for ch,col in zip(letters,cols):
            x0,x1 = COLS[col]
            lo,hi = {'ア':(72,145),'イ':(72,145),'カ':(145,216),'キ':(145,216),'ハ':(420,495),'マ':(495,552),'ヘ':(420,475),'メ':(475,552),'ロ':(640,710),'ヲ':(710,800),'ワ':(730,800)}.get(ch,(y0,y1))
            cell = mask[lo:hi,x0:x1].copy()
            cell = cv2.morphologyEx(cell,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_CROSS,(3,3)))
            n,labels,stats,_ = cv2.connectedComponentsWithStats(cell)
            for i in range(1,n):
                if stats[i,cv2.CC_STAT_AREA]<3: cell[labels==i]=0
            pts = cv2.findNonZero(cell)
            if pts is None or cv2.countNonZero(cell)<20: raise ValueError(f'No ink: {ch}')
            x,y,w,h = cv2.boundingRect(pts)
            if x==0 or y==0 or x+w==cell.shape[1] or y+h==cell.shape[0]:
                raise ValueError(f'Clipped crop: {ch}')
            samples[ch] = (cell[y:y+h,x:x+w],[x+x0,y+lo,x+x0+w,y+lo+h])
    if len(samples)!=46: raise ValueError('Expected 46 basic katakana')
    return samples


def replace(photo,base,out):
    out = Path(out)
    if Path(base).resolve()==out.resolve(): raise ValueError('Separate output required')
    samples = extract(photo)
    chars = set(samples)|set(VOICED)|set(SEMI)|set(SMALL)
    with TTFont(base) as f:
        cmap = f.getBestCmap(); upem = f['head'].unitsPerEm
        names = {ch:cmap[ord(ch)] for ch in chars}
        if len(set(names.values()))!=len(chars): raise ValueError('Glyph alias detected')
        direct = {ch:draw_glyph(mask,upem) for ch,(mask,_) in samples.items()}
        updates = dict(direct)
        for group,kind in [(VOICED,'voiced'),(SEMI,'semi'),(SMALL,'small')]:
            updates.update({ch:derived(direct[src],kind,upem) for ch,src in group.items()})
        for ch,g in updates.items():
            n = names[ch]; f['glyf'][n]=g; f['hmtx'][n]=(upem,min(x for x,y in g.coordinates))
        for record in f['name'].names:
            if record.nameID in (3,5):
                value = 'SagaWriting Prototype 0.5' if record.nameID==3 else 'Version 0.5'
                record.string = value.encode(record.getEncoding())
        out.parent.mkdir(parents=True,exist_ok=True)
        f.recalcTimestamp=False; f.save(out)
    with TTFont(base) as a, TTFont(out) as b:
        if a.getBestCmap()!=b.getBestCmap(): raise ValueError('cmap changed')
        modified = {n for n in a.getGlyphOrder() if a['glyf'][n].compile(a['glyf'])!=b['glyf'][n].compile(b['glyf']) or a['hmtx'][n]!=b['hmtx'][n]}
        if modified!=set(names.values()): raise ValueError('Unexpected changed glyphs')
        if not all(b['glyf'][n].numberOfContours>0 for n in names.values()): raise ValueError('Empty replacement')
        mapped = len(b.getBestCmap())
    report = {'version':'0.5','photo_sha256':sha(photo),'base_sha256':sha(base),'font_sha256':sha(out),'mapped':mapped,'direct':{ch:box for ch,(_,box) in samples.items()},'derived':{**VOICED,**SEMI,**SMALL},'changed':len(modified),'other_glyphs_unchanged':True,'native_install':'NOT_RUN'}
    out.with_suffix('.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    im=Image.new('RGB',(1500,930),'white'); d=ImageDraw.Draw(im); font=ImageFont.truetype(str(out),62)
    for i,line in enumerate(['アイウエオ　カキクケコ　サシスセソ','タチツテト　ナニヌネノ　ハヒフヘホ','マミムメモ　ヤユヨ　ラリルレロ　ワヲン','ガギグゲゴ　ザジズゼゾ　ダヂヅデド','バビブベボ　パピプペポ　ヴヷヺ','ァィゥェォ　ッャュョヮ　ヵヶ','コンピューター・プログラミング','こんにちは　SagaWriting 0123456789','日本語　機械工学　科学技術']):
        d.text((24,12+i*98),line,font=font,fill='black')
    im.save(out.parent/'katakana-preview.png')
    print(json.dumps({k:v for k,v in report.items() if k not in ('direct','derived')},indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('photo'); p.add_argument('--base',required=True); p.add_argument('--out',required=True)
    a=p.parse_args(); replace(a.photo,a.base,a.out)
