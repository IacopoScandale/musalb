from pathlib import Path

DIR_ROOT: Path = Path(__file__).resolve().parent.parent.parent.parent
DIR_DATA: Path = DIR_ROOT / "src" / "musalb" / "data"
DIR_STYLE: Path = DIR_ROOT / "src" / "musalb" / "style"
CSS_ALBUM: Path = DIR_STYLE / "style.tcss"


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
