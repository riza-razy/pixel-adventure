
from os.path import join

from pythonforandroid.recipe import PythonRecipe


class PygameRecipe(PythonRecipe):
    version = "2.6.1"
    url = "https://github.com/pygame/pygame/archive/refs/tags/2.6.1.tar.gz"

    depends = ["sdl2", "sdl2_image", "sdl2_mixer", "sdl2_ttf", "python3", "numpy"]
    hostpython_prerequisites = ["cython"]

    def prebuild_arch(self, arch):
        super().prebuild_arch(arch)

        setup = join(self.get_build_dir(arch.arch), "Setup")

        with open(setup) as source:
            text = source.read()

        old = "surface src_c/surface.c "

        if old not in text:
            raise RuntimeError("pygame Setup changed: surface line not found")

        new = (
            old
            + "src_c/simd_blitters_sse2.c "
            + "src_c/simd_blitters_avx2.c "
        )

        with open(setup, "w") as target:
            target.write(text.replace(old, new))


recipe = PygameRecipe()
