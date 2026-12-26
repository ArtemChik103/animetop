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

        // Convert active dist JPEG posters to compact WebP via Pillow (SHA-256 cached in .astro/webp_cache/) and update dist refs.
        // Idempotent regex strips any existing BASE_PREFIX occurrences so /animetop/posters/*.jpg never becomes /animetop/animetop/posters/*.webp.
        const posterPrefix = `${BASE_PREFIX}/posters/`;
        const webpCacheDir = path.resolve('.astro/webp_cache');
        let webpConverted = false;
        try {
          const pyScript = [
            'import glob, hashlib, json, os, re, shutil',
            'from PIL import Image',
            `dist_dir = ${JSON.stringify(distDir)}`,
            `pdir = ${JSON.stringify(distPostersDir)}`,
            `cdir = ${JSON.stringify(webpCacheDir)}`,
            `base_pref = ${JSON.stringify(BASE_PREFIX)}`,
            `prefix = ${JSON.stringify(posterPrefix)}`,
            'os.makedirs(cdir, exist_ok=True)',
            'converted = set()',
            'reused = 0',
            'for p in glob.glob(os.path.join(pdir, "*.jpg")):',
            '    stem = os.path.splitext(os.path.basename(p))[0]',
            '    out = os.path.splitext(p)[0] + ".webp"',
            '    try:',
            '        h = hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]',
            '        cached = os.path.join(cdir, f"{stem}_{h}.webp")',
            '        if os.path.exists(cached):',
            '            shutil.copy2(cached, out)',
            '            reused += 1',
            '        else:',
            '            with Image.open(p) as im:',
            '                im.convert("RGB").save(out, "WEBP", quality=82, method=4)',
            '            shutil.copy2(out, cached)',
            '        os.remove(p)',
            '        converted.add(stem)',
            '    except Exception as exc:',
            '        print(f"WARN: WebP conversion failed for {p}: {exc}")',
            'if converted:',
            '    pref_pat = f"(?:{re.escape(base_pref)})*" if base_pref else ""',
            '    rx = re.compile(pref_pat + r"/posters/([^/\\\"\\\'\\s<>)]+)\\.jpg")',
            '    def _repl(m):',
            '        stem = m.group(1)',
            '        return (prefix + stem + ".webp") if stem in converted else m.group(0)',
            '    skip_dirs = {"posters", "og", "posters_reading"}',
            '    targets = []',
            '    for root, dirs, files in os.walk(dist_dir):',
            '        dirs[:] = [d for d in dirs if d not in skip_dirs]',
            '        for fn in files:',
            '            if fn.endswith((".html", ".json", ".js", ".xml")):',
            '                targets.append(os.path.join(root, fn))',
            '    rewritten = 0',
            '    for fpath in targets:',
            '        try:',
            '            txt = open(fpath, "r", encoding="utf-8").read()',
            '            if "/posters/" not in txt:',
            '                continue',
            '            new_txt = rx.sub(_repl, txt)',
            '            if new_txt != txt:',
            '                open(fpath, "w", encoding="utf-8").write(new_txt)',
            '                rewritten += 1',
            '        except Exception:',
            '            pass',
            '    print(f"[optimizeDistAssets] Prepared {len(converted)} WebP posters ({reused} cached); rewrote {rewritten} dist files.")',
          ].join('\n');
          execFileSync('python', ['-c', pyScript], { stdio: 'inherit' });
          webpConverted = true;
        } catch (err) {
          console.warn('[optimizeDistAssets] Pillow unavailable; keeping pruned .jpg posters:', err?.message || err);
        }
        if (!webpConverted && BASE_PREFIX) {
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

        // Emit Static JSON API v1 directly into dist/api/v1/ (zero git bloat!)
        const siteOrigin = (process.env.SITE_URL || 'https://artemchik103.github.io').replace(/\/+$/, '');
        const urlBase = `${siteOrigin}${BASE_PREFIX}`;
        const catPath = path.join(distDir, 'data', 'catalog_index.json');
        if (fs.existsSync(catPath)) {
          const catalog = JSON.parse(fs.readFileSync(catPath, 'utf-8'));
          const apiDir = path.join(distDir, 'api', 'v1');
          const apiAnimeDir = path.join(apiDir, 'anime');
          fs.mkdirSync(apiAnimeDir, { recursive: true });

          const lookup = {};
          const anilistLookup = {};
          const compactCatalog = [];
          for (const it of catalog) {
            const mid = String(it.mal_id || it.id || '');
            if (!mid) continue;
            const cqiRank = Number((it.cqi_rank ?? it.cqi ?? 0).toFixed(2));
            const mal = Number((it.mal_score ?? 0).toFixed(2));
            const delta = Number((it.delta ?? (cqiRank - mal)).toFixed(2));
            const badges = [];
            if (it.is_hidden_gem) badges.push('GEM');
            if (it.is_donghua || it.country === 'CN') badges.push('CN');
            const ps = it.preset_scores || {};
            const presetsCompact = {};
            if (ps.curator?.cqi_rank != null) presetsCompact.c = Number(Number(ps.curator.cqi_rank).toFixed(2));
            if (ps.critics?.cqi_rank != null) presetsCompact.cr = Number(Number(ps.critics.cqi_rank).toFixed(2));
            if (ps.reviews_first?.cqi_rank != null) presetsCompact.rf = Number(Number(ps.reviews_first.cqi_rank).toFixed(2));
            if (ps.hall_of_fame?.cqi_rank != null) presetsCompact.hf = Number(Number(ps.hall_of_fame.cqi_rank).toFixed(2));
            lookup[mid] = {
              cqi: cqiRank,
              r: it.global_rank || null,
              m: mal,
              d: delta,
              zg: it.genre_z != null ? Number(Number(it.genre_z).toFixed(2)) : null,
              b: badges,
              en: it.en || '',
              rev: it.rev_adj != null ? Number(Number(it.rev_adj).toFixed(3)) : null,
              ct: it.confidence_tier || 'medium',
              mv: it.is_mv_or_short ? 1 : 0,
              y: it.year || null,
              ps: presetsCompact,
            };
            compactCatalog.push({
              mal_id: it.mal_id || it.id,
              anilist_id: it.id,
              global_rank: it.global_rank,
              en: it.en,
              ru: it.ru || '',
              year: it.year || null,
              studio: it.studio || '',
              format: it.format_type || 'TV',
              cqi: it.cqi,
              cqi_rank: it.cqi_rank,
              mal_score: it.mal_score,
              delta: it.delta,
              rev_adj: it.rev_adj,
              badges,
              url: `${urlBase}/anime/${mid}/`,
              api_url: `${urlBase}/api/v1/anime/${mid}.json`,
            });
            fs.writeFileSync(
              path.join(apiAnimeDir, `${mid}.json`),
              JSON.stringify({
                ...it,
                url: `${urlBase}/anime/${mid}/`,
                og_image: `${urlBase}/og/${mid}.jpg`,
              }),
              'utf-8'
            );
          }

          // Build real AniList ID -> MAL ID lookup (only for IDs present in lookup.json)
          const collDirApi = path.join(distDir, 'data', 'collections');
          if (fs.existsSync(collDirApi)) {
            for (const fname of fs.readdirSync(collDirApi)) {
              if (!fname.endsWith('.json')) continue;
              const arr = JSON.parse(fs.readFileSync(path.join(collDirApi, fname), 'utf-8'));
              if (!Array.isArray(arr)) continue;
              for (const row of arr) {
                const key = String(row?.mal_id || row?.id || '');
                const aid = String(row?.anilist_id || '');
                if (key && aid && lookup[key]) {
                  anilistLookup[aid] = key;
                }
              }
            }
          }
          for (const extraPath of ['data/anilist_tags_cache.json', 'data/anilist_metadata_cache.json']) {
            const absExtra = path.resolve(extraPath);
            if (!fs.existsSync(absExtra)) continue;
            try {
              const obj = JSON.parse(fs.readFileSync(absExtra, 'utf-8'));
              for (const [aid, row] of Object.entries(obj)) {
                const mid = row && typeof row === 'object' ? String(row.idMal || '') : '';
                if (mid && /^\d+$/.test(aid) && lookup[mid] && !anilistLookup[aid]) {
                  anilistLookup[aid] = mid;
                }
              }
            } catch {
              // skip unreadable cache
            }
          }
          // Emit zero-bloat SVG badges into dist/badge/{mal_id}.svg (shields-style)
          const badgeDir = path.join(distDir, 'badge');
          fs.mkdirSync(badgeDir, { recursive: true });
          for (const it of catalog) {
            const mid = String(it.mal_id || it.id || '');
            if (!mid) continue;
            const cqiStr = Number(it.cqi_rank ?? it.cqi ?? 0).toFixed(2);
            const deltaVal = Number(it.delta ?? (Number(it.cqi_rank ?? it.cqi ?? 0) - Number(it.mal_score ?? 0)));
            const dStr = `${deltaVal >= 0 ? '+' : ''}${deltaVal.toFixed(2)}`;
            const rightColor = deltaVal >= 0 ? '#059669' : '#e11d48';
            const svgBadge = `<svg xmlns="http://www.w3.org/2000/svg" width="182" height="20" role="img" aria-label="Honest CQI: ${cqiStr}"><rect width="88" height="20" rx="4" fill="#1e293b"/><rect x="84" width="98" height="20" rx="4" fill="${rightColor}"/><rect x="84" width="6" height="20" fill="${rightColor}"/><g fill="#fff" text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="11" font-weight="600"><text x="43" y="14">Honest CQI</text><text x="133" y="14">${cqiStr} (${dStr})</text></g></svg>`;
            fs.writeFileSync(path.join(badgeDir, `${mid}.svg`), svgBadge, 'utf-8');
          }
          // Emit Reading Edition SVG badges into dist/badge/reading-{id}.svg
          const readingCatPath = path.resolve('public/data/reading_catalog.json');
          if (fs.existsSync(readingCatPath)) {
            const rItems = JSON.parse(fs.readFileSync(readingCatPath, 'utf-8'));
            for (const it of rItems) {
              const rid = String(it.id || '');
              if (!rid) continue;
              const sc = Number(it.cqi_rank ?? it.cqi ?? 0);
              if (sc <= 0) continue;
              const scStr = sc.toFixed(2);
              const rightCol = sc >= 8.5 ? '#059669' : sc >= 8.0 ? '#0891b2' : sc >= 7.5 ? '#4f46e5' : '#d97706';
              const rSvg = `<svg xmlns="http://www.w3.org/2000/svg" width="144" height="20" role="img" aria-label="Reading CQI: ${scStr}"><rect width="88" height="20" rx="4" fill="#1e293b"/><rect x="84" width="60" height="20" rx="4" fill="${rightCol}"/><rect x="84" width="6" height="20" fill="${rightCol}"/><g fill="#fff" text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="11" font-weight="600"><text x="43" y="14">Reading CQI</text><text x="114" y="14">${scStr}</text></g></svg>`;
              fs.writeFileSync(path.join(badgeDir, `reading-${rid}.svg`), rSvg, 'utf-8');
            }
          }

          // Emit exact eastern-platform ID -> MAL ID lookup (Bangumi, AniDB, Filmarks)
          const eastLookup = { bangumi: {}, anidb: {}, filmarks: {} };
          const readJsonSafe = (rel) => {
            const fp = path.resolve(rel);
            if (!fs.existsSync(fp)) return {};
            try { return JSON.parse(fs.readFileSync(fp, 'utf-8')); } catch { return {}; }
          };
          for (const [mid, row] of Object.entries(readJsonSafe('data/bangumi_cache.json'))) {
            const bid = row && typeof row === 'object' ? row.bangumi_id : null;
            if (bid && lookup[mid]) eastLookup.bangumi[String(bid)] = String(mid);
          }
          for (const [mid, row] of Object.entries(readJsonSafe('data/anidb_cache.json'))) {
            const aid = row && typeof row === 'object' ? row.anidb_id : null;
            if (aid && lookup[mid]) eastLookup.anidb[String(aid)] = String(mid);
          }
          for (const [mid, row] of Object.entries(readJsonSafe('data/filmarks_cache.json'))) {
            const u = row && typeof row === 'object' ? String(row.url || '') : '';
            const m = u.match(/filmarks\.com\/((?:animes|movies)\/[0-9/]+)/);
            if (m && lookup[mid]) eastLookup.filmarks[m[1].replace(/\/+$/, '')] = String(mid);
          }
          fs.writeFileSync(path.join(apiDir, 'east-lookup.json'), JSON.stringify(eastLookup), 'utf-8');

          fs.writeFileSync(path.join(apiDir, 'lookup.json'), JSON.stringify(lookup), 'utf-8');
          fs.writeFileSync(path.join(apiDir, 'anilist-lookup.json'), JSON.stringify(anilistLookup), 'utf-8');
          fs.writeFileSync(path.join(apiDir, 'catalog.json'), JSON.stringify(compactCatalog), 'utf-8');
          fs.writeFileSync(path.join(apiDir, 'top50.json'), JSON.stringify(compactCatalog.slice(0, 50)), 'utf-8');
          // Mirror flat CSV & Parquet exports into /api/v1/ when built by scripts/export_dataset_tables.py
          for (const flatName of ['catalog.csv', 'catalog.parquet']) {
            const srcFlat = path.join(distDir, 'data', flatName);
            if (fs.existsSync(srcFlat)) {
              fs.copyFileSync(srcFlat, path.join(apiDir, flatName));
            }
          }
          fs.writeFileSync(
            path.join(apiDir, 'index.json'),
            JSON.stringify(
              {
                name: 'AnimeTop Honest CQI API',
                version: 'v1',
                generated_at: new Date().toISOString(),
                titles_count: compactCatalog.length,
                endpoints: {
                  catalog: `${urlBase}/api/v1/catalog.json`,
                  catalog_csv: `${urlBase}/api/v1/catalog.csv`,
                  catalog_parquet: `${urlBase}/api/v1/catalog.parquet`,
                  top50: `${urlBase}/api/v1/top50.json`,
                  lookup: `${urlBase}/api/v1/lookup.json`,
                  anilist_lookup: `${urlBase}/api/v1/anilist-lookup.json`,
                  east_lookup: `${urlBase}/api/v1/east-lookup.json`,
                  anime_detail: `${urlBase}/api/v1/anime/{mal_id}.json`,
                  openapi_spec: `${urlBase}/api/v1/openapi.json`,
                  summary: `${urlBase}/api/v1/summary.json`,
                  reading_lite: `${urlBase}/api/v1/reading-lite.json`,
                  reading_creators: `${urlBase}/api/v1/reading-creators.json`,
                  adaptation_paradox: `${urlBase}/api/v1/adaptation-paradox.json`,
                  retro_2026: `${urlBase}/api/v1/retro-2026.json`,
                  winter_2027_lookup: `${urlBase}/api/v1/winter-2027-lookup.json`,
                  llms_txt: `${urlBase}/llms.txt`,
                  badge_svg: `${urlBase}/badge/{mal_id}.svg`,
                  embed_html: `${urlBase}/embed/{mal_id}/`,
                  rss_feed: `${urlBase}/feed.xml`,
                  rss_gems_feed: `${urlBase}/feed-gems.xml`,
                },
                cors_note: 'Static JSON served over GitHub Pages with Access-Control-Allow-Origin: *.',
              },
              null,
              2
            ),
            'utf-8'
          );

          // Emit OpenAPI 3.1.0 specification into dist/api/v1/openapi.json
          const rCatDist = path.join(distDir, 'data', 'reading_catalog.json');
          const rLiteDist = path.join(distDir, 'data', 'reading_lite.json');
          const rManDist = path.join(distDir, 'data', 'reading_manifest.json');
          const rCreatorsDist = path.join(distDir, 'data', 'reading_creators_report.json');
          const paradoxDist = path.join(distDir, 'data', 'adaptation_paradox_report.json');
          const retro2026Dist = path.join(distDir, 'data', 'retro_2026_report.json');
          if (fs.existsSync(rCatDist)) {
            fs.copyFileSync(rCatDist, path.join(apiDir, 'reading.json'));
          }
          if (fs.existsSync(rLiteDist)) {
            fs.copyFileSync(rLiteDist, path.join(apiDir, 'reading-lite.json'));
          }
          if (fs.existsSync(rManDist)) {
            fs.copyFileSync(rManDist, path.join(apiDir, 'reading-summary.json'));
          }
          if (fs.existsSync(rCreatorsDist)) {
            fs.copyFileSync(rCreatorsDist, path.join(apiDir, 'reading-creators.json'));
          }
          if (fs.existsSync(paradoxDist)) {
            fs.copyFileSync(paradoxDist, path.join(apiDir, 'adaptation-paradox.json'));
          }
          if (fs.existsSync(retro2026Dist)) {
            fs.copyFileSync(retro2026Dist, path.join(apiDir, 'retro-2026.json'));
          }
          const w27V2 = readJsonSafe('data/winter_2027_predictions_v2.json');
          const w27Lookup = { mal: {}, anilist: {} };
          for (const wi of w27V2.items || []) {
            const row = {
              t0: wi.t0_expectation ?? null,
              v2: wi.v2_expectation ?? null,
              risk: String(wi.risk_v2 || ''),
              studio: String(wi.studio || 'Unknown'),
              en: String(wi.en || ''),
            };
            if (wi.mal_id) w27Lookup.mal[String(wi.mal_id)] = row;
            if (wi.anilist_id) w27Lookup.anilist[String(wi.anilist_id)] = row;
          }
          fs.writeFileSync(path.join(apiDir, 'winter-2027-lookup.json'), JSON.stringify(w27Lookup), 'utf-8');

          const pkgJson = readJsonSafe('package.json');
          const pkgVersion = String(pkgJson.version || '1.14.0');
          const openapi = {
            openapi: '3.1.0',
            info: {
              title: 'AnimeTop Honest CQI API',
              version: pkgVersion,
              description: 'Read-only static JSON, CSV & Parquet API providing zero-drift 5-platform anime rankings, two-model 5D blind ABSA profiles, SVG badges, and embed widgets.',
              license: { name: 'MIT', url: 'https://github.com/ArtemChik103/animetop/blob/master/LICENSE' },
            },
            servers: [{ url: urlBase }],
            paths: {
              '/api/v1/index.json': { get: { summary: 'API metadata and endpoint index', responses: { '200': { description: 'OK' } } } },
              '/api/v1/top50.json': { get: { summary: 'Top-50 All-Time anime by Honest CQI_rank', responses: { '200': { description: 'Array of ranked anime' } } } },
              '/api/v1/catalog.json': { get: { summary: 'Compact full catalog', responses: { '200': { description: 'Array of catalog entries' } } } },
              '/api/v1/catalog.csv': { get: { summary: 'Flat CSV export of the full catalog (UTF-8)', responses: { '200': { description: 'text/csv dataset' } } } },
              '/api/v1/catalog.parquet': { get: { summary: 'Apache Parquet export (Snappy) for pandas/Polars/DuckDB', responses: { '200': { description: 'Parquet binary' } } } },
              '/api/v1/lookup.json': { get: { summary: 'MAL ID -> CQI & 4-preset lookup map', responses: { '200': { description: 'Dictionary keyed by mal_id' } } } },
              '/api/v1/anilist-lookup.json': { get: { summary: 'AniList ID -> MAL ID map', responses: { '200': { description: 'Dictionary keyed by AniList ID' } } } },
              '/api/v1/east-lookup.json': { get: { summary: 'Bangumi / AniDB / Filmarks ID -> MAL ID maps', responses: { '200': { description: 'Platform ID maps' } } } },
              '/api/v1/anime/{mal_id}.json': {
                get: {
                  summary: 'Full Honest CQI profile for a title',
                  parameters: [{ name: 'mal_id', in: 'path', required: true, schema: { type: 'string' } }],
                  responses: { '200': { description: 'Title profile JSON' } },
                },
              },
              '/badge/{mal_id}.svg': {
                get: {
                  summary: 'Shields-style SVG rating badge',
                  parameters: [{ name: 'mal_id', in: 'path', required: true, schema: { type: 'string' } }],
                  responses: { '200': { description: 'SVG image' } },
                },
              },
              '/feed.xml': { get: { summary: 'RSS 2.0 feed of weekly movers and top titles', responses: { '200': { description: 'RSS XML' } } } },
              '/feed-gems.xml': { get: { summary: 'RSS 2.0 feed of Top-25 niche gems (<200K audience)', responses: { '200': { description: 'RSS XML' } } } },
              '/api/v1/summary.json': { get: { summary: 'Machine-readable Honest CQI validation & coverage summary', responses: { '200': { description: 'JSON summary' } } } },
              '/api/v1/reading.json': { get: { summary: 'Reading Edition Honest CQI catalog (manga, light novels, manhwa, manhua, web novels)', responses: { '200': { description: 'Array of ranked reading entries' } } } },
              '/api/v1/reading-lite.json': { get: { summary: 'Compact Reading Edition wire dataset (~500 KB)', responses: { '200': { description: 'Array of compact reading entries' } } } },
              '/api/v1/reading-summary.json': { get: { summary: 'Reading Edition category & platform coverage manifest', responses: { '200': { description: 'JSON summary' } } } },
              '/api/v1/reading-creators.json': { get: { summary: 'Reading Edition authors & artists index with Adaptation Delta', responses: { '200': { description: 'JSON creators report' } } } },
              '/api/v1/adaptation-paradox.json': { get: { summary: 'Cross-media studio and director adaptation delta audit (Anime CQI - Source CQI, EB-shrunk + regression-to-mean)', responses: { '200': { description: 'JSON studio/director adaptation report' } } } },
              '/api/v1/retro-2026.json': { get: { summary: '2026 Year in Review: seasonal Hype vs Honest CQI retrospective', responses: { '200': { description: 'JSON 2026 retrospective' } } } },
              '/api/v1/winter-2027-lookup.json': { get: { summary: 'Compact Winter 2027 pre-season forecast lookup (t0 & v2 EB) keyed by MAL/AniList ID', responses: { '200': { description: 'JSON lookup map' } } } },
              '/llms.txt': { get: { summary: 'Plain-text project brief for AI/research tools', responses: { '200': { description: 'text/plain summary' } } } },
            },
          };
          fs.writeFileSync(path.join(apiDir, 'openapi.json'), JSON.stringify(openapi, null, 2), 'utf-8');

          // Emit compact machine-readable summary.json
          const ootSafe = readJsonSafe('data/oot_ablation_report.json');
          const absaSafe = readJsonSafe('data/absa_calibration_report.json');
          const imSafe = readJsonSafe('data/absa_inter_model_report.json');
          fs.writeFileSync(
            path.join(apiDir, 'summary.json'),
            JSON.stringify(
              {
                name: 'AnimeTop — Honest CQI',
                version: pkgVersion,
                titles_count: compactCatalog.length,
                all_five_platforms: catalog.filter((x) => (x.cultural?.observed_platforms?.length || 0) >= 5).length,
                why_loved_count: catalog.filter((x) => Boolean(x.why_loved)).length,
                why_loved_en_count: catalog.filter((x) => Boolean(x.why_loved_en)).length,
                dual_model_ensemble_count: catalog.filter((x) => (x.absa_models?.length || 0) >= 2).length,
                absa_v2_audit: absaSafe.correlations || {},
                inter_model_agreement: {
                  n: imSafe.sample_matched || 0,
                  composite: imSafe.composite || {},
                },
                holdout_niche_under_400k: ootSafe.full_catalog_holdout_benchmark?.niche_under_400k || {},
                five_year_survival: ootSafe.five_year_survival_validation || {},
                top10: compactCatalog.slice(0, 10),
                links: {
                  parquet: `${urlBase}/api/v1/catalog.parquet`,
                  csv: `${urlBase}/api/v1/catalog.csv`,
                  openapi: `${urlBase}/api/v1/openapi.json`,
                  llms_txt: `${urlBase}/llms.txt`,
                  rss_movers: `${urlBase}/feed.xml`,
                  rss_gems: `${urlBase}/feed-gems.xml`,
                },
              },
              null,
              2
            ),
            'utf-8'
          );
        }

        // Remove build-time-only full catalog_index.json (~9.4 MB) from deployed dist/data/
        const distCatIdx = path.join(distDir, 'data', 'catalog_index.json');
        if (fs.existsSync(distCatIdx)) {
          fs.unlinkSync(distCatIdx);
          console.log('[optimizeDistAssets] Excluded build-time catalog_index.json from dist/data/.');
        }

        // Generate 1200x630 OpenGraph JPEG cards into dist/og/ (graceful skip if Pillow unavailable)
        try {
          execFileSync('python', [path.resolve('scripts/generate_og_cards.py')], { stdio: 'inherit' });
        } catch (err) {
          console.warn('[optimizeDistAssets] OG card generation skipped:', err?.message || err);
        }

        // Generate sitemap.xml for all hubs and static /anime/[id]/ pages
        const urls = [
          `${urlBase}/`,
          `${urlBase}/en/`,
          `${urlBase}/catalog/`,
          `${urlBase}/en/catalog/`,
          `${urlBase}/reading/`,
          `${urlBase}/en/reading/`,
          `${urlBase}/reading/creators/`,
          `${urlBase}/en/reading/creators/`,
          `${urlBase}/dna/`,
          `${urlBase}/en/dna/`,
          `${urlBase}/winter-2027/`,
          `${urlBase}/en/winter-2027/`,
          `${urlBase}/insights/`,
          `${urlBase}/en/insights/`,
          `${urlBase}/franchises/`,
          `${urlBase}/en/franchises/`,
          `${urlBase}/creators/`,
          `${urlBase}/en/creators/`,
          `${urlBase}/lab/`,
          `${urlBase}/en/lab/`,
          `${urlBase}/versus/`,
          `${urlBase}/en/versus/`,
          `${urlBase}/tierlist/`,
          `${urlBase}/en/tierlist/`,
          `${urlBase}/explore/`,
          `${urlBase}/en/explore/`,
          `${urlBase}/developers/`,
          `${urlBase}/en/developers/`,
          `${urlBase}/privacy/`,
          `${urlBase}/en/privacy/`,
          `${urlBase}/llms.txt`,
        ];
        const animeOutDir = path.join(distDir, 'anime');
        if (fs.existsSync(animeOutDir)) {
          for (const d of fs.readdirSync(animeOutDir).sort()) {
            if (fs.existsSync(path.join(animeOutDir, d, 'index.html'))) {
              urls.push(`${urlBase}/anime/${d}/`);
            }
          }
        }
        const enAnimeOutDir = path.join(distDir, 'en', 'anime');
        if (fs.existsSync(enAnimeOutDir)) {
          for (const d of fs.readdirSync(enAnimeOutDir).sort()) {
            if (fs.existsSync(path.join(enAnimeOutDir, d, 'index.html'))) {
              urls.push(`${urlBase}/en/anime/${d}/`);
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
