import fs from 'node:fs';
import path from 'node:path';
import manifest from '../../public/data/collections_manifest.json';
import rankDiff from '../../public/data/rank_diff.json';
import catalogIndex from '../../public/data/catalog_index.json';
import winterEval from '../../data/winter_2027_eval_report.json';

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

  const items: Array<{ title: string; link: string; guid: string; desc: string; pubDate: string }> = [];

  for (const r of (rankDiff.risers || []).slice(0, 5)) {
    items.push({
      title: `▲ ${r.en} (+${Number(r.score_delta || 0).toFixed(3)} CQI, #${r.prev_rank} → #${r.rank})`,
      link: `${urlBase}/anime/${r.mal_id}/`,
      guid: `animetop-mover-up-${r.mal_id}-${rankDiff.updated_at}`,
      desc: `${r.ru ? r.ru + ' — ' : ''}Подъём в All-Time Топ-250 по Honest CQI за неделю.`,
      pubDate: updatedDate,
    });
  }
  for (const f of (rankDiff.fallers || []).slice(0, 5)) {
    items.push({
      title: `▼ ${f.en} (${Number(f.score_delta || 0).toFixed(3)} CQI, #${f.prev_rank} → #${f.rank})`,
      link: `${urlBase}/anime/${f.mal_id}/`,
      guid: `animetop-mover-down-${f.mal_id}-${rankDiff.updated_at}`,
      desc: `${f.ru ? f.ru + ' — ' : ''}Снижение в All-Time Топ-250 по Honest CQI за неделю.`,
      pubDate: updatedDate,
    });
  }
  for (const col of manifest.slice(0, 6)) {
    items.push({
      title: `Коллекция: ${col.label} (${col.items_count} тайтлов, avg CQI ${col.avg_cqi})`,
      link: `${urlBase}/?col=${encodeURIComponent(col.id)}`,
      guid: `animetop-col-${col.id}-${rankDiff.updated_at}`,
      desc: `${col.description} Лидер: ${col.top_title}.`,
      pubDate: updatedDate,
    });
  }
  for (const top of catalogIndex.slice(0, 5)) {
    const mid = top.mal_id || top.id;
    items.push({
      title: `All-Time #${top.global_rank || '?'}: ${top.en} — Honest CQI ${Number(top.cqi_rank ?? top.cqi ?? 0).toFixed(2)}`,
      link: `${urlBase}/anime/${mid}/`,
      guid: `animetop-top-${mid}`,
      desc: `${top.ru ? top.ru + ' — ' : ''}MAL ${Number(top.mal_score ?? 0).toFixed(2)}, Δ ${Number(top.delta ?? 0) >= 0 ? '+' : ''}${Number(top.delta ?? 0).toFixed(2)}.`,
      pubDate: updatedDate,
    });
  }
  items.push({
    title: `Winter 2027 Checkpoints (.ics) — Pre-Registered Forecast vs Reality`,
    link: `${urlBase}/winter-2027.ics`,
    guid: `animetop-winter-2027-ics-${rankDiff.updated_at}`,
    desc: `Subscribe to Winter 2027 Week 2 / Week 6 / Finale evaluation checkpoints (frozen t0 vs Empirical Bayes v2).`,
    pubDate: updatedDate,
  });
  items.push({
    title: `2026 Anime Year in Review — Hype vs Honest CQI`,
    link: `${urlBase}/retro-2026/`,
    guid: `animetop-retro-2026-${rankDiff.updated_at}`,
    desc: `Full retrospective across all four 2026 seasons, top newcomers, Studio Adaptation Index, and OOT 2-year rating decay forecast.`,
    pubDate: updatedDate,
  });
  const wEval: Record<string, any> = winterEval as Record<string, any>;
  for (const cp of wEval.checkpoints || []) {
    if (cp.status === 'done') {
      const h = wEval.head_to_head;
      const summary = h
        ? `t0 ρ=${h.t0.spearman_rho} RMSE=${h.t0.rmse} vs v2_t0 ρ=${h.v2_t0.spearman_rho} RMSE=${h.v2_t0.rmse} (leader: ${h.leader})`
        : `Checkpoint completed.`;
      items.push({
        title: `Winter 2027 Checkpoint DONE: ${cp.label}`,
        link: `${urlBase}/winter-2027/#winter-2027-tracker`,
        guid: `animetop-winter-2027-cp-${cp.id}-${cp.status}`,
        desc: summary,
        pubDate: updatedDate,
      });
    }
  }
  const liveSnapPath = path.resolve('data/winter_2027_live_snapshot.json');
  if (fs.existsSync(liveSnapPath)) {
    try {
      const snap = JSON.parse(fs.readFileSync(liveSnapPath, 'utf-8'));
      if (Number(snap.rated_titles || 0) > 0) {
        items.push({
          title: `Winter 2027 Live Pulse: ${snap.rated_titles}/${snap.tracked_titles} rated`,
          link: `${urlBase}/winter-2027/#winter-2027-tracker`,
          guid: `animetop-winter-2027-live-${snap.captured_at || rankDiff.updated_at}`,
          desc: `Automated live snapshot captured ${snap.captured_at || ''}. Compare t0 vs Empirical Bayes v2 against early airing scores.`,
          pubDate: updatedDate,
        });
      }
    } catch {
      // ignore optional snapshot parse error
    }
  }
  items.push({
    title: `Open Lab: Top-15 Rank Trajectory & ABSA Ensemble`,
    link: `${urlBase}/lab/#rank-trajectory`,
    guid: `animetop-lab-trajectory-${rankDiff.updated_at}`,
    desc: `Weekly Top-15 Honest CQI rank trajectory bump chart, Pareto curves, and inter-model ABSA reliability.`,
    pubDate: updatedDate,
  });

  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>AnimeTop — Honest CQI Feed</title>
    <link>${escXml(urlBase)}/</link>
    <atom:link href="${escXml(urlBase)}/feed.xml" rel="self" type="application/rss+xml" />
    <description>Еженедельные движения рейтинга Honest CQI, сезонные аудиты и обновления каталога AnimeTop (${catalogIndex.length} тайтлов).</description>
    <language>ru</language>
    <lastBuildDate>${updatedDate}</lastBuildDate>
${items
  .map(
    (it) => `    <item>
      <title>${escXml(it.title)}</title>
      <link>${escXml(it.link)}</link>
      <guid isPermaLink="false">${escXml(it.guid)}</guid>
      <description>${escXml(it.desc)}</description>
      <pubDate>${it.pubDate}</pubDate>
    </item>`
  )
  .join('\n')}
  </channel>
</rss>
`;

  return new Response(xml, {
    headers: { 'Content-Type': 'application/rss+xml; charset=utf-8' },
  });
}
