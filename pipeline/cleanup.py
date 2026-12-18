# pipeline/cleanup.py
"""Metadata cleanup for MERGE: parse year, reduce moods, clean genres."""
import re
import pandas as pd

# ---------------------------------------------------------------------------
# Broad genre map (trimmed – extend as you meet new AllMusic genres)
# ---------------------------------------------------------------------------
BROAD_GENRE_MAP = {
    # Jazz
    "Jazz": "Jazz", "Vocal Jazz": "Jazz", "Contemporary Jazz": "Jazz",
    "Smooth Jazz": "Jazz", "Bop": "Jazz", "Cool": "Jazz",
    "Mainstream Jazz": "Jazz", "Piano Jazz": "Jazz", "Swing": "Jazz",
    "Torch Songs": "Jazz", "Standards": "Jazz", "Jazz Instrument": "Jazz",
    "Jazz Blues": "Jazz",
    # Pop / Rock
    "Pop/Rock": "Pop/Rock", "Rock": "Rock", "Hard Rock": "Rock",
    "Pop": "Pop", "Early Pop/Rock": "Pop/Rock",
    "Contemporary Pop/Rock": "Pop/Rock",
    "Adult Alternative Pop/Rock": "Pop/Rock",
    "Alternative/Indie Rock": "Rock", "Alternative Pop/Rock": "Rock",
    "Album Rock": "Rock", "Arena Rock": "Rock", "Soft Rock": "Pop/Rock",
    "Heartland Rock": "Rock", "Grunge": "Rock", "Post-Grunge": "Rock",
    "Punk": "Punk", "Punk/New Wave": "Punk", "New Wave": "New Wave",
    "British Punk": "Punk", "British Invasion": "Pop/Rock",
    "Merseybeat": "Pop/Rock", "Rock & Roll": "Rock & Roll",
    "Post-Punk": "Punk", "Punk Revival": "Punk", "Pop Punk": "Punk",
    "College Rock": "Rock", "Prog-Rock": "Progressive Rock",
    "Neo-Prog": "Progressive Rock", "Psychedelic/Garage": "Rock",
    "Adult Alternative": "Rock", "Aussie Rock": "Rock",
    "Swedish Pop/Rock": "Pop/Rock", "Euro-Pop": "Pop", "Teen Pop": "Pop",
    "Dance-Rock": "Pop/Rock",
    # Metal
    "Heavy Metal": "Metal", "Alternative Metal": "Metal",
    "Goth Metal": "Metal", "Doom Metal": "Metal",
    "Industrial Metal": "Metal", "Speed/Thrash Metal": "Metal",
    "British Metal": "Metal", "New Wave of British Heavy Metal": "Metal",
    "Black Metal": "Metal", "Death Metal": "Metal",
    "Post-Hardcore": "Metal", "Power Metal": "Metal",
    "Rap-Metal": "Metal", "Screamo": "Metal", "Progressive Metal": "Metal",
    # R&B / Soul
    "R&B": "R&B/Soul", "Soul": "R&B/Soul", "Pop-Soul": "R&B/Soul",
    "Smooth Soul": "R&B/Soul", "Contemporary R&B": "R&B/Soul",
    "Urban": "R&B/Soul", "Quiet Storm": "R&B/Soul",
    "Uptown Soul": "R&B/Soul", "Motown": "R&B/Soul",
    "Doo Wop": "R&B/Soul", "Early R&B": "R&B/Soul",
    "Girl Groups": "R&B/Soul", "Blue-Eyed Soul": "R&B/Soul",
    # Country
    "Country": "Country", "Outlaw Country": "Country",
    "Traditional Country": "Country", "Contemporary Country": "Country",
    "Country-Pop": "Country", "Cowboy": "Country",
    # Electronic / Dance
    "Electronic": "Electronic/Dance", "Dance-Pop": "Electronic/Dance",
    "Club/Dance": "Electronic/Dance", "Disco": "Electronic/Dance",
    "House": "Electronic/Dance", "Euro-Dance": "Electronic/Dance",
    "Electronica": "Electronic/Dance", "Techno": "Electronic/Dance",
    "IDM": "Electronic/Dance", "Progressive Electronic": "Electronic/Dance",
    "Alternative Dance": "Electronic/Dance",
    "Experimental Techno": "Electronic/Dance",
    "Hardcore Techno": "Electronic/Dance", "Computer Music": "Electronic/Dance",
    # Hip-Hop / Rap
    "Rap": "Hip-Hop/Rap", "East Coast Rap": "Hip-Hop/Rap",
    "Hardcore Rap": "Hip-Hop/Rap", "Gangsta Rap": "Hip-Hop/Rap",
    "G-Funk": "Hip-Hop/Rap", "West Coast Rap": "Hip-Hop/Rap",
    # Folk / World
    "Celtic": "Folk/World", "Contemporary Celtic": "Folk/World",
    "Celtic New Age": "New Age", "International": "World",
    "Ethnic Fusion": "World", "Folk-Rock": "Folk",
    "Flamenco": "World", "Contemporary Flamenco": "World",
    "Spanish Folk": "World", "Western European Traditions": "World",
    "World Fusion": "World", "Worldbeat": "World",
    "Polka": "World", "Appalachian": "Folk",
    "North American Traditions": "Folk", "Old-Timey": "Folk",
    # Blues
    "Blues": "Blues", "Classic Female Blues": "Blues",
    "Chicago Blues": "Blues", "Electric Blues": "Blues",
    "Electric Chicago Blues": "Blues",
    "Electric Harmonica Blues": "Blues", "Blues Revival": "Blues",
    "Regional Blues": "Blues", "Harmonica Blues": "Blues",
    "Electric Memphis Blues": "Blues",
    # New Age
    "New Age": "New Age", "Healing": "New Age",
    "Meditation/Relaxation": "New Age", "Neo-Classical": "New Age",
    # Vocal
    "Vocal": "Vocal", "Vocal Pop": "Vocal", "Show Tunes": "Vocal",
    "Stage & Screen": "Vocal", "Cast Recordings": "Vocal",
    "Easy Listening": "Vocal", "Harmony Vocal Group": "Vocal",
    # Singer/Songwriter
    "Singer/Songwriter": "Singer/Songwriter",
    "Contemporary Singer/Songwriter": "Singer/Songwriter",
    # Other
    "Experimental": "Experimental", "Experimental Ambient": "Experimental",
    "Glitch": "Experimental", "Noise-Rock": "Experimental",
    "Post-Rock": "Experimental", "Avant-Garde": "Experimental",
    "Holiday": "Holiday", "Holidays": "Holiday", "Christmas": "Holiday",
    "Classical":        "Classical",
    "Latin":            "Latin",
    "Reggae":           "Reggae",
    "Religious":        "Religious",
    "Comedy/Spoken":    "Comedy/Spoken",
    "Children's":       "Children's",
    "Progressive Rock": "Rock",
    "Adult Contemporary":             "Pop/Rock",
    "Art Rock":                       "Rock",
    "Black Gospel":                   "Religious",
    "Latin Pop":                      "Latin",
    "Nashville Sound/Countrypolitan": "Country",
    "Political Rap":                  "Hip-Hop/Rap",
    "Proto-Punk":                     "Punk",
    "Rockabilly":                     "Rock & Roll",
    "Southern Soul":                  "R&B/Soul",
    "Traditional Pop":                "Pop",
}

def split_list(value):
    if pd.isna(value) or not str(value).strip():
        return []
    return [x.strip() for x in str(value).split(",") if x.strip()]


# NOTE: parse_weights() was removed — weights are no longer used.
# Genres and moods are treated as already ordered by relevance
# (most relevant first), which matches the AllMusic export format.


def parse_year(value):
    """Extract 4-digit year from '1970-??-??', '20/06/2005', '1995', NaN, ..."""
    if pd.isna(value) or not str(value).strip():
        return None
    m = re.search(r"(\d{4})", str(value))
    if m:
        y = int(m.group(1))
        if 1900 <= y <= 2030:
            return y
    return None


def get_decade(year):
    if year is None or pd.isna(year):
        return None
    try:
        return f"{(int(year) // 10) * 10}s"
    except (ValueError, TypeError):
        return None


def reduce_moods(moods_str, top_n=5):
    """
    Top-N moods by order (most relevant first).
    Weights are intentionally ignored — the source list is already sorted.
    """
    return split_list(moods_str)[:top_n]


def clean_genres(genres_str, styles_str=None, max_subgenres=5):
    """
    Determine main_genre and subgenres by order only.

    - main_genre  = Genres[0], mapped through BROAD_GENRE_MAP
    - subgenres   = remaining Genres + Styles, in order, deduped,
                    capped at max_subgenres, with the mapped main_genre
                    excluded so it doesn't appear twice.
    """
    genres = split_list(genres_str)
    styles = split_list(styles_str)

    main_genre = None
    if genres:
        main_genre = BROAD_GENRE_MAP.get(genres[0], genres[0])

    # Exclude the mapped main from subgenres. Note we deliberately do NOT
    # exclude the raw top genre — if Genres[0] was e.g. "Art Rock" and the
    # map folded it to "Rock", we still want "Art Rock" recorded as a
    # subgenre so the specific label is preserved.
    seen = set()
    if main_genre:
        seen.add(main_genre)

    subgenres = []
    for g in genres + styles:
        if g and g not in seen:
            seen.add(g)
            subgenres.append(g)
            if len(subgenres) >= max_subgenres:
                break
    return main_genre, subgenres


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------
def apply_cleanup(df: pd.DataFrame, top_moods: int = 5,
                  max_subgenres: int = 5) -> pd.DataFrame:
    """
    Adds cleaned columns to `df` (does NOT drop any existing columns):
      release_year, release_decade, duration, moods, main_genre, subgenres
    """
    out = df.copy()

    # --- release year / decade ---
    years = []
    actual_col = out["ActualYear"] if "ActualYear" in out.columns else None
    year_col   = out["Year"]       if "Year"       in out.columns else None
    for i in range(len(out)):
        y = None
        if actual_col is not None:
            y = parse_year(actual_col.iloc[i])
        if y is None and year_col is not None:
            y = parse_year(year_col.iloc[i])
        years.append(y)
    out["release_year"]   = years
    out["release_decade"] = [get_decade(y) for y in years]

    # --- duration ---
    if "Duration" in out.columns:
        out["duration"] = pd.to_numeric(out["Duration"], errors="coerce")

    # --- moods (first N, semicolon-joined, order-based) ---
    reduced = []
    for i in range(len(out)):
        m = out["MoodsAll"].iloc[i] if "MoodsAll" in out.columns else None
        if pd.isna(m) or not str(m).strip():
            m = out["Moods"].iloc[i] if "Moods" in out.columns else None
        reduced.append("; ".join(reduce_moods(m, top_n=top_moods)))
    out["moods"] = reduced

    # --- genres (main + subgenres, order-based) ---
    main_g, sub_g = [], []
    for i in range(len(out)):
        g = out["Genres"].iloc[i] if "Genres" in out.columns else None
        s = out["Styles"].iloc[i] if "Styles" in out.columns else None
        mg, sg = clean_genres(g, s, max_subgenres=max_subgenres)
        main_g.append(mg)
        sub_g.append("; ".join(sg))
    out["main_genre"] = main_g
    out["subgenres"]  = sub_g

    return out