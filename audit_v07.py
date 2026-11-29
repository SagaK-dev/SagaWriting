"""Re-audit v0.6 with original reference photos and PDF."""
import argparse, hashlib, json
from pathlib import Path
from copy import deepcopy
import cv2, fitz, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
import replace_latin as latin, replace_hiragana as hira, replace_katakana as kata, replace_symbols as sym
from build_v2 import vector_glyph

PDF_BOXES={'南':(15,133,36,151,53,'g'),'半':(15,150,36,162,53,'g'),'動':(15,300,34,318,53,'g'),'植':(37,193,353,213,368,'g'),'物':(37,213,352,229,368,'g'),'結':(61,152,135,170,153,'b'),'弱':(61,222,134,240,151,'b'),'化':(17,124,9,135,23,'g'),'電':(35,335,119,351,136,'b')}
PDF_REJECT='天体細胞塩酸計算'
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def clean(signal):
    peak=float(np.percentile(signal[signal>3],85)) if np.any(signal>3) else 0
    up=cv2.resize(np.pad(signal,2),None,fx=6,fy=6,interpolation=cv2.INTER_CUBIC)
    m=(cv2.GaussianBlur(up,(0,0),.7)>=max(4,peak*.30)).astype(np.uint8)*255
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))
    n,lab,st,_=cv2.connectedComponentsWithStats(m)
    for i in range(1,n):
        if st[i,cv2.CC_STAT_AREA]<20: m[lab==i]=0
    pts=cv2.findNonZero(m)
    if pts is None: raise ValueError('No ink')
    x,y,w,h=cv2.boundingRect(pts); return m[y:y+h,x:x+w]
def trace(mask,aw,height,width,center,left=None):
    h,w=mask.shape; s=min(height/h,width/w); x0=(aw-w*s)/2 if left is None else left; y0=center-h*s/2
    pen=TTGlyphPen(None)
    for c in cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)[0]:
        if abs(cv2.contourArea(c))<5: continue
        p=cv2.approxPolyDP(c,1.05,True).reshape(-1,2)
        if len(p)<3: continue
        pts=[(round(x0+x*s),round(y0+(h-1-y)*s)) for x,y in p]
        pen.moveTo(pts[0]); [pen.lineTo(v) for v in pts[1:]]; pen.closePath()
    g=pen.glyph()
    if g.numberOfContours<=0: raise ValueError('empty outline')
    return g,(round(aw),min(x for x,y in g.coordinates))
def bounds(g):
    xs,ys=zip(*g.coordinates); return min(xs),min(ys),max(xs),max(ys)
def move(g,s,dx,dy):
    g=deepcopy(g); g.coordinates=GlyphCoordinates([(round(x*s+dx),round(y*s+dy)) for x,y in g.coordinates]); return g
def combine(g,d):
    g=deepcopy(g); off=len(g.coordinates); g.coordinates.extend(d.coordinates); g.flags.extend(d.flags); g.endPtsOfContours.extend([x+off for x in d.endPtsOfContours]); g.numberOfContours+=d.numberOfContours; return g
def photos(path,mod):
    with Image.open(path) as im: a=np.asarray(ImageOps.exif_transpose(im).convert('RGB').resize((1408,1056))).astype(np.float32)
    r,g,b=a.transpose(2,0,1); red=r-(g+b)/2; signal=np.maximum(0,red-cv2.GaussianBlur(red,(0,0),5))
    for ch,(seed,box) in mod.extract(path).items():
        x0,y0,x1,y1=box; x0-=2; y0-=2; x1+=2; y1+=2
        crop=signal[y0:y1,x0:x1].copy(); near=cv2.dilate(np.pad(seed,2),np.ones((5,5),np.uint8))>0; crop[~near]=0
        yield ch,clean(crop),[x0,y0,x1,y1]
def pdf_mask(doc,spec):
    page,x0,y0,x1,y1,mode=spec; p=doc[page-1]; r=p.rect
    pix=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(x0*r.width/512,y0*r.height/512,x1*r.width/512,y1*r.height/512),colorspace=fitz.csRGB,alpha=False)
    a=np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width,3).astype(np.float32); red,g,b=a.transpose(2,0,1)
    if mode=='b': signal=np.maximum(0,b-(red+g)/2)
    else:
        gray=(red+g+b)/3; signal=np.maximum(0,cv2.GaussianBlur(gray,(0,0),6)-gray); signal[np.max(a,axis=2)-np.min(a,axis=2)>30]=0
    mask=clean(signal)
    # Remove isolated fragments of neighboring letters at crop edges.
    n,lab,st,cent=cv2.connectedComponentsWithStats(mask); total=cv2.countNonZero(mask); w=mask.shape[1]
    for i in range(1,n):
        if st[i,cv2.CC_STAT_AREA]<total*.035 and (cent[i,0]<w*.06 or cent[i,0]>w*.94): mask[lab==i]=0
    x,y,w,h=cv2.boundingRect(cv2.findNonZero(mask)); return mask[y:y+h,x:x+w]
def replace(args):
    out=Path(args.out); out.mkdir(parents=True,exist_ok=True); target=out/'SagaWriting-Regular.ttf'
    inputs={k:getattr(args,k) for k in ('latin','hiragana','katakana','symbols','pdf','prior','noto')}
    if Path(args.prior).resolve()==target.resolve(): raise ValueError('Separate output required')
    f=TTFont(args.prior); cmap=f.getBestCmap(); assert f['head'].unitsPerEm==1000
    provenance={}; updates={}; direct={}
    def put(ch,g,m,kind,**details):
        updates[cmap[ord(ch)]]=(g,m); provenance[ch]={'kind':kind,**details}
    def put_g(ch,g,aw,kind,**details): put(ch,g,(aw,bounds(g)[0]),kind,**details)
    for category,mod in [('latin',latin),('hiragana',hira),('katakana',kata),('symbols',sym)]:
        for ch,mask,box in photos(inputs[category],mod):
            old=f['glyf'][cmap[ord(ch)]]; old.recalcBounds(f['glyf']); aw=f['hmtx'][cmap[ord(ch)]][0]
            if category=='latin':
                ht=old.yMax-old.yMin; aw=round(mask.shape[1]*ht/mask.shape[0]+110); g,m=trace(mask,aw,ht,aw-110,(old.yMax+old.yMin)/2)
            elif category in ('hiragana','katakana'): g,m=trace(mask,1000,780,790,430)
            else: g,m=trace(mask,aw,max(1,old.yMax-old.yMin),max(1,old.xMax-old.xMin),(old.yMax+old.yMin)/2,old.xMin if ch in '。、゛゜' else None)
            put(ch,g,m,'PHOTO_DIRECT',source=category,box=box); direct[ch]=g
    for mod in (hira,kata):
        for mapping,mark in [(mod.VOICED,'゛'),(mod.SEMI,'゜')]:
            for ch,src in mapping.items():
                g=move(direct[src],.83,25,0); d=direct[mark]; x,y,X,Y=bounds(d); s=min(190/max(1,X-x),170/max(1,Y-y)); d=move(d,s,765-x*s,690-y*s)
                put_g(ch,combine(g,d),1000,'PHOTO_DERIVED',base=src,mark=mark)
        for ch,src in mod.SMALL.items(): put_g(ch,move(direct[src],.70,150,30),1000,'PHOTO_DERIVED',base=src)
    for ch,src in sym.ALIASES.items():
        old=f['glyf'][cmap[ord(ch)]]; old.recalcBounds(f['glyf']); aw=f['hmtx'][cmap[ord(ch)]][0]; g=direct[src]; x,y,X,Y=bounds(g)
        s=min((old.xMax-old.xMin)/max(1,X-x),(old.yMax-old.yMin)/max(1,Y-y)); g=move(g,s,(aw-(X+x)*s)/2,(old.yMax+old.yMin-(Y+y)*s)/2)
        put_g(ch,g,aw,'PHOTO_DERIVED',base=src)
    with fitz.open(args.pdf) as doc:
        for ch,spec in PDF_BOXES.items():
            g,m=trace(pdf_mask(doc,spec),1000,780,790,430); put(ch,g,m,'PDF_DIRECT_CANDIDATE',page=spec[0],box=list(spec[1:5]))
    with TTFont(args.noto,fontNumber=args.index) as base:
        gs=base.getGlyphSet(); bc=base.getBestCmap()
        for ch in PDF_REJECT:
            g,m=vector_glyph(gs,bc[ord(ch)],ord(ch),base['head'].unitsPerEm); put(ch,g,m,'INFERRED_FALLBACK',reason='PDF crop overlaps or incomplete')
    for n,(g,m) in updates.items(): f['glyf'][n]=g; f['hmtx'][n]=m
    for rec in f['name'].names:
        if rec.nameID in (3,5): rec.string=('SagaWriting Prototype 0.7' if rec.nameID==3 else 'Version 0.7').encode(rec.getEncoding())
    f['head'].fontRevision=.7; f.recalcTimestamp=False; f.save(target); f.close()
    with TTFont(args.prior) as a, TTFont(target) as b:
        assert a.getBestCmap()==b.getBestCmap()
        changed={n for n in a.getGlyphOrder() if a['glyf'][n].compile(a['glyf'])!=b['glyf'][n].compile(b['glyf']) or a['hmtx'][n]!=b['hmtx'][n]}
        assert changed<=set(updates); assert all(b['glyf'][n].numberOfContours>0 for n in updates)
        counts={k:sum(p['kind']==k for p in provenance.values()) for k in sorted({p['kind'] for p in provenance.values()})}
        report={'version':'0.7','input_sha256':{k:sha(v) for k,v in inputs.items()},'font_sha256':sha(target),'mapped':len(cmap),'updated_targets':len(updates),'changed':len(changed),'counts':counts,'unlisted':'INFERRED_OR_INHERITED_NON_HANDWRITING','provenance':provenance,'native_install':'NOT_RUN','joyo':'NOT_CHECKED','full_pdf_search':'NOT_RUN'}
    (out/'audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8'); print({k:v for k,v in report.items() if k!='provenance'},flush=True)
    face=ImageFont.truetype(str(target),48); before=ImageFont.truetype(str(args.prior),48); im=Image.new('RGB',(1440,800),'white'); d=ImageDraw.Draw(im)
    lines=['ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz','あいうえお　かきくけこ　さしすせそ','アイウエオ　カキクケコ　サシスセソ','がぎぐげご　ぱぴぷぺぽ　ガギグゲゴ','0123456789　√9＝3　±　≦　→','南半動植物結弱化電　天体細胞塩酸計算']
    for i,line in enumerate(lines):
        d.text((15,8+i*110),'v0.6',fill='black'); d.text((65,8+i*110),line,font=before,fill='black'); d.text((15,60+i*110),'v0.7',fill='black'); d.text((65,60+i*110),line,font=face,fill='black')
    im.save(out/'comparison.png')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['latin','hiragana','katakana','symbols','pdf','prior','noto','out']: p.add_argument('--'+k,required=True)
    p.add_argument('--index',type=int,default=0); replace(p.parse_args())
