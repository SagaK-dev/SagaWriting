import argparse, json, hashlib, random
from pathlib import Path
from functools import lru_cache
import cv2, fitz, numpy as np
from PIL import Image, ImageFont, ImageDraw
from fontTools.ttLib import TTFont
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

# One-based PDF pages; bounding boxes use normalized 512x512 coordinates.
# b = blue ink, g = neutral graphite.
ROWS = [
(15,35,54,'g','南半球の天体動き',[(134,151),(151,164),(164,180),(184,198),(202,215),(215,233),(300,318),(320,339)]),
(37,350,370,'g','植物見ため',[(193,214),(214,229),(241,254),(257,270),(270,282)]),
(61,132,154,'b','細胞の結びつきを弱めるたに塩酸浸す',[(98,118),(118,139),(140,153),(153,171),(171,187),(187,194),(195,209),(209,223),(223,239),(240,253),(254,265),(265,278),(289,305),(306,324),(324,343),(361,376),(376,385)]),
(30,394,420,'g','どうやって計算する？',[(100,112),(112,125),(125,137),(137,146),(146,157),(158,178),(178,193),(194,203),(203,215),(216,226)]),
(35,119,138,'b','電流も圧倍なる',[(335,350),(350,367),(368,377),(391,401),(424,436),(451,465),(466,480)]),
(4,443,463,'g','25+',[(208,220),(224,234),(235,247)]),
(39,184,203,'g','4',[(390,405)]),
(51,124,141,'g','39',[(420,429),(429,438)]),
(4,444,458,'b','6',[(411,421)]),
(1,15,29,'g','8',[(432,440)]),
(53,483,507,'g','17',[(12,18),(32,43)]),
(33,328,347,'g','0',[(355,365)]),
(17,7,28,'g','化カリウム等式',[(124,137),(137,151),(151,161),(164,183),(183,197),(201,218),(255,269)]),
]
REJECT = '球見ど圧倍等式ウ浸るも流っ'

@lru_cache(maxsize=8)
def page_rgb(doc, n):
    p=doc[n-1].get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csRGB,alpha=False)
    return np.frombuffer(p.samples,np.uint8).reshape(p.height,p.width,3)

def crop_mask(doc,n,box,mode):
    a=page_rgb(doc,n); h,w=a.shape[:2]; x0,y0,x1,y1=box
    a=a[round(y0*h/512):round(y1*h/512),round(x0*w/512):round(x1*w/512)].astype(np.int16)
    r,g,b=a.transpose(2,0,1); gray=(r+g+b)/3
    if mode=='b': mask=(b-r>13)&(b-g>8)&(gray<225)
    else: mask=(gray<198)&(np.max(a,axis=2)-np.min(a,axis=2)<35)
    mask=mask.astype(np.uint8)*255
    mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_CROSS,(3,3)))
    count,labels,stats,_=cv2.connectedComponentsWithStats(mask)
    for i in range(1,count):
        if stats[i,cv2.CC_STAT_AREA]<4: mask[labels==i]=0
    return mask

def extract(doc):
    samples={}; meta={}
    for n,y0,y1,mode,chars,boxes in ROWS:
        assert len(chars)==len(boxes)
        for ch,(x0,x1) in zip(chars,boxes):
            if ch in samples or ch in REJECT: continue
            mask=crop_mask(doc,n,(x0,y0,x1,y1),mode)
            if cv2.countNonZero(mask)<15: continue
            samples[ch]=mask; meta[ch]={'page':n,'box':[x0,y0,x1,y1],'mode':mode}
    return samples,meta

def inferred(ch,face):
    im=Image.new('L',(160,160))
    ImageDraw.Draw(im).text((80,125),ch,font=face,fill=255,anchor='ms')
    a=np.array(im); rng=random.Random(ord(ch)); y,x=np.indices(a.shape,dtype=np.float32)
    dx=2.1*np.sin(y/25+rng.uniform(0,6))+0.055*(y-80)
    dy=1.8*np.sin(x/28+rng.uniform(0,6))+rng.uniform(-.04,.04)*(x-80)
    a=cv2.remap(a,x+dx.astype('float32'),y+dy.astype('float32'),cv2.INTER_LINEAR)
    a=(a>100).astype('uint8')*255
    if rng.random()<.65: a=cv2.erode(a,cv2.getStructuringElement(cv2.MORPH_CROSS,(3,3)))
    return a

def outline(mask,ch,direct,face):
    pen=TTGlyphPen(None); points=cv2.findNonZero(mask)
    if points is None: return pen.glyph(),(500,0)
    x,y,w,h=cv2.boundingRect(points); original_x,original_y=x,y
    mask=mask[y:y+h,x:x+w]
    ascii_char=ord(ch)<128; aw=560 if ascii_char else 1000
    scale=min((aw-100)/w,(660 if ascii_char else 820)/h)
    left=(aw-w*scale)/2; bottom=80 if ascii_char else (820-h*scale)/2+35
    if not direct:
        scale=6.0; aw=round(face.getlength(ch)*scale) if ascii_char else 1000
        left=aw/2+(original_x-80)*scale; bottom=80+(125-(original_y+h-1))*scale
    contours,_=cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    for c in contours:
        if abs(cv2.contourArea(c))<2: continue
        poly=cv2.approxPolyDP(c,.45,True).reshape(-1,2)
        if len(poly)<3: continue
        pts=[(round(left+xx*scale),round(bottom+(h-1-yy)*scale)) for xx,yy in poly]
        pen.moveTo(pts[0])
        for pt in pts[1:]: pen.lineTo(pt)
        pen.closePath()
    glyph=pen.glyph()
    return glyph,(aw,min((p[0] for p in glyph.coordinates),default=0) if glyph.numberOfContours else 0)

def ensure_distinct_outputs(inputs, outputs):
    """Reject output aliases before any output file can be opened."""
    sources = [Path(path) for path in inputs if path is not None]
    destinations = [Path(path) for path in outputs]
    for index, target in enumerate(destinations):
        for other in sources + destinations[:index]:
            if target.resolve() == other.resolve() or (
                target.exists() and other.exists() and target.samefile(other)
            ):
                raise ValueError(f'Output aliases an input or another output: {target}')


def build(pdf,base,index,out,quick=False):
    ensure_distinct_outputs((pdf,base), (out/'SagaWriting-Regular.ttf',out/'coverage.json',out/'preview.png'))
    with fitz.open(pdf) as doc:
        samples,meta=extract(doc)
        page_rgb.cache_clear()
    source=TTFont(base,fontNumber=index); cmap=source.getBestCmap()
    face=ImageFont.truetype(str(base),128,index=index)
    wanted=set(range(32,127))|set(range(0x3000,0x3100))|set(range(0xff01,0xff60))|set(range(0x4e00,0xa000))|set(range(0x3400,0x4dc0))|{0x2212,0x00d7,0x00f7,0x2192}
    if quick: wanted={ord(c) for c in 'SagaWriting 0123456789 ABCxyz 南半球の天体動き植物細胞電流化学反応日本語常用漢字こんにちはカタカナ酸塩圧'}
    cps=sorted((wanted&set(cmap))|{ord(c) for c in samples})
    glyphs={'.notdef':TTGlyphPen(None).glyph()}; metrics={'.notdef':(1000,0)}; mapping={}
    for i,cp in enumerate(cps):
        ch=chr(cp); name=f'uni{cp:04X}'; mapping[cp]=name
        if ch.isspace():
            glyphs[name]=TTGlyphPen(None).glyph(); metrics[name]=(500 if cp==32 else 1000,0); continue
        mask=samples[ch] if ch in samples else inferred(ch,face)
        glyphs[name],metrics[name]=outline(mask,ch,ch in samples,face)
        if i and i%1000==0: print(f'{i}/{len(cps)}',flush=True)
    fb=FontBuilder(1000,isTTF=True); fb.setupGlyphOrder(list(glyphs)); fb.setupCharacterMap(mapping)
    fb.setupGlyf(glyphs); fb.setupHorizontalMetrics(metrics); fb.setupHorizontalHeader(ascent=900,descent=-200)
    fb.setupNameTable({'familyName':'SagaWriting','styleName':'Regular','uniqueFontIdentifier':'SagaWriting Prototype 0.1','fullName':'SagaWriting Regular','psName':'SagaWriting-Regular','version':'Version 0.1','licenseDescription':'Derived shapes from Noto Sans CJK under SIL Open Font License 1.1; handwriting samples remain subject to their original rights.','licenseInfoURL':'https://openfontlicense.org/'})
    fb.setupOS2(sTypoAscender=900,sTypoDescender=-200,usWinAscent=950,usWinDescent=200); fb.setupPost(); fb.setupMaxp()
    out.mkdir(parents=True,exist_ok=True); target=out/'SagaWriting-Regular.ttf'; fb.save(target)
    loaded=TTFont(target); assert set(loaded.getBestCmap())==set(mapping)
    empty=[chr(cp) for cp,n in mapping.items() if not chr(cp).isspace() and loaded['glyf'][n].numberOfContours==0]
    report={'source_sha256':hashlib.sha256(Path(pdf).read_bytes()).hexdigest(),'base_sha256':hashlib.sha256(Path(base).read_bytes()).hexdigest(),'direct':meta,'mapped':len(mapping),'inferred':len(mapping)-len(meta),'quick':quick,'empty_outlines':empty,'font_sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
    (out/'coverage.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    preview=Image.new('RGB',(1400,440),'white'); draw=ImageDraw.Draw(preview); f=ImageFont.truetype(str(target),47)
    for i,line in enumerate(['SagaWriting  0123456789','南半球の天体の動き　植物の細胞','電流・電圧・化学反応　日本語','こんにちは　カタカナ　常用漢字']): draw.text((28,20+i*100),line,font=f,fill='black')
    preview.save(out/'preview.png')
    print(json.dumps({k:v for k,v in report.items() if k!='direct'},ensure_ascii=False))
    print('direct:', ''.join(meta))
    if empty: raise SystemExit('Some non-space glyphs are empty; inspect coverage.json.')

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('pdf'); p.add_argument('--base',required=True)
    p.add_argument('--index',type=int,default=0); p.add_argument('--out',type=Path,default=Path('dist'))
    p.add_argument('--quick',action='store_true'); a=p.parse_args()
    build(a.pdf,a.base,a.index,a.out,a.quick)
