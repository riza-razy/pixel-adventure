
"""Pygame 2.6.1 Android recipe."""
from pythonforandroid.recipes.pygame import Pygame2Recipe


class PygameRecipe(Pygame2Recipe):
    version = "2.6.1"

    # Pygame compiles Cython sources using p4a hostpython.
    # Cython installed in the runner Python is not sufficient.
    hostpython_prerequisites = [
        "setuptools",
        "Cython==3.0.11",
    ]


recipe = PygameRecipe()
