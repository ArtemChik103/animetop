import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

const ROOT = process.cwd();
const read = (rel) => fs.readFileSync(path.join(ROOT, rel), 'utf-8');

test('v1.36.0 keeps data-i18n attributes across all unified RU/EN Astro hubs', () => {
  const required = {
    'src/components/CatalogPage.astro': ['backToDashboard', 'catalogHeading', 'catalogSubtitle', 'creators', 'franchises', 'lab'],
    'src/components/CreatorsPage.astro': ['backToDashboard', 'catalog', 'creatorsHeading', 'creatorsSubtitle', 'duosHeading', 'franchises', 'lab'],
    'src/components/ExplorePage.astro': ['backToDashboard', 'catalog', 'exploreHeading', 'exploreSubtitle'],
    'src/components/FranchisesPage.astro': ['backToDashboard', 'catalog', 'creators', 'franchisesHeading', 'lab'],
    'src/components/PrivacyPage.astro': ['backToDashboard'],
    'src/components/TierlistPage.astro': ['backToDashboard', 'tierHeading', 'tierSubtitle'],
    'src/components/VersusPage.astro': ['backToDashboard', 'catalog', 'versusHeading', 'versusSubtitle'],
  };
  for (const [file, keys] of Object.entries(required)) {
    const src = read(file);
    for (const k of keys) {
      assert.match(src, new RegExp(`data-i18n=\\{[^}]*'${k}'\\}|data-i18n="${k}"`), `Missing data-i18n=${k} in ${file}`);
    }
  }
});

test('v1.36.0 unifies index and embed RU/EN page pairs', () => {
  for (const comp of ['HomePage.astro', 'EmbedAnimeCard.astro', 'EmbedReadingCard.astro']) {
    assert.ok(fs.existsSync(path.join(ROOT, 'src/components', comp)), `Missing ${comp}`);
  }
  assert.match(read('src/pages/index.astro'), /HomePage/);
  assert.match(read('src/pages/ru/index.astro'), /HomePage/);
  assert.match(read('src/pages/embed/[id].astro'), /EmbedAnimeCard/);
  assert.match(read('src/pages/ru/embed/[id].astro'), /EmbedAnimeCard/);
  assert.match(read('src/pages/reading/embed/[id].astro'), /EmbedReadingCard/);
  assert.match(read('src/pages/ru/reading/embed/[id].astro'), /EmbedReadingCard/);
});

test('v1.36.0 hardens AniDB fetcher without evasion and wires audit_reaction_weights in CI', () => {
  const anidb = read('scripts/fetch_anidb_cache.py');
  assert.match(anidb, /DELAY_SECONDS\s*=\s*4\.5/);
  assert.match(anidb, /MIN_DELAY_SECONDS\s*=\s*4\.0/);
  assert.match(anidb, /def filter_pending_targets/);
  assert.match(anidb, /seen_aids/);
  assert.match(read('.github/workflows/refresh-data.yml'), /audit_reaction_weights\.py/);
  assert.match(read('tests/test_browser_e2e.py'), /spot-the-bias/);
  assert.match(read('tests/test_browser_e2e.py'), /reading-unadapted-showcase-btn/);
});

test('v1.36.0 ships collections_lite, Spring 2027 t0, conformal/disagreement audits, Source scatter, and Ext v2.11.0 Sort Bias pill', () => {
  assert.match(read('astro.config.mjs'), /collections_lite/);
  assert.match(read('src/utils/appStateHelpers.js'), /collections_lite/);
  assert.match(read('src/components/App.svelte'), /hydrateModalDetail/);
  assert.ok(fs.existsSync(path.join(ROOT, 'data/spring_2027_predictions_t0.json')));
  assert.ok(fs.existsSync(path.join(ROOT, 'public/data/spring_2027_eval_report.json')));
  assert.ok(fs.existsSync(path.join(ROOT, 'public/data/conformal_calibration_report.json')));
  assert.ok(fs.existsSync(path.join(ROOT, 'public/data/absa_disagreement_root_cause.json')));
  assert.ok(fs.existsSync(path.join(ROOT, 'src/components/ConformalReliabilityPanel.svelte')));
  assert.ok(fs.existsSync(path.join(ROOT, 'src/components/SourceVsAnimeScatter.svelte')));
  assert.ok(fs.existsSync(path.join(ROOT, 'docs/store/SUBMISSION_CHECKLIST.md')));
  assert.match(read('src/components/LabPage.astro'), /ConformalReliabilityPanel/);
  assert.match(read('src/components/ReadingPage.astro'), /SourceVsAnimeScatter/);
  assert.match(read('src/components/Winter2027Page.astro'), /spring-2027-t0/);
  assert.match(read('extension/content.js'), /maybeInjectMalReviewSortBiasPill/);
  assert.match(read('extension/animetop-honest-cqi.user.js'), /maybeInjectMalReviewSortBiasPill/);
});
