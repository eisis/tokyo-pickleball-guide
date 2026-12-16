# 記事のサムネイル（一覧・トップ・SNSで使う16:9・1200×675）を作る。\n# ・banners.json の thumb（文字の入っていない写真・絵と、その範囲 box）があれば、それを切り出す（上に何も重ねない）\n# ・写真がない記事は、カテゴリーの色の地に大きな見出し（記事ごとに色が変わる）\n# 以下は以前の生成り色バナーの説明（html 関数。今は使っていない）
#   python3 scripts/banner.py            … 全記事
#   python3 scripts/banner.py 記事ID ...  … 指定した記事だけ
#   python3 scripts/banner.py --og       … サイト共通のカード画像（public/og-default.png）
# 型：深い色の背景／左にカテゴリーの印・見出し（大事な言葉だけボール色）・ひとこと／右に写真（なければコートの線の模様）／右下に誌名
# 記事ごとの見出し・写真は scripts/banners.json に書く。書いていない記事は、タイトル（｜の前）とカテゴリーから自動で作る。
# 作った画像は public/images/posts/<記事ID>-banner.jpg。記事の front matter に banner の行がなければ足す。
import os, re, sys, json, base64, io, yaml
import budoux  # 日本語を文節で改行する（pip install budoux）
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
POSTS = os.path.join(ROOT, 'src/content/posts')
PUB = os.path.join(ROOT, 'public')
SPEC = json.load(open(os.path.join(ROOT, 'scripts/banners.json'), encoding='utf-8'))
W, H = 1600, 900
BG = '#f4f1e8'   # 紙のような生成り色（明るく、威圧感のない誌面）
INK = '#10262b'
BALL = '#d7f23a'
# カテゴリーの色（サイトのカテゴリーバーと同じ。暗い背景で読める明るさ）
CAT = {
  'guide': ('はじめる', '#0f8a7e'), 'news': ('ニュース・特集', '#e2553a'), 'event': ('大会・イベント', '#6d4fd6'),
  'review': ('コートレビュー', '#c27c0e'), 'roundup': ('まとめ', '#1d5f86'),
}
SERIES = {'player-file': 'PLAYER FILE', 'gear-file': 'GEAR FILE'}
PARSER = budoux.load_default_japanese_parser()
TW = 780  # 見出しの枠の幅（右の画像の枠 640px に重ならない）


def front(path):
  t = open(path, encoding='utf-8').read()
  m = re.match(r'^---\n(.*?)\n---\n', t, re.S)
  return yaml.safe_load(m.group(1)), t


def data_uri(path, crop=None):
  im = Image.open(os.path.join(PUB, path.lstrip('/'))).convert('RGB')
  if crop: im = im.crop(tuple(crop))
  # 右の枠（約740×900）に合う大きさに縮める
  k = min(1, 1500 / max(im.size))
  if k < 1: im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
  b = io.BytesIO(); im.save(b, 'JPEG', quality=88)
  return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()


def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def motif(color, seed=0):
  # コートを真上から見た線（外枠・キッチン・センター）とボール。イラストではなく図形で
  return f'''<svg viewBox="0 0 760 900" width="760" height="900" xmlns="http://www.w3.org/2000/svg">
  <g transform="rotate({[-14, 9, -6, 15][seed % 4]} 380 450) translate(150 60)" fill="none" stroke="{color}" stroke-width="7" opacity=".55">
    <rect x="0" y="0" width="440" height="968" rx="2"/>
    <line x1="0" y1="484" x2="440" y2="484" stroke-width="10"/>
    <line x1="0" y1="330" x2="440" y2="330"/><line x1="0" y1="638" x2="440" y2="638"/>
    <line x1="220" y1="0" x2="220" y2="330"/><line x1="220" y1="638" x2="220" y2="968"/>
  </g>
  <g transform="translate({[520, 470, 560, 430][seed % 4]} {[640, 250, 690, 300][seed % 4]})">
    <circle r="92" fill="{BALL}"/>
    <g fill="{BG}" opacity=".55"><circle cx="-38" cy="-30" r="11"/><circle cx="18" cy="-48" r="11"/><circle cx="44" cy="6" r="11"/><circle cx="-6" cy="16" r="11"/><circle cx="-46" cy="34" r="11"/><circle cx="20" cy="54" r="11"/></g>
  </g>
</svg>'''


def html(pid, fm):
  spec = SPEC.get(pid, {})
  cat_ja, color = CAT.get(fm.get('category', 'news'), CAT['news'])
  label = spec.get('label') or (SERIES.get(fm.get('series')) if fm.get('series') else None)
  kicker = f'<div class="series">{esc(label)}</div>' if label else f'<div class="kicker"><i style="background:{color}"></i>{cat_ja}</div>'
  if spec.get('lines'):
    lines = ''.join('<div class="l">' + ''.join(f'<span class="{"a" if acc else ""}">{esc(t)}</span>' for t, acc in l) + '</div>' for l in spec['lines'])
  else:
    phrases = PARSER.parse(fm['title'].split('｜')[0])
    lines = '<div class="l auto">' + '<wbr>'.join(esc(x) for x in phrases) + '</div>'
  sub = spec.get('sub') if 'sub' in spec else (fm['title'].split('｜')[1] if '｜' in fm['title'] else '')
  # 画像はその記事の表紙（cover）。表紙がない記事だけ banners.json の image
  img = fm.get('cover') or spec.get('image')
  if img:
    w, h = Image.open(os.path.join(PUB, img.lstrip('/'))).size
    # 文字入りの表紙（coverFit: contain）・縦長の写真は、切り抜かずに全体を見せる
    if fm.get('coverFit') == 'contain' or w / h <= 1.05:
      # 縦長・正方形（Instagramの表紙など）：全体をそのまま額に入れて見せる
      visual = f'<div class="panel"><img class="whole" src="{data_uri(img)}"></div>'
    else:
      # 横長の写真：右の枠いっぱいに（上下左右の一部が枠の外に出るだけで、上に何も重ねない）
      visual = f'<div class="panel"><div class="fill" style="background-image:url({data_uri(img)})"></div></div>'
  else:
    # 画像のない記事：絵は使わず、カテゴリーの英字で見せる
    en = {'guide': 'START', 'news': 'NEWS', 'event': 'EVENT', 'review': 'REVIEW', 'roundup': 'GUIDE'}.get(fm.get('category'), 'NEWS')
    visual = f'<div class="panel type"><span style="color:{color}">{en}</span></div>'
  return f'''<html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0}}
.b{{width:{W}px;height:{H}px;background:{BG};position:relative;overflow:hidden;font-family:'Noto Sans CJK JP',sans-serif;color:{INK}}}
.panel{{position:absolute;right:0;top:0;width:640px;height:100%;background:#e9e4d6;display:flex;align-items:center;justify-content:center;overflow:hidden}}
.panel .whole{{max-width:580px;max-height:780px;border-radius:10px;box-shadow:0 14px 34px rgba(16,38,43,.18);display:block}}
.panel .fill{{position:absolute;inset:0;background-size:cover;background-position:center}}
.panel.type span{{font-family:'Noto Sans',sans-serif;font-weight:900;font-size:150px;letter-spacing:-.02em;writing-mode:vertical-rl;transform:rotate(180deg);opacity:.9}}
.credit{{position:absolute;right:20px;bottom:16px;z-index:2;font-size:18px;color:rgba(255,255,255,.75);text-shadow:0 1px 6px rgba(0,0,0,.5)}}
.motif{{position:absolute;right:0;top:0;width:760px;height:100%}}
.txt{{position:absolute;left:96px;top:0;bottom:0;width:{TW}px;display:flex;flex-direction:column;justify-content:center;z-index:2}}
.kicker{{display:flex;align-items:center;gap:16px;font-weight:700;font-size:32px;letter-spacing:.04em;color:{INK};margin-bottom:34px}}
.kicker i{{width:18px;height:18px;border-radius:4px;display:block}}
.series{{align-self:flex-start;background:{INK};color:{BALL};font-weight:900;font-size:28px;letter-spacing:.14em;padding:8px 20px;border-radius:6px;margin-bottom:34px}}
.l{{font-weight:900;font-size:96px;line-height:1.22;letter-spacing:-.01em;white-space:nowrap}}
.h{{width:{TW}px}}
.l.auto{{white-space:normal;word-break:keep-all;overflow-wrap:normal;font-size:84px;line-height:1.28}}
.l .a{{background:linear-gradient(transparent 60%,{BALL} 60%,{BALL} 92%,transparent 92%);-webkit-box-decoration-break:clone;box-decoration-break:clone}}
.sub{{font-weight:700;font-size:36px;line-height:1.5;color:rgba(16,38,43,.66);margin-top:34px}}
.brand{{position:absolute;left:96px;bottom:56px;z-index:3;display:flex;align-items:center;gap:12px;font-family:'Noto Sans',sans-serif;font-weight:800;font-size:24px;letter-spacing:.22em}}
.brand i{{width:14px;height:14px;border-radius:50%;background:{BALL};box-shadow:inset 0 0 0 2px {INK}}}
.rule{{position:absolute;left:96px;top:72px;width:72px;height:6px;background:{color};z-index:3}}
</style></head><body><div class="b">
{visual}
<div class="rule"></div>
<div class="txt">{kicker}<div class="h">{lines}</div>{f'<div class="sub">{esc(sub)}</div>' if sub else ''}</div>
<div class="brand"><i></i>PICKLEBALL TOKYO</div>
</div>
<script>
// 見出しが枠からはみ出す・3行を超えるときは、文字を小さくする
const h=document.querySelector('.h'), t=document.querySelector('.txt');
let s=parseFloat(getComputedStyle(h.querySelector('.l')).fontSize);
// 各行の文字の幅（Range で測る）が枠を超える、または3行を超える高さになったら小さくする
const over=()=>{{
  const ls=[...h.querySelectorAll('.l')];
  const wide=ls.some(l=>{{const r=document.createRange();r.selectNodeContents(l);return [...r.getClientRects()].some(x=>x.right-h.getBoundingClientRect().left>{TW}+2);}});
  return wide||h.offsetHeight>s*1.3*3.1;
}};
while(over()&&s>40){{s-=4;h.querySelectorAll('.l').forEach(x=>x.style.fontSize=s+'px');}}
</script></body></html>'''


TW_ = 1200; TH_ = 675  # サムネイル（16:9）


def thumb_html(pid, fm, spec):
  """写真がない記事のサムネイル：カテゴリーの色の地に、大きな見出し（記事ごとに色が変わり、一覧に変化が出る）"""
  cat_ja, color = CAT.get(fm.get('category', 'news'), CAT['news'])
  label = spec.get('label') or (SERIES.get(fm.get('series')) if fm.get('series') else cat_ja)
  if spec.get('lines'):
    lines = ''.join('<div class="l">' + ''.join(f'<span class="{"a" if acc else ""}">{esc(t)}</span>' for t, acc in l) + '</div>' for l in spec['lines'])
  else:
    lines = '<div class="l auto">' + '<wbr>'.join(esc(x) for x in PARSER.parse(fm['title'].split('｜')[0])) + '</div>'
  return f'''<html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0}}
.b{{width:{TW_}px;height:{TH_}px;background:{color};position:relative;overflow:hidden;font-family:'Noto Sans CJK JP',sans-serif;color:#fff}}
.ball{{position:absolute;right:-90px;bottom:-110px;width:420px;height:420px;border-radius:50%;background:{BALL};opacity:.95}}
.ball i{{position:absolute;width:44px;height:44px;border-radius:50%;background:{color};opacity:.35}}
.txt{{position:absolute;left:80px;top:70px;width:820px}}
.lab{{display:inline-block;font-weight:800;font-size:26px;letter-spacing:.1em;padding:6px 14px;border:2px solid rgba(255,255,255,.85);border-radius:4px;margin-bottom:34px}}
.h{{width:820px}}
.l{{font-weight:900;font-size:88px;line-height:1.24;white-space:nowrap}}
.l.auto{{white-space:normal;word-break:keep-all;font-size:76px}}
.l .a{{color:{BALL}}}
.brand{{position:absolute;left:80px;bottom:56px;font-family:'Noto Sans',sans-serif;font-weight:800;font-size:22px;letter-spacing:.22em;color:rgba(255,255,255,.9)}}
</style></head><body><div class="b">
<div class="ball"><i style="left:90px;top:80px"></i><i style="left:190px;top:50px"></i><i style="left:150px;top:160px"></i><i style="left:60px;top:200px"></i><i style="left:250px;top:150px"></i></div>
<div class="txt"><div class="lab">{esc(label)}</div><div class="h">{lines}</div></div>
<div class="brand">PICKLEBALL TOKYO</div>
</div>
<script>
const h=document.querySelector('.h');let s=parseFloat(getComputedStyle(h.querySelector('.l')).fontSize);
const over=()=>{{const ls=[...h.querySelectorAll('.l')];const wide=ls.some(l=>{{const r=document.createRange();r.selectNodeContents(l);return [...r.getClientRects()].some(x=>x.right-h.getBoundingClientRect().left>822);}});return wide||h.offsetHeight>s*1.3*3.1;}};
while(over()&&s>40){{s-=4;h.querySelectorAll('.l').forEach(x=>x.style.fontSize=s+'px');}}
</script></body></html>'''


def photo_thumb(src, box, out, fit=None):
  """文字の入っていない写真・絵の範囲を 16:9 に切り出す（上に何も重ねない）。
  fit='whole' のときは切り抜かず、画像全体を中央に置き、左右を画像の地の色でのばす（自作の表紙をそのまま使うとき）"""
  im = Image.open(os.path.join(PUB, src.lstrip('/'))).convert('RGB')
  if fit == 'whole':
    bg = im.getpixel((8, im.height // 2))
    k = TH_ / im.height
    im2 = im.resize((round(im.width * k), TH_), Image.LANCZOS)
    canvas = Image.new('RGB', (TW_, TH_), bg)
    canvas.paste(im2, ((TW_ - im2.width) // 2, 0))
    canvas.save(out, 'JPEG', quality=88)
    return
  if box: im = im.crop(tuple(box))
  # 16:9 に中央で合わせる
  w, h = im.size; r = TW_ / TH_
  if w / h > r: nw = round(h * r); im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
  else: nh = round(w / r); im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
  im.resize((TW_, TH_), Image.LANCZOS).save(out, 'JPEG', quality=86)


def main(ids):
  files = sorted(f[:-3] for f in os.listdir(POSTS) if f.endswith('.md') and not f.startswith('_'))
  ids = ids or files
  with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': W, 'height': H})
    for pid in ids:
      path = os.path.join(POSTS, pid + '.md')
      fm, text = front(path)
      spec = SPEC.get(pid, {})
      out = f'/images/posts/{pid}-banner.jpg'
      if spec.get('thumb'):
        photo_thumb(spec['thumb']['src'], spec['thumb'].get('box'), os.path.join(PUB, out.lstrip('/')), spec['thumb'].get('fit'))
      else:
        pg.set_viewport_size({'width': TW_, 'height': TH_})
        pg.set_content(thumb_html(pid, fm, spec)); pg.wait_for_timeout(150)
        pg.screenshot(path=os.path.join(PUB, out.lstrip('/')), type='jpeg', quality=88, clip={'x': 0, 'y': 0, 'width': TW_, 'height': TH_})
      if not re.search(r'^banner:', text, re.M):
        text = text.replace('\n---\n', f'\nbanner: {out}\n---\n', 1)
        open(path, 'w', encoding='utf-8').write(text)
      print('ok', pid)
    b.close()





def og_card():
  """サイト共通のカード画像（public/og-default.png・1200×630）。検索結果のサムネイルや SNS で共有したときに出る"""
  logo = 'data:image/png;base64,' + base64.b64encode(open(os.path.join(PUB, 'logo-mark.png'), 'rb').read()).decode()
  html_ = f'''<html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0}}
.b{{width:1200px;height:630px;background:{BG};position:relative;overflow:hidden;font-family:'Noto Sans CJK JP',sans-serif;color:{INK}}}
.rule{{position:absolute;left:80px;top:64px;width:64px;height:6px;background:{INK}}}
.t{{position:absolute;left:80px;top:150px;width:700px}}
.en{{font-family:'Noto Sans',sans-serif;font-weight:900;font-size:76px;letter-spacing:-.02em;line-height:1}}
.en span{{color:#0f8a7e}}
.ja{{margin-top:30px;font-weight:900;font-size:46px;line-height:1.35}}
.ja b{{background:linear-gradient(transparent 60%,{BALL} 60%,{BALL} 92%,transparent 92%)}}
.sub{{margin-top:22px;font-weight:700;font-size:26px;color:rgba(16,38,43,.66);line-height:1.6}}
.panel{{position:absolute;right:0;top:0;width:340px;height:100%;background:#e9e4d6;display:flex;align-items:center;justify-content:center}}
.panel img{{width:200px;height:200px;border-radius:40px;box-shadow:0 14px 34px rgba(16,38,43,.18)}}
.brand{{position:absolute;left:80px;bottom:52px;font-family:'Noto Sans',sans-serif;font-weight:800;font-size:20px;letter-spacing:.22em;display:flex;align-items:center;gap:10px}}
.brand i{{width:12px;height:12px;border-radius:50%;background:{BALL};box-shadow:inset 0 0 0 2px {INK}}}
</style></head><body><div class="b">
<div class="rule"></div>
<div class="t"><div class="en">Pickleball <span>Tokyo</span></div>
<div class="ja">東京発の<b>ピックルボール</b>・<br>マガジン</div>
<div class="sub">プロ・ギア・大会・はじめ方・東京近郊のコート<br>毎日更新</div></div>
<div class="panel"><img src="{logo}"></div>
<div class="brand"><i></i>PICKLEBALL-TOKYO.COM</div>
</div></body></html>'''
  with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1200, 'height': 630})
    pg.set_content(html_); pg.wait_for_timeout(200)
    pg.screenshot(path=os.path.join(PUB, 'og-default.png'), clip={'x': 0, 'y': 0, 'width': 1200, 'height': 630})
    b.close()
  print('ok og-default.png')


if __name__ == '__main__':
  if sys.argv[1:] == ['--og']:
    og_card()
  else:
    main(sys.argv[1:])
