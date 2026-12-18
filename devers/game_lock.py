"""Devers local protocol v1. Keep file names identical across both desktop apps."""
import os
from pathlib import Path
import re


def valid_id(value):
    return (isinstance(value, str) and len(value) <= 64 and value != "default"
            and bool(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value))
            and not re.fullmatch(r"con|aux|nul|prn|com[1-9]|lpt[1-9]", value))


def bridge_dir():
    return Path(os.environ.get("WORKMODS_CONFIG_DIR", Path.home() / ".devers_workmods")) / "bridge"


def acquire(game_id):
    """Hold the returned file open for the operation. OS releases on process exit."""
    if not valid_id(game_id):
        raise ValueError("Invalid game ID")
    root = bridge_dir()
    root.mkdir(exist_ok=True, parents=True)
    handle = (root / (game_id + ".lock")).open("a+b")
    try:
        if os.name == "nt":
            import msvcrt
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return handle
    except OSError:
        handle.close()
        raise
