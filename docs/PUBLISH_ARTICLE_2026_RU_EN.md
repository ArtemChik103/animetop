# Тексты для публикации итогов 2026 года (RU + EN)

Полный пошаговый гайд по всем площадкам (Zenodo, Hugging Face, магазины расширений, Greasy Fork, Habr, Show HN, Reddit, Dev.to) вынесен в [`docs/FULL_PUBLISH_GUIDE.md`](FULL_PUBLISH_GUIDE.md).

Все цифры взяты с реальных платформ (MyAnimeList, AniList, Bangumi, AniDB, Filmarks, Shikimori, MangaDex). Синтетических оценок и придуманных отзывов нет.
Архив датасета (CC-BY-4.0, 20 файлов): <https://github.com/ArtemChik103/animetop/releases/latest> · DOI: <https://doi.org/10.5281/zenodo.25789759>

## English (Show HN / Reddit / Dev.to)

### Title
**I compared 3,835 anime (1960–2026) and 1,024 manga/novels across 7 rating sites to see how much hype distorts scores**

### Body
I spent 2026 building **AnimeTop**, a static open-source site with no backend. It collects real scores for **3,835 anime (83 collections, 1960–2026)** and **1,024 reading titles** (manga, light novels, manhwa, manhua, web novels) from MyAnimeList, AniList, Bangumi, AniDB, Filmarks, Shikimori, and MangaDex.

Instead of relying on MAL alone, the Honest CQI formula accounts for sequel survivorship, review retention, Empirical Bayes shrinkage, and blind 5D review scoring by Qwen and Gemini (the models never see the title's score in the prompt).

#### 5 things the data showed
1. **2026 top 3 without sequel inflation:** Journal with Witch (8.64 vs 8.70 on MAL), False Memory (8.56 vs 8.71), and Re:ZERO Season 4 (8.55 vs 9.04). Biggest drops vs MAL: Steel Ball Run (8.29 vs 9.00), Jujutsu Kaisen S3 (7.87 vs 8.57), and Frieren S2 (8.19 vs 8.83).
2. **MAL's default review tab amplifies extremes:** sorting reviews chronologically (`sort=newest`) instead of `sort=suggested` cuts deviation dispersion against MAL scores by **17.8% on anime** and **32.2% on manga and novels**.
3. **Anime and reading trend in opposite directions:** anime averages climbed from the 1960s to the 2020s on MAL (6.44 to 7.97) and AniList (6.09 to 8.09), while Filmarks stayed almost flat (7.76 to 7.91 on a 10-point scale). From the 1990s to the 2020s, Reading Edition averages dropped on Bangumi (-1.160 vs +0.321 for anime), AniList (-0.322 vs +1.468), and Honest CQI (-0.477 vs +0.487).
4. **Adding 271 Bangumi scores to Reading Edition (626 to 897 / 1,024) cut low-confidence entries from 83 to 42:** overall rank barely moved (Spearman 0.979), but manhwa dropped 62.5 places on average (Bangumi was 1.29 points below the Western baseline) and light novels dropped 16.1 places, while manga rose 10.9 places.
5. **Unpaired cultural comparisons mislead:** Bangumi ZH reviews looked 1.02 points harsher than MAL/AniList reviews on average. On **60 matched titles (12 per format)**, 45.6% of that gap came from catalog mix (more manhua on Bangumi). The actual within-title shift is **-0.555** (95% CI [-0.780, -0.331]), consistent across all 5 formats (Kruskal-Wallis H=2.12, p=0.714).

#### Links
- Dashboard: <https://artemchik103.github.io/animetop/en/>
- 2026 recap: <https://artemchik103.github.io/animetop/en/retro-2026/>
- Browser DuckDB-WASM SQL sandbox: <https://artemchik103.github.io/animetop/en/developers/>
- Dataset release (CC-BY-4.0, 20 files) & extension `v2.18.0`: <https://github.com/ArtemChik103/animetop/releases/latest>
- Code and notebook (`notebooks/reproduce_honest_cqi.ipynb`): <https://github.com/ArtemChik103/animetop>

Winter and Spring 2027 pre-season forecasts are already frozen with SHA-256 hashes ahead of January 15, 2027.

## Русский (Habr / VC / DTF)

### Заголовок
**Как я пересчитал оценки 3 835 аниме и 1 024 манги по 7 сайтам, и почему старые рейтинги ломаются**

### Текст
На MyAnimeList у свежих сиквелов почти всегда завышенный балл: сказываются стартовый хайп, эффект выжившего (третий сезон смотрят фанаты первого) и разница между западной и восточной аудиторией. За 2026 год я собрал открытый статический сайт **AnimeTop** на GitHub Pages без бэкенда.

В базе **3 835 аниме (1960–2026)** и **1 024 тайтла в разделе чтения** (манга, ранобэ, манхва, маньхуа, веб-новеллы). Все оценки реальные: MyAnimeList, AniList, Bangumi, AniDB, Filmarks, Shikimori и MangaDex. Поверх них две модели (Qwen и Gemini) оценивают реальные рецензии по пяти критериям, не видя самого балла тайтла в промпте.

#### 5 главных выводов
1. **Топ 2026 года без накрутки сиквелов:** на первом месте Journal with Witch (CQI 8.64 против 8.70 на MAL), на втором False Memory (8.56 против 8.71), на третьем Re:ZERO 4 (8.55 против 9.04). Сильнее всего просели Steel Ball Run (8.29 против 9.00), Jujutsu Kaisen 3 (7.87 против 8.57) и Frieren 2 (8.19 против 8.83).
2. **Первая страница отзывов на MAL перекошена:** сортировка `sort=newest` вместо `sort=suggested` снижает разброс отклонений от оценки тайтла на **17.8% в аниме** и на **32.2% в манге и ранобэ**.
3. **У аниме оценки растут, у чтения падают:** средний балл аниме на MAL вырос с 6.44 (1960-е) до 7.97 (2020-е), а на Filmarks почти не сдвинулся (7.76 и 7.91 по 10-балльной шкале). За период с 1990-х к 2020-м оценки чтения на Bangumi упали на 1.160 (у аниме выросли на 0.321), на AniList упали на 0.322 (у аниме выросли на 1.468).
4. **Добор 271 оценки Bangumi в раздел чтения (с 626 до 897 из 1 024):** низкое доверие упало с 83 до 42, общий порядок почти не изменился (корреляция 0.979). Манхва просела в среднем на 62.5 позиции (Bangumi ниже западной оценки на 1.29), ранобэ на 16.1, а манга выросла на 10.9.
5. **Наивное сравнение культур завышает разницу:** без подбора пар Bangumi ZH казался строже на 1.02 балла. На **60 одинаковых тайтлах (по 12 на формат)** 45.6% разницы дал состав каталога, а настоящий сдвиг оказался **−0.555** (ДИ от −0.780 до −0.331) и одинаков во всех пяти форматах (Краскел–Уоллис H=2.12, p=0.714).

#### Ссылки
- Сайт: <https://artemchik103.github.io/animetop/> · Итоги 2026: <https://artemchik103.github.io/animetop/retro-2026/>
- SQL-песочница в браузере (DuckDB-WASM): <https://artemchik103.github.io/animetop/developers/>
- Датасет (CC-BY-4.0, 20 файлов) и расширение `v2.18.0`: <https://github.com/ArtemChik103/animetop/releases/latest>
- Код и ноутбук `notebooks/reproduce_honest_cqi.ipynb`: <https://github.com/ArtemChik103/animetop>
