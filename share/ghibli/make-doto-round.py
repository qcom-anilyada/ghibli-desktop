#!/usr/bin/python3 -I
"""make-doto-round.py Doto.ttf OUTDIR -> DotoRound-Bold.ttf + DotoRound-Regular.ttf

Doto is a variable font with a ROND (roundness) axis; conky can't pick variable axes,
so we cut two static, fully-rounded instances named "Doto Round". (OFL allows this:
Doto has no Reserved Font Name.)"""
import os, sys
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

src, out = sys.argv[1], sys.argv[2]
for wght, style in ((700, 'Bold'), (500, 'Regular')):
    s = instantiateVariableFont(TTFont(src), {'ROND': 100, 'wght': wght})
    n = s['name']
    for rec in list(n.names):
        if rec.nameID in (16, 17, 21, 22, 25):
            n.removeNames(nameID=rec.nameID)
    n.setName('Doto Round', 1, 3, 1, 0x409)
    n.setName(style, 2, 3, 1, 0x409)
    n.setName(f'Doto Round {style}', 4, 3, 1, 0x409)
    n.setName(f'DotoRound-{style}', 6, 3, 1, 0x409)
    n.setName(f'DotoRound-{style};1', 3, 3, 1, 0x409)
    if 'STAT' in s:
        del s['STAT']
    s['OS/2'].usWeightClass = wght
    s.save(os.path.join(out, f'DotoRound-{style}.ttf'))
