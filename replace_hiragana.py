"""Replace hiragana from the reference photo; derive voiced/small forms."""
import argparse, hashlib, json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from copy import deepcopy

# Coordinates in normalized 1408 x 1056 reference image; omit crossed-out mark.
ROWS = [
 ('あいうえお',[(407,204),(468,207),(521,206),(563,207),(612,203)],(175,236)),
 ('かきくけこ',[(407,266),(470,267),(520,269),(565,270),(618,269)],(240,296)),
 ('さしすせそ',[(416,326),(476,327),(523,325),(576,325),(625,320)],(298,352)),
 ('たちつてと',[(422,444),(477,445),(522,445),(570,445),(624,445)],(419,470)),
 ('なにぬねの',[(418,498),(479,500),(531,502),(576,498),(636,500)],(472,530)),
 ('はひふへほ',[(414,564),(484,557),(531,560),(583,559),(636,558)],(535,588)),
 ('まみむめも',[(425,617),(485,619),(537,619),(590,620),(638,621)],(593,647)),
 ('やゆよ',[(426,675),(541,676),(643,678)],(649,696)),
 ('らりるれろ',[(425,723),(485,720),(542,716),(595,719),(641,719)],(695,739)),
 ('わを',[(420,765),(640,765)],(739,793)),
 ('ん',[(426,822)],(797,847)),
]
VOICED=dict(zip('がぎぐげござじずぜぞだぢづでどばびぶべぼゔ','かきくけこさしすせそたちつてとはひふへほう'))
SEMI=dict(zip('ぱぴぷぺぽ','はひふへほ'))
SMALL=dict(zip('ぁぃぅぇぉっゃゅょゎ','あいうえおつやゆよわ'))

def extract(photo):
    with Image.open(photo) as im:
        im=ImageOps.exif_transpose(im).convert('RGB')
        if abs(im.width/im.height-4/3)>.02: raise ValueError('Use original 4:3 reference photo')
        a=np.asarray(im.resize((1408,1056))).astype(np.int16)
    r,g,b=a.transpose(2,0,1)
    # Relative redness allows lower rows in shadow to survive.
    red=(r-(g+b)/2).astype(np.float32)
    contrast=red-cv2.GaussianBlur(red,(0,0),3)
    mask=((red>10)&(contrast>3)&(r-g>8)).astype(np.uint8)*255
    samples={}
    for letters,centers,(y0,y1) in ROWS:
        for ch,(cx,cy) in zip(letters,centers):
            x0,x1=(cx-32 if ch=="や" else cx-26),cx+24
            lo,hi={"や":(649,698),"ゆ":(649,695),"る":(695,739),"を":(738,793)}.get(ch,(y0,y1))
            cell=mask[lo:hi,x0:x1].copy()
            cell=cv2.morphologyEx(cell,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_CROSS,(3,3)))
            n,labels,stats,_=cv2.connectedComponentsWithStats(cell)
            for i in range(1,n):
                if stats[i,cv2.CC_STAT_AREA]<3: cell[labels==i]=0
            pts=cv2.findNonZero(cell)
            if pts is None or cv2.countNonZero(cell)<20: raise ValueError(f'No ink: {ch}')
            x,y,w,h=cv2.boundingRect(pts)
            if x==0 or y==0 or x+w==cell.shape[1] or y+h==cell.shape[0]: raise ValueError(f'Crop touches boundary: {ch} {(x,y,w,h)} {cell.shape}')
            samples[ch]=(cell[y:y+h,x:x+w],[x+x0,y+lo,x+x0+w,y+lo+h])
    assert len(samples)==46
    return samples

def draw_glyph(mask,upem):
    mask=cv2.resize(np.pad(mask,2),None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC)
    mask=(cv2.GaussianBlur(mask,(0,0),1.6)>105).astype(np.uint8)*255
    x,y,w,h=cv2.boundingRect(cv2.findNonZero(mask)); mask=mask[y:y+h,x:x+w]
    scale=min(780/h,790/w)*upem/1000
    left=(upem-w*scale)/2; bottom=(780*upem/1000-h*scale)/2+40*upem/1000
    pen=TTGlyphPen(None)
    contours,_=cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    for c in contours:
        if abs(cv2.contourArea(c))<.5: continue
        p=cv2.approxPolyDP(c,.9,True).reshape(-1,2)
        if len(p)<3: continue
        pts=[(round(left+x*scale),round(bottom+(h-1-y)*scale)) for x,y in p]
        pen.moveTo(pts[0])
        for pt in pts[1:]: pen.lineTo(pt)
        pen.closePath()
    g=pen.glyph()
    if not g.numberOfContours: raise ValueError('Empty outline')
    return g

def transform(g,scale,dx,dy):
    g=deepcopy(g); g.coordinates=GlyphCoordinates([(round(x*scale+dx),round(y*scale+dy)) for x,y in g.coordinates]); return g

def derived(g,kind,upem):
    u=upem/1000
    if kind=='small': return transform(g,.70,150*u,30*u)
    # Reserve top-right area for diacritic; contours built as separate polygons.
    g=transform(g,.83,35*u,0)
    pen=TTGlyphPen(None)
    if kind=='voiced':
        for x,y in [(760,810),(865,850)]:
            pts=[(x,y),(x+25,y+12),(x+73,y-68),(x+48,y-82)]
            pen.moveTo(tuple(round(v*u) for v in pts[0]))
            for p in pts[1:]: pen.lineTo(tuple(round(v*u) for v in p))
            pen.closePath()
    else:
        import math
        for rad,direction in [(63,1),(37,-1)]:
            pts=[(round((850+rad*math.cos(direction*i*math.tau/24))*u),round((790+rad*math.sin(direction*i*math.tau/24))*u)) for i in range(24)]
            pen.moveTo(pts[0]); [pen.lineTo(p) for p in pts[1:]]; pen.closePath()
    d=pen.glyph(); offset=len(g.coordinates); g.coordinates.extend(d.coordinates); g.flags.extend(d.flags); g.endPtsOfContours.extend([x+offset for x in d.endPtsOfContours]); g.numberOfContours+=d.numberOfContours
    return g

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def replace(photo,base,out):
    out=Path(out)
    if Path(base).resolve()==out.resolve(): raise ValueError('Separate output required')
    samples=extract(photo); chars=set(samples)|set(VOICED)|set(SEMI)|set(SMALL)
    with TTFont(base) as f:
        cmap=f.getBestCmap(); upem=f['head'].unitsPerEm
        names={ch:cmap[ord(ch)] for ch in chars}
        if len(set(names.values()))!=len(chars): raise ValueError('Glyph alias detected')
        direct={ch:draw_glyph(mask,upem) for ch,(mask,_) in samples.items()}
        updates=dict(direct)
        for group,kind in [(VOICED,'voiced'),(SEMI,'semi'),(SMALL,'small')]:
            updates.update({ch:derived(direct[src],kind,upem) for ch,src in group.items()})
        for ch,g in updates.items():
            n=names[ch]; f['glyf'][n]=g; f['hmtx'][n]=(upem,min(x for x,y in g.coordinates))
        for record in f['name'].names:
            if record.nameID in (3,5):
                value='SagaWriting Prototype 0.4' if record.nameID==3 else 'Version 0.4'
                record.string=value.encode(record.getEncoding())
        out.parent.mkdir(parents=True,exist_ok=True); f.recalcTimestamp=False; f.save(out)
    with TTFont(base) as a, TTFont(out) as b:
        assert a.getBestCmap()==b.getBestCmap()
        modified={n for n in a.getGlyphOrder() if a['glyf'][n].compile(a['glyf'])!=b['glyf'][n].compile(b['glyf']) or a['hmtx'][n]!=b['hmtx'][n]}
        assert modified==set(names.values()),(len(modified),len(names))
        assert all(b['glyf'][n].numberOfContours>0 for n in names.values())
        mapped=len(b.getBestCmap())
    report={'version':'0.4','photo_sha256':sha(photo),'base_sha256':sha(base),'font_sha256':sha(out),'mapped':mapped,'direct':{ch:box for ch,(_,box) in samples.items()},'derived':{**VOICED,**SEMI,**SMALL},'changed':len(modified),'other_glyphs_unchanged':True,'native_install':'NOT_RUN'}
    out.with_suffix('.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    im=Image.new('RGB',(1500,820),'white'); d=ImageDraw.Draw(im); font=ImageFont.truetype(str(out),62)
    for i,line in enumerate(['あいうえお　かきくけこ　さしすせそ','たちつてと　なにぬねの　はひふへほ','まみむめも　やゆよ　らりるれろ　わをん','がぎぐげご　ざじずぜぞ　だぢづでど','ばびぶべぼ　ぱぴぷぺぽ　ゔ','ぁぃぅぇぉ　っゃゅょゎ','こんにちは。きょうはいいてんきです。','SagaWriting 0123456789 日本語']): d.text((24,12+i*98),line,font=font,fill='black')
    im.save(out.parent/'hiragana-preview.png'); print(json.dumps({k:v for k,v in report.items() if k not in ('direct','derived')},indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('photo'); p.add_argument('--base',required=True); p.add_argument('--out',required=True); a=p.parse_args(); replace(a.photo,a.base,a.out)
