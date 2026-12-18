import json
import os
import re
import time
import unicodedata
import urllib.request

CACHE_FILE = "data/posters_cache.json"

def normalize_text(text: str) -> str:
    """Strips accents and non-ascii characters for clean search."""
    nfkd = unicodedata.normalize('NFKD', text)
    ascii_text = nfkd.encode('ASCII', 'ignore').decode('ASCII')
    return ascii_text

def clean_title_for_search(title: str) -> str:
    """Cleans title for better search matching on AniList."""
    # Strip metadata
    cleaned = re.sub(
        r'\(Annual Consensus\)|\(Cour \d+\)|\(Premiere\)|\(Special Edition\)|\(Awards Run\)|\(Shibuya Incident\)|\(Culling Game\)|\(Wano \d+\)|\(Xian Ni\)|\(Doupo Cangqiong\)|\(Mushen Ji\)|\(Wanmei Shijie\)|\(Zhe Tian\)|\(Shen Mu\)|\(Case Closed\)',
        '', title, flags=re.IGNORECASE
    )
    cleaned = normalize_text(cleaned)
    # Remove colons or extra subtitle if very long
    cleaned = re.sub(r'[\'":!?.,~]', ' ', cleaned)
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned

def fetch_posters():
    os.makedirs("data", exist_ok=True)
    cache = {}
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, encoding="utf-8") as f:
                cache = json.load(f)
        except Exception:
            cache = {}

    with open("scratch/titles_to_resolve.json", encoding="utf-8") as f:
        titles = json.load(f)

    # Check which titles still need cover
    pending = [t for t in titles if not cache.get(t)]
    safe_print(f"Total titles: {len(titles)}, already cached: {len(cache)}, pending: {len(pending)}")

    if not pending:
        safe_print("All titles already cached!")
        return

    # Process in batches of 15
    batch_size = 15
    for i in range(0, len(pending), batch_size):
        batch = pending[i:i+batch_size]
        query_parts = []
        mapping = {}

        for idx, title in enumerate(batch):
            alias = f"a{idx}"
            mapping[alias] = title
            search_term = clean_title_for_search(title)
            # Escape quotes
            escaped_term = search_term.replace('"', '\\"')
            query_parts.append(
                f'{alias}: Media(search: "{escaped_term}", type: ANIME) {{ '
                f'id title {{ english romaji }} coverImage {{ large }} }}'
            )

        query = "{\n" + "\n".join(query_parts) + "\n}"
        body = json.dumps({"query": query}).encode("utf-8")
        req = urllib.request.Request(
            "https://graphql.anilist.co",
            data=body,
            headers={"Content-Type": "application/json", "User-Agent": "AnimeTopPosterBot/2.0"}
        )

        success = False
        attempts = 0
        while not success and attempts < 3:
            attempts += 1
            try:
                res = urllib.request.urlopen(req, timeout=10)
                result = json.loads(res.read().decode("utf-8"))
                data_dict = result.get("data", {})
                for alias, media in data_dict.items():
                    orig_title = mapping.get(alias)
                    if media and media.get("coverImage"):
                        cover = media["coverImage"].get("large")
                        cache[orig_title] = cover
                        safe_print(f"[{i+len(mapping)}/{len(pending)}] [OK] {orig_title[:35]} -> {cover}")
                    else:
                        safe_print(f"[{i+len(mapping)}/{len(pending)}] [MISS] {orig_title[:35]}")
                success = True
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    safe_print("[RATE LIMIT 429] Waiting 60 seconds for AniList quota reset...")
                    time.sleep(60)
                else:
                    safe_print(f"[HTTP Error {e.code}] {e.reason}")
                    time.sleep(5)
            except Exception as e:
                safe_print(f"[Network error] {e}, retrying in 5s...")
                time.sleep(5)

        # Save cache incrementally
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False, indent=2)

        time.sleep(1.2)

    safe_print(f"\nBatch pass completed! Total cached with valid URLs: {len([v for v in cache.values() if v])}")

def safe_print(msg: str):
    try:
        print(msg)
    except Exception:
        # Fallback to ascii
        print(msg.encode('ascii', 'replace').decode('ascii'))

if __name__ == "__main__":
    fetch_posters()
