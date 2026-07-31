from argparse import ArgumentParser, Namespace
from pathlib import Path

from musalb.data.constants import (
    COMM,
    COMM_INFO,
    COMM_INIT,
    COMM_REFORMAT,
    INIT_METADATA_LABELS,
)
from musalb.logging_config import setup_logging


def parse_arguments() -> Namespace:
    """
    get musalb command arguments
    """
    parser = ArgumentParser(
        prog=COMM, description="Fast TUI / CLI editor for local music album metadata"
    )

    parser.add_argument(
        "-d",
        "--dir",
        type=lambda p: Path(p).resolve(),
        nargs="?",
        metavar="DIR",
        default=Path.cwd().resolve(),
        help="path of the album directory (default: current directory)",
    )

    subparsers = parser.add_subparsers(dest="command")

    # ==================================================================
    # init subcommand
    # ==================================================================
    init_parser: ArgumentParser = subparsers.add_parser(
        COMM_INIT, help="initialize a music album folder"
    )
    for label in INIT_METADATA_LABELS:
        init_parser.add_argument(
            f"--{label}",
            type=str,
            default=None,
            help=(
                f"Set the {label} metadata for the entire album (use commas"
                + "to separate eventual multiple fields)"
            ),
        )

    # ==================================================================
    # reformat subcommand
    # ==================================================================
    reformat_parser: ArgumentParser = subparsers.add_parser(  # noqa: F841
        COMM_REFORMAT,
        help=("refreshes music album metadata to all files according to init data"),
    )
    # reformat_parser.add_argument(
    #     "-q",
    #     "--quiet",
    #     action="store_true",
    #     default=False,
    #     help="Suppress output verbosity.",
    # )

    # ==================================================================
    # info subcommand
    # ==================================================================
    info_parser: ArgumentParser = subparsers.add_parser(  # noqa: F841
        COMM_INFO,
        help="show current musalb metadata",
    )

    # # enumerate subcommand
    # enumerate_parser = subparsers.add_parser(
    #     "enumerate", help="adds track numbers in alphabetical order"
    # )

    # # titles subcommand
    # titles_parser = subparsers.add_parser(
    #     "titles", help="filename title --> metadata track title"
    # )

    args: Namespace = parser.parse_args()
    return args


def main() -> None:
    """
    musalb cli
    """
    setup_logging()

    args: Namespace = parse_arguments()

    if not args.command:
        from musalb.tui.app import MusalbApp

        MusalbApp(directory=args.dir).run()

    elif args.command == COMM_INFO:
        from musalb.commands.info import comm_info

        comm_info(args.dir)

    elif args.command == COMM_INIT:
        from musalb.commands.init import comm_init

        metadata: dict[str, str | None] = {
            lbl: getattr(args, lbl) for lbl in INIT_METADATA_LABELS
        }
        comm_init(args.dir, metadata)

    elif args.command == COMM_REFORMAT:
        from musalb.commands.reformat import comm_reformat

        comm_reformat(args.dir)
