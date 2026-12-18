# Аудит сезона Лето 2026: Индекс Honest CQI v1.3 — 5 платформ и LLM-ABSA (`season_2026_summer.json`)

Итоговый отчёт по 50 лучшим релизам летней коллекции 2026 года на всех **5 реальных платформах**: **MAL** (`50/50`), **AniList** (`50/50`), **Bangumi** (`44/50`, `api.bgm.tv`), **AniDB** (`31/50`, официальный клиент `animetop` v1, `votes >= 50`) и **Filmarks** (`29/50`, JP), плюс **`20/50`** оффлайн LLM-ABSA профилей (**Groq `qwen/qwen3.8-27b`**).

---

## 1. Таблица Топ-50 сезона Лето 2026 (пресет «Кураторский», по $\text{CQI}_{\text{rank}}$)

| № | Официальное английское название | Студия | MAL | BGM | AniDB | FM | Прогноз CQI | $\text{CQI}_{\text{rank}}$ | Kemeny | Удержание | ABSA | Статус |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 1 | **ONE PIECE** | Toei Animation | 8.72 | 8.3 | 8.34 | — | **8.95** | **8.95** | #3 | 84.7% | LLM | currently_airing |
| 2 | **False Memory (2026)** | Studio Tumble, Flint Sugar | 8.71 | 7.2 | — | — | **8.76** | **8.70** | #5 | 93.5% | LLM | finished_airing |
| 3 | **Chiikawa** | Doga Kobo | 8.64 | 7.2 | — | 4.4 | **8.68** | **8.68** | #7 | 86.7% | LLM | currently_airing |
| 4 | **Re:ZERO -Starting Life in Another World- Season 4** | WHITE FOX | 9.04 | 7.7 | 8.58 | 4.1 | **8.58** | **8.52** | #1 | 97.3% | LLM | finished_airing |
| 5 | **You and I Are Polar Opposites Season 2** | Lapin Track | 8.50 | 8.1 | 8.31 | 4.3 | **8.56** | **8.49** | #8 | 97.2% | LLM | finished_airing |
| 6 | **Mushoku Tensei: Jobless Reincarnation Season 3** | Studio Bind | 8.65 | 8.0 | 9.03 | 4.2 | **8.55** | **8.49** | #6 | 97.6% | LLM | finished_airing |
| 7 | **Heaven Official's Blessing Short Film** | Red Dog Culture House | 8.46 | — | — | — | **8.49** | **8.47** | #10 | 89.0% | Lex | currently_airing |
| 8 | **Detective Conan** | TMS Entertainment | 8.18 | 7.5 | 7.49 | 4.2 | **8.48** | **8.47** | #18 | 67.9% | LLM | currently_airing |
| 9 | **Draw This, Then Die!** | Shin-Ei Animation | 8.05 | 8.1 | 7.07 | 4.1 | **8.45** | **8.39** | #22 | 88.1% | Lex | finished_airing |
| 10 | **Jaadugar: A Witch in Mongolia** | Science SARU | 8.34 | 7.9 | 7.96 | 4.2 | **8.43** | **8.37** | #13 | 91.8% | Lex | finished_airing |
| 11 | **Renegade Immortal** | Build Dream | 8.48 | 6.7 | — | — | **8.37** | **8.36** | #16 | 91.1% | LLM | currently_airing |
| 12 | **Steel Ball Run: JoJo's Bizarre Adventure** | David Production | 9.00 | — | 8.88 | — | **8.45** | **8.36** | #4 | 99.0% | LLM | currently_airing |
| 13 | **Shin Chan** | Shin-Ei Animation | 7.83 | 8.1 | 6.21 | — | **8.30** | **8.29** | #35 | 60.9% | LLM | currently_airing |
| 14 | **Bleach: Thousand-Year Blood War – The Calamity** | PIERROT FILMS | 8.76 | 6.9 | 7.59 | 4.3 | **8.35** | **8.28** | #2 | 98.4% | LLM | finished_airing |
| 15 | **Love Unseen Beneath the Clear Night Sky** | Makaria | 8.43 | 7.3 | 6.93 | 3.7 | **8.33** | **8.27** | #12 | 92.3% | Lex | finished_airing |
| 16 | **Chiikawa Movie: Mermaid Island Secret** | Cypic | 8.17 | 7.2 | — | — | **8.31** | **8.26** | #14 | 94.7% | Lex | finished_airing |
| 17 | **Link Click Season 3 Part 1** | Studio LAN | 8.45 | — | — | — | **8.21** | **8.14** | #11 | 94.8% | LLM | finished_airing |
| 18 | **Doraemon (2005)** | Shin-Ei Animation | 7.79 | 8.5 | 6.62 | 4.0 | **8.14** | **8.14** | #39 | 66.8% | LLM | currently_airing |
| 19 | **All Wishes Come True!** | Studio LAN | 7.84 | 7.1 | — | — | **8.16** | **8.11** | #20 | 93.1% | Lex | finished_airing |
| 20 | **Fanren Xiu Xian Zhuan Di Wu Ji** | Original Force, Wonder Cat Animation | 8.10 | 7.1 | — | — | **8.12** | **8.09** | #15 | 94.0% | Lex | currently_airing |
| 21 | **Though I Am an Inept Villainess** | Doga Kobo | 8.18 | 7.0 | 8.00 | — | **8.12** | **8.07** | #24 | 96.9% | Lex | finished_airing |
| 22 | **Smoking Behind the Supermarket with You** | Asahi Production | 8.16 | 6.8 | 7.35 | 3.9 | **8.11** | **8.05** | #26 | 95.2% | Lex | finished_airing |
| 23 | **Beyond Time's Gaze 2** | Yien Animation | 8.25 | 7.3 | — | — | **8.05** | **8.02** | #9 | 95.2% | Lex | currently_airing |
| 24 | **Star Detective Precure!** | Toei Animation | 7.68 | 6.7 | — | 4.1 | **8.02** | **8.01** | #46 | 90.7% | LLM | currently_airing |
| 25 | **Wareware wa Uchuujin** | NOTHING NEW, Miyu Productions | 7.69 | 8.0 | — | — | **8.07** | **8.00** | #29 | 83.4% | Lex | finished_airing |
| 26 | **THE GHOST IN THE SHELL** | Science SARU | 7.80 | 7.1 | 8.37 | 4.0 | **8.04** | **7.98** | #42 | 87.4% | Lex | finished_airing |
| 27 | **The 100 Girlfriends Who Really, Really, Really, Really, REALLY Love You Season 3** | Bibury Animation Studios | 8.02 | 7.5 | 6.36 | 3.9 | **8.00** | **7.94** | #31 | 93.5% | Lex | finished_airing |
| 28 | **Saga of Tanya the Evil Season 2** | Nut | 8.09 | 7.1 | 7.64 | 4.0 | **7.96** | **7.91** | #25 | 94.6% | Lex | finished_airing |
| 29 | **Puella Magi Madoka Magica the Movie -Walpurgisnacht: Rising-** | Shaft | 8.13 | 7.1 | — | — | **7.95** | **7.89** | #19 | 94.0% | Lex | finished_airing |
| 30 | **One-Room TA** | Unknown Studio | 7.72 | — | — | — | **7.93** | **7.87** | #40 | 94.1% | Lex | finished_airing |
| 31 | **Grand Blue Dreaming Season 3** | Zero-G, Saber Works | 8.32 | 7.0 | 7.34 | 4.0 | **7.91** | **7.86** | #21 | 96.9% | Lex | finished_airing |
| 32 | **Daemons of the Shadow Realm** | bones film | 7.79 | 6.9 | 6.89 | 4.0 | **7.90** | **7.84** | #38 | 87.3% | LLM | finished_airing |
| 33 | **Playing Sister** | Studio Gohan | 7.35 | 7.2 | — | — | **7.93** | **7.84** | #61 | 84.5% | LLM | currently_airing |
| 34 | **The Cat and the Dragon** | OLM | 7.81 | 6.8 | 6.94 | 3.6 | **7.89** | **7.83** | #43 | 86.7% | Lex | finished_airing |
| 35 | **That Time I Got Reincarnated as a Slime Season 4** | 8-bit | 8.21 | 6.3 | 7.55 | 4.0 | **7.87** | **7.81** | #23 | 97.1% | LLM | finished_airing |
| 36 | **Clevatess Season 2** | Lay-duce | 7.80 | 6.9 | 7.23 | 3.6 | **7.84** | **7.78** | #37 | 96.0% | Lex | finished_airing |
| 37 | **Slay The Gods 2** | Shenman Entertainment | 8.05 | 6.0 | — | — | **7.84** | **7.78** | #28 | 85.2% | Lex | finished_airing |
| 38 | **Pokémon Horizons: The Series** | OLM | 7.38 | 6.9 | 5.97 | 3.9 | **7.76** | **7.75** | #70 | 73.6% | LLM | currently_airing |
| 39 | **Welcome to Demon School! Iruma-kun Season 4** | Bandai Namco Pictures | 8.08 | 6.6 | 6.38 | 4.2 | **7.80** | **7.74** | #30 | 91.9% | LLM | finished_airing |
| 40 | **Young Ladies Don't Play Fighting Games** | diomedéa | 7.47 | 7.4 | 5.67 | 3.6 | **7.78** | **7.72** | #54 | 86.4% | Lex | finished_airing |
| 41 | **Iron Wok Jan!** | TROYCA | 7.61 | 7.4 | 5.18 | 3.9 | **7.77** | **7.71** | #48 | 87.3% | Lex | finished_airing |
| 42 | **mofusand** | Monster's Egg | 6.83 | — | — | 4.1 | **7.72** | **7.67** | #96 | 83.0% | Lex | currently_airing |
| 43 | **Ascendance of a Bookworm: Adopted Daughter of an Archduke** | WIT STUDIO | 7.72 | — | 7.34 | — | **7.73** | **7.67** | #44 | 89.3% | Lex | finished_airing |
| 44 | **Dara-san of the Reiwa Era** | Asahi Production | 7.59 | 6.4 | 6.41 | 3.7 | **7.71** | **7.66** | #56 | 81.7% | Lex | finished_airing |
| 45 | **I Want to Love You Till Your Dying Day** | ROLL2 | 7.54 | 6.6 | 6.06 | 3.7 | **7.71** | **7.65** | #53 | 84.1% | Lex | finished_airing |
| 46 | **GuAn** | Shenman Entertainment | 7.24 | 6.4 | — | — | **7.69** | **7.65** | #62 | 91.2% | Lex | currently_airing |
| 47 | **Grow Up Show** | A-1 Pictures, Psyde Kick Studio | 7.39 | 7.2 | 6.00 | 3.7 | **7.68** | **7.62** | #69 | 83.5% | Lex | finished_airing |
| 48 | **Goodbye, Lara** | Kinema Citrus | 7.60 | 6.4 | 6.62 | 3.8 | **7.68** | **7.62** | #50 | 90.2% | Lex | finished_airing |
| 49 | **Shixiong A Shixiong Final** | Sparkly Key Animation | 8.60 | 6.7 | — | — | **7.65** | **7.58** | #27 | 87.3% | Lex | finished_airing |
| 50 | **Dou Po Cangqiong: Nian Fan 4** | Motion Magic | 8.52 | 4.9 | — | — | **7.64** | **7.57** | #17 | 90.0% | LLM | finished_airing |
