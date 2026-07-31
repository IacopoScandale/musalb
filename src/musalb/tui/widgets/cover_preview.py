import logging
from pathlib import Path

from PIL import Image, UnidentifiedImageError
from PIL.ImageFile import ImageFile
from rich_pixels import Pixels
from textual import on
from textual.events import Resize
from textual.widgets import Static

logger: logging.Logger = logging.getLogger(__name__)


class CoverPreview(Static):
    """
    Album cover render in pixels
    """

    def __init__(self, *args, **kvargs):
        super().__init__(*args, **kvargs)
        self.cur_img_path: Path | None = None

    def show_empty(self, text: str = "(No cover)") -> None:
        """
        Empty album cover
        """
        self.update(text)
        self.cur_img_path = None

    def show_from_file(self, filepath: Path) -> None:
        """
        Show cover pixels from a file
        """
        if not filepath.exists() or not filepath.is_file():
            self.update("(File not found)")
            self.cur_img_path = None
            return

        self.cur_img_path = filepath

        try:
            img: ImageFile = Image.open(filepath)
            # img.thumbnail((60, 30))

            # self.notify(f"{self.size.height}")
            # self.notify(f"{self.size.width}")

            s1: tuple[int, int] = (self.size.width, self.size.width // 2)
            s2: tuple[int, int] = (self.size.height * 2, self.size.height)

            s: tuple[int, int] = max(s1, s2)

            if s == (0, 0):
                # s = (60,30)
                return

            # self.notify(str(s))

            img.thumbnail(s)

            pixels: Pixels = Pixels.from_image(img)
            self.update(pixels)
            img.close()
        except (UnidentifiedImageError, OSError, ValueError):  # as e:
            logger.exception("Failed to render cover preview for %s", filepath)
            self.update("(Cannot open the file)")

    def show_from_pixels(self, pixels: Pixels | None, fallback_text: str) -> None:
        """
        Show cached pixels cover
        """
        if pixels:
            self.update(pixels)
        else:
            self.update(fallback_text)
            self.cur_img_path = None

    @on(Resize)
    def zoom_cover(self, event: Resize) -> None:
        """
        do not use event information because sometimes it changes too
        frequently and terminal seems to flicker the cover
        """
        if self.cur_img_path:
            self.show_from_file(self.cur_img_path)
