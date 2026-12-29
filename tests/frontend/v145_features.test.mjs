import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';

test('v1.45.0: Retro 2026 routes, panels, Navbar link, and exportCard split', () => {
  assert.ok(fs.existsSync('src/pages/retro-2026.astro'));
  assert.ok(fs.existsSync('src/pages/en/retro-2026.astro'));
  assert.ok(fs.existsSync('src/components/Retro2026Page.astro'));
  assert.ok(fs.existsSync('src/components/StudioAdaptationPanel.svelte'));
  assert.ok(fs.existsSync('src/components/RatingDecayPanel.svelte'));
  assert.ok(fs.existsSync('src/utils/exportSocialCards.js'));

  const nav = fs.readFileSync('src/components/Navbar.svelte', 'utf-8');
  assert.match(nav, /\/retro-2026\//);

  const insights = fs.readFileSync('src/components/InsightsPage.astro', 'utf-8');
  assert.match(insights, /StudioAdaptationPanel/);
  assert.match(insights, /RatingDecayPanel/);

  const exp = fs.readFileSync('src/utils/exportCard.js', 'utf-8');
  assert.match(exp, /from '\.\/exportSocialCards\.js'/);

  const rd = fs.readFileSync('src/components/ReadingDetailPage.astro', 'utf-8');
  assert.match(rd, /main_complaint_en/);
});
