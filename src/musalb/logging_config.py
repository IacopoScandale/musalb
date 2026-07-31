import logging

from musalb.data.constants import LOG_FILE


def setup_logging(level=logging.WARNING) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        filename=LOG_FILE,
    )
