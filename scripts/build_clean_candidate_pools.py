import csv
import os
import re

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
mal_csv = os.path.join(base_dir, "data", "real_mal_dataset.csv")

with open(mal_csv, encoding="utf-8", errors="ignore") as f:
    rows = list(csv.DictReader(f))

for r in rows:
    url = r.get("URL", "")
    m = re.search(r'/anime/(\d+)', url)
    r["mid"] = int(m.group(1)) if m else None
    sc_raw = r.get("Score", "")
    try: sc = float(sc_raw)
    except ValueError: sc = 0.0
    mem_raw = r.get("Members", "").replace(",", "").strip()
    try: mem = int(mem_raw)
    except ValueError: mem = 0
    r["sc"] = sc
    r["mem"] = mem

print(f"Total MAL rows: {len(rows)}")

# Check available candidates per collection
# 1. 2026 Winter
winter_2026: list[dict[str, str]] = []
# 2. 2026 Spring
spring_2026: list[dict[str, str]] = []
# 3. 2026 Summer
summer_2026: list[dict[str, str]] = []
# 4. 2026 Fall
fall_2026: list[dict[str, str]] = []

for r in rows:
    p = r.get("Premiered", "").strip()
    a = r.get("Aired", "").strip()
    mid = r["mid"]
    if not mid: continue

    # Check 2026
    if "2026" in p or "2026" in a:
        if p == "Winter 2026":
            winter_2026.append(r)
        elif p == "Spring 2026":
            spring_2026.append(r)
        elif p == "Fall 2026":
            fall_2026.append(r)

print(f"Direct Premiered: Winter 2026={len(winter_2026)}, Spring 2026={len(spring_2026)}, Fall 2026={len(fall_2026)}")
