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
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def split_list(value):
    if pd.isna(value) or not str(value).strip():
        return []
    return [x.strip() for x in str(value).split(",") if x.strip()]

def parse_weights(value):
    if pd.isna(value) or not str(value).strip():
        return []
    out = []
    for x in str(value).split(","):
        x = x.strip()
        if x:
            try:
                out.append(float(x))
            except ValueError:
                out.append(0.0)
    return out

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

def reduce_moods(moods_str, weights_str, top_n=5):
    moods = split_list(moods_str)
    if not moods:
        return []
    weights = parse_weights(weights_str)
    if weights and len(weights) == len(moods):
        paired = sorted(zip(moods, weights), key=lambda x: x[1], reverse=True)
        return [m for m, _ in paired[:top_n]]
    return moods[:top_n]

def clean_genres(genres_str, weights_str, styles_str=None):
    genres = split_list(genres_str)
    styles = split_list(styles_str)

    main_genre = None
    if genres:
        weights = parse_weights(weights_str)
        if weights and len(weights) == len(genres):
            top = sorted(zip(genres, weights), key=lambda x: x[1],
                         reverse=True)[0][0]
        else:
            top = genres[0]
        main_genre = BROAD_GENRE_MAP.get(top, top)

    seen, subgenres = set(), []
    for g in genres + styles:
        if g and g != main_genre and g not in seen:
            seen.add(g)
            subgenres.append(g)
    return main_genre, subgenres

# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------
def apply_cleanup(df: pd.DataFrame, top_moods: int = 5) -> pd.DataFrame:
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

    # --- moods (top N, semicolon-joined) ---
    reduced = []
    for i in range(len(out)):
        m = out["MoodsAll"].iloc[i]        if "MoodsAll"        in out.columns else None
        w = out["MoodsAllWeights"].iloc[i] if "MoodsAllWeights" in out.columns else None
        if pd.isna(m) or not str(m).strip():
            m = out["Moods"].iloc[i] if "Moods" in out.columns else None
            w = None
        reduced.append("; ".join(reduce_moods(m, w, top_n=top_moods)))
    out["moods"] = reduced

    # --- genres (main + subgenres) ---
    main_g, sub_g = [], []
    for i in range(len(out)):
        g = out["Genres"].iloc[i]        if "Genres"        in out.columns else None
        w = out["GenreWeights"].iloc[i]  if "GenreWeights"  in out.columns else None
        s = out["Styles"].iloc[i]        if "Styles"        in out.columns else None
        mg, sg = clean_genres(g, w, s)
        main_g.append(mg)
        sub_g.append("; ".join(sg))
    out["main_genre"] = main_g
    out["subgenres"]  = sub_g

    return out