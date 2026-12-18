"""Workmods dashboard for games that explicitly support the integration."""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QComboBox, QFrame, QHBoxLayout, QLabel,
                             QPushButton, QSizePolicy, QVBoxLayout)

from .. import ecosystem
from ..i18n import L
from ..theme import primary_button_style
from ..widgets.page import Page
from .studio import BrandTile


class ModsPage(Page):
    open_requested = pyqtSignal(str, bool)
    profile_requested = pyqtSignal(str)
    details_requested = pyqtSignal(str)
    play_requested = pyqtSignal(str)
    studio_requested = pyqtSignal()
    add_requested = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.games = {}
        self.config = {}
        root = QVBoxLayout(self)
        root.setContentsMargins(34, 30, 34, 28)
        root.setSpacing(16)
        heading = QHBoxLayout()
        titles = QVBoxLayout()
        for text, style in (("DEVERS WORKMODS", "Eyebrow"), (L.t("sidebar.mods"), "PageTitle")):
            label = QLabel(text)
            label.setObjectName(style)
            titles.addWidget(label)
        heading.addLayout(titles, 1)
        self.refresh = QPushButton(L.t("library.refresh"))
        self.refresh.clicked.connect(self.update_status)
        heading.addWidget(self.refresh)
        root.addLayout(heading)

        self.selector = QComboBox()
        self.selector.setAccessibleName(L.t("library.title"))
        self.selector.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.selector.setMinimumHeight(42)
        self.selector.currentIndexChanged.connect(self.update_status)
        root.addWidget(self.selector)
        tiles = QHBoxLayout()
        self.count = BrandTile(L.t("home.stats.games"), "0")
        self.enabled = BrandTile(L.t("mods.enabled"), "—")
        self.profile = BrandTile(L.t("mods.active"), "—")
        for tile, weight in ((self.count, 1), (self.enabled, 1), (self.profile, 2)):
            tile.value.setTextFormat(Qt.TextFormat.PlainText)
            tile.value.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            tiles.addWidget(tile, weight)
        root.addLayout(tiles)

        card = QFrame()
        card.setObjectName("ConnectStatusCard")
        box = QVBoxLayout(card)
        box.setContentsMargins(20, 18, 20, 18)
        box.setSpacing(14)
        self.status = QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setObjectName("SectionTitle")
        self.status.setWordWrap(True)
        box.addWidget(self.status)
        self.hint = QLabel()
        self.hint.setObjectName("PageSubtitle")
        self.hint.setWordWrap(True)
        box.addWidget(self.hint)
        actions = QHBoxLayout()
        self.open = QPushButton(L.t("mods.open"))
        self.open.setStyleSheet(primary_button_style())
        self.apply = QPushButton(L.t("mods.profile"))
        self.unlink = QPushButton(L.t("mods.unlink"))
        self.add = QPushButton("+  " + L.t("home.quick.add"))
        self.add.setStyleSheet(primary_button_style())
        for button in (self.add, self.open, self.apply, self.unlink):
            actions.addWidget(button)
        actions.addStretch()
        box.addLayout(actions)
        root.addWidget(card)
        footer = QHBoxLayout()
        studio = QPushButton(L.t("sidebar.studio") + "  ↗")
        self.details = QPushButton(L.t("home.details"))
        self.play = QPushButton(L.t("card.play"))
        self.play.setStyleSheet(primary_button_style())
        footer.addWidget(studio)
        footer.addStretch()
        footer.addWidget(self.details)
        footer.addWidget(self.play)
        root.addLayout(footer)
        root.addStretch()
        studio.clicked.connect(self.studio_requested)
        self.add.clicked.connect(self.add_requested)
        self.open.clicked.connect(lambda: self.open_requested.emit(self.selector.currentData(), False))
        self.unlink.clicked.connect(lambda: self.open_requested.emit(self.selector.currentData(), True))
        self.apply.clicked.connect(lambda: self.profile_requested.emit(self.selector.currentData()))
        self.details.clicked.connect(lambda: self.details_requested.emit(self.selector.currentData()))
        self.play.clicked.connect(lambda: self.play_requested.emit(self.selector.currentData()))
        self.render({}, {})

    def render(self, manifests, config):
        previous = self.selector.currentData()
        self.config = config
        self.games = {k: m for k, m in manifests.items()
                      if m.get("workmods") is True and m.get("game_id") and m.get("installation_id")}
        self.selector.blockSignals(True)
        self.selector.clear()
        for key, game in sorted(self.games.items(), key=lambda item: str(item[1].get("name")).casefold()):
            self.selector.addItem(str(game.get("name") or key), key)
        if previous in self.games:
            self.selector.setCurrentIndex(self.selector.findData(previous))
        self.selector.blockSignals(False)
        self.count.value.setText(str(len(self.games)))
        self.update_status()

    def update_status(self):
        meta = self.games.get(self.selector.currentData(), {})
        linked = ecosystem.linked(meta, self.config)
        info = ecosystem.mods(meta, self.config)
        self.status.setText("  ·  ".join(filter(None, (meta.get("game_id"), meta.get("game_version"))))
                            if meta else L.t("mods.empty"))
        self.hint.setText(L.t("mods.ready" if info else "mods.wait" if linked else "mods.help"))
        self.enabled.value.setText(str(info["enabled_count"]) if info else "—")
        current = (info or {}).get("profile") or "—"
        self.profile.value.setText(current)
        self.profile.value.setToolTip(current)
        for widget in (self.open, self.details, self.play, self.selector, self.refresh):
            widget.setVisible(bool(meta))
        self.add.setVisible(not meta)
        self.unlink.setVisible(linked)
        self.apply.setVisible(bool(ecosystem.profiles(info)))
