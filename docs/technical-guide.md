# Launcher technical guide

## Source and tests

Python 3.10+ is required for source installations. Run `python "Devers Launcher.py"` from the repository root. The bootstrap creates or repairs the local virtual environment using `requirements.txt`. Published packages include the Python runtime; extract the whole archive.

```sh
python -m compileall -q devers tests
python -m unittest discover -s tests -v
```

Windows is the established platform. Linux/macOS game launch support is experimental. Native executables must match their host OS; Windows games may need separately installed Wine. macOS packages are unsigned and not notarized. Keep the configured game library and save data when upgrading.

## Integration

DVP 2 games can opt into Workmods with a stable game ID and game version. Link the installed Workmods application explicitly for each installation. The local bridge contains profile and mod-count status; both apps must use the same Workmods configuration directory. Launcher passes `DEVERS_GAME_ID` and `DEVERS_MODS_ROOT` to compatible linked games. A per-game lock coordinates profile application with gameplay. Unlinking restores standalone behavior.

Connect uses local HTTPS (port 52100), explicit device approval, certificate fingerprint pinning and revocable tokens. The local server can stay active in the tray. On an address change, pair again if the saved endpoint cannot be reached. See [Connect API](connect-api-v1-game-actions.md) and [mobile API](https://github.com/Made-by-One/Devers-Connect/blob/main/docs/api-v1.md).

Studio reads the website's release catalog and caches the last valid snapshot. See the [ecosystem contracts](https://github.com/Made-by-One/Made-by-One.github.io/tree/main/spec).

## Interface

The [visual architecture](visual-architecture.md) and [screenshots](screenshots/) describe the existing UI. Capture current screenshots using `python scripts/capture_screenshots.py`. Keyboard shortcuts: Ctrl+1 Home, Ctrl+2 Library, Ctrl+3 Favorites, Ctrl+4 Studio, Ctrl+5 Web, Ctrl+6 Connect, Ctrl+7 Mods.

Additional historical detail is retained in the [previous README](reference/README.md).
