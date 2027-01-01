// 編集モード用：記事本文の「段落・見出し」に、元の Markdown の行番号（data-l="開始:終了"）を付ける。
// 編集モードで書き換えた段落は、この行だけを置き換えて保存する（ほかの行には触れない）。
// 1行の箇条書きの項目も対象。写真・表・箱など形の決まった部分は対象外（そこは Claude に頼む）
const SIMPLE = new Set(['a', 'strong', 'b', 'em', 'i', 'code', 'br']);
const simple = (n) => n.type === 'text' || (n.type === 'element' && SIMPLE.has(n.tagName) && (n.children || []).every(simple));

export default function rehypeSrcline() {
  return (tree) => {
    for (const n of tree.children || []) {
      // 箇条書き：1行で書かれた項目だけ（入れ子や複数行の項目は対象外）
      if (n.type === 'element' && (n.tagName === 'ul' || n.tagName === 'ol')) {
        for (const li of n.children || []) {
          if (li.type !== 'element' || li.tagName !== 'li' || !li.position || li.position.start.line !== li.position.end.line) continue;
          if (!(li.children || []).every(simple)) continue;
          li.properties = { ...li.properties, dataL: `${li.position.start.line}:${li.position.end.line}`, dataLi: '1' };
        }
        continue;
      }
      if (n.type !== 'element' || !['p', 'h2', 'h3'].includes(n.tagName) || !n.position) continue;
      if (!(n.children || []).every(simple)) continue;
      n.properties = { ...n.properties, dataL: `${n.position.start.line}:${n.position.end.line}` };
    }
  };
}
