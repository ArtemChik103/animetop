"""
Official titles database and resolution rules for MyAnimeList.
Enforces Rule #2: ZERO manual machine translations; use strictly official licensed names.
"""

from typing import Dict, Optional

# Official English licensed names map
OFFICIAL_TITLES_MAP: Dict[int, str] = {
    60568: "False Memory (2026)",
    61607: "Link Click Season 3",
    61469: "Steel Ball Run: JoJo's Bizarre Adventure",
    60636: "Bleach: Thousand-Year Blood War – The Calamity",
    61316: "Re:ZERO -Starting Life in Another World- Season 4",
    59193: "Mushoku Tensei: Jobless Reincarnation Season 3",
    61280: "Draw This, Then Die!",
    50250: "Chiikawa",
    55809: "Renegade Immortal (Xian Ni)",
    61269: "Digimon Beatbreak",
    51039: "Battle Through the Heavens (Doupo Cangqiong)",
    56524: "Swallowed Star 4th Season",
    60059: "The Elusive Samurai Season 2",
    48820: "Puella Magi Madoka Magica Movie 4: Walpurgisnacht Rising",
    59953: "Tales of Herding Gods (Mushen Ji)",
    62001: "Daemons of the Shadow Realm (Yomi no Tsugai)",
    58929: "The Ghost in the Shell (TV 2026)",
    64398: "Beyond the Timescape 2 (Guangyin Zhi Wai)",
    21: "One Piece",
    235: "Detective Conan",
    63011: "Chiikawa Movie: Mermaid Island Secret",
    51836: "Soul Land II: Peerless Tang Clan",
    63240: "A Record of a Mortal's Journey: Mulan",
    62856: "20th Century Electrical Catalog",
    61562: "Fighter of the Destiny (Ze Tian Ji 2026)",
    47405: "Perfect World (Wanmei Shijie)",
    64979: "Honkai: Star Rail Anime",
    61126: "I Want to Love You Until You Die",
    966: "Crayon Shin-chan",
    62234: "God of War II (Zhan Shen)",
    8687: "Doraemon (2005)",
    51289: "Shrouding the Heavens (Zhe Tian)",
    61921: "Tomb of Fallen Gods (Shen Mu)",
    57466: "Ascendance of a Bookworm S4",
    62651: "The Demon Hunter 3 (Cang Yuan Tu)",
    59970: "That Time I Got Reincarnated as a Slime Season 4",
    60310: "Welcome to Demon School! Iruma-kun Season 4",
    64683: "One Room Assistant Teacher",
    63042: "Detective Precure!",
    60534: "Koupen-chan",
    41409: "Lord of the Martial Arts (Wushen Zhuzai)",
    62241: "Blades of the Guardians 2 (Biao Ren Er)",
    62811: "The 100 Girlfriends Who Really Love You Season 2",
    62248: "A Will Eternal: World Tier (Yi Nian Yong Heng)",
    6149: "Chibi Maruko-chan",
    53876: "Pokemon (2023)",
    54437: "One Hundred Thousand Years of Qi Refining",
    61557: "Against the Gods: Year Arc",
    63967: "Coiling Dragon (Panlong)",
    62233: "One Piece: Heroines",
}


def get_official_title(anime_id: int, fallback_title: str) -> str:
    """
    Returns the official English title if known; otherwise falls back to official MAL title.
    Never attempts machine translation of Asian titles.
    """
    return OFFICIAL_TITLES_MAP.get(anime_id, fallback_title)
