import pygame
import config


def viewport(window_size, mode="fit"):
    """Letterboxed rect that keeps the 16:9 internal picture."""
    w, h = window_size
    scale = max(min(w / config.WIDTH, h / config.HEIGHT), 1 / config.HEIGHT)
    if mode == "integer" and scale >= 1:
        scale = int(scale)
    rect = pygame.Rect(0, 0, round(config.WIDTH * scale), round(config.HEIGHT * scale))
    rect.center = (w // 2, h // 2)
    return rect


def to_internal(pos, window_size, mode="fit"):
    v = viewport(window_size, mode)
    return ((pos[0] - v.x) * config.WIDTH / v.w, (pos[1] - v.y) * config.HEIGHT / v.h)


def route(event, joystick, window_size, on_tap=None, mode="fit"):
    """Send touch (or desktop mouse, for testing) events to the joystick."""
    w, h = window_size
    if event.type in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
        pid, pos = (getattr(event, "touch_id", 0), event.finger_id), (event.x * w, event.y * h)
        kind = {pygame.FINGERDOWN: "down", pygame.FINGERMOTION: "move"}.get(event.type, "up")
    elif event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION, pygame.MOUSEBUTTONUP):
        if getattr(event, "touch", False):  # SDL copy of a finger event
            return
        pid, pos = "mouse", event.pos
        kind = {pygame.MOUSEBUTTONDOWN: "down", pygame.MOUSEMOTION: "move"}.get(event.type, "up")
    else:
        return
    point = to_internal(pos, window_size, mode)
    if kind == "down" and on_tap and on_tap(point):
        return
    getattr(joystick, kind)(pid, point)
