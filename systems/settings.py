import json
import os

CHOICES = {"master": [0, 25, 50, 75, 100], "music": [0, 25, 50, 75, 100], "sfx": [0, 25, 50, 75, 100],
           "opacity": [40, 70, 100], "size": [22, 26, 32], "scaling": ["fit", "integer"], "audio": ["on", "off"], "effects": ["on", "off"]}
DEFAULTS = {"master": 75, "music": 50, "sfx": 75, "opacity": 70, "size": 26, "scaling": "fit", "audio": "on", "effects": "on"}


def load(path):
    values = dict(DEFAULTS)
    try:
        data = json.loads(path.read_text())
        values.update({k: v for k, v in data.items() if k in CHOICES and v in CHOICES[k]})
    except (OSError, ValueError, AttributeError):
        pass
    return values


def save(path, values):
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(values))
        os.replace(tmp, path)
        return True
    except OSError:
        return False
