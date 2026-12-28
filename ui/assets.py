from pathlib import Path
import pygame

DIR = Path(__file__).resolve().parent.parent / "assets" / "sprites"
_cache = {}


def image(name):
    """Cached sprite, or None so callers can draw a fallback."""
    if name not in _cache:
        try:
            _cache[name] = pygame.image.load(str(DIR / f"{name}.png"))
        except (pygame.error, FileNotFoundError):
            _cache[name] = None
    return _cache[name]


def frame(name, index, width):
    sheet = image(name)
    return sheet and sheet.subsurface((index * width, 0, width, sheet.get_height()))
