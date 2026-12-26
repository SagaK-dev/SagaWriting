"""Build a Japanese font with vector-derived unobserved glyphs."""
import argparse, hashlib, json, math, random
from pathlib import Path
import fitz
from PIL import Image, ImageDraw, ImageFont
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from build import extract, outline, page_rgb, ensure_distinct_outputs

REQUIRED = set(range(32,127)) | set(range(0x3041,0x3097)) | set(range(0x30A1,0x30FB)) | {0x3000,0x3001,0x3002,0x30FC,0x2212,0xD7,0xF7,0x2192}
WANTED = REQUIRED | set(range(0x3000,0x3100)) | set(range(0xFF01,0xFFA0)) | set(range(0x4E00,0xA000)) | set(range(0x3400,0x4DC0))

def digest(path):
    with open(path,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def vector_glyph(gs,name,cp,upem):
    pen=TTGlyphPen(gs)
    gs[name].draw(Cu2QuPen(pen,max_err=upem/1000,reverse_direction=True))
    g=pen.glyph()
    if g.isComposite(): raise ValueError('Unexpected CFF composite')
    factor=1000/upem; aw=round(gs[name].width*factor)
    if not g.numberOfContours: return g,(aw,0)
    rng=random.Random(cp); sx,sy=rng.uniform(.95,1),rng.uniform(.96,1.01)
    shear=rng.uniform(.025,.065); phase=rng.uniform(0,2*math.pi)
    pts=[]
    for px,py in g.coordinates:
        x,y=px*factor,py*factor
        pts.append((round(aw/2+(x-aw/2)*sx+shear*(y-350)+6*math.sin(y/190+phase)),round(350+(y-350)*sy+5*math.sin(x/180+phase))))
    g.coordinates=GlyphCoordinates(pts)
    return g,(aw,min(p[0] for p in pts))

def generate(pdf,base,index,out,joyo=None):
    ensure_distinct_outputs((pdf,base,joyo), (out/'SagaWriting-Regular.ttf',out/'coverage.json',out/'preview.png'))
    with fitz.open(pdf) as doc:
        samples,meta=extract(doc); page_rgb.cache_clear()
    source=TTFont(base,fontNumber=index)
    if 'CFF ' not in source: raise ValueError('Use Noto Sans CJK JP CFF OTF/TTC.')
    cmap=source.getBestCmap(); gs=source.getGlyphSet(); face=ImageFont.truetype(str(base),128,index=index)
    cps=sorted((WANTED & cmap.keys()) | {ord(c) for c in samples})
    glyphs={'.notdef':TTGlyphPen(None).glyph()}; metrics={'.notdef':(1000,0)}; mapping={}
    for i,cp in enumerate(cps):
        ch=chr(cp); name=f'uni{cp:04X}'; mapping[cp]=name
        glyphs[name],metrics[name]=outline(samples[ch],ch,True,face) if ch in samples else vector_glyph(gs,cmap[cp],cp,source['head'].unitsPerEm)
        if i and i%5000==0: print(f'{i}/{len(cps)}',flush=True)
    fb=FontBuilder(1000,isTTF=True); fb.setupGlyphOrder(list(glyphs)); fb.setupCharacterMap(mapping); fb.setupGlyf(glyphs); fb.setupHorizontalMetrics(metrics); fb.setupHorizontalHeader(ascent=1000,descent=-300)
    fb.setupNameTable({'familyName':'SagaWriting','styleName':'Regular','uniqueFontIdentifier':'SagaWriting Prototype 0.2','fullName':'SagaWriting Regular','psName':'SagaWriting-Regular','version':'Version 0.2','copyright':'Includes outlines derived from Noto Sans CJK; see original copyright and SIL OFL 1.1.','licenseDescription':'SIL Open Font License 1.1 for Noto-derived outlines; source handwriting rights must be verified.','licenseInfoURL':'https://openfontlicense.org/'})
    fb.setupOS2(sTypoAscender=1000,sTypoDescender=-300,usWinAscent=1100,usWinDescent=350); fb.setupPost(); fb.setupMaxp(); fb.font['head'].created=fb.font['head'].modified=3786912000; fb.font.recalcTimestamp=False
    out.mkdir(parents=True,exist_ok=True); target=out/'SagaWriting-Regular.ttf'; fb.save(target)
    with TTFont(target) as loaded:
        actual=loaded.getBestCmap()
        if set(actual)!=set(mapping): raise ValueError('Saved cmap mismatch')
        empty=[f'U+{cp:04X}' for cp,n in actual.items() if not chr(cp).isspace() and loaded['glyf'][n].numberOfContours==0]
        missing=sorted(REQUIRED-actual.keys()); jr={'status':'NOT_CHECKED','reason':'No independently sourced 2136-character list supplied'}
        if joyo is not None:
            chars=''.join(Path(joyo).read_text(encoding='utf-8-sig').split())
            if len(chars)!=2136 or len(set(chars))!=2136 or any(not (0x3400<=ord(c)<=0x9FFF or 0x20000<=ord(c)<=0x323AF) for c in chars): raise ValueError('Expected 2136 distinct kanji')
            absent=sorted(set(map(ord,chars))-actual.keys()); jr={'status':'PASS' if not absent else 'FAIL','count':2136,'missing':[f'U+{c:04X}' for c in absent],'list_sha256':digest(joyo)}
        report={'version':'0.2','source_sha256':digest(pdf),'base_sha256':digest(base),'font_sha256':digest(target),'mapped':len(actual),'direct_candidate_count':len(meta),'direct_candidates':meta,'vector_inferred':len(actual)-len(meta),'basic_cjk_count':sum(0x4E00<=cp<0xA000 for cp in actual),'extension_a_count':sum(0x3400<=cp<0x4DC0 for cp in actual),'required_missing':[f'U+{cp:04X}' for cp in missing],'empty_outlines':empty,'joyo':jr,'visual_review':'NOT_EXHAUSTIVE','native_os_install':'NOT_RUN'}
    (out/'coverage.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    preview=Image.new('RGB',(1500,590),'white'); draw=ImageDraw.Draw(preview); f=ImageFont.truetype(str(target),53)
    for i,line in enumerate(['SagaWriting 0123456789 ABC abc','南半球の天体の動き　植物の細胞','電流・電圧・化学反応　日本語','こんにちは　カタカナ　常用漢字','鬱　鑑　議　繊　響　藤　橋　機械工学']): draw.text((32,12+i*108),line,font=f,fill='black')
    preview.save(out/'preview.png'); print(json.dumps({k:v for k,v in report.items() if k!='direct_candidates'},ensure_ascii=False),flush=True)
    if empty or missing or jr['status']=='FAIL': raise SystemExit('Coverage validation failed; inspect coverage.json')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('pdf'); p.add_argument('--base',required=True); p.add_argument('--index',type=int,default=0); p.add_argument('--out',type=Path,default=Path('dist')); p.add_argument('--joyo',type=Path)
    a=p.parse_args(); generate(a.pdf,a.base,a.index,a.out,a.joyo)
