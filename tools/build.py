# usage: build.py THEME OUTDIR
# Writes the theme's images, fonts and theme.txt into OUTDIR. Needs Python 3 with
# Pillow and NumPy, and grub-mkfont.
import os, sys
here = os.path.dirname(os.path.abspath(__file__))
theme, out = sys.argv[1], sys.argv[2]
code = "\n".join(open(os.path.join(here, f)).read()
                 for f in ("common.py", "grub.py", theme + ".py"))
ns = {"__name__": "theme"}
exec(compile(code, theme + ".py", "exec"), ns)
os.makedirs(out, exist_ok=True)
ns["make"](out, os.path.join(here, "phyos-logo.png"), os.path.join(here, "fonts"))
with open(os.path.join(out, "theme.txt"), "w") as f:
    f.write(ns["THEME"].lstrip("\n"))
