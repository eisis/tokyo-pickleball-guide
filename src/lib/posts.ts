// 記事に関する共通の決まりごと。カテゴリの名前・説明・リンクの作り方はここだけで管理する。
// カテゴリを増やすときは POST_CATEGORIES に1行足し、content.config.ts の category にも追加する。
import { getCollection, getEntry, type CollectionEntry } from 'astro:content';
import { c as tx } from './copy';

export type Post = CollectionEntry<'posts'>;

// 並び順もこの順番になる
export const POST_CATEGORIES = {
  guide: { k: 'nav.guide', dk: 'cat.guide.desc', ja: tx('nav.guide'), en: 'Start Here', desc: tx('cat.guide.desc') },
  news: { k: 'nav.news', dk: 'cat.news.desc', ja: tx('nav.news'), en: 'News & Features', desc: tx('cat.news.desc') },
  review: { k: 'nav.review', dk: 'cat.review.desc', ja: tx('nav.review'), en: 'Court Reviews', desc: tx('cat.review.desc') },
  roundup: { k: 'cat.roundup', dk: 'cat.roundup.desc', ja: tx('cat.roundup'), en: 'Roundups', desc: tx('cat.roundup.desc') },
  event: { k: 'nav.event', dk: 'cat.event.desc', ja: tx('nav.event'), en: 'Events', desc: tx('cat.event.desc') },
} as const;
export type PostCategory = keyof typeof POST_CATEGORIES;

// 連載（スポーツ誌の「〇〇PRESS」のように、記事の上に連載名を出す）。増やすときは content.config.ts の series にも足す
export const SERIES = {
  'player-file': { k: 'series.player-file.name', ja: tx('series.player-file.name'), desc: tx('series.player-file.desc') },
  'gear-file': { k: 'series.gear-file.name', ja: tx('series.gear-file.name'), desc: tx('series.gear-file.desc') },
} as const;

// トップの「はじめる」に並べる順番（記事のファイル名）。ここにない「はじめる」の記事は後ろに新しい順で続く
export const START_GUIDE = ['beginner-friendly', 'start-with-friends', 'what-to-wear', 'pickleball-rules-beginner', 'doubles-scoring', 'dink-strategy'];

/** 公開中の記事を新しい順で返す */
export async function getPosts(): Promise<Post[]> {
  return (await getCollection('posts', (p) => !p.data.draft)).sort(
    (a, b) => b.data.publishedAt.getTime() - a.data.publishedAt.getTime()
  );
}

export const postUrl = (p: Post) => `/blog/${p.id}/`;
export const categoryUrl = (c: PostCategory) => `/blog/category/${c}/`;
export const tagUrl = (t: string) => `/blog/tag/${encodeURIComponent(t)}/`;
export const ymd = (d: Date) => d.toISOString().slice(0, 10).replaceAll('-', '.');

/** 本文の文字数から、読むのにかかる分数の目安（1分=500字） */
export const readingMinutes = (p: Post) =>
  Math.max(1, Math.round((p.body ?? '').replace(/!\[[^\]]*\]\([^)]*\)|[#*>\-`\s]/g, '').length / 500));

/** 一覧やSNSで使う画像：cover → 本文の最初の画像 → 紹介コートの画像 */
export async function coverOf(p: Post): Promise<{ src: string; alt: string } | null> {
  if (p.data.cover) return { src: p.data.cover, alt: p.data.coverAlt ?? p.data.title };
  const m = (p.body ?? '').match(/!\[([^\]]*)\]\(([^)\s]+)/);
  if (m) return { src: m[2], alt: m[1] || p.data.title };
  for (const id of p.data.courts) {
    const court = await getEntry('courts', id);
    if (court?.data.image) return { src: court.data.image, alt: court.data.name };
  }
  return null;
}

/**
 * カード・SNSのリンク表示に使う横長（16:9）の画像。記事の画像を出す場所はすべてこれを通す。
 * banner → 写真の cover（coverFit: cover）→ 本文の最初の画像 → 紹介コートの画像 の順。
 * 文字入りの縦長の cover（coverFit: contain）は横長の枠に入れると切れるので、banner がなければ使わない
 * （その場合は scripts/check-post-images.mjs がビルド前に止める）。
 */
export async function cardImageOf(p: Post): Promise<{ src: string; alt: string } | null> {
  const alt = p.data.coverAlt ?? p.data.title;
  if (p.data.banner) return { src: p.data.banner, alt };
  if (p.data.cover && p.data.coverFit !== 'contain') return { src: p.data.cover, alt };
  const c = await coverOf({ ...p, data: { ...p.data, cover: undefined } } as Post);
  return c ?? (p.data.cover ? { src: p.data.cover, alt } : null);
}

/** 本文の先頭の文（記事に description がない場合などに使う） */
export const searchText = (p: Post) =>
  [p.data.title, p.data.description, POST_CATEGORIES[p.data.category].ja, ...p.data.tags, (p.body ?? '').replace(/[#*>\[\]()!`\-]/g, ' ').slice(0, 1500)].join(' ');

/** 関連記事：同じカテゴリ・共通タグ・同じコートが多い順 */
export function relatedPosts(p: Post, all: Post[], n = 3): Post[] {
  const score = (o: Post) =>
    (o.data.category === p.data.category ? 2 : 0) +
    o.data.tags.filter((t) => p.data.tags.includes(t)).length +
    o.data.courts.filter((c) => p.data.courts.includes(c)).length * 2;
  return all
    .filter((o) => o.id !== p.id)
    .map((o) => ({ o, s: score(o) }))
    .sort((a, b) => b.s - a.s || b.o.data.publishedAt.getTime() - a.o.data.publishedAt.getTime())
    .slice(0, n)
    .map((x) => x.o);
}
