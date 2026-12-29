
from os.path import join

from pythonforandroid.recipes.pygame import Pygame2Recipe


class Pygame261Recipe(Pygame2Recipe):
    version = "2.6.1"
    url = "https://github.com/pygame/pygame/archive/refs/tags/2.6.1.tar.gz"

    depends = Pygame2Recipe.depends + ["numpy"]

    # Pygame 2.6.1 belum kompatibel dengan Cython 3.x.
    hostpython_prerequisites = ["cython==0.29.36"]

    def prebuild_arch(self, arch):
        super().prebuild_arch(arch)

        setup_path = join(self.get_build_dir(arch.arch), "Setup")

        with open(setup_path, "r") as source:
            lines = source.read().splitlines()

        found = False

        for index, line in enumerate(lines):
            if line.startswith("surface "):
                parts = line.split()

                if "src_c/simd_blitters_sse2.c" not in parts:
                    parts[1:1] = [
                        "src_c/simd_blitters_sse2.c",
                        "src_c/simd_blitters_avx2.c",
                    ]

                lines[index] = " ".join(parts)
                found = True
                break

        if not found:
            raise RuntimeError(
                "pygame Setup error: surface module configuration not found"
            )

        with open(setup_path, "w") as target:
            target.write("\n".join(lines) + "\n")


recipe = Pygame261Recipe()
