from pathlib import Path

from musalb.commands.info import print_metadata
from musalb.core.project import merge_musalb_data
from musalb.style.themes import console


def comm_init(directory: Path, metadata: dict[str, str]) -> None:
    merged_metadata: dict[str, str] = merge_musalb_data(directory, metadata, cli=True)
    console.print()
    print_metadata(merged_metadata)
