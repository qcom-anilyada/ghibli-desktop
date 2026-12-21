"""fit.py IN OUT.jpg [MAXWIDTH]: save IN as a JPEG, downscaled to at most MAXWIDTH (3840) pixels wide.
The colours are left as they are (compare nordify.py, which recolours to the Nord palette)."""
import sys
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
maxw = int(sys.argv[3]) if len(sys.argv) > 3 else 3840
im = Image.open(src).convert('RGB')
if im.width > maxw:
    im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)
im.save(dst, 'JPEG', quality=94)
