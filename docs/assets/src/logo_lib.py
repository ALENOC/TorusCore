# SPDX-License-Identifier: CC-BY-SA-4.0
"""Shapes of the TorusCore logo."""
import math
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
F='/usr/share/fonts/opentype/inter/InterDisplay-%s.otf'
_c={}
def text(s,x,y,size,weight='Bold',track=0.0,anchor='start'):
    """Outlines of a text line, so the logo needs no font on the reader's side. Returns (path, width)."""
    f=_c.setdefault(weight,TTFont(F%weight)); gs=f.getGlyphSet(); cm=f.getBestCmap(); k=size/f['head'].unitsPerEm; h=f['hmtx']
    w=sum(h[cm[ord(c)]][0]*k+track*size for c in s)-track*size; x0=x-(w if anchor=='end' else w/2 if anchor=='middle' else 0); d=[]; cx=x0
    for c in s:
        g=cm[ord(c)]; p=SVGPathPen(gs,ntos=lambda v:('%.2f'%v).rstrip('0').rstrip('.')); gs[g].draw(TransformPen(p,(k,0,0,-k,cx,y))); d.append(p.getCommands()); cx+=h[g][0]*k+track*size
    return ''.join(d),w
