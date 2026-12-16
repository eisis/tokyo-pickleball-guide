// 編集モードの「下書き」一覧（タイトルとURLだけ）。検索には出ない（どこからもリンクしない）
import { getCollection } from 'astro:content';

export async function GET() {
  const drafts = (await getCollection('posts', (p) => p.data.draft))
    .sort((a, b) => b.data.publishedAt.getTime() - a.data.publishedAt.getTime())
    .map((p) => ({ id: p.id, title: p.data.title, url: `/blog/${p.id}/` }));
  return new Response(JSON.stringify(drafts), { headers: { 'Content-Type': 'application/json' } });
}
