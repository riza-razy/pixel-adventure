import os
import sys
VERSION = "0.7.0"
WIDTH, HEIGHT = 320, 180
USE_ATLAS = True  # False: the previous sprites
WINDOW_SIZE = (960, 540)
FPS = 60
MAX_DT = 0.05
WORLD_W, WORLD_H = 960, 832
PLAYER_SPEED = 70
JOY_CENTER = (42, 138)
JOY_RADIUS = 26
JOY_DEADZONE = 0.2
IS_ANDROID = hasattr(sys, "getandroidapilevel") or "ANDROID_ARGUMENT" in os.environ
ORIENTATIONS = "LandscapeLeft LandscapeRight"
