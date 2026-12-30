import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { loadLang, tr } from '../../src/utils/i18n.js';

const ROOT = path.resolve('.');

test('v1.58.0: i18n defaults to English and falls back cleanly', () => {
  assert.equal(loadLang(), 'en');
  assert.equal(tr('en', 'formula'), 'Methodology');
  assert.equal(tr('ru', 'formula'), 'Методология CQI');
});

test('v1.58.0: root serves EN, /ru/ serves RU, /en/* renders canonical RedirectStub', () => {
  for (const rel of ['index.astro', 'catalog.astro', 'reading.astro', 'insights.astro', 'developers.astro', 'methodology.astro', 'movers.astro', 'anime/[id].astro', 'reading/[id].astro']) {
    const enRoot = fs.readFileSync(path.join(ROOT, 'src/pages', rel), 'utf-8');
    const ruPage = fs.readFileSync(path.join(ROOT, 'src/pages/ru', rel), 'utf-8');
    const enStub = fs.readFileSync(path.join(ROOT, 'src/pages/en', rel), 'utf-8');
    assert.match(enRoot, /lang="en"/, `Root ${rel} must render lang="en"`);
    assert.match(ruPage, /lang="ru"/, `/ru/${rel} must render lang="ru"`);
    assert.match(enStub, /RedirectStub/, `/en/${rel} must render RedirectStub`);
  }

  const layout = fs.readFileSync(path.join(ROOT, 'src/layouts/Layout.astro'), 'utf-8');
  assert.match(layout, /hreflang="x-default"\s+href=\{alternates\.en/);

  const sw = fs.readFileSync(path.join(ROOT, 'public/sw.js'), 'utf-8');
  assert.match(sw, /animetop-v1\.(5[89]|[6-9]\d)\.\d+/);
  assert.match(sw, /\.\/ru\//);

  const mf = JSON.parse(fs.readFileSync(path.join(ROOT, 'extension/manifest.json'), 'utf-8'));
  const content = fs.readFileSync(path.join(ROOT, 'extension/content.js'), 'utf-8');
  assert.match(mf.version, /^2\.(2[0-9]|[3-9]\d)\.\d+$/);
  assert.match(content, /activeLang === 'ru' \? '\/ru' : ''/);
  assert.doesNotMatch(content, /\/en\/methodology/);
});
