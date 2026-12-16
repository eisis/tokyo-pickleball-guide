// サイト名・キャッチコピーなど、サイト全体の文言はここだけで管理する
export const SITE = {
  name: 'Pickleball Tokyo',
  url: 'https://www.pickleball-tokyo.com',
  // 検索結果に出る説明文
  description:
    '東京発のピックルボール・マガジン。世界のプロ選手やギアの特集、国内外の大会ニュース、はじめ方のガイド、東京近郊（東京・神奈川・千葉・埼玉）のコート情報まで毎日更新。',
} as const;

/** 構造化データ（<script type="application/ld+json">）に安全に埋め込む。「</script>」などで抜け出せないよう < > & を逃がす */
export const ldJson = (data: unknown) =>
  JSON.stringify(data).replace(/</g, '\\u003c').replace(/>/g, '\\u003e').replace(/&/g, '\\u0026');
