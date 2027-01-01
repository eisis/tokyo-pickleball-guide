// 編集モード（/edit/ で合言葉を入れたブラウザだけで動く）
// サイト上の文字をクリックしてその場で書き換え、「保存」で GitHub に書き込む（数分でサイトに反映）
//   ・サイトの文言  [data-copy]                   見出し・説明文・ボタンの文字・メニュー名
//   ・記事・コート・イベントの項目  [data-ef="posts/ID|title"]  タイトル・説明・料金・営業時間など（カードの上でも直せる）
//   ・本文          [data-body] の中の [data-l]   段落・見出し・1行の箇条書き（写真・表・箱は対象外）
//   ・画像          /images/ の下の画像           クリックして差し替え（同じ場所のファイルを置き換えるので、使っている全ページで変わる）
//   ・下書きの記事  article[data-draft]           「公開する」ボタン
type Change =
  | { kind: 'copy'; key: string; value: string }
  | { kind: 'ef'; file: string; path: string; value: string }
  | { kind: 'block'; file: string; mark: string; lines: string; md: string; li?: boolean }
  | { kind: 'publish'; id: string; mark: string }
  | { kind: 'image'; path: string; sha?: string; blob?: Blob };

const changes = new Map<string, Change>();
const editables: HTMLElement[] = [];
let on = true;

const plainOk = (() => { const d = document.createElement('div'); d.contentEditable = 'plaintext-only'; return d.contentEditable === 'plaintext-only'; })();
const text = (el: HTMLElement) => (el.innerText || el.textContent || '').replace(/\s+\n/g, '\n').trim();

// ---------- 本文（HTML）→ Markdown：段落・見出しの中の文字・リンク・太字だけを扱う ----------
const esc = (s: string) => s.replace(/([*_`])/g, '\\$1');
function inline(n: Node): string {
  if (n.nodeType === Node.TEXT_NODE) return esc((n.textContent || '').replace(/ /g, ' '));
  if (!(n instanceof HTMLElement)) return '';
  const inner = () => [...n.childNodes].map(inline).join('');
  switch (n.tagName) {
    case 'A': return `[${inner()}](${n.getAttribute('href') || ''})`;
    case 'STRONG': case 'B': return `**${inner()}**`;
    case 'EM': case 'I': return `*${inner()}*`;
    case 'CODE': return '`' + (n.textContent || '') + '`';
    case 'BR': return '\n\n';
    case 'DIV': case 'P': return '\n\n' + inner() + '\n\n';
    default: return inner();
  }
}
function toMd(el: HTMLElement): string {
  const body = [...el.childNodes].map(inline).join('');
  const paras = body.split(/\n{2,}/).map((p) => p.replace(/\s*\n\s*/g, '').trim()).filter(Boolean);
  if (el.tagName === 'H2') return paras.length ? '## ' + paras.join(' ') : '';
  if (el.tagName === 'H3') return paras.length ? '### ' + paras.join(' ') : '';
  if (el.tagName === 'LI') return paras.join(' ');
  return paras.join('\n\n');
}

// ---------- 見た目 ----------
const css = document.createElement('style');
css.textContent = `
[data-pt-ed]{outline:1.5px dashed rgba(23,107,135,.45);outline-offset:3px;border-radius:2px;cursor:text}
[data-pt-ed]:hover{outline-color:#176b87;background:rgba(214,240,64,.12)}
[data-pt-ed]:focus{outline:2px solid #176b87;background:rgba(214,240,64,.22)}
[data-pt-ed].pt-dirty{outline-style:solid;outline-color:#e2553a}
.pt-bar{position:fixed;left:50%;bottom:16px;transform:translateX(-50%);z-index:9999;display:flex;align-items:center;gap:6px;padding:6px;border-radius:14px;background:#0f3340;color:#fff;font:700 13px/1 system-ui,sans-serif;box-shadow:0 6px 24px rgba(0,0,0,.25);max-width:calc(100vw - 20px);flex-wrap:wrap;justify-content:center}
.pt-bar button,.pt-bar a{all:unset;cursor:pointer;padding:9px 12px;border-radius:9px;white-space:nowrap}
.pt-bar button:hover,.pt-bar a:hover{background:rgba(255,255,255,.12)}
.pt-bar .pt-save{background:#d6f040;color:#0f3340}
.pt-bar .pt-save[disabled]{opacity:.45;cursor:default}
.pt-bar .pt-tag{padding:9px 10px;color:#d6f040}
.pt-msg{position:fixed;left:50%;top:72px;transform:translateX(-50%);z-index:9999;background:#fff;color:#0f3340;border:1.5px solid #0f3340;border-radius:10px;padding:9px 14px;font:700 13px/1.5 system-ui,sans-serif;max-width:calc(100vw - 24px)}
.pt-msg[hidden]{display:none}
.pt-drafts{position:fixed;left:50%;bottom:76px;transform:translateX(-50%);z-index:9999;background:#fff;border:1.5px solid #0f3340;border-radius:12px;padding:8px;width:min(420px,calc(100vw - 24px));max-height:50vh;overflow:auto;font:14px/1.5 system-ui,sans-serif}
.pt-drafts a{display:block;padding:8px 10px;border-radius:8px;color:#0f3340;text-decoration:none}
.pt-drafts a:hover{background:#eef5f7}
.pt-drafts p{margin:6px 10px;color:#5b6b70}
@media (max-width:520px){.pt-bar{gap:2px;padding:4px;flex-wrap:nowrap}.pt-bar .pt-tag{display:none}.pt-bar button,.pt-bar a{padding:9px 9px;font-size:12px}}
.pt-draftbar{position:sticky;top:0;z-index:9998;display:flex;gap:12px;align-items:center;justify-content:center;padding:10px;background:#fff6d6;color:#5a4300;font:700 14px/1.4 system-ui,sans-serif;border-bottom:1px solid #e9d68f;flex-wrap:wrap}
.pt-off [data-pt-ed]{outline:none!important;background:none!important;cursor:auto}
.pt-img{cursor:pointer!important;outline:2px dashed rgba(23,107,135,.55);outline-offset:-2px}
.pt-img:hover{outline-color:#176b87;filter:brightness(1.04)}
.pt-img.pt-dirty{outline:3px solid #e2553a}
.pt-off .pt-img{outline:none!important;cursor:auto!important}
.pt-imgtip{position:absolute;z-index:9998;pointer-events:none;background:#0f3340;color:#fff;font:700 12px/1 system-ui,sans-serif;padding:7px 10px;border-radius:7px;white-space:nowrap}
.pt-imgtip[hidden]{display:none}
.pt-draftbar button{font:inherit;padding:7px 14px;border-radius:8px;border:0;background:#0f3340;color:#fff;cursor:pointer}
`;
document.head.append(css);

// ---------- 書き換えられる場所を準備 ----------
const origs = new WeakMap<HTMLElement, string>();
const readers = new WeakMap<HTMLElement, (el: HTMLElement) => string>();
function track(el: HTMLElement, key: string, make: (el: HTMLElement) => Change | null, read: (el: HTMLElement) => string, rich = false, onInput?: (el: HTMLElement) => boolean | void) {
  origs.set(el, read(el));
  readers.set(el, read);
  el.dataset.ptEd = key;
  // カード全体に重なったリンクより上に出す（もともと位置を決めている要素はそのまま）
  if (getComputedStyle(el).position === 'static') el.style.position = 'relative';
  el.style.zIndex = '6';
  el.contentEditable = rich ? 'true' : plainOk ? 'plaintext-only' : 'true';
  el.spellcheck = false;
  editables.push(el);
  el.addEventListener('input', () => {
    // onInput が true を返したら、変更の登録はそちらで済ませている（同じ項目が何か所もあるとき）
    if (onInput?.(el) === true) { update(); return; }
    const now = read(el);
    const dirty = now !== origs.get(el);
    el.classList.toggle('pt-dirty', dirty);
    if (dirty) { const c = make(el); if (c) changes.set(key, c); } else changes.delete(key);
    // 同じ文言（メニューとフッターなど）は、画面上の他の場所もそろえる
    if (key.startsWith('copy:')) {
      const v = text(el);
      el.setAttribute('data-ja', v);
      document.querySelectorAll<HTMLElement>(`[data-copy="${CSS.escape(key.slice(5))}"]`).forEach((o) => { if (o !== el) { o.textContent = v; o.setAttribute('data-ja', v); } });
    }
    update();
  });
  el.addEventListener('keydown', (e) => {
    // 見出し・ボタン・1行の文言では改行させない
    if (e.key === 'Enter' && !rich) { e.preventDefault(); el.blur(); }
  });
  // 貼り付けは文字だけにする（よそのサイトの色や大きさを持ち込まない）
  el.addEventListener('paste', (e) => {
    e.preventDefault();
    document.execCommand('insertText', false, e.clipboardData?.getData('text/plain') || '');
  });
}

// 同じ文言は最初の1か所だけ登録し、残りは書き換えに合わせて自動でそろえる
const seenCopy = new Set<string>();
document.querySelectorAll<HTMLElement>('[data-copy]').forEach((el) => {
  const k = el.dataset.copy!;
  if (seenCopy.has(k)) { el.dataset.ptEd = 'copy:' + k; el.contentEditable = plainOk ? 'plaintext-only' : 'true'; editables.push(el); el.addEventListener('input', () => { const first = document.querySelector<HTMLElement>(`[data-copy="${CSS.escape(k)}"]`)!; first.textContent = el.textContent; first.dispatchEvent(new Event('input')); }); return; }
  seenCopy.add(k);
  track(el, 'copy:' + k, (e) => ({ kind: 'copy', key: k, value: text(e) }), text);
});

// 記事・コート・イベントの項目。同じ項目が画面に何か所あっても（カードと記事の見出しなど）、1つの変更としてそろえる
const efFull = new Map<string, string>();
const efEls = new Map<string, HTMLElement[]>();
const efOrig = new Map<string, string>();
const partOf = (full: string, i: number) => (full.split('｜')[i] ?? '');
document.querySelectorAll<HTMLElement>('[data-ef]').forEach((el) => {
  const ef = el.dataset.ef!;
  if (!efFull.has(ef)) { efFull.set(ef, el.dataset.efFull ?? text(el)); efOrig.set(ef, efFull.get(ef)!); }
  (efEls.get(ef) ?? efEls.set(ef, []).get(ef)!).push(el);
  const [file, path] = ef.split('|');
  // 同じ項目は key を1つにまとめる（変更の数は1つ。元に戻したら変更も消える）
  const compose = (e: HTMLElement) => {
    const part = e.dataset.efPart;
    if (part == null) return text(e);
    const parts = efFull.get(ef)!.split('｜');
    parts[Number(part)] = text(e);
    return parts.filter((x, i) => i === 0 || x.trim()).join('｜');
  };
  track(el, `ef:${ef}`, (e) => ({ kind: 'ef', file, path, value: efFull.get(ef)! }), text, false, (e) => {
    // 「見出し｜副題」のように分けて見せている項目は、直した側だけ差し替えて元の形に戻す
    const full = compose(e);
    efFull.set(ef, full);
    efEls.get(ef)!.forEach((o) => {
      if (o === e) return;
      const v = o.dataset.efPart != null ? partOf(full, Number(o.dataset.efPart)) : full;
      if (o.textContent !== v) { o.textContent = v; if (o.hasAttribute('data-ja')) o.setAttribute('data-ja', v); }
    });
    if (e.hasAttribute('data-ja')) e.setAttribute('data-ja', text(e));
    // 元の値と比べて、変更を登録するか消すかを決める（どの場所で直しても同じ1つの変更）
    const dirty = full !== efOrig.get(ef);
    efEls.get(ef)!.forEach((o) => o.classList.toggle('pt-dirty', dirty));
    if (dirty) changes.set(`ef:${ef}`, { kind: 'ef', file, path, value: full }); else changes.delete(`ef:${ef}`);
    return true;
  });
});

// 本文（記事・コート・イベント）
document.querySelectorAll<HTMLElement>('[data-body]').forEach((box, bi) => {
  const file = box.dataset.body!;
  box.querySelectorAll<HTMLElement>('[data-l]').forEach((el, i) => {
    track(el, `block:${bi}:${i}`, (e) => ({ kind: 'block', file, mark: box.dataset.bodyMark!, lines: e.dataset.l!, md: toMd(e), li: e.dataset.li === '1' }), toMd, true);
  });
});

const article = document.querySelector<HTMLElement>('article[data-post-id]');
if (article?.dataset.draft) {
  const id = article.dataset.postId!;
  const bar = document.createElement('div');
  bar.className = 'pt-draftbar';
  bar.innerHTML = '<span>この記事は下書きです（サイトにはまだ出ていません）</span><button type="button">公開する</button>';
  bar.querySelector('button')!.addEventListener('click', () => {
    changes.set('publish', { kind: 'publish', id, mark: article.dataset.postMark ?? '' });
    save('公開しました。数分でサイトに載ります');
  });
  document.body.prepend(bar);
}

// 画像：/images/ の下の画像はクリックで差し替え。同じ画像を使っている場所は画面上でもすべて入れ替える
const localPath = (img: HTMLImageElement) => {
  try {
    const u = new URL(img.getAttribute('src') || '', location.href);
    if (u.origin !== location.origin || !u.pathname.startsWith('/images/') || !/\.(jpe?g|png|webp)$/i.test(u.pathname)) return null;
    return decodeURIComponent(u.pathname);
  } catch { return null; }
};
const imgTip = document.createElement('div');
imgTip.className = 'pt-imgtip';
imgTip.textContent = 'クリックで画像を差し替え';
imgTip.hidden = true;
document.body.append(imgTip);
const picker = document.createElement('input');
picker.type = 'file';
picker.accept = 'image/jpeg,image/png,image/webp';
picker.hidden = true;
document.body.append(picker);
let pickFor: string | null = null;
const MAX_SIDE = 1600; // サイトでは1600pxより大きく表示しないので、これ以上は容量を増やすだけ
const MAX_BYTES = 2.5 * 1024 * 1024; // 送るときは約1.35倍（base64）になるので、1回の通信の上限（4.5MB）に収まる大きさ
const GOOD_BYTES = 450 * 1024; // できればこの大きさまで軽くする（公開のたびに保存されるサイトの容量を増やさないため）
// 選んだ写真を、元のファイルと同じ形式（jpg / png / webp）で、大きすぎないように整える
async function prepare(file: File, path: string): Promise<Blob> {
  const ext = path.split('.').pop()!.toLowerCase();
  const type = ext === 'png' ? 'image/png' : ext === 'webp' ? 'image/webp' : 'image/jpeg';
  const bmp = await createImageBitmap(file);
  let scale = Math.min(1, MAX_SIDE / Math.max(bmp.width, bmp.height));
  for (let tries = 0; tries < 6; tries++) {
    const c = document.createElement('canvas');
    c.width = Math.round(bmp.width * scale); c.height = Math.round(bmp.height * scale);
    c.getContext('2d')!.drawImage(bmp, 0, 0, c.width, c.height);
    const q = type === 'image/png' ? undefined : Math.max(0.62, 0.82 - tries * 0.05);
    const blob: Blob | null = await new Promise((r) => c.toBlob(r, type, q));
    // 目安の大きさに収まったら決める。収まらなくても上限以下なら、最後の1回で決める
    if (blob && (blob.size <= GOOD_BYTES || (tries === 5 && blob.size <= MAX_BYTES))) return blob;
    if (tries === 5) throw new Error('big');
    if (type === 'image/png' || tries >= 2) scale *= 0.85; // 画質を少し下げても足りないときは、大きさも少し縮める
  }
  throw new Error('big');
}
const imgs: HTMLImageElement[] = [];
document.querySelectorAll<HTMLImageElement>('img').forEach((img) => {
  const path = localPath(img);
  if (!path || img.closest('.pt-bar, .site-header .brand, .footer')) return;
  img.dataset.ptImg = path;
  img.classList.add('pt-img');
  imgs.push(img);
});
// 画像の上にカーソルがあるとき（上にリンクが重なっていても）「差し替え」の案内を出す
document.addEventListener('mousemove', (e) => {
  if (!on) { imgTip.hidden = true; return; }
  const over = (e.target as HTMLElement).closest?.('[data-pt-ed]') ? undefined
    : document.elementsFromPoint(e.clientX, e.clientY).find((x) => x instanceof HTMLImageElement && x.classList.contains('pt-img'));
  if (!over) { imgTip.hidden = true; return; }
  const r = over.getBoundingClientRect();
  imgTip.style.left = `${r.left + scrollX + 8}px`; imgTip.style.top = `${r.top + scrollY + 8}px`;
  imgTip.hidden = false;
}, { passive: true });
document.addEventListener('click', (e) => {
  if (!on) return;
  const t = e.target as HTMLElement;
  if (t.closest('[data-pt-ed], .pt-bar, .pt-drafts, .pt-draftbar')) return;
  // 写真の上にカード全体のリンクが重なっていることがあるので、押した場所の下にある画像を探す
  const img = t.closest<HTMLImageElement>('img.pt-img')
    ?? (document.elementsFromPoint(e.clientX, e.clientY).find((x) => x instanceof HTMLImageElement && x.classList.contains('pt-img')) as HTMLImageElement | undefined);
  if (!img) return;
  e.preventDefault(); e.stopPropagation();
  pickFor = img.dataset.ptImg!;
  picker.value = '';
  picker.click();
}, true);
picker.addEventListener('change', async () => {
  const f = picker.files?.[0];
  const path = pickFor;
  if (!f || !path) return;
  try {
    say('画像を整えています…', 0);
    const blob = await prepare(f, path);
    const url = URL.createObjectURL(blob);
    imgs.filter((i) => i.dataset.ptImg === path).forEach((i) => { i.removeAttribute('srcset'); i.src = url; i.classList.add('pt-dirty'); });
    changes.set(`img:${path}`, { kind: 'image', path: 'public' + path, blob });
    say('画像を差し替えました。「保存」を押すとサイトに反映されます');
    update();
  } catch {
    say('この画像は使えませんでした。jpg・png・webp の、大きすぎない画像を選んでください', 10000);
  }
});

// 書き換え中はリンクに飛ばない（文字をクリックしたら編集になる）
document.addEventListener('click', (e) => {
  if (!on) return;
  const t = e.target as HTMLElement;
  if (t.closest('[data-pt-ed]') && t.closest('a')) e.preventDefault();
}, true);

// ---------- 下のバー ----------
const bar = document.createElement('div');
bar.className = 'pt-bar';
bar.innerHTML = `<span class="pt-tag">編集モード</span><button type="button" data-a="toggle">リンクを開く</button><button type="button" data-a="drafts">下書き</button><button type="button" class="pt-save" data-a="save" disabled>保存</button><button type="button" data-a="exit">終える</button>`;
document.body.append(bar);
const msg = document.createElement('div');
msg.className = 'pt-msg';
msg.hidden = true;
document.body.append(msg);
const saveBtn = bar.querySelector<HTMLButtonElement>('[data-a="save"]')!;
const toggleBtn = bar.querySelector<HTMLButtonElement>('[data-a="toggle"]')!;
let msgTimer = 0;
function say(s: string, ms = 6000) { msg.textContent = s; msg.hidden = false; clearTimeout(msgTimer); if (ms) msgTimer = window.setTimeout(() => (msg.hidden = true), ms); }
function update() { saveBtn.disabled = changes.size === 0; saveBtn.textContent = changes.size ? `保存（${changes.size}）` : '保存'; }

function setOn(v: boolean) {
  on = v;
  editables.forEach((el) => { el.contentEditable = v ? (el.closest('.prose') ? 'true' : plainOk ? 'plaintext-only' : 'true') : 'false'; });
  document.documentElement.classList.toggle('pt-off', !v);
  toggleBtn.textContent = v ? 'リンクを開く' : '書き換えに戻る';
  imgTip.hidden = true;
}

const blobToBase64 = (b: Blob) => new Promise<string>((res, rej) => { const r = new FileReader(); r.onload = () => res(String(r.result).split(',')[1]); r.onerror = rej; r.readAsDataURL(b); });
const post = (body: object) => fetch('/api/edit', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PT-Edit': '1' }, body: JSON.stringify(body) }).then((x) => x.json());

async function save(okText = '保存しました。2〜3分でサイトに反映されます') {
  if (!changes.size) return;
  saveBtn.disabled = true;
  say('保存しています…', 0);
  try {
    // 画像は1枚ずつ先に送る（1回の通信で送れる大きさに限りがあるため）
    const images = [...changes.values()].filter((c): c is Extract<Change, { kind: 'image' }> => c.kind === 'image');
    for (const [i, c] of images.entries()) {
      if (c.sha) continue;
      say(`画像を送っています（${i + 1}/${images.length}）…`, 0);
      const r = await post({ action: 'upload', path: c.path, data: await blobToBase64(c.blob!) });
      if (!r.ok) { say(r.error || '画像を送れませんでした', 12000); update(); return; }
      c.sha = r.sha;
    }
    say('保存しています…', 0);
    const payload = [...changes.values()].map((c) => (c.kind === 'image' ? { kind: 'image', path: c.path, sha: c.sha } : c));
    const r = await post({ action: 'save', changes: payload });
    if (!r.ok) { say(r.error || '保存できませんでした', 12000); update(); return; }
    // 続けて同じページを直せるように：本文ごとに、段落の行数が変わった分だけ後ろの行番号をずらし、本文の印を新しくする
    document.querySelectorAll<HTMLElement>('[data-body]').forEach((box) => {
      const file = box.dataset.body!;
      const saved = [...changes.values()].filter((c): c is Extract<Change, { kind: 'block' }> => c.kind === 'block' && c.file === file)
        .map((c) => { const [s, e] = c.lines.split(':').map(Number); return { s, e, n: c.li ? (c.md ? 1 : 0) : c.md ? c.md.split('\n').length : 0 }; })
        .sort((x, y) => x.s - y.s);
      if (saved.length) {
        const shiftOf = (line: number) => saved.filter((b) => b.e < line).reduce((t, b) => t + b.n - (b.e - b.s + 1), 0);
        box.querySelectorAll<HTMLElement>('[data-l]').forEach((el) => {
          const [s, e] = el.dataset.l!.split(':').map(Number);
          const own = saved.find((b) => b.s === s);
          const d = shiftOf(s);
          if (own && own.n === 0) { el.removeAttribute('data-l'); el.contentEditable = 'false'; el.removeAttribute('data-pt-ed'); editables.splice(editables.indexOf(el), 1); return; }
          el.dataset.l = own ? `${s + d}:${s + d + own.n - 1}` : `${s + d}:${e + d}`;
        });
      }
      if (r.marks?.[file]) box.dataset.bodyMark = r.marks[file];
    });
    if (article && r.marks?.[article.dataset.postId!]) article.dataset.postMark = r.marks[article.dataset.postId!];
    changes.clear();
    editables.forEach((el) => { el.classList.remove('pt-dirty'); const rd = readers.get(el); if (rd) origs.set(el, rd(el)); });
    imgs.forEach((i) => i.classList.remove('pt-dirty'));
    efFull.forEach((v, k) => efOrig.set(k, v));
    if (article?.dataset.draft && r.published) document.querySelector('.pt-draftbar')?.remove();
    say(okText);
  } catch (err) {
    console.error('pt-edit save', err);
    say('通信できませんでした。もう一度押してください', 12000);
  }
  update();
}

bar.addEventListener('click', async (e) => {
  const a = (e.target as HTMLElement).closest<HTMLElement>('[data-a]')?.dataset.a;
  if (a === 'save') save();
  if (a === 'toggle') setOn(!on);
  if (a === 'exit') {
    if (changes.size && !confirm('保存していない変更があります。終えてよいですか？')) return;
    changes.clear();
    await post({ action: 'logout' });
    location.reload();
  }
  if (a === 'drafts') {
    const old = document.querySelector('.pt-drafts');
    if (old) { old.remove(); return; }
    const box = document.createElement('div');
    box.className = 'pt-drafts';
    box.innerHTML = '<p>読み込んでいます…</p>';
    document.body.append(box);
    const list: { title: string; url: string }[] = await fetch('/edit/drafts.json', { cache: 'no-store' }).then((r) => r.json()).catch(() => []);
    box.innerHTML = list.length ? '' : '<p>いま下書きはありません</p>';
    list.forEach((d) => { const l = document.createElement('a'); l.href = d.url; l.textContent = d.title; box.append(l); });
  }
});

window.addEventListener('beforeunload', (e) => { if (changes.size) { e.preventDefault(); e.returnValue = ''; } });
update();
