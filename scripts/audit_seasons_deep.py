import csv
import glob
import json
import os
import re


def clean(s):
    return re.sub(r'[^a-z0-9]+', '', str(s).lower())

def audit():
    mal_by_id = {}
    mal_by_title = {}
    with open('data/real_mal_dataset.csv', encoding='utf-8', errors='ignore') as f:
        for r in csv.DictReader(f):
            url = r.get('URL', '')
            m = re.search(r'/anime/(\d+)', url)
            mid = int(m.group(1)) if m else None
            if mid: mal_by_id[mid] = r
            if r.get('Title'): mal_by_title[clean(r['Title'])] = r
            if r.get('English'): mal_by_title[clean(r['English'])] = r

    colls = sorted(glob.glob('data/collections/*.json'))

    total_violations = 0

    for cpath in colls:
        fname = os.path.basename(cpath)
        with open(cpath, encoding='utf-8') as f:
            items = json.load(f)

        print("\n==================================================")
        print(f"=== {fname} ({len(items)} items) ===")
        print("==================================================")

        # 1. Duplicates by mal_id
        seen_mids = {}
        for it in items:
            mid = it.get('mal_id')
            title = it.get('en') or it.get('title')
            if mid and mid in seen_mids:
                print(f"  [ERROR - DUPLICATE MAL_ID {mid}]: '{title}' collides with '{seen_mids[mid]}'")
                total_violations += 1
            if mid: seen_mids[mid] = title

        # 2. Duplicates by clean title
        seen_titles = {}
        for it in items:
            title = it.get('en') or it.get('title')
            key = clean(title)
            if key in seen_titles:
                print(f"  [ERROR - DUPLICATE TITLE]: '{title}' collides with '{seen_titles[key]}'")
                total_violations += 1
            seen_titles[key] = title

        # 3. Check Season and Year
        for it in items:
            title = it.get('en') or it.get('title')
            mid = it.get('mal_id')
            rec = mal_by_id.get(mid) or mal_by_title.get(clean(title))
            if rec:
                prem = rec.get('Premiered', '').strip()
                aired = rec.get('Aired', '').strip()

                # Seasonal check (respects 2-cour carryovers & continuing 2026 broadcasts)
                if 'season_2026_' in fname:
                    target_s = fname.replace('season_2026_', '').replace('.json', '')
                    airing_seasons = it.get('airing_seasons_2026') or []
                    is_continuing = (it.get('status') == 'Currently Airing' or it.get('is_carryover') or (target_s in airing_seasons))
                    if airing_seasons:
                        if target_s not in airing_seasons:
                            print(f"  [WRONG SEASON]: '{title}' (MAL ID {mid}) airing_seasons_2026={airing_seasons}")
                            total_violations += 1
                    elif prem and prem != '?' and not is_continuing:
                        p_lower = prem.lower()
                        if target_s not in p_lower or '2026' not in p_lower:
                            print(f"  [WRONG SEASON]: '{title}' (MAL ID {mid}) has Premiered='{prem}' (Aired: {aired[:25]})")
                            total_violations += 1

                # Annual check (uses verified AniList release_year first when CSV placeholder dates differ)
                elif fname.startswith('year_'):
                    target_y = int(fname.replace('year_', '').replace('.json', ''))
                    rel_y = it.get('release_year')
                    if rel_y:
                        if int(rel_y) != target_y:
                            print(f"  [WRONG YEAR]: '{title}' (MAL ID {mid}) has release_year={rel_y}, expected {target_y}")
                            total_violations += 1
                    elif prem and prem != '?':
                        if str(target_y) not in prem and str(target_y) not in aired:
                            print(f"  [WRONG YEAR]: '{title}' (MAL ID {mid}) has Premiered='{prem}' (Aired: {aired[:25]})")
                            total_violations += 1

    print("\n==================================================")
    print(f"TOTAL DETECTED VIOLATIONS: {total_violations}")
    print("==================================================")

if __name__ == '__main__':
    audit()
