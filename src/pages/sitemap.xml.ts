import catalogIndex from '../../public/data/catalog_index.json';
import readingCatalog from '../../public/data/reading_catalog.json';

const STATIC_ROUTES = [
  '/',
  '/en/',
  '/catalog/',
  '/en/catalog/',
  '/reading/',
  '/en/reading/',
  '/reading/creators/',
  '/en/reading/creators/',
  '/dna/',
  '/en/dna/',
  '/retro-2026/',
  '/en/retro-2026/',
  '/winter-2027/',
  '/en/winter-2027/',
  '/methodology/',
  '/en/methodology/',
  '/movers/',
  '/en/movers/',
  '/insights/',
  '/en/insights/',
  '/franchises/',
  '/en/franchises/',
  '/creators/',
  '/en/creators/',
  '/lab/',
  '/en/lab/',
  '/versus/',
  '/en/versus/',
  '/tierlist/',
  '/en/tierlist/',
  '/explore/',
  '/en/explore/',
  '/developers/',
  '/en/developers/',
  '/privacy/',
  '/en/privacy/',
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
      urls.push(`/anime/${id}/`, `/en/anime/${id}/`);
    }
  }
  for (const r of readingCatalog as any[]) {
    if (r.id != null) {
      urls.push(`/reading/${r.id}/`, `/en/reading/${r.id}/`);
    }
  }

  const body =
    '<?xml version="1.0" encoding="UTF-8"?>\n' +
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    urls
      .map((u) => {
        const prio = u === '/' || u === '/en/' ? '1.0' : u.includes('/anime/') || u.includes('/reading/') && !u.endsWith('/reading/') ? '0.6' : '0.8';
        return `  <url><loc>${esc(urlBase + u)}</loc><lastmod>${lastmod}</lastmod><priority>${prio}</priority></url>`;
      })
      .join('\n') +
    '\n</urlset>\n';

  return new Response(body, {
    headers: { 'Content-Type': 'application/xml; charset=utf-8' },
  });
}
