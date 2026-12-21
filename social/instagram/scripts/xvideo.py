# 記事告知のX用動画（1920×1080・15秒・30fps・無音のMP4）。紺 #0d2742 の地に、ストーリーズ（story.py）と同じロゴ・書体。
# 1）写真（記事の -thumb.jpg）＋カテゴリ・見出し・補足 → 2）表で要点 → 3）締め（ロゴとサイトのアドレス）
# V に（出力名, 記事ID, カテゴリ, 見出し, 補足, 表の見出し, 表の行[(左,右)], 最後のひとこと）を書き、python3 xvideo.py 出力先フォルダ で実行（ffmpeg が必要）
import base64, sys, os, subprocess, tempfile
from playwright.sync_api import sync_playwright
P=os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../public/images/posts/')
D=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts/')  # playfair-display-latin-400-italic.woff2（story.py と同じ）
def b64(p): return base64.b64encode(open(p,'rb').read()).decode()
V=[('asia-2027','ppa-tour-asia-2027-first-stops','NEWS','PPA Tour Asia、<br>2027年は<br>バンコクから','最初の4大会が決まりました','2027年の最初の4大会（すべて PPA Asia 500）',
    [('1/27–31','バンコク（タイ）'),('2/24–28','マニラ（フィリピン）'),('3/16–20','ペナン（マレーシア）'),('3/31–4/4','ホーチミン（ベトナム）')],'日本での開催は、まだ発表されていません'),
   ('balls','official-balls-2026','GEAR FILE','プロの試合球は、<br>どのボール？','ツアーごとの公式球をまとめました','2026年の公式球',
    [('PPA Tour','LT Pro 48'),('MLP','LT Pro 48'),('PPA Tour Asia','LT Pro 48'),('APP Tour','Franklin X-40'),('DUPRの公認大会','JOOLA HC-40')],'有明の全国大会も、HC-40を使う予定でした')]
FPS, DUR = 30, 15
css=f'''@font-face{{font-family:PF;font-style:italic;src:url(data:font/woff2;base64,{b64(D+'playfair-display-latin-400-italic.woff2')})}}
*{{margin:0;box-sizing:border-box}}body{{width:1920px;height:1080px;background:#0d2742;position:relative;overflow:hidden;font-family:"Noto Serif CJK JP",serif;color:#f3efe6}}
.s{{position:absolute;inset:0}}
.logo{{position:absolute;top:58px;left:90px;font-family:PF;font-style:italic;font-size:44px}}.logo b{{font-weight:400;color:#d7f23a}}
.frame{{position:absolute;left:90px;top:200px;width:1040px;height:585px;border-radius:8px;overflow:hidden}}.frame img{{width:100%;height:100%;object-fit:cover}}
.cat{{position:absolute;left:1210px;top:250px;font-size:28px;letter-spacing:.38em;color:#8fb0d6}}
h1{{position:absolute;left:1210px;right:80px;top:305px;font-size:74px;line-height:1.42;font-weight:500}}
.rule{{position:absolute;left:1210px;right:90px;top:700px;height:1px;background:rgba(255,255,255,.25)}}
.sub{{position:absolute;left:1210px;right:80px;top:728px;font-size:34px;color:#d5dbe2}}
.ft{{position:absolute;bottom:70px;left:0;right:0;text-align:center;font-size:22px;letter-spacing:.42em;color:#7d8ea3}}
.th{{position:absolute;left:0;right:0;top:150px;text-align:center;font-size:40px;letter-spacing:.06em;color:#c3ccd7}}
.tb{{position:absolute;left:330px;right:330px;top:250px}}
.row{{display:flex;justify-content:space-between;align-items:baseline;padding:22px 10px;border-bottom:1px solid rgba(255,255,255,.18);font-size:50px}}
.row .l{{color:#c3ccd7}}.row .r{{font-weight:500}}
.last{{position:absolute;left:0;right:0;text-align:center;font-size:46px;color:#d7f23a}}
.end{{text-align:center;position:absolute;left:0;right:0;top:330px}}.end .lg{{font-family:PF;font-style:italic;font-size:120px}}.end .lg b{{font-weight:400;color:#d7f23a}}
.end .tg{{font-size:34px;letter-spacing:.3em;color:#c3ccd7;margin-top:28px}}.end .url{{font-size:44px;letter-spacing:.12em;margin-top:90px}}'''
JS='''window.R=function(t){
 const cl=(x)=>Math.max(0,Math.min(1,x)), e=(x)=>{x=cl(x);return 1-Math.pow(1-x,3)};
 const fade=(a,b,c,d)=>Math.min(e((t-a)/(b-a)), 1-e((t-c)/(d-c)));
 const S=(id,o)=>{document.getElementById(id).style.opacity=o};
 const up=(el,a)=>{const k=e((t-a)/.7);el.style.opacity=Math.min(k,1);el.style.transform=`translateY(${(1-k)*30}px)`};
 S('s1',fade(-1,0,5.6,6.2)); S('s2',fade(5.8,6.5,11.4,12)); S('s3',fade(11.7,12.4,99,100));
 document.querySelector('.frame img').style.transform=`scale(${1+0.07*cl(t/6.2)})`;
 up(document.querySelector('.cat'),.4); up(document.querySelector('h1'),.8); up(document.querySelector('.rule'),1.8); up(document.querySelector('.sub'),2.0);
 up(document.querySelector('.th'),6.3); document.querySelectorAll('.row').forEach((r,i)=>up(r,6.8+i*.55)); up(document.querySelector('.last'),6.8+document.querySelectorAll('.row').length*.55+.4);
 up(document.querySelector('.end .lg'),12.2); up(document.querySelector('.end .tg'),12.6); up(document.querySelector('.end .url'),13.0);
}'''
with sync_playwright() as p:
  b=p.chromium.launch(); pg=b.new_page(viewport={'width':1920,'height':1080})
  for k,pid,cat,h,sub,th,rows,last in V:
    rr=''.join(f'<div class="row"><span class="l">{l}</span><span class="r">{r}</span></div>' for l,r in rows)
    lt=250+len(rows)*114+60
    html=f'''<html><head><style>{css}</style></head><body>
<div class="s" id="s1"><div class="logo">Pickleball Tokyo<b>.</b></div><div class="frame"><img src="data:image/jpeg;base64,{b64(P+pid+'-thumb.jpg')}"></div>
<div class="cat">{cat}</div><h1>{h}</h1><div class="rule"></div><p class="sub">{sub}</p><div class="ft">PICKLEBALL-TOKYO.COM</div></div>
<div class="s" id="s2"><div class="logo">Pickleball Tokyo<b>.</b></div><div class="th">{th}</div><div class="tb">{rr}</div><div class="last" style="top:{lt}px">{last}</div><div class="ft">PICKLEBALL-TOKYO.COM</div></div>
<div class="s" id="s3"><div class="end"><div class="lg">Pickleball Tokyo<b>.</b></div><div class="tg">東京発の、ピックルボール・マガジン</div><div class="url">記事は pickleball-tokyo.com で</div></div></div>
<script>{JS}</script></body></html>'''
    pg.set_content(html); pg.wait_for_timeout(500)
    ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','image2pipe','-framerate',str(FPS),'-c:v','mjpeg','-i','-','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',f'{sys.argv[1]}/x-{k}.mp4'],stdin=subprocess.PIPE)
    for i in range(FPS*DUR):
      pg.evaluate(f'R({i/FPS})'); ff.stdin.write(pg.screenshot(type='jpeg',quality=92))
    ff.stdin.close(); ff.wait()
    for t in (3,8.5,13.5):
      pg.evaluate(f'R({t})'); pg.screenshot(path=f'{sys.argv[1]}/x-{k}-{t}.jpg',type='jpeg',quality=80)
  b.close()
