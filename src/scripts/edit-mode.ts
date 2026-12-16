// 編集モード（/edit/ で合言葉を入れたブラウザだけで動く）
// サイト上の文字をクリックしてその場で書き換え、「保存」で GitHub に書き込む（数分でサイトに反映）
//   ・サイトの文言  [data-copy]                   見出し・説明文・ボタンの文字・メニュー名
//   ・記事          [data-post-field]             タイトル・説明文
//                   .prose [data-l]               本文の段落・見出し（写真・表・箱・リストは対象外）
//   ・下書きの記事  article[data-draft]           「公開する」ボタン
type Change =
  | { kind: 'copy'; key: string; value: string }
  | { kind: 'field'; id: string; mark: string; field: string; value: string }
  | { kind: 'block'; id: string; mark: string; lines: string; md: string }
  | { kind: 'publish'; id: string; mark: string };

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
.pt-draftbar button{font:inherit;padding:7px 14px;border-radius:8px;border:0;background:#0f3340;color:#fff;cursor:pointer}
`;
document.head.append(css);

// ---------- 書き換えられる場所を準備 ----------
const origs = new WeakMap<HTMLElement, string>();
const readers = new WeakMap<HTMLElement, (el: HTMLElement) => string>();
function track(el: HTMLElement, key: string, make: (el: HTMLElement) => Change | null, read: (el: HTMLElement) => string, rich = false) {
  origs.set(el, read(el));
  readers.set(el, read);
  el.dataset.ptEd = key;
  el.contentEditable = rich ? 'true' : plainOk ? 'plaintext-only' : 'true';
  el.spellcheck = false;
  editables.push(el);
  el.addEventListener('input', () => {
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

const article = document.querySelector<HTMLElement>('article[data-post-id]');
if (article) {
  const id = article.dataset.postId!;
  const mark = () => article.dataset.postMark!;
  article.querySelectorAll<HTMLElement>('[data-post-field]').forEach((el) => {
    const field = el.dataset.postField!;
    track(el, `field:${field}`, (e) => ({ kind: 'field', id, mark: mark(), field, value: text(e) }), text);
  });
  article.querySelectorAll<HTMLElement>('.prose [data-l]').forEach((el, i) => {
    track(el, `block:${i}`, (e) => ({ kind: 'block', id, mark: mark(), lines: e.dataset.l!, md: toMd(e) }), toMd, true);
  });
  if (article.dataset.draft) {
    const bar = document.createElement('div');
    bar.className = 'pt-draftbar';
    bar.innerHTML = '<span>この記事は下書きです（サイトにはまだ出ていません）</span><button type="button">公開する</button>';
    bar.querySelector('button')!.addEventListener('click', () => {
      changes.set('publish', { kind: 'publish', id, mark: mark() });
      save('公開しました。数分でサイトに載ります');
    });
    document.body.prepend(bar);
  }
}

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
}

async function save(okText = '保存しました。2〜3分でサイトに反映されます') {
  if (!changes.size) return;
  saveBtn.disabled = true;
  say('保存しています…', 0);
  try {
    const r = await fetch('/api/edit', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PT-Edit': '1' }, body: JSON.stringify({ action: 'save', changes: [...changes.values()] }) }).then((x) => x.json());
    if (!r.ok) { say(r.error || '保存できませんでした', 12000); update(); return; }
    // 続けて同じ記事を直せるように：段落の行数が変わった分だけ、後ろの段落の行番号をずらす
    const saved = [...changes.values()].filter((c): c is Extract<Change, { kind: 'block' }> => c.kind === 'block')
      .map((c) => { const [s, e] = c.lines.split(':').map(Number); return { s, e, n: c.md ? c.md.split('\n').length : 0 }; })
      .sort((x, y) => x.s - y.s);
    if (saved.length && article) {
      const blocks = [...article.querySelectorAll<HTMLElement>('.prose [data-l]')];
      const shiftOf = (line: number) => saved.filter((b) => b.e < line).reduce((t, b) => t + b.n - (b.e - b.s + 1), 0);
      blocks.forEach((el) => {
        const [s, e] = el.dataset.l!.split(':').map(Number);
        const own = saved.find((b) => b.s === s);
        const d = shiftOf(s);
        if (own && own.n === 0) { el.removeAttribute('data-l'); el.contentEditable = 'false'; el.removeAttribute('data-pt-ed'); editables.splice(editables.indexOf(el), 1); return; }
        el.dataset.l = own ? `${s + d}:${s + d + own.n - 1}` : `${s + d}:${e + d}`;
      });
    }
    if (article && r.marks?.[article.dataset.postId!]) article.dataset.postMark = r.marks[article.dataset.postId!];
    changes.clear();
    editables.forEach((el) => { el.classList.remove('pt-dirty'); const rd = readers.get(el); if (rd) origs.set(el, rd(el)); });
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
    await fetch('/api/edit', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PT-Edit': '1' }, body: JSON.stringify({ action: 'logout' }) });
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
