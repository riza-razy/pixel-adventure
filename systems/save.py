import json
import math
import os
from pathlib import Path
from systems.state import ITEMS, QUESTS, State
from world.living import SIDE


def default_path():
    base = os.environ.get("ANDROID_PRIVATE") or Path.home() / ".pixel_adventure"
    return Path(base) / "save.json"


def _write(path, text):
    """Atomic write: a crash or full disk leaves the old file untouched."""
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w") as out:
        out.write(text)
        out.flush()
        os.fsync(out.fileno())
    os.replace(tmp, path)


def save(path, state, pos, world="plain", outside=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    try:  # keep the previous good save; never replace it with a damaged file
        old = path.read_text()
        _parse(old)
        _write(path.with_suffix(".prev"), old)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    _write(path, json.dumps({"version": 2, "pos": pos, "state": vars(state), "world": world, "outside": outside}))


def place(path):
    """(world, outside position) of a save. Older saves are on the plain."""
    try:
        data = json.loads(path.read_text())
        outside = data.get("outside")
        if outside is not None:
            outside = tuple(float(v) for v in outside)
        return data.get("world", "plain"), outside
    except (OSError, ValueError, TypeError, AttributeError):
        return "plain", None


def archive(path):
    """Copy the save to save.oldN before a new game. Nothing is deleted."""
    for source in (path, path.with_suffix(".prev")):
        if source.exists():
            n = 1
            while path.with_suffix(f".old{n}").exists():
                n += 1
            _write(path.with_suffix(f".old{n}"), source.read_text())


def exists(path):
    return path.exists() or path.with_suffix(".prev").exists()


def load(path):
    """Load the save. A missing or damaged one is restored from the previous copy."""
    data = _read(path)
    if data is None:
        prev = path.with_suffix(".prev")
        data = _read(prev)
        if data:
            try:
                _write(path, prev.read_text())
            except OSError:
                pass  # still playable; prev stays on disk
    return data


def _parse(text):
    """Return (state, pos) or raise when the content is not a valid save."""
    data = json.loads(text)
    state, raw = State(), data["state"]
    for key, value in vars(state).items():
        if type(raw[key]) is not type(value):
            raise ValueError(key)
        setattr(state, key, raw[key])
    x, y = (float(v) for v in data["pos"])
    if (data.get("world", "plain") not in ("plain", "cave") or data["version"] not in (1, 2)  # v1 has the same fields
            or not all(math.isfinite(v) for v in (x, y))
            or set(state.quests.values()) - {"Active", "Completed"}
            or any(i not in ITEMS for i in state.equip) or any(n <= 0 for n in state.inv.values()) or not 0 < state.hp <= 100 or set(state.quests) - set(QUESTS) - set(SIDE)
            or set(state.inv) - set(ITEMS) or not all(type(n) is int for n in state.inv.values())
            or set(state.flags) != {"met", "kills", "secret"}):
        raise ValueError("invalid")
    return state, (x, y)


def _read(path):
    """Return (state, pos), or None when missing or invalid. Bad files are kept as .bak."""
    try:
        return _parse(path.read_text())
    except FileNotFoundError:
        return None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        try:
            backup, n = path.with_suffix(".bak"), 1
            while backup.exists():  # never overwrite an older backup
                backup, n = path.with_suffix(f".bak{n}"), n + 1
            os.replace(path, backup)
        except OSError:
            pass
        return None
