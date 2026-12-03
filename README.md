<p align="center">
  <img src="https://github.com/Made-by-One/Made-by-One.github.io/blob/main/data/Devers.png?raw=true" alt="Devers logo" width="160">
</p>

<h1 align="center">✦ Devers Launcher</h1>
<p align="center">Your games. One library. Nothing in the way.</p>
<p align="center">
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-white" alt="Windows, Linux and macOS">
  <a href="https://github.com/Made-by-One/Devers-Launcher/releases"><img src="https://img.shields.io/badge/stable-v1.6-white" alt="Stable v1.6"></a>
  <a href="https://github.com/Made-by-One/Devers-Launcher/pull/1"><img src="https://img.shields.io/badge/1.7-in%20development-555555" alt="1.7 in development"></a>
  <a href="https://github.com/Made-by-One/Devers-Launcher/actions/workflows/tests.yml?query=branch%3Amain"><img src="https://github.com/Made-by-One/Devers-Launcher/actions/workflows/tests.yml/badge.svg?branch=main" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-lightgrey" alt="MIT"></a>
</p>

Devers is a minimal, monochrome cross-platform game launcher for local games, Steam titles and portable `.dvp` packages created with [Devers Packer](https://github.com/Made-by-One/Devers-Packer).

> **1.7 development preview:** this branch contains the redesigned dashboard, game cards, navigation, extraction panel and reliability improvements. The stable downloadable release remains separate. No 1.7 stable release has been published as part of this update.

## Interface · 1.7

| Area | What's new |
| --- | --- |
| Home | Larger cinematic hero, distinct statistics tiles, recently played games and quick actions. |
| Library | Persistent play buttons, compact cards, multi-word search, clear-search control and sorting by launch count. |
| Navigation | Larger monochrome icons, improved contrast and smoother active-marker transitions. |
| Extraction | Global progress panel with transferred bytes, average speed, percentage and cancellation. |
| Accessibility | Keyboard navigation for game cards, readable contrast and controls that remain available without hovering. |

The original Devers visual identity is preserved: black-and-white chrome, sharp edges and full-color game artwork.

### Screenshots

Current interface captures are generated from the real PyQt application using a synthetic demo library. Download the PNG files from the latest successful [Interface screenshots workflow](https://github.com/Made-by-One/Devers-Launcher/actions/workflows/screenshots.yml). No old release images or mockups are used.

## Features

- Unified library for DVP and ZIP archives, executables, scripts, shortcuts, linked game folders and Steam games.
- Game detail pages, favorites, playtime and launch statistics.
- Built-in browser, command palette, cover caching and configurable animations.
- Streamed archive extraction with byte-based progress, available-space checks, validated paths and isolated temporary directories.
- Optional automatic cleanup after a game closes.
- Eight existing interface languages; new strings fall back to English where translations are unavailable.

## Getting started

### Stable release

Download the current executable from [GitHub Releases](https://github.com/Made-by-One/Devers-Launcher/releases). Python is not needed for the packaged version.

### Try the 1.7 development branch

**Requirements:** Python 3.10+ on Windows, Linux or macOS. Linux/macOS support is experimental; Windows remains the established platform.

```bat
git clone --branch main https://github.com/Made-by-One/Devers-Launcher.git
cd Devers-Launcher
python -m pip install -r requirements.txt
python "Devers Launcher.py"
```

Dependencies: PyQt6 6.6+ and PyQt6-WebEngine 6.6+.

1. Add games using the library toolbar, drag and drop supported files, or import Steam games.
2. Select a game and press **Play**.
3. For DVP or ZIP packages, monitor extraction in the global panel.
4. Cancel extraction if needed; when a game closes, temporary files are cleaned if auto-cleanup is enabled.

Only run games and archives from sources you trust. Archive validation is not a malware scanner.

## Platform support

| Platform | Local game support | Build |
| --- | --- | --- |
| Windows | EXE, BAT, CMD and existing DVP/ZIP workflow | EXE |
| Linux (experimental) | Native executables, SH, AppImage; Windows EXE via installed Wine | tar.gz |
| macOS (experimental) | Native executables, SH, APP bundles; Windows EXE via compatible installed Wine | ZIP containing app bundle |

Steam launches through the installed Steam client. Native games must be compatible with the host OS; Windows packages are not automatically portable. Wine is not bundled. Native executables extracted from archives may require manual execute permission. macOS builds are not signed or notarized. CI artifacts are development builds, not published releases.

## Settings

Configure the games folder, temporary files folder, auto-cleanup, extensions, sidebar, language, animation speed and style, hover effects, grid backdrop and compact cards in the settings dialog.

Settings are stored in the application's configuration file. Use the configured games folder rather than assuming a fixed location.

## Keyboard shortcuts

| Shortcut | Action |
| --- | --- |
| `Ctrl+F` | Focus library search |
| `Ctrl+R` | Refresh library |
| `Ctrl+K` | Open command palette |
| `Ctrl+Shift+X` | Cancel extraction |
| `Ctrl+1` / `2` / `3` | Home / Library / Favorites |
| `Ctrl+4` / `5` | Studio / Browser |
| `Ctrl+W` | Close current game tab |
| `Enter` | Open details of a focused game card |
| `Space` | Play a focused game card, when enabled |
| `Esc` | Return to Home |
| `Ctrl+Q` | Quit |

## Development

Run archive unit tests and headless Qt widget smoke tests locally:

```bat
python -m compileall -q devers tests
python -m unittest discover -s tests -v
```

GitHub Actions runs checks on Windows, Linux and macOS. These automated checks do not replace manual visual testing of the desktop interface.

Development continues on [main](https://github.com/Made-by-One/Devers-Launcher/tree/main).

## Related

- [Devers Packer](https://github.com/Made-by-One/Devers-Packer) — package games as DVP files.
- [Made by One Studio](https://made-by-one.github.io/) — studio website.

## License

[MIT](LICENSE).

<p align="center">Made with ✦ by <strong>Made by One Studio</strong></p>
