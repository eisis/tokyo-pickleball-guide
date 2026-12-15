# 記事のバナー（16:9・1600×900）を、すべて同じ型で作る。
#   python3 scripts/banner.py            … 全記事
#   python3 scripts/banner.py 記事ID ...  … 指定した記事だけ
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
BG = '#0c1c21'
BALL = '#d7f23a'
# カテゴリーの色（サイトのカテゴリーバーと同じ。暗い背景で読める明るさ）
CAT = {
  'guide': ('はじめる', '#3dd3c0'), 'news': ('ニュース・特集', '#ff8a6e'), 'event': ('大会・イベント', '#ab97ff'),
  'review': ('コートレビュー', '#f5b847'), 'roundup': ('まとめ', '#7cc4ff'),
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
.b{{width:{W}px;height:{H}px;background:{BG};position:relative;overflow:hidden;font-family:'Noto Sans CJK JP',sans-serif;color:#fff}}
.panel{{position:absolute;right:0;top:0;width:640px;height:100%;background:#13292f;display:flex;align-items:center;justify-content:center;overflow:hidden}}
.panel .whole{{max-width:580px;max-height:780px;border-radius:10px;box-shadow:0 20px 50px rgba(0,0,0,.35);display:block}}
.panel .fill{{position:absolute;inset:0;background-size:cover;background-position:center}}
.panel.type span{{font-family:'Noto Sans',sans-serif;font-weight:900;font-size:150px;letter-spacing:-.02em;writing-mode:vertical-rl;transform:rotate(180deg);opacity:.9}}
.credit{{position:absolute;right:20px;bottom:16px;z-index:2;font-size:18px;color:rgba(255,255,255,.75);text-shadow:0 1px 6px rgba(0,0,0,.5)}}
.motif{{position:absolute;right:0;top:0;width:760px;height:100%}}
.txt{{position:absolute;left:96px;top:0;bottom:0;width:{TW}px;display:flex;flex-direction:column;justify-content:center;z-index:2}}
.kicker{{display:flex;align-items:center;gap:16px;font-weight:700;font-size:32px;letter-spacing:.04em;color:rgba(255,255,255,.88);margin-bottom:34px}}
.kicker i{{width:18px;height:18px;border-radius:4px;display:block}}
.series{{align-self:flex-start;background:{BALL};color:#0f3d33;font-weight:900;font-size:28px;letter-spacing:.14em;padding:8px 20px;border-radius:6px;margin-bottom:34px}}
.l{{font-weight:900;font-size:96px;line-height:1.22;letter-spacing:-.01em;white-space:nowrap}}
.h{{width:{TW}px}}
.l.auto{{white-space:normal;word-break:keep-all;overflow-wrap:normal;font-size:84px;line-height:1.28}}
.l .a{{color:{BALL}}}
.sub{{font-weight:700;font-size:36px;line-height:1.5;color:rgba(255,255,255,.72);margin-top:34px}}
.brand{{position:absolute;left:96px;bottom:56px;z-index:3;display:flex;align-items:center;gap:12px;font-family:'Noto Sans',sans-serif;font-weight:800;font-size:24px;letter-spacing:.22em}}
.brand i{{width:12px;height:12px;border-radius:50%;background:{BALL}}}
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


def main(ids):
  files = sorted(f[:-3] for f in os.listdir(POSTS) if f.endswith('.md') and not f.startswith('_'))
  ids = ids or files
  with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': W, 'height': H})
    for pid in ids:
      path = os.path.join(POSTS, pid + '.md')
      fm, text = front(path)
      pg.set_content(html(pid, fm)); pg.wait_for_timeout(150)
      out = f'/images/posts/{pid}-banner.jpg'
      pg.screenshot(path=os.path.join(PUB, out.lstrip('/')), type='jpeg', quality=88, clip={'x': 0, 'y': 0, 'width': W, 'height': H})
      if not re.search(r'^banner:', text, re.M):
        text = text.replace('\n---\n', f'\nbanner: {out}\n---\n', 1)
        open(path, 'w', encoding='utf-8').write(text)
      print('ok', pid)
    b.close()


if __name__ == '__main__':
  main(sys.argv[1:])
