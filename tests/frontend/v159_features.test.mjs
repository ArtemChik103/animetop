import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve(import.meta.dirname, '..', '..');

test('v1.59.0: extension v2.21.0 uses EN-default links, HIGH/LOW/SRC pills, Winter 2027 popup pulse, and 0 innerHTML', () => {
  const mf = JSON.parse(fs.readFileSync(path.join(ROOT, 'extension/manifest.json'), 'utf8'));
  const parts = mf.version.split('.').map(Number);
  assert.ok(parts[0] > 2 || (parts[0] === 2 && parts[1] >= 21), `Expected extension >= 2.21.0, got ${mf.version}`);
  const content = fs.readFileSync(path.join(ROOT, 'extension/content.js'), 'utf8');
  assert.ok(!content.includes("activeLang === 'en' ? 'en/'"), 'No stale /en/ branch links left in content.js');
  assert.ok(content.includes("textContent = 'HIGH'"), 'Expected HIGH confidence pill');
  assert.ok(content.includes('SRC '), 'Expected SRC adaptation indicator pill');
  assert.ok(!/\.(innerHTML|outerHTML|insertAdjacentHTML)\b|document\.write\(/.test(content), 'Unsafe HTML sink in content.js');

  const userJs = fs.readFileSync(path.join(ROOT, 'extension/animetop-honest-cqi.user.js'), 'utf8');
  assert.ok(userJs.includes(`// @version      ${mf.version}`), `Userscript version must match manifest ${mf.version}`);
  assert.ok(!userJs.includes("activeLang === 'en' ? 'en/'"), 'No stale /en/ branch links left in userscript');

  const popupHtml = fs.readFileSync(path.join(ROOT, 'extension/popup/popup.html'), 'utf8');
  const popupJs = fs.readFileSync(path.join(ROOT, 'extension/popup/popup.js'), 'utf8');
  assert.ok(popupHtml.includes('id="winterPulse"'), 'Expected Winter 2027 pulse box in popup.html');
  assert.ok(popupJs.includes('cron_health_digest.json'), 'Expected popup.js to read cron_health_digest.json');
  assert.ok(!/\.(innerHTML|outerHTML|insertAdjacentHTML)\b|document\.write\(/.test(popupJs), 'Unsafe HTML sink in popup.js');
});

test('v1.59.0: per-title OG cards use WebP while section banners stay JPG', () => {
  const animePage = fs.readFileSync(path.join(ROOT, 'src/components/AnimeDetailPage.astro'), 'utf8');
  const readingPage = fs.readFileSync(path.join(ROOT, 'src/components/ReadingDetailPage.astro'), 'utf8');
  const ogGen = fs.readFileSync(path.join(ROOT, 'scripts/generate_og_cards.py'), 'utf8');
  assert.ok(animePage.includes('/og/${mid}.webp'), 'AnimeDetailPage should reference .webp OG card');
  assert.ok(readingPage.includes('/og/reading/${item.id}.webp'), 'ReadingDetailPage should reference .webp OG card');
  assert.ok(ogGen.includes('"WEBP"'), 'generate_og_cards.py should emit WebP per-title cards');
  assert.ok(ogGen.includes('"home.jpg"'), 'Section banners should remain JPEG');
});
