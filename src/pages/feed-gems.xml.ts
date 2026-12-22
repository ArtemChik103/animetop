import nicheGems from '../../public/data/collections/niche_gems_top50.json';
import rankDiff from '../../public/data/rank_diff.json';

function escXml(s: unknown): string {
  return String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&apos;');
}

export async function GET() {
  const basePrefix = (import.meta.env.BASE_URL || '/').replace(/\/+$/, '');
  const siteOrigin = (import.meta.env.SITE || 'https://artemchik103.github.io').replace(/\/+$/, '');
  const urlBase = `${siteOrigin}${basePrefix}`;
  const updatedDate = new Date(`${rankDiff.updated_at || '2026-12-22'}T04:00:00Z`).toUTCString();

  const items = nicheGems.slice(0, 25).map((it: any) => {
    const mid = it.mal_id || it.id;
    const cqi = Number(it.cqi_rank ?? it.cqi ?? 0).toFixed(2);
    const mal = Number(it.mal_score ?? 0).toFixed(2);
    const d = Number(it.delta ?? 0);
    const deltaStr = `${d >= 0 ? '+' : ''}${d.toFixed(2)}`;
    const ru = it.ru && it.ru !== it.en ? `${it.ru} — ` : '';
    const why = it.why_loved ? ` ${it.why_loved}` : '';
    return `    <item>
      <title>${escXml(`#${it.rank} Gem: ${it.en} — CQI ${cqi} (${deltaStr} vs MAL)`)}</title>
      <link>${escXml(`${urlBase}/anime/${mid}/`)}</link>
      <guid isPermaLink="false">${escXml(`animetop-gem-${mid}-${rankDiff.updated_at}`)}</guid>
      <description>${escXml(`${ru}MAL ${mal}, ${it.studio || 'Unknown'}, ${it.year || ''}.${why}`)}</description>
      <pubDate>${updatedDate}</pubDate>
    </item>`;
  });

  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>AnimeTop — Hidden Niche Gems (&lt;200K)</title>
    <link>${escXml(`${urlBase}/?col=niche-gems`)}</link>
    <atom:link href="${escXml(`${urlBase}/feed-gems.xml`)}" rel="self" type="application/rss+xml" />
    <description>Топ-25 недооценённых нишевых аниме (&lt;200K зрителей) по индексу Honest CQI — готовая лента для RSS/Telegram-каналов.</description>
    <language>ru</language>
    <lastBuildDate>${updatedDate}</lastBuildDate>
${items.join('\n')}
  </channel>
</rss>
`;

  return new Response(xml, {
    headers: { 'Content-Type': 'application/rss+xml; charset=utf-8' },
  });
}
