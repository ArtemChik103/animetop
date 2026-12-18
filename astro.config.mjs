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

        // Convert active dist JPEG posters to compact WebP via Pillow and update dist JSON/HTML refs
        try {
          const posterPrefix = `${BASE_PREFIX}/posters/`;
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
            '    except Exception:',
            '        pass',
            'if converted:',
            '    rx = re.compile(r"/posters/(" + "|".join(re.escape(x) for x in converted) + r")\\.jpg")',
            `    for fpath in [${JSON.stringify(path.join(distDir, 'index.html'))}, ${JSON.stringify(path.join(distDir, 'animetop_export.json'))}, ${JSON.stringify(path.join(distDir, 'data', 'catalog_index.json'))}] + glob.glob(os.path.join(${JSON.stringify(path.join(distDir, 'data', 'collections'))}, "*.json")):`,
            '        if os.path.exists(fpath):',
            '            txt = open(fpath, "r", encoding="utf-8").read()',
            '            new_txt = rx.sub(lambda m: prefix + m.group(1) + ".webp", txt)',
            '            if new_txt != txt:',
            '                open(fpath, "w", encoding="utf-8").write(new_txt)',
          ].join('\n');
          execFileSync('python', ['-c', pyScript], { stdio: 'ignore' });
        } catch {
          // Keep pruned .jpg files if Pillow is unavailable
        }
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
