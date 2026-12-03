"""Validated, streamed extraction of game packages into a fresh directory."""
import re
import shutil
import stat
import zipfile
from pathlib import Path, PurePosixPath

CHUNK_SIZE = 1024 * 1024
RESERVED = re.compile(r"^(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\.|$)", re.I)


class ExtractionCancelled(Exception):
    pass


def extract_package(source, destination, progress=lambda value: None,
                    cancelled=lambda: False, transferred=lambda done, total: None):
    """Extract regular files only; callers own the empty destination."""
    root = Path(destination).resolve()
    root.mkdir(parents=True, exist_ok=True)
    if any(root.iterdir()):
        raise ValueError("Extraction destination must be empty")
    with zipfile.ZipFile(source) as archive:
        entries = []
        seen = set()
        for info in archive.infolist():
            if cancelled():
                raise ExtractionCancelled()
            name = info.filename.replace("\\", "/")
            parts = name.rstrip("/").split("/")
            if any(not p or p in (".", "..") or p.endswith((" ", "."))
                   or RESERVED.match(p) or any(c in p for c in '<>:"|?*')
                   or any(ord(c) < 32 for c in p) for p in parts):
                raise ValueError(f"Unsafe archive path: {name}")
            mode = (info.external_attr >> 16) & 0xFFFF
            if stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFDIR):
                raise ValueError(f"Unsupported archive entry: {name}")
            target = root.joinpath(*PurePosixPath(name).parts)
            if not target.resolve().is_relative_to(root):
                raise ValueError(f"Unsafe archive path: {name}")
            key = "/".join(parts).casefold()
            if key in seen:
                raise ValueError(f"Duplicate archive entry: {name}")
            seen.add(key)
            entries.append((info, target))
        total = sum(info.file_size for info, _ in entries)
        if total > shutil.disk_usage(root).free:
            raise OSError("Not enough free disk space to extract the game")
        done = 0
        last = -1
        progress(0)
        transferred(0, total)
        for info, target in entries:
            if cancelled():
                raise ExtractionCancelled()
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info) as src, target.open("xb") as dst:
                while True:
                    if cancelled():
                        raise ExtractionCancelled()
                    chunk = src.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    dst.write(chunk)
                    done += len(chunk)
                    value = min(99, done * 100 // max(1, total))
                    if value != last:
                        progress(value)
                        last = value
                        transferred(done, total)
        if cancelled():
            raise ExtractionCancelled()
        transferred(done, total)
        progress(100)
