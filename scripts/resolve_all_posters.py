import json
import os
import re
import sys
import time
import unicodedata
import urllib.request

# Reconfigure stdout to UTF-8 to prevent Windows CP1251 charmap crashes
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

CACHE_FILE = "data/posters_cache.json"

DONGHUA_MAP = {
    "Soul Land II": "Douluo Dalu 2",
    "Beyond the Timescape": "Guangyin Zhi Wai",
    "A Record of a Mortal's Journey": "Fanren Xiu Xian Chuan",
    "Fighter of the Destiny": "Ze Tian Ji",
    "Tomb of Fallen Gods": "Shen Mu",
    "Lord of the Martial Arts": "Wushen Zhuzai",
    "Blades of the Guardians": "Biao Ren",
    "God of War II": "Zhan Shen",
    "The Demon Hunter": "Cang Yuan Tu",
    "False Memory": "Xu Gou Shou Ji"
}

def clean_title(title: str) -> str:
    cleaned = re.sub(
        r'\(Annual Consensus\)|\(Cour \d+\)|\(Premiere\)|\(Special Edition\)|\(Awards Run\)|\(Shibuya Incident\)|\(Culling Game\)|\(Wano \d+\)|\(Xian Ni\)|\(Doupo Cangqiong\)|\(Mushen Ji\)|\(Wanmei Shijie\)|\(Zhe Tian\)|\(Shen Mu\)|\(Case Closed\)',
        '', title, flags=re.IGNORECASE
    )
    nfkd = unicodedata.normalize('NFKD', cleaned)
    ascii_text = nfkd.encode('ASCII', 'ignore').decode('ASCII')
    ascii_text = re.sub(r'[\'":!?.,~]', ' ', ascii_text)
    return re.sub(r'\s+', ' ', ascii_text).strip()

def get_search_terms(orig_title: str) -> list:
    terms = []
    ct = clean_title(orig_title)
    terms.append(ct)

    # Check donghua map
    for k, v in DONGHUA_MAP.items():
        if k.lower() in orig_title.lower():
            terms.append(v)

    # Subtitle before colon
    if ":" in orig_title:
        p = clean_title(orig_title.split(":")[0])
        if p and p not in terms:
            terms.append(p)

    # Subtitle before dash
    if " - " in orig_title:
        p = clean_title(orig_title.split(" - ")[0])
        if p and p not in terms:
            terms.append(p)

    # First 3-4 words if long
    words = ct.split()
    if len(words) > 4:
        short = " ".join(words[:3])
        if short not in terms:
            terms.append(short)

    return terms

def run():
    with open("scratch/titles_to_resolve.json", encoding="utf-8") as f:
        titles = json.load(f)

    cache = {}
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, encoding="utf-8") as f:
            cache = json.load(f)

    pending = [t for t in titles if not cache.get(t)]
    print(f"Total titles: {len(titles)}, already valid: {len([v for v in cache.values() if v])}, pending: {len(pending)}")

    query = """
    query ($search: String) {
      Media(search: $search, type: ANIME) {
        id
        title {
          english
          romaji
        }
        coverImage {
          large
        }
      }
    }
    """

    for idx, orig_title in enumerate(pending):
        terms = get_search_terms(orig_title)
        found_cover = None

        for term in terms:
            body = json.dumps({"query": query, "variables": {"search": term}}).encode("utf-8")
            req = urllib.request.Request(
                "https://graphql.anilist.co",
                data=body,
                headers={"Content-Type": "application/json", "User-Agent": "AnimeTopBot/4.0"}
            )
            try:
                res = urllib.request.urlopen(req, timeout=6)
                res_data = json.loads(res.read().decode("utf-8"))
                media = res_data.get("data", {}).get("Media")
                if media and media.get("coverImage"):
                    found_cover = media["coverImage"].get("large")
                    break
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    print("\n[Rate Limit 429] Waiting 50s for AniList quota reset...")
                    time.sleep(50)
                    try:
                        res = urllib.request.urlopen(req, timeout=6)
                        res_data = json.loads(res.read().decode("utf-8"))
                        media = res_data.get("data", {}).get("Media")
                        if media and media.get("coverImage"):
                            found_cover = media["coverImage"].get("large")
                            break
                    except Exception:
                        pass
                else:
                    time.sleep(0.3)
            except Exception:
                time.sleep(0.3)

        if found_cover:
            cache[orig_title] = found_cover
            print(f"[{idx+1}/{len(pending)}] [OK] {orig_title[:32]:32s} -> {found_cover}")
        else:
            print(f"[{idx+1}/{len(pending)}] [MISS] {orig_title[:32]:32s}")

        # Save cache every 10 items
        if (idx + 1) % 10 == 0:
            with open(CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump(cache, f, ensure_ascii=False, indent=2)

        time.sleep(0.7)

    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)

    total_valid = len([v for v in cache.values() if v])
    print(f"\nFinished! Total valid posters: {total_valid} / {len(titles)}")

if __name__ == "__main__":
    run()
