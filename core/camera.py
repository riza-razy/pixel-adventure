import config


class Camera:
    def __init__(self):
        self.x = self.y = 0
        self.fx = self.fy = 0.0
        self.bounds = None  # (width, height) of the current map

    def follow(self, tx, ty, dt=None):
        """Snap when dt is None, otherwise ease toward the target."""
        w, h = self.bounds or (config.WORLD_W, config.WORLD_H)
        gx = max(0, min(tx - config.WIDTH / 2, w - config.WIDTH))
        gy = max(0, min(ty - config.HEIGHT / 2, h - config.HEIGHT))
        k = 1 if dt is None else 1 - 0.001 ** dt
        self.fx = gx if dt is None else self.fx + (gx - self.fx) * k
        self.fy = gy if dt is None else self.fy + (gy - self.fy) * k
        self.x, self.y = round(self.fx), round(self.fy)
