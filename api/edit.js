// ============================================================
// 編集モードAPI（Vercel Serverless Function）
//   POST /api/edit {action:'login', password}  → 合言葉が合えば編集モードのクッキーを渡す
//   POST /api/edit {action:'logout'}           → クッキーを消す
//   POST /api/edit {action:'save', changes}    → 変更を main に1つのコミットで保存（Vercel が自動で公開）
//
// 変更の種類（changes の中身）
//   {kind:'copy',  key, value}                   サイトの文言（src/data/copy.json）
//   {kind:'field', id, mark, field, value}       記事のタイトル・説明文（title / description）
//   {kind:'block', id, mark, lines:'開始:終了', md} 記事本文の段落・見出し（その行だけ置き換える）
//   {kind:'publish', id, mark}                   下書きを公開する（draft: true → false）
//   mark は記事ページを作ったときの本文の印。いまの本文と違えば（ページが古ければ）保存しない
//
// 必要な環境変数（Vercel > Settings > Environment Variables）
//   EDIT_PASSWORD         編集モードの合言葉（運営者だけが知る）
//   GITHUB_SUBMIT_TOKEN   このリポジトリの Contents 読み書き権限（掲載フォームと共用）
// ============================================================
import crypto from 'node:crypto';
import { readFile, commitToMain, githubReady } from './_lib/github.js';
import { splitPost, textMark } from './_lib/post-file.js';

const DAYS = 30;
const COPY_PATH = 'src/data/copy.json';
const postPath = (id) => `src/content/posts/${id}.md`;

const sign = (exp) => crypto.createHmac('sha256', process.env.EDIT_PASSWORD).update(`pt-edit:${exp}`).digest('hex');
function authed(req) {
  if (!process.env.EDIT_PASSWORD) return false;
  const m = (req.headers.cookie || '').match(/(?:^|;\s*)pt_edit=(\d+)\.([a-f0-9]{64})/);
  if (!m || Number(m[1]) < Date.now()) return false;
  const a = Buffer.from(m[2]), b = Buffer.from(sign(m[1]));
  return a.length === b.length && crypto.timingSafeEqual(a, b);
}
const cookie = (name, value, maxAge, httpOnly) =>
  `${name}=${value}; Path=/; Max-Age=${maxAge}; Secure; SameSite=Strict${httpOnly ? '; HttpOnly' : ''}`;

// YAML の1行（title: …）を、記号が入っていても壊れない書き方にする
const yamlStr = (v) => JSON.stringify(v);
const clean = (v, max) => String(v ?? '').replace(/\r/g, '').trim().slice(0, max);

export default async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  if (req.method !== 'POST') return res.status(405).json({ ok: false });
  // ほかのサイトからの送信を防ぐ（同じサイトの画面だけがこの見出しを付ける）
  if (req.headers['x-pt-edit'] !== '1') return res.status(403).json({ ok: false });
  const body = typeof req.body === 'string' ? JSON.parse(req.body || '{}') : (req.body || {});

  if (body.action === 'login') {
    const pw = String(body.password || '');
    const want = process.env.EDIT_PASSWORD || '';
    const ok = want && pw.length === want.length && crypto.timingSafeEqual(Buffer.from(pw), Buffer.from(want));
    if (!ok) { await new Promise((r) => setTimeout(r, 1200)); return res.status(401).json({ ok: false, error: '合言葉が違います' }); }
    const exp = Date.now() + DAYS * 864e5;
    res.setHeader('Set-Cookie', [cookie('pt_edit', `${exp}.${sign(exp)}`, DAYS * 86400, true), cookie('pt_editor', '1', DAYS * 86400, false)]);
    return res.status(200).json({ ok: true });
  }
  if (body.action === 'logout') {
    res.setHeader('Set-Cookie', [cookie('pt_edit', '', 0, true), cookie('pt_editor', '', 0, false)]);
    return res.status(200).json({ ok: true });
  }
  if (!authed(req)) {
    res.setHeader('Set-Cookie', cookie('pt_editor', '', 0, false));
    return res.status(401).json({ ok: false, error: 'ログインが切れました。/edit/ から入り直してください' });
  }
  if (body.action !== 'save') return res.status(400).json({ ok: false });
  if (!githubReady()) return res.status(500).json({ ok: false, error: '保存の設定（GitHub）がまだです' });

  try {
    const changes = Array.isArray(body.changes) ? body.changes.slice(0, 300) : [];
    if (!changes.length) return res.status(400).json({ ok: false, error: '変更がありません' });
    const files = [];
    const notes = [];
    const marks = {};
    let published = false;

    // 1) サイトの文言
    const copyChanges = changes.filter((c) => c.kind === 'copy');
    if (copyChanges.length) {
      const table = JSON.parse((await readFile(COPY_PATH)) || '{}');
      for (const c of copyChanges) {
        if (!(c.key in table)) throw new Error(`知らない文言です：${c.key}`);
        table[c.key] = clean(c.value, 400);
        notes.push(`文言 ${c.key}`);
      }
      files.push({ path: COPY_PATH, content: JSON.stringify(table, null, 2) + '\n' });
    }

    // 2) 記事
    const ids = [...new Set(changes.filter((c) => c.id).map((c) => String(c.id)))];
    for (const id of ids) {
      if (!/^[a-z0-9][a-z0-9-]*$/.test(id)) throw new Error('記事の指定が不正です');
      const text = await readFile(postPath(id));
      if (text == null) throw new Error(`記事が見つかりません：${id}`);
      let { fm, body: md } = splitPost(text);
      const mine = changes.filter((c) => c.id === id);
      // 本文の行を書き換えるときだけ、ページが古くないか確かめる（タイトル・説明文・公開は前置きだけなので確かめない）
      if (mine.some((c) => c.kind === 'block' && c.mark !== textMark(md))) {
        return res.status(409).json({ ok: false, error: 'この記事はページを開いた後に更新されています。保存されていない変更を控えてから、ページを再読み込みしてください' });
      }
      // 本文：記事ページの行番号は「先頭の空行を除いた本文」の何行目か
      const lines = md.split('\n');
      const lead = lines.findIndex((l) => l.trim() !== '');
      const blocks = mine.filter((c) => c.kind === 'block')
        .map((c) => { const [s, e] = String(c.lines).split(':').map(Number); return { s, e, md: clean(c.md, 8000) }; })
        .sort((a, b) => b.s - a.s);
      for (const b of blocks) {
        if (!(b.s >= 1 && b.e >= b.s && lead + b.e <= lines.length)) throw new Error('本文の場所が不正です');
        if (/^---\s*$/m.test(b.md)) throw new Error('「---」だけの行は使えません');
        lines.splice(lead + b.s - 1, b.e - b.s + 1, ...(b.md ? b.md.split('\n') : []));
      }
      md = lines.join('\n');
      // タイトル・説明文
      for (const c of mine.filter((c) => c.kind === 'field')) {
        if (!['title', 'description'].includes(c.field)) throw new Error('変更できない項目です');
        const v = clean(c.value, 300).replace(/\n+/g, ' ');
        if (!v) throw new Error('タイトル・説明文は空にできません');
        const re = new RegExp(`^${c.field}:.*$`, 'm');
        if (!re.test(fm)) throw new Error(`${c.field} が見つかりません`);
        fm = fm.replace(re, `${c.field}: ${yamlStr(v)}`);
      }
      // 公開
      if (mine.some((c) => c.kind === 'publish')) {
        fm = fm.replace(/^draft:\s*true\s*$/m, 'draft: false');
        notes.push(`公開 ${id}`);
        published = true;
      }
      if (blocks.length || mine.some((c) => c.kind === 'field')) notes.push(`記事 ${id}`);
      marks[id] = textMark(md);
      files.push({ path: postPath(id), content: fm + md });
    }

    const sha = await commitToMain({
      message: `編集モードで更新：${notes.slice(0, 6).join('、')}${notes.length > 6 ? ' ほか' : ''}`,
      files,
      authorName: 'Pickleball Tokyo 編集モード',
    });
    return res.status(200).json({ ok: true, sha, marks, published });
  } catch (e) {
    console.error('edit save failed', e);
    return res.status(400).json({ ok: false, error: e.message || '保存に失敗しました' });
  }
}
