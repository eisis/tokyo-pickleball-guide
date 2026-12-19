// コートに関する共通の決まりごと。表示名・並び順・リンクの作り方はここだけで管理する。
// 都道府県は全国47を api/_lib/prefectures.js で管理（サイトの一覧には掲載があるところだけ出る）。
import { getCollection, type CollectionEntry } from 'astro:content';
import { PREFECTURES as ALL_PREFECTURES } from '../../api/_lib/prefectures.js';

export type Court = CollectionEntry<'courts'>;
export type Environment = 'indoor' | 'outdoor';

// 並び順もこの順番になる（北から）
export const PREFECTURES = ALL_PREFECTURES;

// 絞り込み用の地方。サイトの軸である首都圏（1都3県）を先頭に独立させ、残りの関東は「北関東」とする
const METRO = ['tokyo', 'kanagawa', 'chiba', 'saitama'];
export const REGIONS = {
  metro: { ja: '首都圏', en: 'Greater Tokyo' },
  'hokkaido-tohoku': { ja: '北海道・東北', en: 'Hokkaido & Tohoku' },
  'kita-kanto': { ja: '北関東', en: 'North Kanto' },
  chubu: { ja: '中部', en: 'Chubu' },
  kinki: { ja: '近畿', en: 'Kansai' },
  'chugoku-shikoku': { ja: '中国・四国', en: 'Chugoku & Shikoku' },
  'kyushu-okinawa': { ja: '九州・沖縄', en: 'Kyushu & Okinawa' },
} as const;
export type Region = keyof typeof REGIONS;
const REGION_BY_LABEL: Record<string, Region> = {
  '北海道・東北': 'hokkaido-tohoku', '関東': 'kita-kanto', '中部': 'chubu', '近畿': 'kinki', '中国・四国': 'chugoku-shikoku', '九州・沖縄': 'kyushu-okinawa',
};
export function regionOf(pref: string): Region {
  if (METRO.includes(pref)) return 'metro';
  return REGION_BY_LABEL[(PREFECTURES as Record<string, { region: string }>)[pref]?.region] ?? 'metro';
}

// 施設の種類（専用コート以外はカードに小さく表示）
export const CATEGORIES = {
  dedicated: { ja: '専用コート', en: 'Dedicated' },
  fitness: { ja: 'ジム・スクール', en: 'Gym / School' },
  public: { ja: '公共施設', en: 'Public' },
  circle: { ja: 'サークル', en: 'Club' },
} as const;

export const ENVIRONMENTS = {
  indoor: { ja: '屋内', en: 'Indoor' },
  outdoor: { ja: '屋外', en: 'Outdoor' },
} as const;

// レンタル（道具の貸し出し）。書いていないコートは表示しない
export const RENTAL = {
  free: { ja: 'レンタル無料', en: 'Free rental' },
  paid: { ja: 'レンタル有料', en: 'Paid rental' },
  available: { ja: 'レンタルあり', en: 'Rental' },
  none: { ja: 'レンタルなし', en: 'No rental' },
} as const;

export const RESERVATION = {
  online: { ja: 'ネット予約', en: 'Online' },
  line: { ja: 'LINE予約', en: 'LINE' },
  phone: { ja: '電話予約', en: 'Phone' },
  walkin: { ja: '当日受付', en: 'Walk-in' },
} as const;

// 公共施設の使い方（category: public のときに表示）
export const USAGE = {
  dropin: { ja: '個人開放', en: 'Drop-in' },
  group: { ja: '団体で予約', en: 'Group booking' },
} as const;

/** 公共施設か（トップやエリアページでは写真付きの一覧と分けて、文字だけの一覧で見せる） */
export const isPublic = (court: Court) => court.data.category === 'public';

/** 道具を借りられるか（無料・有料どちらでも true） */
export const hasRental = (court: Court) => !!court.data.rental && court.data.rental.status !== 'none';

/** 詳細ページ・記事で使う表示文（書いていなければ null＝その行を出さない） */
export const rentalText = (court: Court) => {
  const r = court.data.rental;
  if (!r) return null;
  return r.note ? `${RENTAL[r.status].ja}（${r.note}）` : RENTAL[r.status].ja;
};
export const reservationText = (court: Court) =>
  court.data.reservation ? court.data.reservation.map((r) => RESERVATION[r].ja).join('・') : null;

/** 期間限定コートで、営業最終日（closesAt）が過ぎたか。ビルドした日（日本時間）で判定し、毎朝の再ビルドで反映される */
export const isClosed = (court: Court) =>
  !!court.data.closesAt &&
  court.data.closesAt.toISOString().slice(0, 10) < new Date(Date.now() + 9 * 3600 * 1000).toISOString().slice(0, 10);

/** 公開中のコートを、都道府県順→名前順で返す（hidden と、期間が終わったコートは除く） */
export async function getCourts(): Promise<Court[]> {
  const order = Object.keys(PREFECTURES);
  return (await getCollection('courts', (c) => !c.data.hidden && !isClosed(c))).sort(
    (a, b) =>
      order.indexOf(a.data.prefecture) - order.indexOf(b.data.prefecture) ||
      a.data.name.localeCompare(b.data.name, 'ja')
  );
}

export const courtUrl = (court: Court) => `/courts/${court.id}/`;
export const mapUrl = (court: Court) => `https://maps.google.com/?q=${encodeURIComponent(court.data.mapQuery)}`;

export const bookingLabel = (court: Court) =>
  court.data.booking.label === 'info' ? { ja: '詳細を見る →', en: 'Learn More →' } : { ja: '予約する →', en: 'Book Now →' };

/** 開業から半年以内なら NEW */
export const isNew = (court: Court) =>
  !!court.data.openedAt && Date.now() - court.data.openedAt.getTime() < 1000 * 60 * 60 * 24 * 180;

/** 屋内・屋外・両方 の区分（地図のピンの色分けに使う） */
export const envKind = (court: Court): 'indoor' | 'outdoor' | 'both' =>
  court.data.environment.length > 1 ? 'both' : court.data.environment[0];

const DAY_INDEX = { sun: 0, mon: 1, tue: 2, wed: 3, thu: 4, fri: 5, sat: 6 } as const;
/** 定期開催の枠を、今日（日本時間）から days 日分の開催日に展開する */
export function sessionDates(court: Court, days = 60) {
  const today = new Date(Date.now() + 9 * 3600 * 1000).toISOString().slice(0, 10);
  const out: { date: string; s: Court['data']['sessions'][number]; i: number }[] = [];
  court.data.sessions.forEach((s, i) => {
    for (let k = 0; k < days; k++) {
      const date = new Date(Date.parse(today) + k * 86400000);
      const d = date.toISOString().slice(0, 10);
      if (s.from && d < s.from.toISOString().slice(0, 10)) continue;
      if (s.until && d > s.until.toISOString().slice(0, 10)) continue;
      if (s.days.some((w) => DAY_INDEX[w] === date.getUTCDay())) out.push({ date: d, s, i });
    }
  });
  return out;
}

