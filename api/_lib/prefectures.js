// ============================================================
// 都道府県の一覧（全国47）。サイト・フォーム・受付APIのすべてがここを使う
// ・並び順もこの順番（北から）。ただしサイトの一覧では、掲載中のものだけが出る
// ・region はフォームの選択肢のまとまりと、エリア一覧の見出しに使う
// ============================================================

/** @type {Record<string, { ja: string, full: string, en: string, region: string }>} */
export const PREFECTURES = {
  hokkaido: { ja: '北海道', full: '北海道', en: 'Hokkaido', region: '北海道・東北' },
  aomori: { ja: '青森', full: '青森県', en: 'Aomori', region: '北海道・東北' },
  iwate: { ja: '岩手', full: '岩手県', en: 'Iwate', region: '北海道・東北' },
  miyagi: { ja: '宮城', full: '宮城県', en: 'Miyagi', region: '北海道・東北' },
  akita: { ja: '秋田', full: '秋田県', en: 'Akita', region: '北海道・東北' },
  yamagata: { ja: '山形', full: '山形県', en: 'Yamagata', region: '北海道・東北' },
  fukushima: { ja: '福島', full: '福島県', en: 'Fukushima', region: '北海道・東北' },
  tokyo: { ja: '東京', full: '東京都', en: 'Tokyo', region: '関東' },
  kanagawa: { ja: '神奈川', full: '神奈川県', en: 'Kanagawa', region: '関東' },
  saitama: { ja: '埼玉', full: '埼玉県', en: 'Saitama', region: '関東' },
  chiba: { ja: '千葉', full: '千葉県', en: 'Chiba', region: '関東' },
  ibaraki: { ja: '茨城', full: '茨城県', en: 'Ibaraki', region: '関東' },
  tochigi: { ja: '栃木', full: '栃木県', en: 'Tochigi', region: '関東' },
  gunma: { ja: '群馬', full: '群馬県', en: 'Gunma', region: '関東' },
  niigata: { ja: '新潟', full: '新潟県', en: 'Niigata', region: '中部' },
  toyama: { ja: '富山', full: '富山県', en: 'Toyama', region: '中部' },
  ishikawa: { ja: '石川', full: '石川県', en: 'Ishikawa', region: '中部' },
  fukui: { ja: '福井', full: '福井県', en: 'Fukui', region: '中部' },
  yamanashi: { ja: '山梨', full: '山梨県', en: 'Yamanashi', region: '中部' },
  nagano: { ja: '長野', full: '長野県', en: 'Nagano', region: '中部' },
  gifu: { ja: '岐阜', full: '岐阜県', en: 'Gifu', region: '中部' },
  shizuoka: { ja: '静岡', full: '静岡県', en: 'Shizuoka', region: '中部' },
  aichi: { ja: '愛知', full: '愛知県', en: 'Aichi', region: '中部' },
  mie: { ja: '三重', full: '三重県', en: 'Mie', region: '近畿' },
  shiga: { ja: '滋賀', full: '滋賀県', en: 'Shiga', region: '近畿' },
  kyoto: { ja: '京都', full: '京都府', en: 'Kyoto', region: '近畿' },
  osaka: { ja: '大阪', full: '大阪府', en: 'Osaka', region: '近畿' },
  hyogo: { ja: '兵庫', full: '兵庫県', en: 'Hyogo', region: '近畿' },
  nara: { ja: '奈良', full: '奈良県', en: 'Nara', region: '近畿' },
  wakayama: { ja: '和歌山', full: '和歌山県', en: 'Wakayama', region: '近畿' },
  tottori: { ja: '鳥取', full: '鳥取県', en: 'Tottori', region: '中国・四国' },
  shimane: { ja: '島根', full: '島根県', en: 'Shimane', region: '中国・四国' },
  okayama: { ja: '岡山', full: '岡山県', en: 'Okayama', region: '中国・四国' },
  hiroshima: { ja: '広島', full: '広島県', en: 'Hiroshima', region: '中国・四国' },
  yamaguchi: { ja: '山口', full: '山口県', en: 'Yamaguchi', region: '中国・四国' },
  tokushima: { ja: '徳島', full: '徳島県', en: 'Tokushima', region: '中国・四国' },
  kagawa: { ja: '香川', full: '香川県', en: 'Kagawa', region: '中国・四国' },
  ehime: { ja: '愛媛', full: '愛媛県', en: 'Ehime', region: '中国・四国' },
  kochi: { ja: '高知', full: '高知県', en: 'Kochi', region: '中国・四国' },
  fukuoka: { ja: '福岡', full: '福岡県', en: 'Fukuoka', region: '九州・沖縄' },
  saga: { ja: '佐賀', full: '佐賀県', en: 'Saga', region: '九州・沖縄' },
  nagasaki: { ja: '長崎', full: '長崎県', en: 'Nagasaki', region: '九州・沖縄' },
  kumamoto: { ja: '熊本', full: '熊本県', en: 'Kumamoto', region: '九州・沖縄' },
  oita: { ja: '大分', full: '大分県', en: 'Oita', region: '九州・沖縄' },
  miyazaki: { ja: '宮崎', full: '宮崎県', en: 'Miyazaki', region: '九州・沖縄' },
  kagoshima: { ja: '鹿児島', full: '鹿児島県', en: 'Kagoshima', region: '九州・沖縄' },
  okinawa: { ja: '沖縄', full: '沖縄県', en: 'Okinawa', region: '九州・沖縄' },
};

/** 保存する値の一覧（content.config.ts の z.enum に渡す） */
export const PREF_IDS = /** @type {[string, ...string[]]} */ (Object.keys(PREFECTURES));

/** フォームの選択肢（{ v, label }）。首都圏を先頭に出す */
const HOME = ['tokyo', 'kanagawa', 'chiba', 'saitama'];
export const PREFECTURE_SELECT = [
  ...HOME.map((v) => ({ v, label: PREFECTURES[v].full })),
  ...PREF_IDS.filter((v) => !HOME.includes(v)).map((v) => ({ v, label: PREFECTURES[v].full })),
];
