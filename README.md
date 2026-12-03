# ✦ Devers Launcher
![Devers](https://github.com/Made-by-One/Made-by-One.github.io/blob/main/data/Devers.png)
A modern, minimal game launcher for `.dvp` files — created by [Devers Packer](https://github.com/Made-by-One/Devers-Packer).

![Platform](https://img.shields.io/badge/platform-Windows-white)
[![Release](https://img.shields.io/badge/release-v1.6-white)](https://github.com/Made-by-One/Devers-Launcher/releases)
[![License](https://img.shields.io/badge/license-MIT-lightgrey)](LICENSE)
[![Made by](https://img.shields.io/badge/Made%20by%20One%20Studio-black)](https://made-by-one.github.io/)


---
<p align="center">
  <img src="https://raw.githubusercontent.com/Made-by-One/Made-by-One.github.io/main/preview_launcher/preview_launcher_1.png" width="400" />
  <img src="https://raw.githubusercontent.com/Made-by-One/Made-by-One.github.io/main/preview_launcher/preview_launcher_2.png" width="400" />
  <img src="https://raw.githubusercontent.com/Made-by-One/Made-by-One.github.io/main/preview_launcher/preview_launcher_3.png" width="800" />
</p>

## 🚀 Quick start

1. Download **Devers Launcher** from [Releases](https://github.com/Made-by-One/Devers-Launcher/releases).
2. Run `Devers Launcher.exe` — the `games/` folder is created automatically next to it.
3. Place `.dvp` files into `games/` (or drag & drop them onto the window).
4. Press ▶ on a card — the game is extracted to temp and launched.
5. When the game closes, temp files are cleaned up automatically.

---

## ⚙️ Settings

Accessible from the sidebar:

- **Games folder** — where `.dvp` files live
- **Temp files folder** — where games are extracted; with a "Clear now" button
- **Auto-cleanup** — remove temp files after game closes
- **Show file extensions** — display `.exe` / `.dvp` in card info
- **Start with collapsed sidebar**
- **Language** — pick from the list of available translations

All settings are stored in `devers_config.json`.

---


- ⌨️ **Shortcuts:**
  - `Ctrl+F` — focus search
  - `Ctrl+R` — refresh library
  - `Ctrl+Shift+X` — cancel game extraction (also available in the global extraction panel)
  - `Ctrl+K` — command palette
  - `Esc` — return to Home
  - `Ctrl+Q` — quit
  
---

## 🧱 Two ways to use

### Option 1 — Ready-to-use `.exe` (recommended)

Download the latest `Devers Launcher.exe` from [Releases](https://github.com/Made-by-One/Devers-Launcher/releases) and run it. No Python installation required.

### Option 2 — Run from source (Windows only)

Requirements:
- **Windows 10 / 11**
- **Python 3.10+** — https://www.python.org/downloads/ (check "Add Python to PATH" during installation)

Steps:

```bat
git clone https://github.com/Made-by-One/Devers-Launcher.git
cd Devers-Launcher
pip install -r requirements.txt
python "Devers Launcher.py"
```

### `requirements.txt`

```
PyQt6>=6.6
PyQt6-WebEngine>=6.6
```

---


## 🔗 Related

- [Devers Packer](https://github.com/Made-by-One/Devers-Packer) — packs game folders into `.dvp` files

---

## 📄 License

MIT — see [LICENSE](LICENSE).

---

Made with ✦ by **Made by One Studio**
