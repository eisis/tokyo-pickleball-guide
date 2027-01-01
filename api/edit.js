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
//   {kind:'ef', file:'courts/ID', path:'price', value}  記事・コート・イベントの front matter の1項目（元の書き方を崩さず値だけ置き換える）
//   {kind:'block', file, mark, lines, md, li?}          本文の段落・見出し・1行の箇条書き（posts 以外も file で指す）
//   {kind:'image', path:'public/images/…', sha}         画像の差し替え（先に action:'upload' で送り、返った sha を渡す）
//   mark は記事ページを作ったときの本文の印。いまの本文と違えば（ページが古ければ）保存しない
//
// 必要な環境変数（Vercel > Settings > Environment Variables）
//   EDIT_PASSWORD         編集モードの合言葉（運営者だけが知る）
//   GITHUB_SUBMIT_TOKEN   このリポジトリの Contents 読み書き権限（掲載フォームと共用）
// ============================================================
import crypto from 'node:crypto';
import { parseDocument } from 'yaml';
import { readFile, commitToMain, githubReady, createBlob } from './_lib/github.js';
import { splitPost, textMark } from './_lib/post-file.js';

const DAYS = 30;
const COPY_PATH = 'src/data/copy.json';
const postPath = (id) => `src/content/posts/${id}.md`;
// 編集できるファイル：記事・コート・イベント（"posts/記事ID" の形で指す）
const FILE_RE = /^(posts|courts|events)\/[a-z0-9][a-z0-9-]*$/;
const filePath = (key) => `src/content/${key}.md`;
const FILE_LABEL = { posts: '記事', courts: 'コート', events: 'イベント' };
// 差し替えできる画像：public/images の下の jpg・png・webp だけ
const IMAGE_RE = /^public\/images\/[A-Za-z0-9_\-/.]+\.(jpe?g|png|webp)$/i;
const MAGIC = { jpg: 'ffd8ff', jpeg: 'ffd8ff', png: '89504e47', webp: '52494646' };

// front matter の1つの値だけを、元の書き方を崩さずに置き換える（ほかの行には触れない）
function setScalar(fm, path, value) {
  const inner = fm.replace(/^---\r?\n/, '').replace(/\r?\n---\r?\n$/, '');
  const head = fm.slice(0, fm.indexOf(inner));
  const tail = fm.slice(fm.indexOf(inner) + inner.length);
  const doc = parseDocument(inner);
  const keys = path.split('.').map((k) => (/^\d+$/.test(k) ? Number(k) : k)); // sessions.0.title のような番号も
  const node = doc.getIn(keys, true);
  if (!node || typeof node.value !== 'string' || !node.range) throw new Error(`この項目は変更できません：${path}`);
  const next = inner.slice(0, node.range[0]) + JSON.stringify(value) + inner.slice(node.range[1]);
  if (parseDocument(next).getIn(keys) !== value) throw new Error(`うまく書き換えられませんでした：${path}`);
  return head + next + tail;
}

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
  if (body.action === 'upload') {
    // 画像を先に送る：大きさと中身（拡張子どおりの画像か）を確かめてから GitHub に置く
    if (!githubReady()) return res.status(500).json({ ok: false, error: '保存の設定（GitHub）がまだです' });
    const path = String(body.path || '');
    if (!IMAGE_RE.test(path) || path.includes('..')) return res.status(400).json({ ok: false, error: '差し替えできない画像です' });
    const data = String(body.data || '');
    const buf = Buffer.from(data, 'base64');
    if (buf.length < 100 || buf.length > 3.5 * 1024 * 1024) return res.status(400).json({ ok: false, error: '画像が大きすぎるか、読み込めません' });
    const ext = path.split('.').pop().toLowerCase();
    if (!buf.toString('hex', 0, 4).startsWith(MAGIC[ext])) return res.status(400).json({ ok: false, error: '画像の形式が合いません' });
    try { return res.status(200).json({ ok: true, sha: await createBlob(data) }); }
    catch (e) { console.error('upload failed', e); return res.status(500).json({ ok: false, error: '画像を送れませんでした' }); }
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

    // 2) 記事・コート・イベントのファイル（古い形の {id, field} も受け付ける）
    const norm = changes.map((c) => {
      if (c.kind === 'image') return c;
      const file = c.file ?? (c.id ? `posts/${c.id}` : null);
      if (c.kind === 'field') return { ...c, kind: 'ef', file, path: c.field };
      return { ...c, file };
    });
    const keys = [...new Set(norm.filter((c) => c.file).map((c) => String(c.file)))];
    for (const key of keys) {
      if (!FILE_RE.test(key)) throw new Error('ファイルの指定が不正です');
      const text = await readFile(filePath(key));
      if (text == null) throw new Error(`見つかりません：${key}`);
      let { fm, body: md } = splitPost(text);
      const mine = norm.filter((c) => c.file === key);
      // 本文の行を書き換えるときだけ、ページが古くないか確かめる（front matter の項目と公開は、行の位置に頼らないので確かめない）
      if (mine.some((c) => c.kind === 'block' && c.mark !== textMark(md))) {
        return res.status(409).json({ ok: false, error: 'このページは開いた後に更新されています。保存されていない変更を控えてから、ページを再読み込みしてください' });
      }
      // 本文：ページの行番号は「先頭の空行を除いた本文」の何行目か
      const lines = md.split('\n');
      const lead = lines.findIndex((l) => l.trim() !== '');
      const blocks = mine.filter((c) => c.kind === 'block')
        .map((c) => { const [s, e] = String(c.lines).split(':').map(Number); return { s, e, li: !!c.li, md: clean(c.md, 8000) }; })
        .sort((a, b) => b.s - a.s);
      for (const b of blocks) {
        if (!(b.s >= 1 && b.e >= b.s && lead + b.e <= lines.length)) throw new Error('本文の場所が不正です');
        if (/^---\s*$/m.test(b.md)) throw new Error('「---」だけの行は使えません');
        if (b.li) {
          // 箇条書きの1項目：行頭の「- 」や「1. 」はそのまま残し、文字だけ置き換える
          const orig = lines[lead + b.s - 1];
          const m = orig.match(/^(\s*(?:[-*+]|\d+[.)])\s+)/);
          if (!m) throw new Error('箇条書きの場所が不正です');
          if (!b.md) lines.splice(lead + b.s - 1, 1); else lines[lead + b.s - 1] = m[1] + b.md.replace(/\s*\n+\s*/g, ' ');
          continue;
        }
        lines.splice(lead + b.s - 1, b.e - b.s + 1, ...(b.md ? b.md.split('\n') : []));
      }
      md = lines.join('\n');
      // front matter の項目（タイトル・料金・営業時間など）
      const efs = mine.filter((c) => c.kind === 'ef');
      for (const c of efs) {
        if (!/^[a-zA-Z]+(\.([a-zA-Z]+|\d{1,3}))*$/.test(String(c.path))) throw new Error('項目の指定が不正です');
        const v = clean(c.value, 2000);
        if (!v && ['title', 'name', 'description', 'description.ja'].includes(c.path)) throw new Error('タイトル・名前・説明は空にできません');
        fm = setScalar(fm, String(c.path), ['title', 'name', 'description'].includes(c.path) ? v.replace(/\n+/g, ' ') : v);
      }
      // 公開
      if (key.startsWith('posts/') && mine.some((c) => c.kind === 'publish')) {
        fm = fm.replace(/^draft:\s*true\s*$/m, 'draft: false');
        notes.push(`公開 ${key.slice(6)}`);
        published = true;
      }
      if (blocks.length || efs.length) notes.push(`${FILE_LABEL[key.split('/')[0]]} ${key.split('/')[1]}`);
      marks[key] = textMark(md);
      if (key.startsWith('posts/')) marks[key.slice(6)] = marks[key];
      files.push({ path: filePath(key), content: fm + md });
    }

    // 3) 画像の差し替え（先に upload で送った画像を、同じ場所のファイルとして置き換える）
    for (const c of norm.filter((c) => c.kind === 'image')) {
      if (!IMAGE_RE.test(String(c.path)) || String(c.path).includes('..')) throw new Error('差し替えできない画像です');
      if (!/^[a-f0-9]{40}$/.test(String(c.sha))) throw new Error('画像の指定が不正です');
      files.push({ path: String(c.path), sha: String(c.sha) });
      notes.push(`画像 ${String(c.path).replace('public/images/', '')}`);
    }
    if (!files.length) return res.status(400).json({ ok: false, error: '変更がありません' });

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
