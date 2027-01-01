<script>
  import { downloadAnimeCardPng } from '../utils/exportCard.js';
  let { anime = null, malId = '', lang = 'ru' } = $props();
  const basePrefix = (import.meta.env.BASE_URL || '/').replace(/\/+$/, '');
  let busy = $state(false);
  async function handleClick() {
    busy = true;
    try {
      let payload = anime;
      if (!payload && malId) {
        const res = await fetch(`${basePrefix}/api/v1/anime/${encodeURIComponent(String(malId))}.json`);
        if (res.ok) {
          payload = await res.json();
          if (payload && !payload.poster) payload.poster = `${basePrefix}/posters/${malId}.webp`;
        }
      }
      if (payload) await downloadAnimeCardPng(payload, lang);
    } finally {
      busy = false;
    }
  }
</script>

<button
  type="button"
  disabled={busy}
  onclick={handleClick}
  class="inline-flex items-center gap-1.5 rounded-xl border border-emerald-600/60 bg-emerald-950/60 hover:bg-emerald-900/70 disabled:opacity-50 px-3 py-1.5 text-xs font-bold text-emerald-200 cursor-pointer transition"
>
  {busy ? (lang === 'en' ? 'Rendering…' : 'Рендер…') : (lang === 'en' ? 'Share Card PNG' : 'Карточка PNG')}
</button>
