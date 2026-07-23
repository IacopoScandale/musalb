import json
from pathlib import Path

from rich import box
from rich.table import Table

from musalb.data.constants import COMM, COMM_INIT, DIR_MUSALB, JSON_METADATA
from musalb.data.utils import check_already_init
from musalb.style.themes import console


def get_metadata(directory: Path) -> dict[str, str]:
    json_metadata: Path = directory / DIR_MUSALB / JSON_METADATA
    try:
        with open(json_metadata, "r", encoding="utf-8") as f:
            metadata: dict[str, str] = json.load(f)
        return metadata
    except Exception as e:
        console.print(repr(e))
        return dict()


def print_metadata(metadata: dict[str, str]) -> None:
    console.print("Current Musalb Metadata:", style="primary")

    table = Table(show_header=False, box=box.HORIZONTALS)

    # keys
    table.add_column("Key", justify="left", style="text-muted")
    # values
    table.add_column("Value", justify="left", style="accent")

    for k, v in metadata.items():
        table.add_row(k.capitalize(), str(v))

    console.print(table)


def comm_info(directory: Path) -> None:
    if not check_already_init():
        console.print(f"This folder '{directory.name}' is not initialized")
        console.print(f"First run '{COMM} {COMM_INIT}'")
        return

    metadata: dict[str, str] = get_metadata(directory)
    print_metadata(metadata)
