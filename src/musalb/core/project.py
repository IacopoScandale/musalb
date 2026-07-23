import json
import os
from pathlib import Path

from musalb.data.constants import COMM, COMM_REFORMAT, DIR_MUSALB, JSON_METADATA
from musalb.data.utils import check_already_init
from musalb.style.themes import console


def get_init_data(json_metadata: Path) -> dict:
    """Carica i dati di inizializzazione dal file JSON del progetto."""
    try:
        with open(json_metadata, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return dict()


def get_musalb_data(album_dir: Path) -> dict:
    """
    Scans in `album_dir` directory for the `DIR_MUSALB/JSON_METADATA`
    file to retriever musalb metadata, otherwise return an empty dict
    """
    metadata_file: Path = album_dir / DIR_MUSALB / JSON_METADATA
    if metadata_file.exists():
        try:
            with open(metadata_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            return dict()
    else:
        return dict()


def merge_musalb_data(
    album_dir: Path, new_data: dict[str, str], cli: bool = False
) -> dict[str, str]:
    """
    Save `musalb_data` dictionary into the JSON file in
    `album_dir/DIR_MUSALB/JSON_METADATA`
    """
    dir_musalb: Path = album_dir / DIR_MUSALB
    dir_musalb.mkdir(parents=True, exist_ok=True)

    json_metadata: Path = dir_musalb / JSON_METADATA

    # hide DIR_MUSALB directory in windows
    if os.name == "nt":
        import ctypes

        FILE_ATTRIBUTE_HIDDEN = 0x02
        ret = ctypes.windll.kernel32.SetFileAttributesW(
            str(dir_musalb.resolve()), FILE_ATTRIBUTE_HIDDEN
        )
        if not ret:
            console.print(
                f"[yellow]Cannot hide `{dir_musalb.name}` folder in Windows[/yellow]"
            )

    # merge new data in the old one if exists
    if check_already_init():
        with open(json_metadata, "r", encoding="utf-8") as f:
            old_data: dict[str, str] = json.load(f)
    else:
        old_data = dict()

    # ignore empty fields in new_data
    merged_data: dict[str, str] = {
        **old_data,
        **{k: v for k, v in new_data.items() if v},
    }
    # input(f"{merged_data = }")

    with open(json_metadata, "w", encoding="utf-8") as f:
        json.dump(merged_data, f, indent=4, ensure_ascii=False)

    if cli:
        console.print(f"Album metadata saved in '{dir_musalb.parent.name}'")
        console.print(f"Use '{COMM} {COMM_REFORMAT}' to apply them to all tracks")

    return merged_data
