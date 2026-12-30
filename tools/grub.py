# Helpers shared by the phyOS GRUB theme generators: nine-slice pixmaps, menu
# icons, fonts and the progress bar. Loaded after common.py by build.py.
import shutil
import subprocess

from PIL import ImageFont

PIECES = {
    "nw": (0, 0), "n": (1, 0), "ne": (2, 0),
    "w": (0, 1), "c": (1, 1), "e": (2, 1),
    "sw": (0, 2), "s": (1, 2), "se": (2, 2),
}


def slice9(img, out, prefix, cut):
    """Cut img into GRUB's nine pixmap pieces (prefix_nw.png ... prefix_c.png).

    cut is the corner size. The edge and centre pieces are one pixel thick in the
    direction GRUB stretches them, taken from the middle of img.
    """
    w, h = img.size
    mx, my = w // 2, h // 2
    xs = [(0, cut), (mx, mx + 1), (w - cut, w)]
    ys = [(0, cut), (my, my + 1), (h - cut, h)]
    for name, (i, j) in PIECES.items():
        box = (xs[i][0], ys[j][0], xs[i][1], ys[j][1])
        save(img.crop(box), os.path.join(out, "%s_%s.png" % (prefix, name)))


def framed_box(w, h, radius, fill, outline, line_w, glow_rgb=None, glow_r=0,
               brackets=None, pad=None):
    """A rounded box with an optional glow and HUD corner brackets.

    Returns (image, cut) where cut is the corner size to pass to slice9. The box
    content area starts at the corner size, so GRUB keeps text inside the frame.
    """
    if pad is None:
        pad = glow_r * 2 + 4
    W, H = w + 2 * pad, h + 2 * pad
    c = canvas(W, H)
    d = ImageDraw.Draw(c)
    o = pad * SS
    rect = (o, o, o + w * SS, o + h * SS)
    if glow_rgb is not None and glow_r > 0:
        g = canvas(W, H)
        ImageDraw.Draw(g).rounded_rectangle(rect, radius=radius * SS,
                                            outline=glow_rgb + (200,), width=line_w * 2 * SS)
        c.alpha_composite(g.filter(ImageFilter.GaussianBlur(glow_r * SS)))
    d.rounded_rectangle(rect, radius=radius * SS, fill=fill, outline=outline,
                        width=line_w * SS)
    if brackets:
        rgb, length, bw, gap = brackets
        L, G = length * SS, gap * SS
        for (x, y, sx, sy) in ((rect[0], rect[1], 1, 1), (rect[2], rect[1], -1, 1),
                               (rect[0], rect[3], 1, -1), (rect[2], rect[3], -1, -1)):
            x -= sx * G
            y -= sy * G
            d.line((x, y, x + sx * L, y), fill=rgb + (255,), width=bw * SS)
            d.line((x, y, x, y + sy * L), fill=rgb + (255,), width=bw * SS)
    img = finish(c, W, H)
    cut = pad + max(radius, (brackets[1] if brackets else 0)) + 2
    return img, cut


def progress_assets(out, track_rgba, bar_rgb, glow_r=3):
    """Pixmaps for the timeout progress bar: a faint track line and a glowing fill.

    GRUB makes the timeout bar at least as tall as its font, so both images are
    29 pixels tall with the line in the middle row, and only that row is
    stretched. Set the progress_bar height to 29.
    """
    cut = 14
    W, H = 64, 2 * cut + 1
    t = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(t).line((0, cut, W, cut), fill=track_rgba)
    slice9(t, out, "progress_bar", cut)
    c = canvas(W, H)
    ImageDraw.Draw(c).rectangle((0, (cut - 1) * SS, W * SS, (cut + 2) * SS - 1), fill=bar_rgb + (255,))
    c = finish(glow(c, glow_r * SS, 1.6), W, H)
    slice9(c, out, "progress_highlight", cut)
    return H


def icon_canvas(size=32):
    return canvas(size, size), size * SS


def make_icons(out, logo_path, rgb, accent_rgb, size=32):
    """Menu icons for the entry classes grub-mkconfig writes on phyOS."""
    d = os.path.join(out, "icons")
    os.makedirs(d, exist_ok=True)

    logo = tint_logo(logo_path, size - 4, rgb, rgb, 2, 2)
    logo = logo.resize((size, size), Image.LANCZOS)
    for cls in ("phyos", "arch", "gnu-linux", "linux"):
        save(logo, os.path.join(d, cls + ".png"))

    # Windows: four panes
    c, S = icon_canvas(size)
    dr = ImageDraw.Draw(c)
    g, m = 2 * SS, 4 * SS
    half = (S - 2 * m - g) // 2
    for i in range(2):
        for j in range(2):
            x = m + i * (half + g)
            y = m + j * (half + g)
            dr.rectangle((x, y, x + half, y + half), outline=rgb + (255,), width=2 * SS)
    save(finish(c, size, size), os.path.join(d, "windows.png"))

    # firmware settings: a chip with pins
    c, S = icon_canvas(size)
    dr = ImageDraw.Draw(c)
    k = S // 4
    dr.rounded_rectangle((k, k, S - k, S - k), radius=2 * SS, outline=rgb + (255,), width=2 * SS)
    dr.rectangle((S // 2 - 3 * SS, S // 2 - 3 * SS, S // 2 + 3 * SS, S // 2 + 3 * SS),
                 fill=accent_rgb + (255,))
    for t in (0.38, 0.62):
        p = int(S * t)
        dr.line((p, 2 * SS, p, k), fill=rgb + (255,), width=2 * SS)
        dr.line((p, S - k, p, S - 2 * SS), fill=rgb + (255,), width=2 * SS)
        dr.line((2 * SS, p, k, p), fill=rgb + (255,), width=2 * SS)
        dr.line((S - k, p, S - 2 * SS, p), fill=rgb + (255,), width=2 * SS)
    save(finish(c, size, size), os.path.join(d, "efi.png"))

    # anything else: a drive
    c, S = icon_canvas(size)
    dr = ImageDraw.Draw(c)
    dr.rounded_rectangle((3 * SS, 9 * SS, S - 3 * SS, S - 9 * SS), radius=3 * SS,
                         outline=rgb + (255,), width=2 * SS)
    dr.ellipse((S - 10 * SS, S // 2 - 2 * SS, S - 6 * SS, S // 2 + 2 * SS),
               fill=accent_rgb + (255,))
    os_icon = finish(c, size, size)
    for cls in ("os", "submenu", "recovery", "memtest", "unknown"):
        save(os_icon, os.path.join(d, cls + ".png"))


def font(path, size, weight=None):
    f = ImageFont.truetype(path, size)
    if weight is not None:
        try:
            f.set_variation_by_axes([weight])
        except OSError:
            pass
    return f


def make_fonts(out, fonts_dir, specs):
    """specs: list of (ttf file, size, name). Writes <name> <size>.pf2 files.

    The theme refers to each font by "<name> <size>". Only Latin glyphs are kept
    (ASCII, Latin-1 and Latin Extended-A, which covers Turkish) to keep /boot small.
    """
    mkfont = shutil.which("grub-mkfont") or shutil.which("grub2-mkfont")
    if not mkfont:
        raise SystemExit("grub-mkfont not found (install grub)")
    for ttf, size, name in specs:
        dst = os.path.join(out, "%s-%d.pf2" % (name.lower().replace(" ", "-"), size))
        subprocess.run([mkfont, "-s", str(size), "-n", name, "-r", "0x20-0x7E,0xA0-0x17F,0x2022-0x2022",
                        "-o", dst, os.path.join(fonts_dir, ttf)], check=True)
