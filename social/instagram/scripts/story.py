# 記事告知のInstagramストーリーズ（1080×1920）。紺 #0d2742 の地に、ロゴ・写真（記事の -thumb.jpg）・カテゴリ・見出し（明朝）・区切り線・補足2行・サイトのアドレス。
# 補足の下はリンクのスタンプ（運営者が付ける）を置くために空けておく。S に（出力名, 記事ID, カテゴリ, 見出し, 補足）を書き、python3 story.py 出力先フォルダ で実行
import base64, sys, os
from playwright.sync_api import sync_playwright
P=os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../public/images/posts/')
D=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts/')  # playfair-display-latin-400-italic.woff2 を置く（npm pack @fontsource/playfair-display@5.0.0 の files/ から）
def b64(p): return base64.b64encode(open(p,'rb').read()).decode()
S=[('records','pro-pickleball-2026-records','NEWS','プロのピックルボール、<br>2026年は記録づくし','テレビ中継は史上最多の79万1,000人<br>2027年には初のワールドカップも'),
   ('paddle-guide','how-to-choose-paddle','GUIDE','はじめてのパドル、<br>どう選ぶ？','見るのは、重さ・形・グリップの3つだけ<br>初心者向けの目安をまとめました')]
css=f'''@font-face{{font-family:PF;font-style:italic;src:url(data:font/woff2;base64,{b64(D+'playfair-display-latin-400-italic.woff2')})}}
*{{margin:0;box-sizing:border-box}}body{{width:1080px;height:1920px;background:#0d2742;position:relative;overflow:hidden;font-family:"Noto Serif CJK JP",serif;color:#f3efe6}}
.logo{{position:absolute;top:170px;width:100%;text-align:center;font-family:PF;font-style:italic;font-size:68px;color:#f3efe6}}
.logo b{{font-weight:400;color:#d7f23a}}
.tag{{position:absolute;top:272px;width:100%;text-align:center;font-size:25px;letter-spacing:.32em;color:#c3ccd7;font-weight:400}}
.ph{{position:absolute;left:70px;top:400px;width:940px;height:529px;object-fit:cover;border-radius:6px}}
.cat{{position:absolute;left:90px;top:995px;font-size:28px;letter-spacing:.38em;color:#8fb0d6}}
h1{{position:absolute;left:90px;right:70px;top:1045px;font-size:78px;line-height:1.45;font-weight:500;letter-spacing:.02em}}
.rule{{position:absolute;left:90px;right:80px;top:1325px;height:1px;background:rgba(255,255,255,.22)}}
.sub{{position:absolute;left:90px;right:70px;top:1362px;font-size:36px;line-height:1.85;color:#d5dbe2;font-weight:400}}
.ft{{position:absolute;bottom:125px;width:100%;text-align:center;font-size:23px;letter-spacing:.42em;color:#7d8ea3}}'''
with sync_playwright() as p:
  b=p.chromium.launch(); pg=b.new_page(viewport={'width':1080,'height':1920})
  for k,pid,cat,h,sub in S:
    html=f'''<html><head><style>{css}</style></head><body><div class="logo">Pickleball Tokyo<b>.</b></div><div class="tag">東京発の、ピックルボール・マガジン</div>
<img class="ph" src="data:image/jpeg;base64,{b64(P+pid+'-thumb.jpg')}"><div class="cat">{cat}</div><h1>{h}</h1><div class="rule"></div><p class="sub">{sub}</p>
<div class="ft">PICKLEBALL-TOKYO.COM</div></body></html>'''
    pg.set_content(html); pg.wait_for_timeout(300); pg.screenshot(path=f'{sys.argv[1]}/story-{k}.jpg',type='jpeg',quality=92)
  b.close()
