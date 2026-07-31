import colorsys
import hashlib
import logging
import re
from pathlib import Path

from PIL import Image, UnidentifiedImageError
from rich.console import Console
from rich.theme import Theme as ThemeRich
from textual.theme import Theme as ThemeTextual

logger: logging.Logger = logging.getLogger(__name__)


BACKGROUND = "#080c10"
SURFACE = "#10161e"
PANEL = "#1e293b"
PRIMARY = "#06b6d4"
SECONDARY = "#1a222d"
# accent="#22c55e",
ACCENT = "#a2edfb"
WARNING = "#1a222d"
ERROR = "#ff6fd4"

MUSALB_THEME: ThemeTextual = ThemeTextual(
    name="musalb_default",
    background=BACKGROUND,
    surface=SURFACE,
    panel=PANEL,
    primary=PRIMARY,
    secondary=SECONDARY,
    accent=ACCENT,
    warning=WARNING,
    error=ERROR,
)

MUSALB_CLI_THEME: ThemeRich = ThemeRich(
    {
        "primary": f"bold {PRIMARY}",
        "accent": f"bold {ACCENT}",
        "text-muted": "dim",
        # auto representations
        "repr.str": f"italic {ACCENT}",
        # other
        "secondary": f"{SECONDARY}",
        "surface": f"{SURFACE}",
        "warning": f"{WARNING}",
        "error": f"{ERROR}",
        "success": "bold #22c55e",
    }
)

console = Console(theme=MUSALB_CLI_THEME)


def generate_theme_from_cover(
    image: Path | Image.Image,
    unique_theme_name: str | None = None,
) -> ThemeTextual:
    # get Image.Image value
    if isinstance(image, Path):
        try:
            img: Image.Image = Image.open(image).convert("RGB")
        except (UnidentifiedImageError, OSError):
            logger.exception("Failed to open cover image for theme: %s", image)
            return MUSALB_THEME

    elif isinstance(image, Image.Image):
        img: Image.Image = image

    # extract average color value
    try:
        img = img.resize((1, 1), resample=Image.Resampling.BILINEAR)
        r, g, b = img.getpixel((0, 0))  # type: ignore
    except (OSError, ValueError, TypeError):
        logger.exception("Failed to extract average color from cover image: %s", image)
        return MUSALB_THEME

    # convert in HSV
    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)

    # dynamic theme colors:
    # dark background: cover tint at 6% brightness
    bg: tuple[float, float, float] = colorsys.hsv_to_rgb(h, max(0.1, s * 0.4), 0.06)
    # input surface: cover tint at 12% brightness
    surf: tuple[float, float, float] = colorsys.hsv_to_rgb(h, max(0.1, s * 0.4), 0.12)
    # borders (30% brightness)
    panel: tuple[float, float, float] = colorsys.hsv_to_rgb(h, max(0.1, s * 0.5), 0.30)
    # primary color
    prim: tuple[float, float, float] = colorsys.hsv_to_rgb(h, max(0.4, s), max(0.7, v))
    # accent: very bright, almost white
    accent: tuple[float, float, float] = colorsys.hsv_to_rgb(h, max(0.1, s * 0.2), 0.90)

    def to_hex(rgb_float) -> str:
        return f"#{int(rgb_float[0] * 255):02x}{int(rgb_float[1] * 255):02x}{int(rgb_float[2] * 255):02x}"

    if unique_theme_name is None:
        unique_theme_name = get_safe_dynamic_theme_name(image)

    return ThemeTextual(
        name=unique_theme_name,
        background=to_hex(bg),
        surface=to_hex(surf),
        panel=to_hex(panel),
        primary=to_hex(prim),
        secondary=to_hex(surf),  # same as surface
        accent=to_hex(accent),
        warning=to_hex(surf),
        error="#ef4444",  # fixed warning red
    )


def get_safe_dynamic_theme_name(image: Path | Image.Image) -> str:
    """
    map a cover filename to a safe dynamic theme name
    """
    if isinstance(image, Path):
        safe_filename: str = re.sub(r"[^a-zA-Z0-9_]", "_", image.name).lower()
    elif isinstance(image, Image.Image):
        safe_filename: str = hashlib.md5(image.tobytes()).hexdigest()[:16]

    theme_name: str = f"dynamic-theme-cover-{safe_filename}"
    return theme_name
