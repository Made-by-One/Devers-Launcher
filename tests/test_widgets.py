"""Headless Qt smoke tests for the redesigned widgets."""
import os
import unittest
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt
from devers.widgets.cards import CoverImage, GameCard
from devers.widgets.sidebar import CollapsibleSidebar
from devers.widgets.transfer import TransferPanel
from devers.pages.home import HeroBanner, StatTile
from devers.pages.game import GameDetailPage, VideoTile


class WidgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_card_play_button_and_running_state(self):
        card = GameCard("demo", {"name": "Demo", "size": 1})
        calls = []
        card.play_requested.connect(calls.append)
        card.play_button.click()
        self.assertEqual(calls, ["demo"])
        card.set_running(True)
        self.assertFalse(card.play_button.isEnabled())
        card.set_running(False)
        self.assertTrue(card.play_button.isEnabled())
        card.close()

    def test_cover_not_erased_by_label(self):
        card = GameCard("demo", {"name": "Demo", "size": 1})
        image = QPixmap(32, 32)
        image.fill(Qt.GlobalColor.white)
        card._on_cover_loaded("demo", image.toImage())
        self.assertFalse(card.cover.pixmap().isNull())
        card.close()

    def test_steam_cover_prefers_portrait_library_art(self):
        from devers.covers import _cover_url_candidates
        candidates = list(_cover_url_candidates(
            "https://shared.steamstatic.com/store_item_assets/steam/apps/123/header.jpg"))
        self.assertTrue(candidates[0].endswith("/123/library_600x900.jpg"))
        self.assertTrue(candidates[1].endswith("/123/header.jpg"))

    def test_cover_preserves_full_artwork(self):
        cover = CoverImage()
        cover.resize(200, 200)
        source = QPixmap(400, 100)
        source.fill(Qt.GlobalColor.white)
        cover.set_cover_pixmap(source)
        rendered = cover.pixmap()
        self.assertEqual((rendered.width(), rendered.height()), (200, 50))
        cover.close()

    def test_video_tiles_open_their_global_gallery_index(self):
        page = GameDetailPage("demo", {
            "name": "Demo", "size": 1, "type": "exe",
        }, {}, {})
        page._shot_items = [{"kind": "image"}, {"kind": "image"}]
        page._user_media = {"videos": [{
            "label": "Local clip", "path": "clip.mp4", "thumb": "",
        }]}
        selected = []
        page._open_media = selected.append
        page._render_videos([{
            "name": "Developer trailer", "mp4": "https://example.test/trailer.mp4",
        }])
        tiles = page.videos_body.parentWidget().findChildren(VideoTile)
        self.assertEqual(len(tiles), 2)
        for tile in tiles:
            tile.clicked.emit()
        self.assertEqual(selected, [2, 3])
        page.close()

    def test_sidebar_switch(self):
        sidebar = CollapsibleSidebar()
        sidebar.set_active("library", animate=False)
        self.assertTrue(sidebar.btn_library.isChecked())
        self.assertFalse(sidebar.btn_home.isChecked())
        sidebar.close()

    def test_transfer_panel(self):
        panel = TransferPanel()
        panel.begin("Demo")
        panel.update_bytes(50, 100)
        self.assertEqual(panel.bar.value(), 50)
        panel.cancelling()
        self.assertFalse(panel.cancel.isEnabled())
        panel.finish()

    def test_popup_palette(self):
        from PyQt6.QtWidgets import QComboBox
        from PyQt6.QtGui import QPalette
        from devers.theme import apply_application_theme
        apply_application_theme(self.app)
        combo = QComboBox()
        combo.addItems(["English", "Russian"])
        combo.show()
        combo.showPopup()
        self.app.processEvents()
        palette = combo.view().palette()
        self.assertLess(palette.color(QPalette.ColorRole.Base).lightness(),
                        palette.color(QPalette.ColorRole.Text).lightness())
        self.assertEqual(combo.count(), 2)
        combo.hidePopup()
        combo.close()

    def test_settings_categories(self):
        from devers.dialogs.settings import SettingsDialog
        from devers.paths import DEFAULT_CONFIG
        dialog = SettingsDialog(DEFAULT_CONFIG)
        self.assertEqual(dialog.tabs.count(), 5)
        for index in range(dialog.tabs.count()):
            dialog.tabs.setCurrentIndex(index)
            self.app.processEvents()
        self.assertEqual(dialog.auto_cleanup.isChecked(), DEFAULT_CONFIG["auto_cleanup"])
        dialog.close()

    def test_poster_card_and_details_disclosure(self):
        from devers.pages.game import GameDetailPage
        card = GameCard("demo", {"name": "Demo", "size": 1})
        self.assertGreater(card.cover.height(), card.width())
        self.assertTrue(card.play_button.isEnabled())
        card.close()
        page = GameDetailPage("demo", {"name": "Demo", "size": 1, "type": "exe"}, {}, {})
        self.assertFalse(page.details_toggle.isChecked())
        page.details_toggle.click()
        self.assertTrue(page.details_toggle.isChecked())
        page.details_toggle.click()
        self.assertFalse(page.details_toggle.isChecked())
        page.close()

    def test_responsive_poster_dimensions(self):
        from devers.widgets.cards import SkeletonCard, card_dimensions
        for compact in (False, True):
            card = GameCard("demo", {"name": "Demo"}, compact=compact)
            skeleton = SkeletonCard(compact=compact)
            for width in (180, 204, 260):
                card.set_card_width(width)
                skeleton.set_card_width(width)
                self.assertEqual(card.height(), card_dimensions(width, compact)[2])
                self.assertEqual(card.height(), skeleton.height())
                self.assertEqual(card.cover.height(), card_dimensions(width, compact)[1])
            card.close()
            skeleton.close()

    def test_home_widgets(self):
        hero = HeroBanner()
        hero.set_empty()
        tile = StatTile("Games")
        tile.set_value(12)
        self.assertEqual(tile.value.text(), "12")
        hero.close()
        tile.close()


if __name__ == "__main__":
    unittest.main()


class IntegrationWidgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_profile_control_only_for_linked_games(self):
        from unittest.mock import patch
        meta = {"name": "Demo", "type": "dvp", "workmods": True, "game_id": "mbo-demo",
                "installation_id": "copy", "game_version": "0.1.0"}
        config = {"workmods_links": {"copy": "mbo-demo"}}
        with patch("devers.ecosystem.mods", return_value={"enabled_count": 1,
                   "profile": "Demo", "profiles": ["Demo", "Clean"]}):
            page = GameDetailPage("demo", meta, config, {})
            actions = []
            page.profile_requested.connect(actions.append)
            self.assertFalse(page.profile_btn.isHidden())
            page.profile_btn.click()
            self.assertEqual(actions, ["demo"])
            page.update_meta({"name": "Old", "type": "dvp"})
            self.assertTrue(page.profile_btn.isHidden())
            self.assertTrue(page.mods_btn.isHidden())
            page.close()

    def test_studio_offline_catalog(self):
        from devers.pages.studio import StudioPage
        page = StudioPage()
        self.assertEqual(page.projects.count(), 4)
        self.assertFalse(page._render_catalog({"products": {}}))
        self.assertEqual(page.projects.count(), 4)
        page.close()


class ModsDashboardTests(unittest.TestCase):
    def test_select_linked_profile_and_return_to_empty(self):
        from unittest.mock import patch
        from devers.pages.mods import ModsPage
        app = QApplication.instance() or QApplication([])
        page = ModsPage()
        self.assertTrue(page.selector.isHidden())
        games = {"old": {"name": "Legacy"}, "demo": {
            "game_id": "demo", "name": "Demo", "workmods": True, "installation_id": "one"}}
        page.render(games, {})
        self.assertEqual(page.selector.count(), 1)
        self.assertTrue(page.apply.isHidden())
        calls = []
        page.open_requested.connect(lambda key, unlink: calls.append((key, unlink)))
        page.open.click()
        self.assertEqual(calls, [("demo", False)])
        with patch("devers.ecosystem.mods", return_value={"profile": "Night", "enabled_count": 2,
                                                         "profiles": ["Night", "Day"]}):
            page.render(games, {"workmods_links": {"one": "demo"}})
            self.assertEqual(page.enabled.value.text(), "2")
            self.assertFalse(page.apply.isHidden())
            page.unlink.click()
            self.assertEqual(calls[-1], ("demo", True))
        page.render({}, {})
        self.assertTrue(page.play.isHidden())
        self.assertEqual(page.profile.value.text(), "—")
        page.close()
