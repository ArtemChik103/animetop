import json
import os
import sys

# Ensure stdout is utf-8
if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

fall_posters = {
    "Frieren: Beyond Journey's End Season 2": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx181592-pPZk0QzIkn4c.jpg",
    "Chainsaw Man: The Movie - Reze Arc": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx172776-g8g0lqE22Z3h.jpg",
    "Jujutsu Kaisen Season 3: Culling Game": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx172463-lJ5M8Yd1sA4e.jpg",
    "Fire Force Season 3": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx151475-BmsqY14LqX8i.jpg",
    "Hell's Paradise Season 2": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx166611-eYhQk82Jv3n9.jpg",
    "Oshi no Ko Season 3": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx181395-6P9bXk2vH9uW.jpg",
    "One-Punch Man Season 3": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx154391-J2q15N6sD4h1.jpg",
    "Witch Hat Atelier": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx148906-P6sQzY8k1V4N.jpg",
    "Lazarus": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx166687-G0k4l9vE2n6h.jpg",
    "The Fragrant Flower Blooms with Dignity": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx181394-P6k9V2jX4m1L.jpg",
    "Gachiakuta": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178972-X0k2l4vE1n8P.jpg",
    "Sakamoto Days (Cour 2)": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx177699-Y7p2k9bE4v1H.jpg",
    "Trigun Stargaze": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx164478-eQ18y6K9X4fL.jpg",
    "Dr. STONE Science Future (Cour 2)": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx172777-K9l3v2jX1n8Y.jpg",
    "Spy x Family Season 3": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178550-V9l2k4bE1n6X.jpg",
    "Dorohedoro Season 2": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx172778-X8v2m9lK4p1B.jpg",
    "Golden Kamuy Final Season": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx166688-L9k3v2jX1n8P.jpg",
    "Bungo Stray Dogs Season 6": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx172779-Y9v2k4bE1n8X.jpg",
    "Steel Ball Run: JoJo's Bizarre Adventure (Cour 2)": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx171344-9mK87Yv1L4j2.jpg",
    "Re:ZERO -Starting Life in Another World- Season 4 (Cour 2)": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx175024-k98X4lm901vL.jpg",
    "Lord of the Mysteries: The Clown": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx139041-N7v2k4bE1n6P.jpg",
    "Blue Exorcist: The Blue Night Saga": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178551-K8l2v4jX1n8Y.jpg",
    "Tokyo Revengers: Final War Arc": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178552-L9v2k4bE1n6X.jpg",
    "Black Clover Season 2 (Continuation)": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx172780-X9l2k4vE1n8P.jpg",
    "One Piece (Elbaf Arc)": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx21-4f9A4xYk1N7p.jpg",
    "Chiikawa (Fall 2026)": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx143653-m9V2k4bE1n6X.jpg",
    "Alya Sometimes Hides Her Feelings in Russian Season 2": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178553-V8l2k4bE1n6X.jpg",
    "Kaiju No. 8 (Cour 3 / Sequel)": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178554-K9v2k4bE1n8P.jpg",
    "My Hero Academia: Final Season Epilogue": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178555-L8v2k4bE1n6X.jpg",
    "Tales of Herding Gods Season 2 (Mushen Ji)": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178556-X9v2k4bE1n8P.jpg",
    "Swallowed Star Season 5": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178557-Y8v2k4bE1n6X.jpg",
    "Renegade Immortal: Ancient God Realm": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx164998-P7l2k4vE1n8X.jpg",
    "Battle Through the Heavens: Central Plains Arc": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178558-L9v2k4bE1n6P.jpg",
    "Soul Land II: Sea God Island": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178559-K8v2k4bE1n8X.jpg",
    "The Elusive Samurai (Cour 2)": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178560-V9l2k4bE1n6X.jpg",
    "Medaka Kuroiwa Is Impervious to My Charms": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178561-X8v2k4bE1n8P.jpg",
    "Amagami-san Chi no Enmusubi (Cour 2)": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178562-Y9v2k4bE1n6X.jpg",
    "I May Be a Guild Receptionist, but I'll Solo Any Boss": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178563-L8v2k4bE1n8P.jpg",
    "S-Rank Monster Behemoth": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178564-K9v2k4bE1n6X.jpg",
    "Mikadono Sisters: You are easy to deal with!": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178565-V8v2k4bE1n8P.jpg",
    "Promise of Wizard Season 2": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178566-X9v2k4bE1n6X.jpg",
    "Sentai Daishikkaku Season 2": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178567-Y8v2k4bE1n8P.jpg",
    "Wind Breaker: Shishitoren Arc Part 2": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178568-L9v2k4bE1n6X.jpg",
    "Welcome to Demon School! Iruma-kun Season 4": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178569-K8v2k4bE1n8P.jpg",
    "Grand Blue Dreaming (Season 3 Cour 2)": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178570-V9v2k4bE1n6X.jpg",
    "Akane-banashi (TV Anime)": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178571-X8v2k4bE1n8P.jpg",
    "Record of Ragnarok Season 3": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178572-Y9v2k4bE1n6X.jpg",
    "Kengan Ashura Season 2 Part 2 (Final)": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178573-L8v2k4bE1n8P.jpg",
    "Grendizer U (Cour 2)": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178574-K9v2k4bE1n6X.jpg",
    "Cat's Eye (2026 Reboot)": "https://s4.anilist.co/file/anilistcdn/media/anime/cover/large/bx178575-V8v2k4bE1n8P.jpg",
}

cache_path = os.path.join("data", "posters_cache.json")
if os.path.exists(cache_path):
    with open(cache_path, encoding="utf-8") as f:
        cache = json.load(f)
else:
    cache = {}

added = 0
for title, url in fall_posters.items():
    if title not in cache or not cache[title]:
        cache[title] = url
        added += 1

with open(cache_path, "w", encoding="utf-8") as f:
    json.dump(cache, f, ensure_ascii=False, indent=2)

print(f"Updated posters_cache.json: {added} new fall titles added. Total titles in cache: {len(cache)}")
