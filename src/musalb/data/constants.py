from pathlib import Path

DIR_ROOT: Path = Path(__file__).resolve().parent.parent.parent.parent
DIR_DATA: Path = DIR_ROOT / "src" / "musalb" / "data"
DIR_STYLE: Path = DIR_ROOT / "src" / "musalb" / "style"
CSS_ALBUM: Path = DIR_STYLE / "style.tcss"

LOG_FILE: Path = DIR_ROOT / "musalb.log"

# hardcoded file extensions
EXT_IMG: set[str] = {".jpg", ".jpeg", ".png"}
EXT_AUDIO_VORBIS_COMMENTS: set[str] = {".opus", ".flac", ".ogg"}
EXT_AUDIO_ID3: set[str] = {".mp3"}
EXT_AUDIO: set[str] = EXT_AUDIO_VORBIS_COMMENTS.union(EXT_AUDIO_ID3)


# musalb relative files and folders
DIR_MUSALB: str = ".musalb"
JSON_METADATA: str = "metadata.json"


# command strings
COMM: str = "musalb"
"""main bin command name (edit manually the one in pyproject.toml)"""
COMM_INIT: str = "init"
COMM_REFORMAT: str = "reformat"
COMM_INFO: str = "info"


KEY_COVER_INFO: list[str] = ["File", "Dimensions", "Size", "Format", "Mode", "Error"]

INIT_METADATA_LABELS: list[str] = [
    "album",
    "artist",
    "year",
    "genre",
    "tracktotal",
    "cover",
]
TRACK_FORM_FIELDS: list[str] = [
    "title",
    "artist",
    "album",
    "track",
    "tracktotal",
    "date",
    "genre",
]
STANDARD_KEYS: set[str] = {
    "title",
    "artist",
    "album",
    "track",
    "tracktotal",
    "totaltracks",
    "tracknumber",
    "date",
    "year",
    "genre",
}
"""
In musalb tags are divided into standard (this set) and extra.
"""


EMBEDDED_PICTURE_TYPES: dict[int, str] = {
    0: "Other",
    1: "32x32 pixels 'file icon' (PNG only)",
    2: "Other file icon",
    3: "Cover (front)",
    4: "Cover (back)",
    5: "Leaflet page",
    6: "Media (e.g. label side of CD)",
    7: "Lead artist/lead performer/soloist",
    8: "Artist/performer",
    9: "Conductor",
    10: "Band/Orchestra",
    11: "Composer",
    12: "Lyricist/text writer",
    13: "Recording Location",
    14: "During recording",
    15: "During performance",
    16: "Movie/video screen capture",
    17: "A bright coloured fish",
    18: "Illustration",
    19: "Band/artist logotype",
    20: "Publisher/Studio logotype",
}
"""
Standard ID3v2 / FLAC embedded picture types
"""
