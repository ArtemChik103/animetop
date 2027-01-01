import catalogIndex from '../../public/data/catalog_index.json';
import readingCatalog from '../../public/data/reading_catalog.json';

const STATIC_ROUTES = [
  '/',
  '/ru/',
  '/catalog/',
  '/ru/catalog/',
  '/reading/',
  '/ru/reading/',
  '/reading/creators/',
  '/ru/reading/creators/',
  '/dna/',
  '/ru/dna/',
  '/retro-2026/',
  '/ru/retro-2026/',
  '/winter-2027/',
  '/ru/winter-2027/',
  '/methodology/',
  '/ru/methodology/',
  '/movers/',
  '/ru/movers/',
  '/insights/',
  '/ru/insights/',
  '/franchises/',
  '/ru/franchises/',
  '/creators/',
  '/ru/creators/',
  '/lab/',
  '/ru/lab/',
  '/versus/',
  '/ru/versus/',
  '/tierlist/',
  '/ru/tierlist/',
  '/explore/',
  '/ru/explore/',
  '/developers/',
  '/ru/developers/',
  '/story/',
  '/ru/story/',
  '/privacy/',
  '/ru/privacy/',
];

function esc(s: string): string {
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

export async function GET() {
  const siteOrigin = (import.meta.env.SITE || 'https://artemchik103.github.io').replace(/\/+$/, '');
  const basePrefix = (import.meta.env.BASE_URL || '/').replace(/\/+$/, '');
  const urlBase = `${siteOrigin}${basePrefix}`;
  const lastmod = new Date().toISOString().slice(0, 10);

  const urls: string[] = [...STATIC_ROUTES];
  for (const a of catalogIndex as any[]) {
    const id = a.mal_id || a.id;
    if (id != null) {
      urls.push(`/anime/${id}/`, `/ru/anime/${id}/`);
    }
  }
  for (const r of readingCatalog as any[]) {
    if (r.id != null) {
      urls.push(`/reading/${r.id}/`, `/ru/reading/${r.id}/`);
    }
  }

  const body =
    '<?xml version="1.0" encoding="UTF-8"?>\n' +
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    urls
      .map((u) => {
        const prio = u === '/' || u === '/ru/' ? '1.0' : u.includes('/anime/') || u.includes('/reading/') && !u.endsWith('/reading/') ? '0.6' : '0.8';
        return `  <url><loc>${esc(urlBase + u)}</loc><lastmod>${lastmod}</lastmod><priority>${prio}</priority></url>`;
      })
      .join('\n') +
    '\n</urlset>\n';

  return new Response(body, {
    headers: { 'Content-Type': 'application/xml; charset=utf-8' },
  });
}
