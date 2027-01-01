/**
 * Pure MyAnimeList Plan-to-Watch XML exporter extracted from exportCard.js.
 */

import { triggerDownload } from './canvasHelpers.js';

/**
 * Generates and downloads a valid MyAnimeList <myanimelist> Plan-to-Watch XML file.
 * @param {Array<any>} items
 * @param {string} [filename]
 */
export function downloadPlanToWatchXml(items, filename = 'animetop_plan_to_watch.xml') {
  /** @param {any} s */
  const esc = (s) => String(s ?? '').replace(/[<>&'"]/g, (c) => ({ '<': '&lt;', '>': '&gt;', '&': '&amp;', "'": '&apos;', '"': '&quot;' }[c] || c));
  const blocks = items.map((it) => `  <anime>
    <series_animedb_id>${esc(it.mal_id ?? it.id)}</series_animedb_id>
    <series_title><![CDATA[${String(it.en ?? it.title ?? '').replace(/\]\]>/g, '')}]]></series_title>
    <series_type>${esc(it.format_type || it.category || 'TV')}</series_type>
    <my_watched_episodes>0</my_watched_episodes>
    <my_score>0</my_score>
    <my_status>Plan to Watch</my_status>
    <my_comments><![CDATA[Honest CQI: ${(it.cqi_rank ?? it.cqi ?? 0).toFixed(2)} (MAL ${(it.mal_score ?? 0).toFixed(2)})]]></my_comments>
    <update_on_import>1</update_on_import>
  </anime>`).join('\n');

  const xml = `<?xml version="1.0" encoding="UTF-8" ?>
<myanimelist>
  <myinfo>
    <user_export_type>1</user_export_type>
    <user_total_anime>${items.length}</user_total_anime>
  </myinfo>
${blocks}
</myanimelist>\n`;
  const blob = new Blob([xml], { type: 'application/xml;charset=utf-8' });
  triggerDownload(blob, filename);
}
