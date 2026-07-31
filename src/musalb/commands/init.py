from pathlib import Path

from musalb.commands.info import print_metadata
from musalb.core.project import merge_musalb_data
from musalb.data.constants import COMM, COMM_INFO, INIT_METADATA_LABELS
from musalb.style.themes import console


def comm_init(directory: Path, metadata: dict[str, str | None]) -> None:
    # if value is None then remove the (k,v)
    new_data: dict[str, str] = {k: v for k, v in metadata.items() if v is not None}

    if not new_data:
        console.print(
            "[primary]Usage:[/primary] save your album metadata choices: you can use the following flags:"
        )
        for label in INIT_METADATA_LABELS:
            console.print(f"  --{label}", style="text-muted")
        console.print(f"\nUse '{COMM} {COMM_INFO}' to see current musalb metadata")

    else:
        merged_metadata: dict[str, str] = merge_musalb_data(
            directory, new_data, cli=True
        )

        console.print()
        print_metadata(merged_metadata)
