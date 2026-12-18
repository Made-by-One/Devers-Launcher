"""Capture the actual launcher widgets using a deterministic demo library."""
import os
import sys
import time
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PyQt6.QtCore import Qt, QThreadPool
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPixmap
from PyQt6.QtWidgets import QApplication
from devers.i18n import L
from devers.paths import DEFAULT_CONFIG
from devers.utils import build_app_icon
from devers.window import LauncherWindow
from devers.theme import apply_application_theme
from devers.dialogs.settings import SettingsDialog
from devers.connect_dialog import ConnectDialog
from devers.pages.game import GameDetailPage


def main():
    app = QApplication([])
    apply_application_theme(app)
    app.setWindowIcon(build_app_icon())
    L.load_available()
    L.set_language("en")
    out = ROOT / "docs" / "screenshots"
    out.mkdir(parents=True, exist_ok=True)
    import tempfile
    with tempfile.TemporaryDirectory() as temp:
        manifests = {}
        for i, (name, c1, c2) in enumerate([
            ("Orbital Drift", "#142e50", "#547fa5"),
            ("Neon Circuit", "#39184c", "#b04e83"),
            ("Northwind", "#17423a", "#75a994"),
            ("Signal Lost", "#4d3021", "#c18a51"),
            ("Deep Horizon", "#162647", "#5260a0"),
            ("Afterlight", "#352e43", "#a48dba"),
        ]):
            cover = Path(temp) / f"cover-{i}.png"
            pix = QPixmap(900, 500)
            painter = QPainter(pix)
            gradient = QLinearGradient(0, 0, 900, 500)
            gradient.setColorAt(0, QColor(c1))
            gradient.setColorAt(1, QColor(c2))
            painter.fillRect(pix.rect(), gradient)
            painter.setPen(QColor("#ffffff"))
            painter.setFont(QFont("Sans Serif", 40, QFont.Weight.Bold))
            painter.drawText(pix.rect(), Qt.AlignmentFlag.AlignCenter, name)
            painter.end()
            if not pix.save(str(cover)):
                raise RuntimeError("Unable to save demo artwork")
            key = f"demo-{i}"
            manifests[key] = {"name": name, "type": "dvp" if i % 2 else "exe",
                              "size": (i + 1) * 1024**3, "mtime": i,
                              "cover_path": str(cover), "path": str(Path(temp) / key)}
        cfg = dict(DEFAULT_CONFIG, animations=False, check_updates=False,
                   auto_steam_import=False, favorites=["demo-0", "demo-1", "demo-2"],
                   temp_dir=temp, games_dir=temp)
        stats = {"play_times": {"demo-0": 7200, "demo-1": 3600},
                 "launch_counts": {"demo-0": 8, "demo-1": 3},
                 "last_played": {"demo-0": 1700000000, "demo-1": 1699999999}}
        with patch.object(LauncherWindow, "_post_show_init", lambda self: None), \
             patch.object(LauncherWindow, "_build_tray", lambda self: None), \
             patch("devers.window.load_json", side_effect=[cfg, {}, {}, stats]):
            window = LauncherWindow()
        window.resize(1440, 900)
        manifests["demo-1"].update(game_id="orbital-drift", installation_id="local-1",
                                   game_version="2.0", workmods=True)
        window.manifests = manifests
        window.library_page.render(manifests)
        window._render_favorites()
        window._refresh_home()
        window._update_bottom()
        window.show()

        def capture(page, filename):
            window.sidebar.set_active(page, animate=False)
            window.switch_page(page, animate=False)
            for _ in range(10):
                app.processEvents()
                QThreadPool.globalInstance().waitForDone(1000)
                time.sleep(0.03)
            app.processEvents()
            if not window.grab().save(str(out / filename)):
                raise RuntimeError(f"Unable to capture {filename}")

        capture("home", "home.png")
        capture("library", "library.png")
        capture("favorites", "favorites.png")
        capture("mods", "mods.png")
        window.resize(1060, 700)
        capture("library", "library-compact.png")
        window.resize(1440, 900)
        connect = ConnectDialog(window)
        connect.resize(530, 695)
        connect.show()
        for _ in range(5):
            app.processEvents()
            time.sleep(0.02)
        if not connect.grab().save(str(out / "connect.png")):
            raise RuntimeError("Unable to capture connect.png")
        connect.resize(440, 520)
        app.processEvents()
        if not connect.grab().save(str(out / "connect-compact.png")):
            raise RuntimeError("Unable to capture connect-compact.png")
        connect.hide()

        settings = SettingsDialog(cfg, window)
        settings.tabs.setCurrentIndex(1)
        settings.show()
        page = GameDetailPage("demo-0", manifests["demo-0"], cfg, stats)
        page.resize(1100, 820)
        page.show()
        for _ in range(10):
            app.processEvents()
            QThreadPool.globalInstance().waitForDone(1000)
            time.sleep(0.03)
        for widget, filename in ((settings, "settings.png"), (page, "game.png")):
            if not widget.grab().save(str(out / filename)):
                raise RuntimeError(f"Unable to capture {filename}")
        settings.hide()
        page.hide()
        page.shutdown()
        window.transfer_panel.begin("Orbital Drift")
        window.transfer_panel.update_bytes(3 * 1024**3, 5 * 1024**3)
        capture("library", "extraction.png")
        window.hide()
        QThreadPool.globalInstance().waitForDone()
    return 0


if __name__ == "__main__":
    sys.exit(main())
