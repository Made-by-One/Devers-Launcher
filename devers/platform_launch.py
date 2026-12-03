"""Platform-aware launch commands for explicitly selected local games."""
import os
import shutil
import sys
from pathlib import Path


def launch_command(path, platform=None, which=shutil.which):
    platform = platform or sys.platform
    target = str(Path(path).absolute())
    suffix = Path(target).suffix.lower()
    if platform.startswith("win"):
        if suffix in (".bat", ".cmd"):
            return ["cmd", "/c", target]
        return [target]
    if suffix == ".app" and platform == "darwin":
        return ["open", "-W", "-a", target]
    if suffix == ".exe":
        wine = which("wine")
        if not wine:
            raise OSError("Windows games require Wine or a compatible Steam/Proton installation.")
        return [wine, target]
    if suffix in (".bat", ".cmd", ".lnk", ".url", ".app"):
        raise OSError("This file type is not supported on your platform.")
    if suffix == ".sh":
        return ["/bin/sh", target]
    if not os.access(target, os.X_OK):
        raise PermissionError("The selected game is not executable. Grant execute permission and try again.")
    return [target]


def is_native_candidate(path):
    path = Path(path)
    return path.is_file() and (path.suffix.lower() in (".sh", ".appimage", ".bin", ".run")
                               or (not path.suffix and os.access(path, os.X_OK)))
