import base64
import io
import logging
from pathlib import Path

from mutagen import File
from mutagen.flac import Picture
from PIL import Image, UnidentifiedImageError

from musalb.data.constants import (
    DIR_MUSALB,
    EMBEDDED_PICTURE_TYPES,
    EXT_IMG,
    JSON_METADATA,
)

logger: logging.Logger = logging.getLogger(__name__)


def check_already_init(directory: Path | None = None) -> bool:
    """
    returns True if album floder contains the .musalb folder (see
    constant DIR_MUSALB), False otherwise
    """
    if directory is None:
        directory = Path.cwd().resolve()
    dir_musalb: Path = directory / DIR_MUSALB
    json_metadata: Path = dir_musalb / JSON_METADATA

    return json_metadata.exists()


def extract_embedded_pictures(filepath: Path) -> list[dict]:
    """
    extracts all embedded covers in an audio file if present

    each returned dict contains:
    - `image`: Image.Image
    - `mime`: str (e.g. 'image/jpeg')
    - `type`: int (standard id e.g., 3)
    - `type_desc`: str (e.g., Cover (front))
    - `description`: str
    - `size_bytes`: int
    """
    covers = []
    try:
        audio = File(filepath)
        if audio is None:
            return covers

        # MP3 (ID3): find all APIC tags
        if hasattr(audio, "tags") and audio.tags:
            for tag_key, tag_value in audio.tags.items():
                if tag_key.startswith("APIC"):
                    img_data = tag_value.data
                    covers.append(
                        {
                            "image": Image.open(io.BytesIO(img_data)),
                            "mime": tag_value.mime,
                            "type": int(tag_value.type),
                            "type_desc": EMBEDDED_PICTURE_TYPES.get(
                                tag_value.type, "Unknown"
                            ),
                            "description": tag_value.desc,
                            "size_bytes": len(img_data),
                        }
                    )

        # FLAC: native picture block (can contain more than one image)
        if hasattr(audio, "pictures") and audio.pictures:
            for pic in audio.pictures:
                img_data = pic.data
                covers.append(
                    {
                        "image": Image.open(io.BytesIO(img_data)),
                        "mime": pic.mime,
                        "type": pic.type,
                        "type_desc": EMBEDDED_PICTURE_TYPES.get(pic.type, "Unknown"),
                        "description": pic.desc,
                        "size_bytes": len(img_data),
                    }
                )

        # OGG / OPUS (Vorbis Comments): base64 img array
        if hasattr(audio, "get") and audio.get("metadata_block_picture"):
            for b64_data in audio["metadata_block_picture"]:
                pic = Picture(base64.b64decode(b64_data))
                img_data = pic.data
                covers.append(
                    {
                        "image": Image.open(io.BytesIO(img_data)),
                        "mime": pic.mime,
                        "type": pic.type,
                        "type_desc": EMBEDDED_PICTURE_TYPES.get(pic.type, "Unknown"),
                        "description": pic.desc,
                        "size_bytes": len(img_data),
                    }
                )

    except Exception:
        logger.exception("Failed to extract embedded pictures from %s", filepath)

    return covers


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
        return {}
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
    except (UnidentifiedImageError, OSError) as e:
        logger.exception("Cannot read image: %s", imagepath)
        return {"Error": f"Cannot read image: {e!r}"}
