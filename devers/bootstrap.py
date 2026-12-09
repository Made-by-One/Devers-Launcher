"""First-run environment bootstrap for source checkouts.

Packaged builds never run pip. Source users get an isolated .venv and a
requirements check before any Qt modules are imported.
"""
from __future__ import annotations

import importlib.metadata
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parents[1]
REQUIREMENTS = ROOT / "requirements.txt"
SOURCE_FILES = (
    ROOT / "Devers Launcher.py",
    ROOT / "devers" / "app.py",
    ROOT / "devers" / "window.py",
    REQUIREMENTS,
    ROOT / "data" / "localization" / "en.json",
)
IMPORTS = {
    "PyQt6": ("PyQt6",),
    "PyQt6-WebEngine": ("PyQt6.QtWebEngineWidgets",),
    "certifi": ("certifi",),
    "cryptography": ("cryptography",),
    "qrcode": ("qrcode",),
}


def _say(message: str) -> None:
    stream = sys.stdout or sys.stderr
    if stream is not None:
        try:
            print(message, file=stream, flush=True)
        except Exception:
            pass


def _python_in_venv() -> Path:
    if os.name == "nt":
        return ROOT / ".venv" / "Scripts" / "python.exe"
    return ROOT / ".venv" / "bin" / "python"


def _relaunch_in_project_venv() -> bool:
    """Start a separate process in the project venv; never replace IDLE's shell."""
    if sys.prefix != sys.base_prefix:
        return False
    interpreter = _python_in_venv()
    if not interpreter.exists():
        _say("Devers Launcher: creating an isolated Python environment (.venv)…")
        venv.EnvBuilder(with_pip=True, clear=False).create(interpreter.parent.parent)
    if not interpreter.exists():
        raise RuntimeError("Could not create the project virtual environment.")
    _say("Devers Launcher: starting Devers Launcher in the project virtual environment…")
    script = Path(sys.argv[0]).resolve()
    command = [str(interpreter), str(script), *sys.argv[1:]]
    if os.name == "nt":
        flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
        subprocess.Popen(command, cwd=ROOT, creationflags=flags,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, close_fds=True)
    else:
        subprocess.Popen(command, cwd=ROOT, start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, close_fds=True)
    return True


def _read_requirements():
    try:
        from pip._vendor.packaging.requirements import Requirement
    except Exception as exc:
        raise RuntimeError("pip is missing or damaged; install Python with pip enabled.") from exc

    requirements = []
    for raw in REQUIREMENTS.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("-"):
            continue
        requirements.append(Requirement(line))
    return requirements


def _missing_requirements():
    missing = []
    for requirement in _read_requirements():
        try:
            installed = importlib.metadata.version(requirement.name)
        except importlib.metadata.PackageNotFoundError:
            missing.append(str(requirement))
            continue
        if requirement.specifier and not requirement.specifier.contains(installed, prereleases=True):
            missing.append(str(requirement))
            continue
        for module in IMPORTS.get(requirement.name, ()):
            try:
                present = importlib.util.find_spec(module) is not None
            except (ImportError, ModuleNotFoundError, ValueError):
                present = False
            if not present:
                missing.append(str(requirement))
                break
    return missing


def ensure_source_environment() -> int:
    """Return 0=ready, 1=error, 2=launched in the project venv."""
    if getattr(sys, "frozen", False):
        return True

    missing_files = [str(path.relative_to(ROOT)) for path in SOURCE_FILES if not path.is_file()]
    if missing_files:
        _say("Devers Launcher source checkout is incomplete:")
        for name in missing_files:
            _say("  - " + name)
        _say("Download the complete source archive or clone the repository, then run this launcher again.")
        return False

    if sys.version_info < (3, 10):
        _say("Devers Launcher requires Python 3.10 or newer. Detected: " + sys.version.split()[0])
        return False

    try:
        if _relaunch_in_project_venv():
            return 2
        missing = _missing_requirements()
        if not missing:
            _say("Devers Launcher: Python environment verified.")
            return True

        _say("Devers Launcher: installing or updating required libraries:")
        for item in missing:
            _say("  - " + item)
        command = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check",
                   "-r", str(REQUIREMENTS)]
        result = subprocess.run(command, cwd=ROOT, check=False)
        if result.returncode:
            _say("Dependency installation failed. Check your internet connection and Python/pip installation.")
            _say("You can also run: " + " ".join(command))
            return False

        remaining = _missing_requirements()
        if remaining:
            _say("Some dependencies are still unavailable:")
            for item in remaining:
                _say("  - " + item)
            return False
        _say("Devers Launcher: all required libraries are ready.")
        return 0
    except Exception as exc:
        _say("Devers Launcher environment check failed: " + str(exc))
        return 1
