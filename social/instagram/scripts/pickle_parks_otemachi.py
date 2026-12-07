from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os

W, H = 1080, 1350
PAPER = (243, 238, 229)
INK = (42, 41, 38)
SUB = (120, 114, 104)
SLATE = (58, 72, 80)
SAGE = (122, 136, 112)
SAND = (217, 205, 184)
WHITE = (255, 255, 255)

F = "/home/claude/otemachi/fonts/"
N = "/usr/share/fonts/opentype/noto/"
def pf(s, w=400, it=False):
    f = ImageFont.truetype(F + ("PlayfairDisplay-Italic[wght].ttf" if it else "PlayfairDisplay[wght].ttf"), s)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
def serif(s, wt="Regular"): return ImageFont.truetype(N + f"NotoSerifCJK-{wt}.ttc", s, index=0)
def sans(s, wt="Regular"): return ImageFont.truetype(N + f"NotoSansCJK-{wt}.ttc", s, index=0)
def inter(s, wt="Medium"): return ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{wt}.otf", s)

P1 = Image.open("/mnt/user-data/uploads/3f9ef3a5-image.png").convert("RGB")  # empty court
P2 = Image.open("/mnt/user-data/uploads/b69a5c9a-image.png").convert("RGB")  # play

def crop(img, w, h, cx=0.5, cy=0.5, zoom=1.0):
    iw, ih = img.size
    s = max(w / iw, h / ih) * zoom
    r = img.resize((round(iw * s), round(ih * s)), Image.LANCZOS)
    x = int((r.width - w) * cx); y = int((r.height - h) * cy)
    return r.crop((x, y, x + w, y + h))

def warm(img, a=0.06):
    ov = Image.new("RGB", img.size, (240, 225, 200))
    return Image.blend(img, ov, a)

def spaced(d, xy, text, font, fill, sp=4, anchor="l"):
    x, y = xy
    tw = sum(d.textlength(c, font=font) for c in text) + sp * (len(text) - 1)
    if anchor == "r": x -= tw
    if anchor == "m": x -= tw / 2
    for c in text:
        d.text((x, y), c, font=font, fill=fill)
        x += d.textlength(c, font=font) + sp
    return tw

def folio(d, n, dark=False):
    c = (235, 230, 220) if dark else SUB
    spaced(d, (72, 1280), "PICKLEBALL TOKYO", inter(15, "Medium"), c, 4)
    spaced(d, (W - 72, 1280), f"ISSUE 21 — {n:02d}", inter(15, "Medium"), c, 4, anchor="r")

def grad(img, y0, y1, alpha_max=170, up=False):
    # smooth dark gradient between y0..y1
    ov = Image.new("L", img.size, 0)
    od = ImageDraw.Draw(ov)
    for y in range(y0, y1):
        t = (y - y0) / max(1, (y1 - y0))
        if up: t = 1 - t
        od.line([(0, y), (W, y)], fill=int(alpha_max * (t ** 1.6)))
    black = Image.new("RGB", img.size, (20, 20, 18))
    return Image.composite(black, img, ov)

def credit(d, xy, dark=False, anchor="l"):
    spaced(d, xy, "PHOTO: PICKLE PARKS", inter(12, "Medium"), (230, 225, 215) if dark else SUB, 3, anchor)

out = "/home/claude/otemachi/out"; os.makedirs(out, exist_ok=True)

# 1 COVER
im = warm(crop(P1, W, H, cx=0.5, cy=0.5))
im = grad(im, 0, 320, 175, up=True)
im = grad(im, 700, H, 250)
d = ImageDraw.Draw(im)
spaced(d, (72, 70), "PICKLEBALL TOKYO", inter(22, "SemiBold"), WHITE, 8)
spaced(d, (W - 72, 74), "ISSUE 21 · NEW OPENING", inter(16, "Medium"), (240, 236, 228), 4, anchor="r")
d.line([(72, 118), (W - 72, 118)], fill=(240, 236, 228), width=1)
spaced(d, (78, 944), "NEW OPEN  12/5", inter(18, "SemiBold"), (235, 230, 220), 6)
d.text((74, 1004), "Pickle Parks Court", font=pf(62, 500), fill=WHITE)
d.text((68, 1066), "Otemachi", font=pf(128, 400, True), fill=WHITE)
d.text((76, 1232), "一人でも、仲間とも。", font=serif(40, "Medium"), fill=WHITE)
credit(d, (W - 72, 1300), True, "r")
im.save(f"{out}/01.jpg", quality=93)

# 2 NEW OPENING (paper)
im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
spaced(d, (72, 80), "NEW OPENING", inter(18, "SemiBold"), SAGE, 6)
d.text((72, 112), "12/5", font=pf(96, 400), fill=INK)
dw = d.textlength("12/5", font=pf(96, 400))
d.text((72 + dw + 18, 150), "（土）", font=serif(34, "Regular"), fill=INK)
spaced(d, (72 + dw + 28, 198), "2026", inter(16, "Medium"), SUB, 5)
d.text((72, 260), "大手町駅直結の、", font=serif(60, "Medium"), fill=INK)
d.text((72, 345), "新しいコート。", font=serif(60, "Medium"), fill=INK)
ph = warm(crop(P2, W - 144, 520, cx=0.5, cy=0.55)); im.paste(ph, (72, 470))
credit(d, (W - 72, 1002), False, "r")
body = ["東京サンケイビルの地下2階、吹き抜けのガーデンに",
        "屋外の正規サイズコートが1面。朝7時から夜23時まで、",
        "一人でも、仲間とも気軽に打てる都心の新拠点です。"]
for i, t in enumerate(body):
    d.text((72, 1050 + i * 54), t, font=sans(29, "Regular"), fill=INK)
folio(d, 2)
im.save(f"{out}/02.jpg", quality=93)

# 3 HOURS (full photo + vertical text)
im = warm(crop(P1, W, H, cx=0.0, cy=0.5, zoom=1.0), 0.08)
im = grad(im, 640, H, 225)
d = ImageDraw.Draw(im)
# right-side soft panel for vertical text
panel = Image.new("RGB", (150, 520), PAPER)
im.paste(panel, (W - 72 - 150, 110))
vt = "朝から、夜まで。"
f = serif(44, "Medium")
x = W - 72 - 75 - 22; y = 165
for c in vt:
    if c in "、。":
        d.text((x + 26, y - 22), c, font=f, fill=INK)
    else:
        d.text((x, y), c, font=f, fill=INK)
    y += 56 if c not in "、。" else 34
d.text((72, 1030), "7:00 – 23:00", font=pf(118, 500), fill=WHITE)
d.text((78, 1180), "出勤前も、仕事帰りも。", font=serif(36, "Regular"), fill=WHITE)
folio(d, 3, True)
credit(d, (W - 72, 1236), True, "r")
im.save(f"{out}/03.jpg", quality=93)

# 4 TWO WAYS TO PLAY
im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
ph = warm(crop(P2, W, 470, cx=0.5, cy=0.72, zoom=1.25)); im.paste(ph, (0, 0))
credit(d, (W - 40, 440), True, "r")
d.text((72, 520), "Two ways to play", font=pf(70, 400, True), fill=INK)
d.line([(72, 625), (W - 72, 625)], fill=SAND, width=2)
def item(y, no, en, ja, lines):
    d.text((72, y - 6), no, font=pf(52, 400), fill=SAGE)
    spaced(d, (180, y), en, inter(18, "SemiBold"), SUB, 5)
    d.text((180, y + 34), ja, font=serif(40, "Medium"), fill=INK)
    for i, t in enumerate(lines):
        d.text((180, y + 102 + i * 46), t, font=sans(27), fill=INK)
item(670, "01", "RENTAL COURT", "仲間と、コートを貸切で。",
     ["同僚や友人と、正規サイズの1面をまるごと。", "パドルのレンタルもあります。"])
d.line([(180, 905), (W - 72, 905)], fill=SAND, width=1)
item(945, "02", "PICKLE PARKS SESSION", "一人でも参加できるレッスン。",
     ["超初級・初級・初中級のレベル別（順次開始予定）。", "インストラクター付き、パドルとボールも込み。"])
folio(d, 4)
im.save(f"{out}/04.jpg", quality=93)

# 5 MENU
im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
d.rectangle([60, 60, W - 60, H - 110], outline=INK, width=2)
d.rectangle([72, 72, W - 72, H - 122], outline=INK, width=1)
spaced(d, (W / 2, 140), "— MENU —", inter(18, "SemiBold"), SUB, 8, "m")
t = "Court & Session"; f = pf(76, 400, True)
d.text(((W - d.textlength(t, font=f)) / 2, 180), t, font=f, fill=INK)
def row(y, l1, l2, price, unit):
    d.text((130, y), l1, font=serif(36, "Medium"), fill=INK)
    if l2: d.text((130, y + 52), l2, font=sans(24), fill=SUB)
    pw = d.textlength(price, font=pf(46, 500)); uw = d.textlength(unit, font=sans(22))
    px = W - 130 - uw - 8 - pw
    d.text((px, y - 6), price, font=pf(46, 500), fill=INK)
    d.text((W - 130 - uw, y + 16), unit, font=sans(22), fill=SUB)
    lx0 = 130 + d.textlength(l1, font=serif(36, "Medium")) + 20
    for x in range(int(lx0), int(px - 20), 14):
        d.ellipse([x, y + 30, x + 3, y + 33], fill=SAND)
spaced(d, (130, 330), "RENTAL COURT", inter(18, "SemiBold"), SAGE, 6)
row(380, "平日 デイ", "7:00 – 18:00", "¥6,000", "/ 1時間")
row(500, "平日 ナイト", "18:00 – 23:00", "¥8,000", "/ 1時間")
row(620, "土日祝", "7:00 – 23:00", "¥9,000", "/ 1時間")
row(740, "パドルレンタル", "ボール1個付き", "¥800", "/ 1本")
d.line([(130, 860), (W - 130, 860)], fill=SAND, width=1)
spaced(d, (130, 900), "PICKLE PARKS SESSION", inter(18, "SemiBold"), SAGE, 6)
row(950, "レベル別レッスン", "パドル・ボールのレンタル付き", "¥4,000", "/ 1回")
t = "すべて事前予約・事前決済制"; f = sans(24)
d.text(((W - d.textlength(t, font=f)) / 2, 1120), t, font=f, fill=SUB)
folio(d, 5)
im.save(f"{out}/05.jpg", quality=93)

# 6 HOW TO GET THERE (original route diagram)
im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
spaced(d, (72, 80), "HOW TO GET THERE", inter(18, "SemiBold"), SAGE, 6)
d.text((72, 115), "改札を出たら、", font=serif(58, "Medium"), fill=INK)
d.text((72, 195), "そのままコートへ。", font=serif(58, "Medium"), fill=INK)
# route line
x = 200; ys = [380, 600, 820, 1040]
d.line([(x, ys[0]), (x, ys[-1])], fill=SLATE, width=6)
for i in range(ys[0], ys[-1], 26):
    pass
labels = [("STATION", "大手町駅", "丸ノ内線・東西線・千代田線・半蔵門線・三田線"),
          ("EXIT", "E1・A4出口", "東京サンケイビルに直結"),
          ("B2F", "東京サンケイビル 地下2階", "館内を抜けて、ガーデンへ"),
          ("COURT", "Pickle Parks Court", "屋外・正規サイズ1面")]
for i, (y, (en, ja, sub)) in enumerate(zip(ys, labels)):
    last = i == len(ys) - 1
    r = 26 if last else 18
    if last:
        d.ellipse([x - r, y - r, x + r, y + r], fill=SAGE)
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=PAPER)
    else:
        d.ellipse([x - r, y - r, x + r, y + r], fill=PAPER, outline=SLATE, width=6)
    spaced(d, (x - 128, y - 10), en, inter(15, "SemiBold"), SUB, 3)
    d.text((x + 60, y - 40), ja, font=(pf(46, 500, True) if last else serif(40, "Medium")), fill=INK)
    d.text((x + 62, y + 18), sub, font=sans(24), fill=SUB)
# connector label
d.text((x + 24, 700), "直結", font=serif(26, "Regular"), fill=SAGE)
# small court icon near court
cw, ch = 140, 66
cx0 = int(x + 60 + d.textlength("Pickle Parks Court", font=pf(46, 500, True)) + 36); cy0 = ys[-1] - 28
d.rectangle([cx0, cy0, cx0 + cw, cy0 + ch], fill=SLATE)
ix0, iy0, ix1, iy1 = cx0 + 10, cy0 + 10, cx0 + cw - 10, cy0 + ch - 10
d.rectangle([ix0, iy0, ix1, iy1], outline=PAPER, width=2)
mx = (ix0 + ix1) / 2; k = (ix1 - ix0) * 7 / 44; my = (iy0 + iy1) / 2
d.line([(mx - k, iy0), (mx - k, iy1)], fill=PAPER, width=2)
d.line([(mx + k, iy0), (mx + k, iy1)], fill=PAPER, width=2)
d.line([(ix0, my), (mx - k, my)], fill=PAPER, width=2)
d.line([(mx + k, my), (ix1, my)], fill=PAPER, width=2)
d.line([(mx, cy0 + 3), (mx, cy0 + ch - 3)], fill=SAND, width=3)
d.line([(72, 1130), (W - 72, 1130)], fill=SAND, width=1)
d.text((72, 1160), "東京都千代田区大手町1-7-2 東京サンケイビル B2F ガーデン", font=sans(24), fill=INK)
d.text((72, 1202), "JR東京駅 丸の内北口からは徒歩約7分", font=sans(24), fill=SUB)
folio(d, 6)
im.save(f"{out}/06.jpg", quality=93)

# 7 CLOSING
im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
ph = warm(crop(P1, W - 144, 580, cx=0.5, cy=0.62, zoom=1.15)); im.paste(ph, (72, 72))
credit(d, (W - 72, 664), False, "r")
t = "See you in Otemachi."; f = pf(74, 400, True)
d.text(((W - d.textlength(t, font=f)) / 2, 715), t, font=f, fill=INK)
t = "仕事帰りは、大手町で打とう。"; f = serif(42, "Medium")
d.text(((W - d.textlength(t, font=f)) / 2, 828), t, font=f, fill=INK)
d.line([(W / 2 - 40, 918), (W / 2 + 40, 918)], fill=SAGE, width=2)
for i, (a, b) in enumerate([("RESERVE", "pickle.xparks.jp"), ("INSTAGRAM", "@pickle__parks")]):
    y = 950 + i * 58
    spaced(d, (W / 2 - 30, y + 8), a, inter(16, "SemiBold"), SUB, 4, "r")
    d.text((W / 2 + 10, y), b, font=inter(30, "Medium"), fill=INK)
d.line([(72, 1100), (W - 72, 1100)], fill=SAND, width=1)
spaced(d, (72, 1132), "EDITOR'S NOTE", inter(15, "SemiBold"), SAGE, 5)
d.text((72, 1160), "東京・神奈川・千葉・埼玉のピックルボールコートをまとめています。", font=sans(23), fill=SUB)
d.text((72, 1198), "ほかのコートは pickleball-tokyo.com と @pickleballtokyo で。", font=sans(23), fill=SUB)
folio(d, 7)
im.save(f"{out}/07.jpg", quality=93)

# contact sheet
sheet = Image.new("RGB", (W * 4 // 3 + 40, H * 2 // 3 + 20), (200, 200, 200))
for i in range(7):
    t = Image.open(f"{out}/{i+1:02d}.jpg").resize((W // 3, H // 3))
    sheet.paste(t, (10 + (i % 4) * (W // 3 + 5), 5 + (i // 4) * (H // 3 + 5)))
sheet.save(f"{out}/sheet.jpg", quality=85)
