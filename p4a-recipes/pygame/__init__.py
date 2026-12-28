"""Same as the python-for-android pygame recipe, but the version desktop tests use."""
from pythonforandroid.recipes.pygame import Pygame2Recipe


class PygameRecipe(Pygame2Recipe):
    version = "2.6.1"


recipe = PygameRecipe()
