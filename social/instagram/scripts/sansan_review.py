# 投稿20「Sansanピックルボールコート池袋」旅行雑誌風レビュー（9枚、1080×1350）
# 写真：運営者が撮影（2026年）。人が写っていた屋内・入口の写真は、AIで人を消したうえで、
#       消した跡（ネットや線のゆがみ）が出た部分を切り落として使う。屋上は人のいない写真だけを使う。
#       更衣室・ロッカーの写真は使わない。
# 事実は公式サイトで確認（2026-12-05）：
#   https://sansan-pickleball.com/ ・ /pricing/ ・ /facilities/
#   コンセプト「Where New Meets」：Sansanプレスリリース https://prtimes.jp/main/html/rd/p/000000853.000049627.html
# 使い方：python3 sansan_review.py 写真フォルダ 英字フォントフォルダ 出力先フォルダ
#   写真：3101_c 3094_c 3119 3114 3116 3096 3128 3107（.jpg）
#   フォント：Google Fonts の DM Serif Display（通常・イタリック）、Inter、Caveat、Klee One
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageEnhance
import os, sys, random, math

SRC = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/src'
FD = sys.argv[2] if len(sys.argv) > 2 else '/home/claude/work/fonts'
OUT = sys.argv[3] if len(sys.argv) > 3 else '/home/claude/ig-sansan'
SITE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../..'))
os.makedirs(OUT, exist_ok=True)
W, H = 1080, 1350; N = 7
random.seed(20)
PAPER = (244, 237, 224); INK = (38, 32, 27); BROWN = (120, 98, 78); TERRA = (192, 86, 52)
COURT = (24, 98, 186); LIME = (205, 226, 60); WHITE = (255, 255, 255); CREAM = (252, 248, 240)
CJK = '/usr/share/fonts/opentype/noto/NotoSansCJK-%s.ttc'
SERIF = '/usr/share/fonts/opentype/noto/NotoSerifCJK-%s.ttc'


def jp(w, s): return ImageFont.truetype(CJK % w, s, index=0)
def mincho(w, s): return ImageFont.truetype(SERIF % w, s, index=0)
def dm(s, italic=False): return ImageFont.truetype(os.path.join(FD, 'DMSerifDisplay-%s.ttf' % ('Italic' if italic else 'Regular')), s)
def hand(s, w=600):
    f = ImageFont.truetype(os.path.join(FD, 'Caveat%5Bwght%5D.ttf'), s); f.set_variation_by_axes([w]); return f
def klee(s): return ImageFont.truetype(os.path.join(FD, 'KleeOne-SemiBold.ttf'), s)
def inter(s, w=500):
    f = ImageFont.truetype(os.path.join(FD, 'Inter%5Bopsz,wght%5D.ttf'), s); f.set_variation_by_axes([min(32, max(14, s)), w]); return f


def T(d, xy, s, f, c, a='la'): d.text(xy, s, font=f, fill=c, anchor=a)


def tracked(d, xy, s, f, c, sp=4, a='l'):
    w = sum(d.textlength(ch, font=f) + sp for ch in s) - sp
    x = xy[0] - (w / 2 if a == 'm' else w if a == 'r' else 0)
    for ch in s:
        d.text((x, xy[1]), ch, font=f, fill=c, anchor='ls'); x += d.textlength(ch, font=f) + sp


def paper():
    """紙の地（ごく弱いざらつき）"""
    im = Image.new('RGB', (W, H), PAPER)
    n = Image.effect_noise((W, H), 18).convert('L').point(lambda v: 128 + (v - 128) // 3)
    return ImageChops.overlay(im, Image.merge('RGB', (n, n, n)))


BR = {'3094_wide.jpg': 1.0, '3128.jpg': 1.30, '3096.jpg': 1.08, 'lounge2.jpg': 1.08, '_lounge_warm.jpg': 1.0}


def crop(name, w, h, cx=0.5, cy=0.5, zoom=1.0):
    ph = Image.open(os.path.join(SRC, name)).convert('RGB')
    if not name.startswith('off_'):
        ph = ImageEnhance.Brightness(ph).enhance(BR.get(name, 1.14)); ph = ImageEnhance.Color(ph).enhance(1.10)
    r = max(w / ph.width, h / ph.height) * zoom
    ph = ph.resize((int(ph.width * r) + 1, int(ph.height * r) + 1), Image.LANCZOS)
    ox, oy = int((ph.width - w) * cx), int((ph.height - h) * cy)
    return ph.crop((ox, oy, ox + w, oy + h))


def shade(im, y0, y1, a0, a1, col=(0, 0, 0), p=1.3):
    h = y1 - y0; g = Image.new('L', (1, h))
    for y in range(h): g.putpixel((0, y), int(a0 + (a1 - a0) * (y / h) ** p))
    im.paste(Image.new('RGB', (W, h), col), (0, y0), g.resize((W, h)))


def print_photo(im, photo, w, h, cx, cy, angle=0, border=22, bottom=None, pcx=0.5, pcy=0.5, zoom=1.0, caption=None):
    """白ふちのプリント写真を、影つきで少し傾けて置く。cx, cy は置く中心"""
    bottom = border if bottom is None else bottom
    card = Image.new('RGB', (w + border * 2, h + border + bottom), CREAM)
    card.paste(crop(photo, w, h, pcx, pcy, zoom), (border, border))
    if caption:
        T(ImageDraw.Draw(card), (border + 6, h + border + bottom * 0.62), caption, hand(46), INK, 'lm')
    card = card.convert('RGBA').rotate(angle, resample=Image.BICUBIC, expand=True)
    a = card.getchannel('A')
    sh = Image.new('RGBA', card.size, (40, 28, 18, 0)); sh.putalpha(a.point(lambda v: int(v * 0.42)))
    sh = sh.filter(ImageFilter.GaussianBlur(16))
    x, y = int(cx - card.width / 2), int(cy - card.height / 2)
    im.paste(sh, (x + 10, y + 18), sh); im.paste(card, (x, y), card)


def tape(im, cx, cy, w=150, h=46, angle=0):
    t = Image.new('RGBA', (w, h), (236, 224, 196, 200))
    t = t.rotate(angle, resample=Image.BICUBIC, expand=True)
    im.paste(t, (int(cx - t.width / 2), int(cy - t.height / 2)), t)


def stamp(im, cx, cy, r, lines, col=TERRA, angle=-12):
    """丸いスタンプ（少しかすれさせる）"""
    s = r * 2 + 20
    lay = Image.new('L', (s, s), 0); d = ImageDraw.Draw(lay); c = s / 2
    d.ellipse((c - r, c - r, c + r, c + r), outline=255, width=6)
    d.ellipse((c - r + 14, c - r + 14, c + r - 14, c + r - 14), outline=255, width=2)
    y = c - (len(lines) - 1) * r * 0.2
    for i, (t, f) in enumerate(lines):
        tracked(d, (c, y + f.size * 0.36), t, f, 255, sp=3, a='m'); y += r * 0.4
    lay = lay.rotate(angle, resample=Image.BICUBIC)
    grit = Image.effect_noise((s, s), 90).convert('L').point(lambda v: 255 if v > 70 else 120)
    lay = ImageChops.multiply(lay, grit).point(lambda v: int(v * 0.85))
    im.paste(Image.new('RGB', (s, s), col), (int(cx - c), int(cy - c)), lay)



def shadow_text(im, items, blur=10, alpha=150, col=(6, 30, 70)):
    """写真の上の白文字に、やわらかい影をつける。items = [(xy, 文字, フォント, アンカー), ...]"""
    lay = Image.new('L', im.size, 0); ld = ImageDraw.Draw(lay)
    for xy, t, f, a in items: ld.text(xy, t, font=f, fill=255, anchor=a)
    sh = lay.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: min(255, int(v * alpha / 100)))
    im.paste(Image.new('RGB', im.size, col), (0, 0), sh)
    d = ImageDraw.Draw(im)
    for xy, t, f, a in items: d.text(xy, t, font=f, fill=WHITE, anchor=a)


def folio(d, page, c=BROWN):
    tracked(d, (70, H - 46), 'PICKLEBALL TOKYO', inter(19, 600), c, sp=3)
    tracked(d, (W - 70, H - 46), f'IKEBUKURO TRIP  {page:02d}/{N:02d}', inter(19, 600), c, sp=3, a='r')


def save(im, page): im.convert('RGB').save(os.path.join(OUT, f'{page:02d}.jpg'), quality=94)


# ================================================= 1 表紙
im = crop('off_roof.jpg', W, H, cx=0.42, cy=0.5)
shade(im, 0, 420, 90, 0, (20, 60, 120))
shade(im, 720, H, 0, 175, (8, 50, 120))
d = ImageDraw.Draw(im)
tracked(d, (70, 112), 'WEEKEND TRIP', inter(22, 700), WHITE, sp=6)
tracked(d, (W - 70, 112), 'TOKYO · TOSHIMA', inter(22, 700), WHITE, sp=6, a='r')
f = dm(250); w = d.textlength('Ikebukuro', font=f); f = dm(int(250 * (W - 130) / w))
shadow_text(im, [((60, 380), 'Ikebukuro', f, 'ls'), ((74, 470), '池袋で、ピックルボール旅。', klee(54), 'ls'),
                 ((70, 1110), 'ピックルボールのための', mincho('SemiBold', 54), 'ls'), ((70, 1184), 'ビルを訪ねて。', mincho('SemiBold', 54), 'ls'),
                 ((70, 1250), 'Sansanピックルボールコート池袋｜東池袋駅から徒歩3分', jp('Medium', 25), 'ls')], blur=12, alpha=170)
stamp(im, 900, 1000, 112, [('IKEBUKURO', inter(22, 700)), ('PICKLEBALL', inter(17, 600)), ('2026', inter(22, 700))], col=(255, 255, 255))
T(ImageDraw.Draw(im), (W - 70, 1300), 'Photo: Sansan', inter(16, 500), (230, 238, 248), 'rs')
save(im, 1)
# ================================================= 2 地図（国土地理院の道路・鉄道データから描いた正確なイラスト地図）
import sansan_map_data as MD
im = paper(); d = ImageDraw.Draw(im)
tracked(d, (70, 120), 'HOW TO GET THERE', inter(21, 700), TERRA, sp=5)
T(d, (66, 232), 'Getting there', dm(92, True), INK, 'ls')
T(d, (72, 300), '東池袋駅から、歩いて3分。', mincho('Bold', 48), INK, 'ls')
CX0, CY0, CX1, CY1 = 140, 20, 900, 520          # データ座標で切り出す範囲
MX0, MY0 = 70, 350; MW = W - 140; sc = MW / (CX1 - CX0); MH = int((CY1 - CY0) * sc)
def P(q): return (MX0 + (q[0] - CX0) * sc, MY0 + (q[1] - CY0) * sc)
lay = Image.new('RGB', (W, H), (250, 246, 236)); ld = ImageDraw.Draw(lay)
for lv, mw, pts in MD.R:
    if mw: continue
    ld.line([P(q) for q in pts], fill=(232, 222, 202), width={3: 16, 2: 11, 1: 6}[lv], joint='curve')
for lv, mw, pts in MD.R:
    if mw: ld.line([P(q) for q in pts], fill=(196, 202, 214), width=14 if lv == 3 else 8, joint='curve')
for (pts,) in MD.L:
    ld.line([P(q) for q in pts], fill=(150, 146, 140), width=4, joint='curve')
mk = Image.new('L', (W, H), 0); ImageDraw.Draw(mk).rounded_rectangle((MX0, MY0, MX0 + MW, MY0 + MH), radius=24, fill=255)
im.paste(lay, (0, 0), mk); d = ImageDraw.Draw(im)
d.rounded_rectangle((MX0, MY0, MX0 + MW, MY0 + MH), radius=24, outline=(214, 202, 180), width=2)
def label(xy, t, f, col, a='ms', pad=8):
    x, y = xy; b = d.textbbox((x, y), t, font=f, anchor=a)
    d.rounded_rectangle((b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad), radius=8, fill=(250, 246, 236))
    d.text((x, y), t, font=f, fill=col, anchor=a)
# 駅・目印
ik = P((232, 128)); label((ik[0] - 24, ik[1] + 56), '池袋駅', jp('Bold', 30), INK, 'ls')
hi = P(MD.HI); d.ellipse((hi[0] - 16, hi[1] - 16, hi[0] + 16, hi[1] + 16), fill=INK); d.ellipse((hi[0] - 7, hi[1] - 7, hi[0] + 7, hi[1] + 7), fill=CREAM)
label((hi[0] - 30, hi[1] + 52), '東池袋駅', jp('Bold', 28), INK, 'rs')
ss = P(MD.SS); d.rounded_rectangle((ss[0] - 14, ss[1] - 14, ss[0] + 14, ss[1] + 14), radius=4, fill=(150, 146, 140))
label((ss[0], ss[1] - 26), 'サンシャイン60', jp('Medium', 22), BROWN)
ex = P((533, 60)); label((ex[0] - 14, ex[1]), '首都高速', jp('Medium', 20), (120, 128, 146), 'rs')
fp = P(MD.F)
d.ellipse((fp[0] - 34, fp[1] - 92, fp[0] + 34, fp[1] - 24), fill=COURT)
d.polygon([(fp[0] - 26, fp[1] - 44), (fp[0] + 26, fp[1] - 44), (fp[0], fp[1])], fill=COURT)
d.ellipse((fp[0] - 15, fp[1] - 73, fp[0] + 15, fp[1] - 43), fill=LIME)
label((fp[0] + 52, fp[1] - 50), 'Sansanピックルボール', jp('Bold', 22), INK, 'ls', pad=6)
label((fp[0] + 52, fp[1] - 18), 'コート池袋', jp('Bold', 22), INK, 'ls', pad=6)
def arc(p, q, col, bend, r=6, gap=22):
    """駅からコートへ、ゆるいカーブの点線（道順ではなく方向と時間の目安）"""
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2; dx, dy = q[0] - p[0], q[1] - p[1]
    c = (mx - dy * bend, my + dx * bend); L = math.dist(p, q); n = int(L / gap)
    pts = [((1 - t) ** 2 * p[0] + 2 * (1 - t) * t * c[0] + t * t * q[0], (1 - t) ** 2 * p[1] + 2 * (1 - t) * t * c[1] + t * t * q[1]) for t in [k / n for k in range(n + 1)]]
    for x, y in pts[1:-2]: d.ellipse((x - r, y - r, x + r, y + r), fill=col)
    return pts[len(pts) // 2]
ikp = P((232, 128)); d.ellipse((ikp[0] - 16, ikp[1] - 16, ikp[0] + 16, ikp[1] + 16), fill=INK); d.ellipse((ikp[0] - 7, ikp[1] - 7, ikp[0] + 7, ikp[1] + 7), fill=CREAM)
tip = (fp[0], fp[1] - 6)
m1 = arc(ikp, tip, COURT, -0.18, r=6)
m2 = arc(hi, tip, TERRA, 0.25, r=7)
def badge(xy, t, col):
    f = klee(30); b = d.textbbox(xy, t, font=f, anchor='mm')
    d.rounded_rectangle((b[0] - 16, b[1] - 10, b[2] + 16, b[3] + 10), radius=24, fill=col)
    d.text(xy, t, font=f, fill=WHITE, anchor='mm')
badge((m1[0], m1[1] - 34), '徒歩約10分', COURT)
badge((m2[0] + 118, m2[1] + 4), '徒歩約3分', TERRA)
T(d, (MX0, MY0 + MH + 26), '点線は方向と時間の目安です', jp('Regular', 16), BROWN, 'ls')
nx, ny = MX0 + 44, MY0 + 40
d.polygon([(nx, ny - 18), (nx - 12, ny + 16), (nx + 12, ny + 16)], fill=INK); T(d, (nx, ny + 44), 'N', inter(18, 700), INK, 'ms')
T(d, (MX0 + MW, MY0 + MH + 26), '地図：国土地理院の道路・鉄道データをもとに作成', jp('Regular', 16), BROWN, 'rs')
y = MY0 + MH + 76
T(d, (70, y), '東池袋駅（有楽町線）6番出口から 徒歩約3分', jp('Medium', 27), INK, 'ls')
T(d, (70, y + 44), '池袋駅 35番出口（サンシャイン方面）から 徒歩約10分', jp('Medium', 27), INK, 'ls')
y += 110
T(d, (70, y), '東京都豊島区東池袋4-27-10 サンソウゴ池袋ビル', jp('Bold', 27), INK, 'ls')
T(d, (70, y + 44), '6F 屋外4面・4F 受付と屋内3面・3F 屋内3面＋ハーフ1面', jp('Regular', 22), BROWN, 'ls')
folio(d, 2)
save(im, 2)

# ================================================= 3 到着（横長で全体が分かる写真）
im = paper(); d = ImageDraw.Draw(im)
tracked(d, (70, 120), 'ARRIVAL  ·  4F', inter(21, 700), TERRA, sp=5)
print_photo(im, '3094_wide.jpg', 960, 594, W / 2, 520, angle=-1.2, border=18, bottom=80, caption='Check-in at 4F')
tape(im, W / 2, 190, angle=2)
d = ImageDraw.Draw(im)
T(d, (66, 980), 'Where New Meets.', dm(96, True), INK, 'ls')
d.rectangle((72, 1012, 136, 1018), fill=TERRA)
T(d, (70, 1096), '入口で迎えてくれるのは、この言葉。', mincho('Bold', 44), INK, 'ls')
T(d, (70, 1156), '施設が掲げるのは「これまでにない出会いが、ここから。」', jp('Regular', 27), BROWN, 'ls')
T(d, (70, 1198), '奥のガラス越しに、もう青いコートが見える。', jp('Regular', 27), BROWN, 'ls')
folio(d, 3)
save(im, 3)

# ================================================= 4 コート（屋内＋屋上）
im = paper(); d = ImageDraw.Draw(im)
tracked(d, (70, 120), 'THE COURTS', inter(21, 700), TERRA, sp=5)
T(d, (66, 232), 'Rain or shine', dm(92, True), INK, 'ls')
T(d, (72, 300), '屋内でも、屋上でも。', mincho('Bold', 48), INK, 'ls')
print_photo(im, 'off_indoor.png', 700, 340, 440, 560, angle=-2, bottom=22)
print_photo(im, 'off_roof.jpg', 580, 360, 710, 915, angle=2.5, bottom=22, pcx=0.9, pcy=0.62, zoom=1.35)
tape(im, 440, 380, angle=3)
d = ImageDraw.Draw(im)
T(d, (900, 560), 'INDOOR', inter(18, 700), TERRA, 'ls'); T(d, (900, 600), '3F・4F', klee(32), INK, 'ls')
T(d, (900, 640), '6:00-23:00', inter(20, 600), BROWN, 'ls')
T(d, (70, 880), 'ROOFTOP', inter(18, 700), TERRA, 'ls'); T(d, (70, 922), '6F', klee(32), INK, 'ls')
T(d, (70, 962), '9:00-21:00', inter(20, 600), BROWN, 'ls')
T(d, (70, 1170), '屋内はフルコート6面とハーフ1面、', klee(36), INK, 'ls')
T(d, (70, 1220), '屋上に4面。冬も雨も、晴れの日も！', klee(36), INK, 'ls')
T(d, (W - 70, 1270), 'Photos: Sansan', inter(15, 500), BROWN, 'rs')
folio(d, 4)
save(im, 4)

# ================================================= 5 持ち物リスト（レンタルのパドル＋館内のパドル）
im = paper(); d = ImageDraw.Draw(im)
tracked(d, (70, 120), 'PACKING LIST', inter(21, 700), TERRA, sp=5)
T(d, (66, 232), 'Travel light', dm(92, True), INK, 'ls')
T(d, (72, 300), '手ぶらで、行ける。', mincho('Bold', 48), INK, 'ls')
print_photo(im, '3116.jpg', 560, 400, 360, 590, angle=-2.5, pcx=0.42, caption=None)
print_photo(im, '3096.jpg', 300, 400, 850, 640, angle=4, pcy=0.35)
d = ImageDraw.Draw(im)
T(d, (90, 850), 'まずはレンタルで打ってみて、', klee(30), INK, 'ls')
T(d, (90, 892), '気になったら館内のパドルを見比べよう。', klee(30), INK, 'ls')
d.line([(90, 906), (640, 902)], fill=TERRA, width=3)
rows = [('パドル', '1時間500円'), ('シューズ', '1時間500円'), ('ウェア', '各500円'), ('タオル', '2,200円で買える'), ('シャワー', '更衣室とシャワー室あり')]
y = 990
for i, (k, v) in enumerate(rows):
    x = 70 if i < 3 else 560; yy = y + (i if i < 3 else i - 3) * 70
    d.rounded_rectangle((x, yy - 30, x + 30, yy), radius=5, outline=INK, width=3)
    d.line([(x + 5, yy - 16), (x + 14, yy - 5), (x + 34, yy - 38)], fill=TERRA, width=5)
    T(d, (x + 48, yy), k, jp('Bold', 30), INK, 'ls')
    T(d, (x + 48 + d.textlength(k, font=jp('Bold', 30)) + 16, yy), v, klee(26), BROWN, 'ls')
T(d, (560, 1200), '当日受付・キャッシュレスのみ', jp('Regular', 22), BROWN, 'ls')
folio(d, 5)
save(im, 5)

# ================================================= 6 ラウンジ（カフェのような、あたたかい色）
im = paper(); d = ImageDraw.Draw(im)
tracked(d, (70, 120), 'LOUNGE & CAFE', inter(21, 700), TERRA, sp=5)
T(d, (66, 232), 'Coffee break', dm(92, True), INK, 'ls')
T(d, (72, 300), '打ったあとは、ひと休み。', mincho('Bold', 48), INK, 'ls')
ph = crop('lounge2.jpg', 940, 580, 0.5, 0.55)
ph = Image.blend(ph, ImageChops.multiply(ph, Image.new('RGB', ph.size, (255, 222, 176))), 0.30)
ph.save(os.path.join(SRC, '_lounge_warm.jpg'), quality=95)
print_photo(im, '_lounge_warm.jpg', 940, 580, W / 2, 690, angle=0, border=0, bottom=0)
d = ImageDraw.Draw(im)
T(d, (70, 1080), 'ラウンジでは、ドリンクやアイス。', jp('Regular', 30), INK, 'ls')
T(d, (70, 1126), 'Wi-Fiと電源のある作業スペースもある。', jp('Regular', 30), INK, 'ls')
T(d, (W - 80, 1230), 'take a break', hand(58), TERRA, 'rs')
folio(d, 6)
save(im, 6)

# ================================================= 7 旅のメモ＋締め
im = paper(); d = ImageDraw.Draw(im)
tracked(d, (70, 120), 'TRAVEL NOTES', inter(21, 700), TERRA, sp=5)
T(d, (66, 232), 'Good to know', dm(92, True), INK, 'ls')
X0, Y0, X1, Y1 = 70, 290, W - 70, 1010
d.rounded_rectangle((X0, Y0, X1, Y1), radius=24, fill=CREAM, outline=(214, 202, 180), width=2)
tracked(d, (X0 + 44, Y0 + 66), 'COURT FEE', inter(20, 700), BROWN, sp=3)
T(d, (X0 + 210, Y0 + 66), '1面1時間・税込（12月利用分）', jp('Medium', 22), BROWN, 'ls')
T(d, (X0 + 400, Y0 + 130), '平日18時まで', jp('Medium', 26), BROWN, 'ms')
T(d, (X0 + 720, Y0 + 130), '平日夜・土日祝', jp('Medium', 26), BROWN, 'ms')
yy = Y0 + 222
for k, a, b in (('屋内', '7,000', '11,000'), ('屋外', '4,000', '7,000')):
    T(d, (X0 + 44, yy), k, jp('Bold', 40), INK, 'ls')
    T(d, (X0 + 400, yy + 6), '¥' + a, dm(74), INK, 'ms'); T(d, (X0 + 720, yy + 6), '¥' + b, dm(74), TERRA, 'ms')
    yy += 100
cy = Y0 + 410
for xx in range(X0 + 30, X1 - 30, 26): d.line([(xx, cy), (xx + 13, cy)], fill=(200, 186, 160), width=3)
d.ellipse((X0 - 26, cy - 26, X0 + 26, cy + 26), fill=PAPER); d.ellipse((X1 - 26, cy - 26, X1 + 26, cy + 26), fill=PAPER)
info = [('ACCESS', '東池袋駅 徒歩3分／池袋駅 徒歩10分'), ('HOURS', '屋内 6:00〜23:00／屋外 9:00〜21:00'),
        ('RENTAL', 'パドル・シューズ 1時間500円'), ('BOOKING', '公式サイトから')]
yy = cy + 70
for k, v in info:
    tracked(d, (X0 + 44, yy), k, inter(19, 700), BROWN, sp=3)
    T(d, (X0 + 240, yy + 2), v, jp('Medium', 30), INK, 'ls'); yy += 62
T(d, (X1, Y1 + 30), '出典：公式サイト（2026年12月5日確認）', jp('Regular', 18), BROWN, 'rs')
T(d, (70, 1108), '次の休みは、池袋で打とう。', mincho('Bold', 40), INK, 'ls')
T(d, (W - 70, 1112), 'See you on court!', hand(54, 700), TERRA, 'rs')
# Pickleball Tokyo の案内
BX0, BY0, BX1, BY1 = 70, 1140, W - 70, 1268
d.rounded_rectangle((BX0, BY0, BX1, BY1), radius=22, fill=(14, 52, 82))
logo = Image.open(os.path.join(SITE, 'public/logo-mark.png')).convert('RGBA'); logo.thumbnail((88, 88))
im.paste(logo, (BX0 + 22, (BY0 + BY1) // 2 - logo.height // 2), logo); d = ImageDraw.Draw(im)
tx = BX0 + 22 + logo.width + 22
T(d, (tx, BY0 + 50), '首都圏のコート探しは、Pickleball Tokyo', jp('Bold', 27), WHITE, 'ls')
T(d, (tx, BY0 + 94), 'pickleball-tokyo.com　@pickleballtokyo', inter(24, 600), (205, 226, 60), 'ls')
folio(d, 7)
save(im, 7)
print('done', OUT)
