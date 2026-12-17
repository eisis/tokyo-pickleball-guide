// サイトの文言（見出し・説明文・ボタンの文字など）。中身は src/data/copy.json
// 編集モード（/edit/）でサイト上の文字を直接書き換えると、この JSON が更新される
import COPY from '../data/copy.json';

const TABLE = COPY as Record<string, string>;
export const c = (key: string): string => TABLE[key] ?? key;

// 文言がまだ登録されていないときは fallback を使う（例：トップの「はじめる」に新しい記事を足したとき）
export const cOr = (key: string, fallback: string): string => TABLE[key] ?? fallback;
