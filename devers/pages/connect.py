"""Dedicated Devers Connect management page inside the launcher."""
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMessageBox,
    QPushButton, QVBoxLayout, QWidget,
)

from ..connect_auth import PairingStore
from ..i18n import L
from ..paths import SAVE_DIR


class ConnectPage(QWidget):
    configure_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.window = parent
        self.store = PairingStore(storage=SAVE_DIR / "connect" / "devices.json")
        root = QVBoxLayout(self)
        root.setContentsMargins(34, 30, 34, 28)
        root.setSpacing(16)

        header = QHBoxLayout()
        titles = QVBoxLayout()
        title = QLabel(L.t("connect.page_title"))
        title.setObjectName("PageTitle")
        subtitle = QLabel(L.t("connect.page_subtitle"))
        subtitle.setObjectName("PageSubtitle")
        subtitle.setWordWrap(True)
        titles.addWidget(title)
        titles.addWidget(subtitle)
        header.addLayout(titles, 1)
        self.configure = QPushButton(L.t("connect.open_setup"))
        self.configure.setObjectName("PrimaryButton")
        self.configure.setMinimumHeight(42)
        self.configure.clicked.connect(self.configure_requested)
        header.addWidget(self.configure, 0, Qt.AlignmentFlag.AlignVCenter)
        root.addLayout(header)

        self.status_card = QFrame()
        self.status_card.setObjectName("ConnectStatusCard")
        status_layout = QVBoxLayout(self.status_card)
        status_layout.setContentsMargins(20, 18, 20, 18)
        status_layout.setSpacing(8)
        self.status = QLabel(L.t("connect.status_stopped"))
        self.status.setObjectName("SectionTitle")
        self.address = QLabel(L.t("connect.page_not_started"))
        self.address.setObjectName("PageSubtitle")
        self.address.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.address.setWordWrap(True)
        status_layout.addWidget(self.status)
        status_layout.addWidget(self.address)
        root.addWidget(self.status_card)

        devices_header = QHBoxLayout()
        devices_title = QLabel(L.t("connect.paired_devices"))
        devices_title.setObjectName("SectionTitle")
        devices_header.addWidget(devices_title)
        devices_header.addStretch()
        self.refresh_button = QPushButton(L.t("connect.refresh_devices"))
        self.refresh_button.clicked.connect(self.refresh)
        devices_header.addWidget(self.refresh_button)
        root.addLayout(devices_header)

        self.devices = QListWidget()
        self.devices.setMinimumHeight(180)
        root.addWidget(self.devices, 1)
        footer = QHBoxLayout()
        self.revoke = QPushButton(L.t("connect.revoke_selected"))
        self.revoke.clicked.connect(self.revoke_selected)
        self.forget = QPushButton(L.t("connect.forget_all"))
        self.forget.clicked.connect(self.forget_all)
        footer.addWidget(self.revoke)
        footer.addWidget(self.forget)
        root.addLayout(footer)

        self.hint = QLabel(L.t("connect.page_hint"))
        self.hint.setObjectName("PageSubtitle")
        self.hint.setWordWrap(True)
        root.addWidget(self.hint)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(1500)
        self.refresh()

    def refresh(self):
        dialog = getattr(self.window, "_connect_dialog", None)
        if dialog is not None:
            self.store = dialog.pairing
        running = bool(dialog is not None and dialog.server is not None)
        self.status.setText(L.t("connect.status_running") if running else L.t("connect.status_stopped"))
        if running:
            self.address.setText(dialog.info_origin)
        else:
            self.address.setText(L.t("connect.page_not_started"))
        selected = self.devices.currentItem()
        selected_id = selected.data(Qt.ItemDataRole.UserRole) if selected else None
        self.devices.clear()
        for device in self.store.devices():
            item = QListWidgetItem(device["name"])
            item.setData(Qt.ItemDataRole.UserRole, device["id"])
            self.devices.addItem(item)
            if device["id"] == selected_id:
                self.devices.setCurrentItem(item)
        self.revoke.setEnabled(self.devices.currentItem() is not None)
        self.forget.setEnabled(self.devices.count() > 0)

    def revoke_selected(self):
        item = self.devices.currentItem()
        if item and self.store.revoke(item.data(Qt.ItemDataRole.UserRole)):
            self.refresh()
            dialog = getattr(self.window, "_connect_dialog", None)
            if dialog is not None:
                dialog.refresh_devices()

    def forget_all(self):
        if not self.devices.count():
            return
        answer = QMessageBox.question(
            self, L.t("connect.title_confirm"), L.t("connect.confirm_forget"))
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.store.revoke_all()
        self.refresh()
        dialog = getattr(self.window, "_connect_dialog", None)
        if dialog is not None:
            dialog.refresh_devices()
