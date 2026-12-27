#!/usr/bin/env python3
"""Rebuild the DadIcons font embedded at the top of index.html's <style>.

Each symbol the page prints (▶ ★ ♥ ⤴ ...) is a 24x24 SVG path below. Add one,
run this, and it is swapped into index.html in place. Not part of the served site.
    pip install fonttools brotli skia-pathops && python3 build_icons.py
"""
import re,base64,io
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path
import pathops
heart="M12 20.5C4 15 2.5 11.5 2.5 8.6A5 5 0 0 1 12 6.4a5 5 0 0 1 9.5 2.2c0 2.9-1.5 6.4-9.5 11.9z"
star="M12 2.8l2.9 6 6.6.9-4.8 4.6 1.2 6.6L12 17.7l-5.9 3.2 1.2-6.6L2.5 9.7l6.6-.9z"
# char: (path, stroke width, filled)
I={'ϟ':("M14 2 5 13.5h6L9.5 22 19 10h-6.2z",2,1),'★':(star,2,1),'❐':("M4 8h11v13H4zM7.6 12.6h3.8M7.6 16.6h3.8M8.5 3.2H20v13.3",2.2,0),'▶':("M7 4.5v15l12.5-7.5z",3,1),'▸':("M8 6v12l10-6z",3,1),
'♡':(heart,2.8,0),'♥':(heart,2,1),'⤴':("M12 15V3.5M7.5 7.5 12 3l4.5 4.5M5 12.5V20h14v-7.5",2.8,0),'⬇':("M12 3.5v11M7 10l5 5 5-5M4.5 20.5h15",2.8,0),
'▼':("M5 9l7 7 7-7",3.2,0),'←':("M20 12H4.5M11 5l-7 7 7 7",3.4,0),'→':("M4 12h15.5M13 5l7 7-7 7",3.4,0),'▦':("M4 5.6h16v14.8H4zM4 8h16M4 9.6h16M8 2.6v3M16 2.6v3M8.2 15.2h.1M12 15.2h.1M15.8 15.2h.1",2.2,0),'⏮':("M19 5.5v13L9 12zM5.5 5.5v13",3,1),'⏭':("M5 5.5v13L15 12zM18.5 5.5v13",3,1),
'＋':("M12 5v14M5 12h14",2.8,0),'×':("M6 6l12 12M18 6 6 18",2.8,0),'✕':("M6 6l12 12M18 6 6 18",2.8,0),'✓':("M4.5 12.5l5 5 10-11",3,0)}
g={'.notdef':TTGlyphPen(None).glyph()};cm={};k=1100/24
for n,(c,(d,w,fill)) in enumerate(I.items()):
    a=pathops.Path();parse_path(d,a.getPen())
    s=pathops.Path(a);s.stroke(w,pathops.LineCap.ROUND_CAP,pathops.LineJoin.ROUND_JOIN,4)
    a.convertConicsToQuads();s.convertConicsToQuads()
    o=pathops.op(a,s,pathops.PathOp.UNION) if fill else s
    o.simplify();o.convertConicsToQuads()
    t=TTGlyphPen(None);o.draw(TransformPen(Cu2QuPen(t,1.0,reverse_direction=False),(k,0,0,-k,0,360+12*k)))
    nm='i%d'%n;g[nm]=t.glyph();cm[ord(c)]=nm
f=FontBuilder(1000,isTTF=True);f.setupGlyphOrder(list(g));f.setupCharacterMap(cm,uvs=[(c,0xFE0E,None) for c in cm]);f.setupGlyf(g)
f.setupHorizontalMetrics({n:(1100,getattr(g[n],'xMin',0) or 0) for n in g});f.setupHorizontalHeader(ascent=800,descent=-200)
f.setupNameTable({'familyName':'DadIcons','styleName':'Regular'});f.setupOS2(sTypoAscender=800,sTypoDescender=-200,usWinAscent=1000,usWinDescent=300);f.setupPost(keepGlyphNames=False)
f.font.flavor='woff2';o=io.BytesIO();f.save(o)
b=base64.b64encode(o.getvalue()).decode()
h=open('index.html',encoding='utf-8').read()
h,n=re.subn(r'(data:font/woff2;base64,)[^)]*',lambda m:m.group(1)+b,h)
assert n==1,n
open('index.html','w',encoding='utf-8').write(h);print(len(I),'icons,',len(b),'bytes')
