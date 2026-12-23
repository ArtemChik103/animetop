<script>
  let { dataset = [], filename = 'animetop_export', label = 'Export', lang = 'ru' } = $props();
  const isEn = $derived(lang === 'en');

  function downloadFile(content, ext, mime) {
    const blob = new Blob([content], { type: `${mime};charset=utf-8` });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${filename}.${ext}`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function exportJson() {
    downloadFile(JSON.stringify(dataset, null, 2), 'json', 'application/json');
  }

  function exportCsv() {
    const rows = Array.isArray(dataset) ? dataset : [];
    if (!rows.length) return;
    const cols = Array.from(new Set(rows.flatMap((r) => Object.keys(r || {}))));
    const esc = (v) => {
      const s = v == null ? '' : (typeof v === 'object' ? JSON.stringify(v) : String(v));
      return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
    };
    const csv = [cols.join(','), ...rows.map((r) => cols.map((c) => esc(r?.[c])).join(','))].join('\n');
    downloadFile(csv, 'csv', 'text/csv');
  }
</script>

<div class="inline-flex flex-wrap items-center gap-1.5 text-[11px] font-mono">
  {#if label}
    <span class="text-slate-400 font-sans text-[10px] uppercase tracking-wider mr-0.5">{label}:</span>
  {/if}
  <button
    type="button"
    onclick={exportCsv}
    class="rounded-lg border border-slate-700 bg-slate-950 hover:bg-slate-800 hover:border-emerald-500/50 px-2.5 py-1 text-emerald-300 font-bold cursor-pointer transition"
  >
    CSV ↓
  </button>
  <button
    type="button"
    onclick={exportJson}
    class="rounded-lg border border-slate-700 bg-slate-950 hover:bg-slate-800 hover:border-indigo-500/50 px-2.5 py-1 text-indigo-300 font-bold cursor-pointer transition"
  >
    JSON ↓
  </button>
</div>
