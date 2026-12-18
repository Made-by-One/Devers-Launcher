> Archived reference from commit `ba7e3598ea23`. Version numbers, download links and older workflows are historical. See the [current README](../../README.md) and [technical guide](../technical-guide.md).

<p align="center">
  <img src="https://github.com/Made-by-One/Made-by-One.github.io/blob/main/data/Devers.png?raw=true" alt="Devers logo" width="160">
</p>

<h1 align="center">✦ Devers Launcher</h1>
<p align="center">Your games. One library. Nothing in the way.</p>
<p align="center">
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-white" alt="Windows, Linux and macOS">
  <a href="https://github.com/Made-by-One/Devers-Launcher/releases"><img src="https://img.shields.io/github/v/release/Made-by-One/Devers-Launcher?color=white" alt="Latest release"></a>
  <a href="https://github.com/Made-by-One/Devers-Launcher/actions/workflows/tests.yml?query=branch%3Amain"><img src="https://github.com/Made-by-One/Devers-Launcher/actions/workflows/tests.yml/badge.svg?branch=main" alt="Tests"></a>
  <a href="../../LICENSE"><img src="https://img.shields.io/badge/license-MIT-lightgrey" alt="MIT"></a>
</p>

Devers is a minimal, monochrome cross-platform game launcher for local games, Steam titles and portable `.dvp` packages created with [Devers Packer](https://github.com/Made-by-One/Devers-Packer).

> **Version 2.0.0** · Use **Mods** (Ctrl+7) to link compatible games, select a Workmods profile and launch. Open **Devers Connect** (Ctrl+6) to pair Android. **Studio** lists current product releases. Existing games retain their library keys and play history. Linux and macOS support remains experimental.

## Interface · 1.9

| Area | What's new |
| --- | --- |
| Home | Larger cinematic hero, distinct statistics tiles, recently played games and quick actions. |
| Library | Portrait covers, responsive grid, persistent play buttons, adaptive filters and concise metadata. |
| Navigation | Larger monochrome icons, improved contrast and smoother active-marker transitions. |
| Extraction | Global progress panel with transferred bytes, average speed, percentage and cancellation. |
| Accessibility | Keyboard navigation for game cards, readable contrast and controls that remain available without hovering. |

The original Devers visual identity is preserved: monochrome chrome, subtle rounded edges and full-color game artwork.

| Settings | Five categories, shorter labels and a persistent action footer. |
| Game details | Larger hero, stat tiles and collapsible technical information. |

### Screenshots

Actual PyQt interface captures with a demonstration library.

| Home | Library |
| --- | --- |
| ![Home dashboard](../../docs/screenshots/home.png) | ![Game library](../../docs/screenshots/library.png) |
| **Favorites** | **Extraction panel** |
| ![Favorites](../../docs/screenshots/favorites.png) | ![Extraction panel](../../docs/screenshots/extraction.png) |
| **Settings** | **Game details** |
| ![Settings](../../docs/screenshots/settings.png) | ![Game details](../../docs/screenshots/game.png) |

[Compact window preview](../../docs/screenshots/library-compact.png)

[Download screenshots from GitHub Actions](https://github.com/Made-by-One/Devers-Launcher/actions/workflows/screenshots.yml).

## Features

- Unified library for DVP and ZIP archives, executables, scripts, shortcuts, linked game folders and Steam games.
- Game detail pages, favorites, playtime and launch statistics.
- Built-in browser, command palette, cover caching and configurable animations.\n- Devers Connect: local HTTPS pairing, QR setup, device revocation and automatic local certificate generation.
- Streamed archive extraction with byte-based progress, available-space checks, validated paths and isolated temporary directories.
- Optional automatic cleanup after a game closes.
- Eight existing interface languages; new strings fall back to English where translations are unavailable.

## Getting started

### Stable release

Download the current executable from [GitHub Releases](https://github.com/Made-by-One/Devers-Launcher/releases). Python is not needed for the packaged version.

### Run from source

**Requirements:** Python 3.10+ on Windows, Linux or macOS. Linux/macOS support is experimental; Windows remains the established platform.

```bat
git clone --branch main https://github.com/Made-by-One/Devers-Launcher.git
cd Devers-Launcher
python "Devers Launcher.py"
```

On the first source launch, the bootstrap checks the project files and Python version, creates an isolated `.venv`, and installs or repairs the libraries declared in `requirements.txt` (PyQt6, PyQt6-WebEngine, certifi, cryptography and qrcode). Later launches only verify the installed versions and do not reinstall packages unnecessarily. Packaged builds skip this step entirely. Keep an internet connection available for the first setup.

1. Add games using the library toolbar, drag and drop supported files, or import Steam games.
2. Select a game and press **Play**.
3. For DVP or ZIP packages, monitor extraction in the global panel.
4. Cancel extraction if needed; when a game closes, temporary files are cleaned if auto-cleanup is enabled.

Only run games and archives from sources you trust. Archive validation is not a malware scanner.

## Platform support

| Platform | Local game support | Build |
| --- | --- | --- |
| Windows | EXE, BAT, CMD and existing DVP/ZIP workflow | ZIP bundle (EXE + bundled Python runtime) |
| Linux (experimental) | Native executables, SH, AppImage; Windows EXE via installed Wine | tar.gz |
| macOS (experimental) | Native executables, SH, APP bundles; Windows EXE via compatible installed Wine | ZIP containing app bundle |

Steam launches through the installed Steam client. Native games must be compatible with the host OS; Windows packages are not automatically portable. Wine is not bundled. Native executables extracted from archives may require manual execute permission. macOS builds are not signed or notarized. Development builds are available through GitHub Actions; release packages through GitHub Releases.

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

## Devers Connect persistence

The Devers Connect local HTTPS server uses a stable LAN port (`52100`), while the TLS certificate identity and approved-device records are stored in the launcher's save directory. Automatic server startup is enabled by default for saved pairings and can be disabled in the Connect settings. Closing the launcher to the system tray keeps the server running. Fully exiting the launcher stops the local server; it is automatically restored the next time the launcher opens when saved devices exist and automatic startup is enabled. The phone retries its saved endpoint while offline; if the PC's LAN address changes, use the app's **Forget computer and pair again** control and scan a fresh QR code.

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

[MIT](../../LICENSE).

<p align="center">Made with ✦ by <strong>Made by One Studio</strong></p>

## Ecosystem integration · development branch

Open a DVP 2 game built with Workmods enabled and choose **Open Workmods**.
Select the trusted Workmods application once. The desktop keeps that association
per installation. Use Disconnect to revoke the link. Game metadata alone cannot
select a program or enable sharing. Compatible games receive DEVERS_GAME_ID
and DEVERS_MODS_ROOT on launch. Applying a Workmods profile is blocked while
a linked game holds its lock. Both apps must use the same local configuration
directory. On Android, an updated Connect shows the profile and enabled count.

Studio loads the four product versions on first visit from the public site,
with a last-known-good local cache. Old DVP files, Connect v1 routes, local
statistics and favorites continue to use their existing keys.
