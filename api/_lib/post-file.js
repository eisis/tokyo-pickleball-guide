// 記事ファイル（src/content/posts/*.md）を「前置き（---で囲んだ設定）」と「本文」に分ける。
// 編集モードの保存（api/edit.js）と、記事ページ（行番号の確認用の印）の両方で同じ分け方を使う
export function splitPost(text) {
  const m = text.match(/^---\r?\n[\s\S]*?\r?\n---\r?\n/);
  const fm = m ? m[0] : '';
  return { fm, body: text.slice(fm.length) };
}

// 本文が保存のときと同じかを確かめる短い印（FNV-1a）。ページを作った後に本文が変わっていたら保存を止める
export function textMark(s) {
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193); }
  return (h >>> 0).toString(16);
}
