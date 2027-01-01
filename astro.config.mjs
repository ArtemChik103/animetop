import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { defineConfig } from 'astro/config';
import svelte from '@astrojs/svelte';
import tailwindcss from '@tailwindcss/vite';
import { emitApiV1 } from './scripts/emit_api_v1.mjs';
import { buildApiV1Manifest } from './scripts/api_v1_manifest.mjs';
import { emitCollectionsLite, externalizeAstroIslandRuntime } from './scripts/optimize_dist_assets.mjs';

const BASE = (process.env.ASTRO_BASE || '/').replace(/\/+$/, '');
const BASE_PREFIX = BASE ? `${BASE}` : '';
const IS_ASTRO_BUILD = process.argv.includes('build');

/**
 * Mirrors public/ into .astro/public_build/ excluding public/posters/ (171.8 MB WebP posters in Git LFS)
 * so Astro build never copies all poster files before optimize_dist_posters.py hardlinks active ones.
 * Dev server and `astro check` keep using public/ untouched.
 */
function prepareFastPublicDir() {
  const srcRoot = path.resolve('public');
  const dstRoot = path.resolve('.astro', 'public_build');
  fs.rmSync(dstRoot, { recursive: true, force: true });
  fs.mkdirSync(dstRoot, { recursive: true });
  const copyTree = (srcDir, dstDir, isRoot) => {
    for (const entry of fs.readdirSync(srcDir, { withFileTypes: true })) {
      if (isRoot && entry.name === 'posters') continue;
      const s = path.join(srcDir, entry.name);
      const d = path.join(dstDir, entry.name);
      if (entry.isDirectory()) {
        fs.mkdirSync(d, { recursive: true });
        copyTree(s, d, false);
      } else {
        try {
          fs.linkSync(s, d);
        } catch {
          fs.copyFileSync(s, d);
        }
      }
    }
  };
  copyTree(srcRoot, dstRoot, true);
  return dstRoot;
}

const BUILD_PUBLIC_DIR = IS_ASTRO_BUILD ? prepareFastPublicDir() : 'public';

/**
 * Builds active dist/posters/*.webp directly from public/posters/*.jpg + .astro/webp_cache/,
 * strips duplicate dist JSON, and rewrites only data/api/hub references (HTML /anime & /embed
 * templates emit .webp natively at SSR time via resolvePosterUrl).
 */
function optimizeDistAssets() {
  return {
    name: 'optimize-dist-assets',
    hooks: {
      'astro:build:done': ({ dir }) => {
        const distDir = fileURLToPath(dir);
        const publicCollDir = path.resolve('public/data/collections');
        const srcPostersDir = path.resolve('public/posters');
        const distPostersDir = path.join(distDir, 'posters');
        if (!fs.existsSync(publicCollDir) || !fs.existsSync(srcPostersDir)) return;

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

        fs.mkdirSync(distPostersDir, { recursive: true });
        for (const fname of fs.readdirSync(distPostersDir)) {
          const stemJpg = fname.replace(/\.webp$/i, '.jpg');
          if (!usedFiles.has(fname) && !usedFiles.has(stemJpg)) {
            fs.rmSync(path.join(distPostersDir, fname), { force: true });
          }
        }

        const dupDistJson = path.join(distDir, 'data', 'anime_top50_enriched.json');
        if (fs.existsSync(dupDistJson)) {
          fs.rmSync(dupDistJson, { force: true });
        }

        // Convert active source JPEG posters straight to dist/posters/*.webp via Pillow + ThreadPoolExecutor + SHA-256 cache.
        // SSR routes (/anime, /en/anime, /embed, /en/embed, Layout preload) emit .webp natively, so only data/api/hub files are rewritten.
        const posterPrefix = `${BASE_PREFIX}/posters/`;
        const webpCacheDir = path.resolve('.astro/webp_cache');
        const usedJsonPath = path.resolve('.astro/used_posters.json');
        fs.mkdirSync(path.dirname(usedJsonPath), { recursive: true });
        fs.writeFileSync(usedJsonPath, JSON.stringify(Array.from(usedFiles)), 'utf-8');
        let webpConverted = false;
        try {
          execFileSync(
            'python',
            [
              path.resolve('scripts/optimize_dist_posters.py'),
              distDir,
              srcPostersDir,
              webpCacheDir,
              BASE_PREFIX,
              usedJsonPath,
            ],
            { stdio: 'inherit' }
          );
          webpConverted = true;
        } catch (err) {
          console.warn('[optimizeDistAssets] Pillow unavailable; copying active .jpg posters:', err?.message || err);
        } finally {
          fs.rmSync(usedJsonPath, { force: true });
        }
        if (!webpConverted) {
          for (const fname of usedFiles) {
            const src = path.join(srcPostersDir, fname);
            if (fs.existsSync(src)) {
              fs.copyFileSync(src, path.join(distPostersDir, fname));
            }
          }
          if (BASE_PREFIX) {
            const escBase = BASE_PREFIX.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
            const rx = new RegExp(`(?:${escBase})*/posters/([^"'\\s<>)]+\\.jpg)`, 'g');
            const walk = (dirPath) => {
              for (const entry of fs.readdirSync(dirPath, { withFileTypes: true })) {
                const full = path.join(dirPath, entry.name);
                if (entry.isDirectory()) {
                  walk(full);
                } else if (/\.(html|json|js|xml)$/.test(entry.name)) {
                  const txt = fs.readFileSync(full, 'utf-8');
                  if (!txt.includes('/posters/')) continue;
                  const next = txt.replace(rx, `${posterPrefix}$1`);
                  if (next !== txt) fs.writeFileSync(full, next, 'utf-8');
                }
              }
            };
            walk(distDir);
          }
        }

        // Emit Static JSON API v1, SVG badges, OpenAPI 3.1.0, and summary.json via scripts/emit_api_v1.mjs
        // Declarative endpoint registries live in scripts/api_v1_manifest.mjs.
        const siteOrigin = (process.env.SITE_URL || 'https://artemchik103.github.io').replace(/\/+$/, '');
        const urlBase = `${siteOrigin}${BASE_PREFIX}`;
        const { indexEndpoints, apiMirrorPairs, openapiPaths, summaryLinks } = buildApiV1Manifest(urlBase);
        emitApiV1({
          distDir,
          publicCollDir,
          urlBase,
          apiMirrorPairs,
          indexEndpoints,
          openapiPaths,
          summaryLinks,
        });

        // Remove build-time-only full catalog_index.json (~9.4 MB) from deployed dist/data/
        const distCatIdx = path.join(distDir, 'data', 'catalog_index.json');
        if (fs.existsSync(distCatIdx)) {
          fs.unlinkSync(distCatIdx);
          console.log('[optimizeDistAssets] Excluded build-time catalog_index.json from dist/data/.');
        }

        // Emit slim minified collections_lite/*.json and exclude duplicate dist/data/collections/.
        emitCollectionsLite(distDir);

        // Generate 1200x630 OpenGraph JPEG cards into dist/og/ (skippable via SKIP_OG=1 for intermediate subpath QA builds)
        if (process.env.SKIP_OG === '1') {
          console.log('[optimizeDistAssets] SKIP_OG=1 set; skipping OG card generation.');
        } else {
          try {
            execFileSync('python', [path.resolve('scripts/generate_og_cards.py')], { stdio: 'inherit' });
          } catch (err) {
            console.warn('[optimizeDistAssets] OG card generation skipped:', err?.message || err);
          }
        }

        // Deduplicate Astro's identical inline `astro-island` runtime across HTML pages.
        externalizeAstroIslandRuntime(distDir, BASE_PREFIX);

        // Note: sitemap.xml is generated dynamically by src/pages/sitemap.xml.ts (includes /retro-2026/ & /reading/[id]/).
      },
    },
  };
}

// https://astro.build/config
export default defineConfig({
  base: process.env.ASTRO_BASE || '/',
  publicDir: BUILD_PUBLIC_DIR,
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
