<p align="center">
  <img src="https://github.com/Made-by-One/Made-by-One.github.io/blob/main/data/Devers.png?raw=true" alt="Devers logo" width="160">
</p>

<h1 align="center">✦ Devers Launcher</h1>
<p align="center">Your games. One library. Nothing in the way.</p>
<p align="center">
  <img src="https://img.shields.io/badge/platform-Windows-white" alt="Windows">
  <a href="https://github.com/Made-by-One/Devers-Launcher/releases"><img src="https://img.shields.io/badge/stable-v1.6-white" alt="Stable v1.6"></a>
  <a href="https://github.com/Made-by-One/Devers-Launcher/pull/1"><img src="https://img.shields.io/badge/2.0-in%20development-555555" alt="2.0 in development"></a>
  <a href="https://github.com/Made-by-One/Devers-Launcher/actions/workflows/tests.yml?query=branch%3Adevers-2.0"><img src="https://github.com/Made-by-One/Devers-Launcher/actions/workflows/tests.yml/badge.svg?branch=devers-2.0" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-lightgrey" alt="MIT"></a>
</p>

Devers is a minimal, monochrome Windows game launcher for local games, Steam titles and portable `.dvp` packages created with [Devers Packer](https://github.com/Made-by-One/Devers-Packer).

> **2.0 development preview:** this branch contains the redesigned dashboard, game cards, navigation, extraction panel and reliability improvements. The stable downloadable release remains separate. No 2.0 executable has been published as part of this update.

## Interface · 2.0

| Area | What's new |
| --- | --- |
| Home | Larger cinematic hero, distinct statistics tiles, recently played games and quick actions. |
| Library | Persistent play buttons, compact cards, multi-word search, clear-search control and sorting by launch count. |
| Navigation | Larger monochrome icons, improved contrast and smoother active-marker transitions. |
| Extraction | Global progress panel with transferred bytes, average speed, percentage and cancellation. |
| Accessibility | Keyboard navigation for game cards, readable contrast and controls that remain available without hovering. |

The original Devers visual identity is preserved: black-and-white chrome, sharp edges and full-color game artwork.

### Screenshots

The following screenshots show the **previous 1.x interface**, not the redesigned 2.0 build. Updated screenshots will need to be captured from the running 2.0 application.

<p align="center">
  <img src="https://raw.githubusercontent.com/Made-by-One/Made-by-One.github.io/main/preview_launcher/preview_launcher_1.png" alt="Previous 1.x launcher preview 1" width="400">
  <img src="https://raw.githubusercontent.com/Made-by-One/Made-by-One.github.io/main/preview_launcher/preview_launcher_2.png" alt="Previous 1.x launcher preview 2" width="400">
  <img src="https://raw.githubusercontent.com/Made-by-One/Made-by-One.github.io/main/preview_launcher/preview_launcher_3.png" alt="Previous 1.x launcher preview 3" width="800">
</p>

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

### Try the 2.0 development branch

**Requirements:** Windows 10/11 and Python 3.10+.

```bat
git clone --branch devers-2.0 https://github.com/Made-by-One/Devers-Launcher.git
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

GitHub Actions runs checks on Windows. These automated checks do not replace manual visual testing of the desktop interface.

Follow the [2.0 development pull request](https://github.com/Made-by-One/Devers-Launcher/pull/1) for the ongoing changes.

## Related

- [Devers Packer](https://github.com/Made-by-One/Devers-Packer) — package games as DVP files.
- [Made by One Studio](https://made-by-one.github.io/) — studio website.

## License

[MIT](LICENSE).

<p align="center">Made with ✦ by <strong>Made by One Studio</strong></p>
