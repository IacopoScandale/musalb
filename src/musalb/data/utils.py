import base64
import io
from pathlib import Path

from mutagen import File
from mutagen.flac import Picture
from PIL import Image

from musalb.data.constants import DIR_MUSALB, EXT_IMG, JSON_METADATA


def check_already_init(directory: Path | None = None) -> bool:
    """
    returns True if album floder contains the .musalb folder (see
    constant DIR_MUSALB), False otherwise
    """
    if directory is None:
        directory = Path(".").resolve()
    dir_musalb: Path = directory / DIR_MUSALB
    json_metadata: Path = dir_musalb / JSON_METADATA

    return json_metadata.exists()


def extract_embedded_art(filepath: Path) -> Image.Image | None:
    """
    Estrae la copertina incorporata in un file audio usando Mutagen
    e restituisce un'immagine Pillow pronta per essere renderizzata.
    """
    try:
        audio = File(filepath)
        if audio is None:
            return None

        # MP3 (ID3): find APIC tag (Attached Picture)
        if hasattr(audio, "tags") and audio.tags:
            for tag_key, tag_value in audio.tags.items():
                if tag_key.startswith("APIC"):
                    return Image.open(io.BytesIO(tag_value.data))

        # FLAC: native picture block
        if hasattr(audio, "pictures") and audio.pictures:
            return Image.open(io.BytesIO(audio.pictures[0].data))

        # 3. OGG / OPUS (Vorbis Comments): base64 encoded img
        if hasattr(audio, "get") and audio.get("metadata_block_picture"):
            b64_data = audio["metadata_block_picture"][0]
            # reconstruct mutagen Picture from decoded data
            picture = Picture(base64.b64decode(b64_data))
            return Image.open(io.BytesIO(picture.data))

    except Exception:
        pass

    return None


def get_cover_info(imagepath: Path) -> dict:
    """
    Extracts main metadata from the path:

    returns dict[
        "Dimensions": "800x800"
        "Size": "4.24 MB" o "450.12 KB"
        "Format": "JPEG",
        "Mode": "RGB",
    ]
    """
    if not imagepath.is_file():
        # return {"Error": f"File '{imagepath}' not found"}
        return dict()
    if imagepath.suffix.lower() not in EXT_IMG:
        return {
            "Error": f"Cover extension ({imagepath.suffix}) not supported\nplease use {EXT_IMG}"
        }

    # human readable size
    size_bytes: int = imagepath.stat().st_size

    if size_bytes < 1024 * 1024:
        size_str: str = f"{size_bytes / 1024:.2f} KB"
    else:
        size_str = f"{size_bytes / (1024 * 1024):.2f} MB"

    try:
        with Image.open(imagepath) as img:
            width, height = img.size

            return {
                "File": imagepath.name,
                "Dimensions": f"{width}x{height}",
                "Size": size_str,
                "Format": img.format,
                "Mode": img.mode,
            }
    except Exception as e:
        return {"Error": f"Cannot read image: {repr(e)}"}
