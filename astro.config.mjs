import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { defineConfig } from 'astro/config';
import svelte from '@astrojs/svelte';
import tailwindcss from '@tailwindcss/vite';

const BASE = (process.env.ASTRO_BASE || '/').replace(/\/+$/, '');
const BASE_PREFIX = BASE ? `${BASE}` : '';

/**
 * Prunes unreferenced candidate posters in dist/posters/, strips duplicate dist JSON,
 * and converts active dist posters to WebP while rewriting dist references.
 */
function optimizeDistAssets() {
  return {
    name: 'optimize-dist-assets',
    hooks: {
      'astro:build:done': ({ dir }) => {
        const distDir = fileURLToPath(dir);
        const publicCollDir = path.resolve('public/data/collections');
        const distPostersDir = path.join(distDir, 'posters');
        if (!fs.existsSync(publicCollDir) || !fs.existsSync(distPostersDir)) return;

        const usedFiles = new Set();
        for (const fname of fs.readdirSync(publicCollDir)) {
          if (!fname.endsWith('.json')) continue;
          const items = JSON.parse(fs.readFileSync(path.join(publicCollDir, fname), 'utf-8'));
          if (!Array.isArray(items)) continue;
          for (const item of items) {
            if (typeof item?.poster === 'string' && item.poster.startsWith('/posters/')) {
              usedFiles.add(item.poster.slice('/posters/'.length));
            }
          }
        }

        for (const fname of fs.readdirSync(distPostersDir)) {
          if (!usedFiles.has(fname)) {
            fs.rmSync(path.join(distPostersDir, fname), { force: true });
          }
        }

        const dupDistJson = path.join(distDir, 'data', 'anime_top50_enriched.json');
        if (fs.existsSync(dupDistJson)) {
          fs.rmSync(dupDistJson, { force: true });
        }

        // Convert active dist JPEG posters to compact WebP via Pillow and update dist JSON/HTML refs.
        // If Pillow is unavailable, still prefix /posters/*.jpg with BASE_PREFIX for subpath deployments.
        const posterPrefix = `${BASE_PREFIX}/posters/`;
        let webpConverted = false;
        try {
          const pyScript = [
            'import glob, os, re',
            'from PIL import Image',
            `pdir = ${JSON.stringify(distPostersDir)}`,
            `prefix = ${JSON.stringify(posterPrefix)}`,
            'converted = set()',
            'for p in glob.glob(os.path.join(pdir, "*.jpg")):',
            '    out = os.path.splitext(p)[0] + ".webp"',
            '    try:',
            '        with Image.open(p) as im:',
            '            im.convert("RGB").save(out, "WEBP", quality=82, method=4)',
            '        os.remove(p)',
            '        converted.add(os.path.splitext(os.path.basename(p))[0])',
            '    except Exception as exc:',
            '        print(f"WARN: WebP conversion failed for {p}: {exc}")',
            'if converted:',
            '    rx = re.compile(r"/posters/(" + "|".join(re.escape(x) for x in converted) + r")\\.jpg")',
            `    anime_htmls = glob.glob(os.path.join(${JSON.stringify(path.join(distDir, 'anime'))}, "**", "*.html"), recursive=True)`,
            `    cat_html = [${JSON.stringify(path.join(distDir, 'catalog', 'index.html'))}]`,
            `    for fpath in [${JSON.stringify(path.join(distDir, 'index.html'))}, ${JSON.stringify(path.join(distDir, 'animetop_export.json'))}, ${JSON.stringify(path.join(distDir, 'data', 'catalog_index.json'))}] + glob.glob(os.path.join(${JSON.stringify(path.join(distDir, 'data', 'collections'))}, "*.json")) + anime_htmls + cat_html:`,
            '        if os.path.exists(fpath):',
            '            txt = open(fpath, "r", encoding="utf-8").read()',
            '            new_txt = rx.sub(lambda m: prefix + m.group(1) + ".webp", txt)',
            '            if new_txt != txt:',
            '                open(fpath, "w", encoding="utf-8").write(new_txt)',
          ].join('\n');
          execFileSync('python', ['-c', pyScript], { stdio: 'inherit' });
          webpConverted = true;
        } catch (err) {
          console.warn('[optimizeDistAssets] Pillow unavailable; keeping pruned .jpg posters:', err?.message || err);
        }
        if (!webpConverted && BASE_PREFIX) {
          const rx = /"\/posters\/([^"]+\.jpg)"/g;
          const animeDir = path.join(distDir, 'anime');
          const animeHtmls = fs.existsSync(animeDir)
            ? fs.readdirSync(animeDir, { recursive: true }).filter((f) => String(f).endsWith('.html')).map((f) => path.join(animeDir, String(f)))
            : [];
          const targets = [
            path.join(distDir, 'index.html'),
            path.join(distDir, 'animetop_export.json'),
            path.join(distDir, 'data', 'catalog_index.json'),
            ...fs.readdirSync(path.join(distDir, 'data', 'collections')).filter((f) => f.endsWith('.json')).map((f) => path.join(distDir, 'data', 'collections', f)),
            ...animeHtmls,
          ];
          for (const fpath of targets) {
            if (!fs.existsSync(fpath)) continue;
            const txt = fs.readFileSync(fpath, 'utf-8');
            const next = txt.replace(rx, `"${posterPrefix}$1"`);
            if (next !== txt) fs.writeFileSync(fpath, next, 'utf-8');
          }
        }

        // Generate sitemap.xml for /, /catalog/, and all static /anime/[id]/ pages
        const siteOrigin = (process.env.SITE_URL || 'https://artemchik103.github.io').replace(/\/+$/, '');
        const urlBase = `${siteOrigin}${BASE_PREFIX}`;
        const urls = [`${urlBase}/`, `${urlBase}/catalog/`];
        const animeOutDir = path.join(distDir, 'anime');
        if (fs.existsSync(animeOutDir)) {
          for (const d of fs.readdirSync(animeOutDir).sort()) {
            if (fs.existsSync(path.join(animeOutDir, d, 'index.html'))) {
              urls.push(`${urlBase}/anime/${d}/`);
            }
          }
        }
        const xml = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls
          .map((u) => `  <url><loc>${u}</loc></url>`)
          .join('\n')}\n</urlset>\n`;
        fs.writeFileSync(path.join(distDir, 'sitemap.xml'), xml, 'utf-8');
      },
    },
  };
}

// https://astro.build/config
export default defineConfig({
  base: process.env.ASTRO_BASE || '/',
  integrations: [svelte(), optimizeDistAssets()],
  output: 'static',
  server: {
    host: '127.0.0.1',
    port: 4321,
  },
  preview: {
    host: '127.0.0.1',
    port: 4321,
  },
  vite: {
    plugins: [tailwindcss()],
  },
});
