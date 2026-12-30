# GRUB theme "horizon": a neon grid floor running toward a striped sun with the
# phyOS logo cut out of it, the still frame of the Plymouth theme of the same name.
NAME = "horizon"
MAGENTA = hex_rgb("#ff2fd0")
CYAN = hex_rgb("#35e6ff")
GOLD = hex_rgb("#ffd36e")
HOT = hex_rgb("#ff2f8e")
HORIZON = 0.80  # horizon height as a share of the screen (theme.txt uses 80% too)
SUN_R = 170


def sun(logo_path, R):
    halo = 60
    sw, sh, cyy = 2 * (R + halo), R + halo, R + halo
    c = canvas(sw, sh)
    yy, xx = np.mgrid[0:sh * SS, 0:sw * SS].astype(np.float32) / SS
    dist = np.sqrt((xx - sw / 2) ** 2 + (yy - cyy) ** 2)
    disc = np.clip(R - dist + 0.5, 0, 1)
    t = np.clip((yy - (cyy - R)) / (R * 1.1), 0, 1)
    col = np.array(GOLD, np.float32) * (1 - t[..., None]) + np.array(HOT, np.float32) * t[..., None]
    top = cyy - R * 0.4
    rel = (yy - top) / (R * 0.4)
    stripes = np.ones_like(yy)
    period = 20.0 * R / 255
    phase = ((yy - top) % period) / period
    thick = np.clip(0.1 + rel * 0.5, 0, 0.65)
    stripes[(rel > 0) & (phase < thick)] = 0
    alpha = disc * stripes
    logo = Image.open(logo_path).convert("RGBA")
    logo = logo.crop(logo.getbbox())
    ls = 132 * R / 255 * SS / max(logo.size)
    logo = logo.resize((round(logo.size[0] * ls), round(logo.size[1] * ls)), Image.LANCZOS)
    la = np.zeros_like(alpha)
    lx = int(sw * SS / 2 - logo.size[0] / 2)
    ly = int((cyy - R * 0.66) * SS - logo.size[1] / 2)
    la[ly:ly + logo.size[1], lx:lx + logo.size[0]] = np.asarray(logo)[..., 3] / 255
    alpha = alpha * (1 - la * 0.88)
    body = np.zeros((sh * SS, sw * SS, 4), np.float32)
    body[..., :3] = col
    body[..., 3] = alpha * 255
    halo_img = Image.fromarray(np.dstack([
        np.full(alpha.shape, MAGENTA[0], np.uint8), np.full(alpha.shape, MAGENTA[1], np.uint8),
        np.full(alpha.shape, MAGENTA[2], np.uint8), (disc * 150).astype(np.uint8)]))
    c.alpha_composite(halo_img.filter(ImageFilter.GaussianBlur(24 * SS)))
    c.alpha_composite(Image.fromarray(body.astype(np.uint8)))
    arr = np.asarray(c).copy()
    arr[cyy * SS:, :, 3] = 0
    return finish(Image.fromarray(arr), sw, sh)


def wordmark(fonts_dir, text, size):
    f = font(os.path.join(fonts_dir, "Orbitron.ttf"), size * SS, 800)
    box = f.getbbox(text)
    tw, th = box[2] - box[0], box[3] - box[1]
    pad = 30 * SS
    W, H = tw + 2 * pad, th + 2 * pad
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).text((pad - box[0], pad - box[1]), text, font=f, fill=255)
    m = np.asarray(mask).astype(np.float32) / 255
    t = np.clip((np.arange(H)[:, None] - pad) / th, 0, 1)
    rgb = np.array(GOLD, np.float32) * (1 - t[..., None]) + np.array(HOT, np.float32) * t[..., None]
    rgb = rgb * np.ones((1, W, 1), np.float32)
    txt = Image.fromarray(np.dstack([rgb, m * 255]).astype(np.uint8))
    g = Image.fromarray(np.dstack([np.broadcast_to(np.array(MAGENTA, np.uint8), (H, W, 3)),
                                   (m * 200).astype(np.uint8)]))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(g.filter(ImageFilter.GaussianBlur(10 * SS)))
    out.alpha_composite(txt)
    return out.resize((W // SS, H // SS), Image.LANCZOS)


def make(out, logo_path, fonts_dir):
    w, h = 1920, 1080
    hy = int(h * HORIZON)
    y = np.arange(h, dtype=np.float32)[:, None]
    sky_t = np.clip(y / hy, 0, 1) ** 2.2
    sky = (np.array((3, 1, 10), np.float32) * (1 - sky_t[..., None])
           + np.array((46, 6, 64), np.float32) * sky_t[..., None])
    floor_t = np.clip((y - hy) / (h - hy), 0, 1) ** 0.6
    floor = (np.array((26, 3, 36), np.float32) * (1 - floor_t[..., None])
             + np.array((2, 0, 6), np.float32) * floor_t[..., None])
    rgb = np.where((y < hy)[..., None], sky, floor) * np.ones((1, w, 1), np.float32)
    haze = np.exp(-((y - hy) / 34) ** 2)
    rgb += haze[..., None] * np.array((150, 20, 120), np.float32) * 0.45
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

    rng = np.random.default_rng(11)
    st = ImageDraw.Draw(img)
    for _ in range(170):
        sx, sy = rng.uniform(0, w), rng.uniform(0, hy * 0.9)
        b = int(rng.uniform(60, 200))
        r = rng.uniform(0.6, 1.3)
        st.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(b, b, min(255, b + 40), 255))

    s = sun(logo_path, SUN_R)
    img.alpha_composite(s, ((w - s.size[0]) // 2, hy - s.size[1]))

    # floor grid: lines converging on the centre of the horizon, and cross lines
    over = canvas(w, h)
    d = ImageDraw.Draw(over)
    vx, vy = w / 2 * SS, hy * SS
    for i in range(-26, 27):
        xb = (w / 2 + i * 150) * SS
        d.line((vx, vy, xb, h * SS), fill=MAGENTA + (150,), width=2 * SS)
    for k in range(1, 9):
        z = k ** 1.9
        yl = vy + (h * SS - vy) * z / 8 ** 1.9
        d.line((0, yl, w * SS, yl), fill=MAGENTA + (150,), width=2 * SS)
    arr = np.asarray(over).astype(np.float32)
    yy = np.arange(h * SS, dtype=np.float32)[:, None]
    arr[..., 3] *= np.clip((yy - vy) / ((h * SS - vy) * 0.6), 0, 1) ** 1.2
    over = Image.fromarray(arr.astype(np.uint8))
    d = ImageDraw.Draw(over)
    d.line((0, vy, w * SS, vy), fill=CYAN + (200,), width=2 * SS)
    img.alpha_composite(finish(glow(over, 4 * SS, 1.1), w, h))

    wm = wordmark(fonts_dir, "phyOS", 64)
    img.alpha_composite(wm, ((w - wm.size[0]) // 2, round(h * 0.13 - wm.size[1] / 2)))
    dither_save_rgb(np.asarray(img.convert("RGB")).astype(np.float32),
                    os.path.join(out, "background.png"))

    sel, cut = framed_box(300, 44, 6, (60, 6, 70, 150), MAGENTA + (235,), 2, MAGENTA, 3,
                          brackets=(CYAN, 10, 2, 4), pad=6)
    slice9(sel, out, "select", cut)
    # the timeout bar runs along the horizon line: no track, a white-hot fill
    progress_assets(out, (0, 0, 0, 0), (245, 250, 255))
    make_icons(out, logo_path, (255, 233, 247), CYAN)
    make_fonts(out, fonts_dir, [
        ("Orbitron.ttf", 21, "phyOS Horizon Menu"),
        ("Rajdhani-Medium.ttf", 20, "phyOS Horizon Label"),
        ("ShareTechMono-Regular.ttf", 18, "phyOS Horizon Mono"),
    ])


THEME = """
# phyOS Horizon GRUB theme. Generated by tools/build.py; edit tools/horizon.py.
title-text: ""
desktop-image: "background.png"
desktop-image-scale-method: "crop"
desktop-color: "#030110"
terminal-font: "phyOS Horizon Mono Regular 18"
terminal-left: "0"
terminal-top: "0"
terminal-width: "100%"
terminal-height: "100%"
terminal-border: "0"

+ boot_menu {
  left = 29%
  top = 25%
  width = 42%
  height = 36%
  item_font = "phyOS Horizon Menu Regular 21"
  item_color = "#a98bbf"
  selected_item_font = "phyOS Horizon Menu Regular 21"
  selected_item_color = "#ffe9f7"
  icon_width = 26
  icon_height = 26
  item_icon_space = 18
  item_height = 38
  item_padding = 0
  item_spacing = 24
  selected_item_pixmap_style = "select_*.png"
  scrollbar = false
}

+ progress_bar {
  id = "__timeout__"
  left = 20%
  top = 80%-14
  width = 60%
  height = 29
  show_text = false
  highlight_overlay = true
  bar_style = "progress_bar_*.png"
  highlight_style = "progress_highlight_*.png"
}

+ label {
  id = "__timeout__"
  left = 0
  top = 82%
  width = 100%
  align = "center"
  font = "phyOS Horizon Label Regular 20"
  color = "#7fe9ff"
  text = "Booting in %d s"
}

+ label {
  left = 0
  top = 95%
  width = 100%
  align = "center"
  font = "phyOS Horizon Label Regular 20"
  color = "#c9a3dd"
  text = "ENTER  boot      E  edit      C  console"
}
"""
