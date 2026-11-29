"""Replace Latin outlines with 52 glyphs from the supplied handwriting photo."""
import argparse, hashlib, json, string
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen

ROWS = [
    (200, 280, string.ascii_uppercase, [49,113,175,217,274,333,392,441,503,558,615,681,744,796,854,916,967,1020,1075,1113,1158,1203,1250,1294,1326,1365]),
    (290, 380, string.ascii_lowercase, [53,119,176,218,275,327,383,434,501,554,602,659,726,791,842,902,953,1002,1057,1110,1153,1194,1255,1294,1326,1363]),
]

def extract(photo):
    with Image.open(photo) as img:
        img=ImageOps.exif_transpose(img).convert('RGB')
        if abs(img.width/img.height-4/3)>.02: raise ValueError('Expected the original 4:3 reference photo')
        a=np.asarray(img.resize((1408,1056))).astype(np.int16)
    r,g,b=a.transpose(2,0,1)
    mask=((r-g>20)&(r-b>12)&(g<200)).astype(np.uint8)*255
    result={}
    for y0,y1,letters,centers in ROWS:
        bounds=[max(0,centers[0]-30)]+[(x+y)//2 for x,y in zip(centers,centers[1:])]+[min(1408,centers[-1]+35)]
        for ch,x0,x1 in zip(letters,bounds,bounds[1:]):
            cell=mask[y0:y1,x0:x1].copy()
            cell=cv2.morphologyEx(cell,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_CROSS,(3,3)))
            count,labels,stats,_=cv2.connectedComponentsWithStats(cell)
            for i in range(1,count):
                if stats[i,cv2.CC_STAT_AREA]<3: cell[labels==i]=0
            pts=cv2.findNonZero(cell)
            if pts is None or cv2.countNonZero(cell)<30: raise ValueError(f'Missing ink: {ch}')
            x,y,w,h=cv2.boundingRect(pts)
            if x==0 or y==0 or x+w==cell.shape[1] or y+h==cell.shape[0]: raise ValueError(f'Clipped crop: {ch}')
            result[ch]=(cell[y:y+h,x:x+w], [x0+x,y0+y,x0+x+w,y0+y+h])
    return result

def glyph(ch,mask,upem):
    h,w=mask.shape; bottom=0
    if ch=='Q': height=820; bottom=-110
    elif ch.isupper(): height=710
    elif ch in 'gjpqy': height=620 if ch!='j' else 850; bottom=-190
    elif ch in 'bdfhkli': height=690
    elif ch=='t': height=570
    else: height=470
    # Uniform scaling within each character; preserve its actual proportions.
    s=height/h*upem/1000; side=round(55*upem/1000)
    advance=round(w*s+side*2)
    pen=TTGlyphPen(None)
    contours,_=cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    for c in contours:
        if abs(cv2.contourArea(c))<.5: continue
        points=cv2.approxPolyDP(c,.30,True).reshape(-1,2)
        if len(points)<3: continue
        pts=[(round(side+x*s),round(bottom*upem/1000+(h-1-y)*s)) for x,y in points]
        pen.moveTo(pts[0])
        for pt in pts[1:]: pen.lineTo(pt)
        pen.closePath()
    g=pen.glyph()
    if not g.numberOfContours: raise ValueError(f'Empty glyph: {ch}')
    return g,(advance,min(p[0] for p in g.coordinates))

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def replace(photo,base,out):
    if Path(base).resolve()==Path(out).resolve(): raise ValueError('Use a separate output path')
    samples=extract(photo)
    with TTFont(base) as f:
        cmap=f.getBestCmap(); upem=f['head'].unitsPerEm
        if 'glyf' not in f: raise ValueError('Expected a TrueType outline font')
        names=[cmap[ord(ch)] for ch in samples]
        if len(set(names))!=52: raise ValueError('Latin glyphs must have distinct names')
        for ch,(mask,box) in samples.items():
            name=cmap[ord(ch)]
            f['glyf'][name],f['hmtx'][name]=glyph(ch,mask,upem)
        f['name'].setName('Version 0.3',5,3,1,0x409)
        f['name'].setName('SagaWriting Prototype 0.3',3,3,1,0x409)
        out=Path(out); out.parent.mkdir(parents=True,exist_ok=True); f.recalcTimestamp=False; f.save(out)
    with TTFont(base) as before, TTFont(out) as after:
        assert before.getBestCmap()==after.getBestCmap()
        modified=[]
        for name in before.getGlyphOrder():
            if before['glyf'][name].compile(before['glyf'])!=after['glyf'][name].compile(after['glyf']) or before['hmtx'][name]!=after['hmtx'][name]: modified.append(name)
        assert set(modified)==set(names), (len(modified),set(modified)-set(names))
        assert all(after['glyf'][n].numberOfContours>0 for n in names)
        mapped=len(after.getBestCmap())
    report={'version':'0.3','photo_sha256':sha(photo),'base_sha256':sha(base),'font_sha256':sha(out),'mapped':mapped,'latin_direct':{ch:box for ch,(m,box) in samples.items()},'changed_glyphs':len(modified),'other_glyphs_unchanged':True,'native_install':'NOT_RUN'}
    out.with_suffix('.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    im=Image.new('RGB',(1600,510),'white'); d=ImageDraw.Draw(im); f=ImageFont.truetype(str(out),54)
    for i,line in enumerate(['ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz','SagaWriting — Hello, World!','The quick brown fox jumps over the lazy dog.','0123456789   日本語・機械工学']): d.text((25,10+i*98),line,font=f,fill='black')
    im.save(out.parent/'latin-preview.png')
    print(json.dumps({k:v for k,v in report.items() if k!='latin_direct'},indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('photo'); p.add_argument('--base',required=True); p.add_argument('--out',required=True); a=p.parse_args(); replace(a.photo,a.base,a.out)
