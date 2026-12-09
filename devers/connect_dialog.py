"""Responsive Devers Connect setup and device management."""
import hashlib
import io
import json
import socket
import ssl
import uuid
from pathlib import Path

from PyQt6.QtCore import QTimer, Qt, QSettings
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QDialog, QFileDialog, QFormLayout, QFrame, QGroupBox,
    QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox,
    QPushButton, QScrollArea, QSizePolicy, QTabWidget, QVBoxLayout, QWidget,
)

from .connect_identity import ensure_identity
from .paths import SAVE_DIR
from .i18n import L
from .connect_auth import PairingStore
from .connect_api import ConnectAPI
from .connect_qt import QtConnectBackend
from .connect_transport import ConnectServer, DEFAULT_CONNECT_PORT


class ConnectDialog(QDialog):
    """Connection flow with scroll-safe content on small displays."""

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.server = None
        self.backend = None
        self.instance_id = uuid.uuid4().hex
        self.connect_dir = SAVE_DIR / "connect"
        self.pairing = PairingStore(storage=self.connect_dir / "devices.json")
        self.info_origin = ""
        self.fingerprint = ""
        self.preferences = QSettings("Made by One Studio", "Devers Launcher")

        self.setWindowTitle(L.t("connect.title"))
        self.setWindowIcon(QApplication.windowIcon())
        self.setObjectName("connectDialog")
        screen = QApplication.primaryScreen()
        available = screen.availableGeometry() if screen else None
        width = min(620, available.width() - 48) if available else 620
        height = min(760, available.height() - 48) if available else 760
        self.resize(max(480, width), max(560, height))
        self.setMinimumSize(440, 520)

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(12)

        header = QHBoxLayout()
        mark = QLabel("✦")
        mark.setObjectName("connectMark")
        heading = QVBoxLayout()
        title = QLabel(L.t("connect.title"))
        title.setObjectName("connectTitle")
        subtitle = QLabel(L.t("connect.subtitle"))
        subtitle.setObjectName("connectSubtitle")
        subtitle.setWordWrap(True)
        heading.addWidget(title)
        heading.addWidget(subtitle)
        header.addWidget(mark, 0, Qt.AlignmentFlag.AlignTop)
        header.addLayout(heading, 1)
        root.addLayout(header)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        root.addWidget(self.tabs, 1)
        self._build_pairing_tab()
        self._build_settings_tab()

        self.expiry = QTimer(self)
        self.expiry.setSingleShot(True)
        self.expiry.timeout.connect(self.expire_offer)
        self.refresh = QTimer(self)
        self.refresh.timeout.connect(self.refresh_devices)
        self.refresh.start(2000)
        self._style()
        self.refresh_devices()

    def tr(self, key):
        return L.t("connect." + key)

    def _scroll_page(self, tab_title):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        page = QWidget()
        page.setObjectName("connectPage")
        page.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(10, 14, 10, 14)
        layout.setSpacing(12)
        scroll.setWidget(page)
        self.tabs.addTab(scroll, tab_title)
        return layout

    def _build_pairing_tab(self):
        layout = self._scroll_page(self.tr("tab_connect"))

        self.status = QLabel(self.tr("status_stopped"))
        self.status.setObjectName("connectStatus")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        self.address_label = QLabel()
        self.address_label.setObjectName("connectAddress")
        self.address_label.setWordWrap(True)
        self.address_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.address_label)

        self.toggle = QPushButton(self.tr("start"))
        self.toggle.setObjectName("connectPrimary")
        self.toggle.setMinimumHeight(44)
        self.toggle.clicked.connect(self.toggle_server)
        layout.addWidget(self.toggle)

        self.qr = QLabel(self.tr("qr_placeholder"))
        self.qr.setObjectName("connectQr")
        self.qr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.qr.setMinimumSize(150, 150)
        self.qr.setMaximumHeight(205)
        self.qr.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout.addWidget(self.qr)

        self.secret = QLineEdit()
        self.secret.setReadOnly(True)
        self.secret.setMinimumHeight(38)
        self.secret.setPlaceholderText(self.tr("secret_placeholder"))
        layout.addWidget(self.secret)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        self.offer = QPushButton(self.tr("new_qr"))
        self.offer.setEnabled(False)
        self.offer.clicked.connect(self.new_offer)
        self.copy = QPushButton(self.tr("copy_secret"))
        self.copy.setEnabled(False)
        self.copy.clicked.connect(lambda: QApplication.clipboard().setText(self.secret.text()))
        actions.addWidget(self.offer)
        actions.addWidget(self.copy)
        layout.addLayout(actions)

        devices_group = QGroupBox(self.tr("paired_devices"))
        devices_group.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        devices_layout = QVBoxLayout(devices_group)
        devices_layout.setContentsMargins(12, 16, 12, 12)
        devices_layout.setSpacing(8)
        self.devices_empty = QLabel(self.tr("no_devices"))
        self.devices_empty.setObjectName("connectHint")
        self.devices_empty.setWordWrap(True)
        devices_layout.addWidget(self.devices_empty)
        self.devices = QListWidget()
        self.devices.setMinimumHeight(58)
        self.devices.setMaximumHeight(116)
        devices_layout.addWidget(self.devices)
        self.devices.currentItemChanged.connect(lambda *_: self._update_device_actions())

        revoke_row = QHBoxLayout()
        revoke_row.setSpacing(8)
        self.revoke_button = QPushButton(self.tr("revoke_selected"))
        self.revoke_button.clicked.connect(self.revoke_selected)
        self.forget_button = QPushButton(self.tr("forget_all"))
        self.forget_button.clicked.connect(self.forget_all)
        revoke_row.addWidget(self.revoke_button)
        revoke_row.addWidget(self.forget_button)
        devices_layout.addLayout(revoke_row)
        layout.addWidget(devices_group)
        layout.addStretch(1)

    def _build_settings_tab(self):
        layout = self._scroll_page(self.tr("tab_settings"))

        network = QGroupBox(self.tr("network"))
        form = QFormLayout(network)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        self.host = QLineEdit(self.local_address())
        self.host.setPlaceholderText("192.168.1.10")
        form.addRow(self.tr("lan_address"), self.host)
        hint = QLabel(self.tr("lan_hint"))
        hint.setWordWrap(True)
        hint.setObjectName("connectHint")
        form.addRow("", hint)
        layout.addWidget(network)

        self.auto_start = QCheckBox(self.tr("auto_start"))
        self.auto_start.setChecked(self.preferences.value("connect/auto_start", True, type=bool))
        self.auto_start.toggled.connect(lambda value: self.preferences.setValue("connect/auto_start", value))
        auto_hint = QLabel(self.tr("auto_start_hint"))
        auto_hint.setWordWrap(True)
        auto_hint.setObjectName("connectHint")
        layout.addWidget(self.auto_start)
        layout.addWidget(auto_hint)

        self.advanced = QCheckBox(self.tr("advanced_tls"))
        layout.addWidget(self.advanced)
        self.tls_group = QGroupBox(self.tr("certificate_group"))
        tls_form = QFormLayout(self.tls_group)
        tls_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        self.cert = QLineEdit()
        self.key = QLineEdit()
        self.cert.setPlaceholderText(self.tr("auto_generated"))
        self.key.setPlaceholderText(self.tr("auto_generated"))
        self.cert_browse = QPushButton(self.tr("browse"))
        self.key_browse = QPushButton(self.tr("browse"))
        self.cert_browse.clicked.connect(lambda: self.browse(self.cert))
        self.key_browse.clicked.connect(lambda: self.browse(self.key))
        cert_row = QHBoxLayout()
        cert_row.addWidget(self.cert, 1)
        cert_row.addWidget(self.cert_browse)
        key_row = QHBoxLayout()
        key_row.addWidget(self.key, 1)
        key_row.addWidget(self.key_browse)
        tls_form.addRow(self.tr("certificate"), cert_row)
        tls_form.addRow(self.tr("private_key"), key_row)
        self.tls_group.setVisible(False)
        self.advanced.toggled.connect(self.tls_group.setVisible)
        layout.addWidget(self.tls_group)

        note = QLabel(self.tr("security_note"))
        note.setWordWrap(True)
        note.setObjectName("connectHint")
        layout.addWidget(note)
        layout.addStretch(1)

    def _style(self):
        self.setStyleSheet("""
            QDialog#connectDialog { background: #1d1d1f; color: #f3f3f4; }
            QWidget#connectPage { background: transparent; }
            QLabel { color: #f3f3f4; }
            QLabel#connectMark { color: #f3f3f4; font-size: 32px; padding-right: 7px; }
            QLabel#connectTitle { font-size: 20px; font-weight: 650; }
            QLabel#connectSubtitle, QLabel#connectHint { color: #aaaab0; }
            QLabel#connectStatus { background: #29292d; border-radius: 9px; padding: 11px 13px; font-weight: 600; }
            QLabel#connectAddress { color: #c6c6cc; padding: 2px 3px; }
            QLabel#connectQr { background: #f4f3f6; color: #343239; border-radius: 13px; padding: 8px; }
            QTabWidget::pane { border: 1px solid #39393e; border-radius: 12px; top: -1px; }
            QTabBar::tab { background: transparent; color: #a6a6ad; padding: 11px 18px; border: 0; }
            QTabBar::tab:selected { color: #f5f5f6; border-bottom: 2px solid #d8c8ed; }
            QLineEdit, QListWidget { background: #242428; color: #f3f3f4; border: 1px solid #414147; border-radius: 8px; padding: 8px 10px; }
            QGroupBox { background: #242428; border: 1px solid #39393e; border-radius: 10px; margin-top: 12px; padding: 10px; font-weight: 600; }
            QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 5px; }
            QPushButton { background: #2b2b30; color: #ededf0; border: 1px solid #45454c; border-radius: 8px; padding: 9px 11px; min-height: 18px; }
            QPushButton:hover { background: #36363c; }
            QPushButton:disabled { color: #77777f; background: #29292d; }
            QPushButton#connectPrimary { background: #f0eef3; color: #1d1d1f; border: none; font-weight: 700; }
            QPushButton#connectPrimary:hover { background: #dcd5e6; }
            QCheckBox { color: #ededf0; spacing: 9px; }
            QScrollBar:vertical { background: transparent; width: 7px; margin: 3px 1px; }
            QScrollBar::handle:vertical { background: #4a4a51; border-radius: 3px; min-height: 28px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
        """)

    @staticmethod
    def local_address():
        """Prefer a real private LAN address over VPN/tunnel interfaces.

        Do not probe an external route here: VPN clients can make that route
        point at a tunnel adapter (for example 172.18.x.x) rather than Wi-Fi.
        The user can still override this value in Settings.
        """
        import ipaddress

        try:
            candidates = {
                item[4][0]
                for item in socket.getaddrinfo(
                    socket.gethostname(), None, socket.AF_INET,
                    socket.SOCK_STREAM,
                )
                if item[4] and item[4][0]
            }
            candidates = {
                address for address in candidates
                if not ipaddress.ip_address(address).is_loopback
                and not ipaddress.ip_address(address).is_link_local
            }

            def priority(address):
                ip = ipaddress.ip_address(address)
                octets = tuple(int(part) for part in address.split("."))
                if ip in ipaddress.ip_network("192.168.0.0/16"):
                    return (0, octets)
                if ip in ipaddress.ip_network("10.0.0.0/8"):
                    return (1, octets)
                if ip in ipaddress.ip_network("172.16.0.0/12"):
                    return (2, octets)
                return (3, octets)

            if candidates:
                return sorted(candidates, key=priority)[0]
        except (OSError, ValueError):
            pass
        return "127.0.0.1"

    def browse(self, field):
        path, _ = QFileDialog.getOpenFileName(
            self, self.tr("select_pem"), "",
            "PEM files (*.pem *.crt *.key);;All files (*)")
        if path:
            field.setText(path)

    def begin_pairing(self):
        self.refresh_devices()

    def toggle_server(self):
        if self.server:
            self.stop()
            return
        try:
            if self.cert.text().strip() or self.key.text().strip():
                if not self.cert.text().strip() or not self.key.text().strip():
                    raise ValueError(self.tr("cert_key_both"))
                cert, key = Path(self.cert.text().strip()), Path(self.key.text().strip())
            else:
                cert, key = ensure_identity(self.connect_dir)
                self.cert.setText(str(cert))
                self.key.setText(str(key))
            pem = cert.read_text(encoding="ascii")
            fingerprint = hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest()
            self.backend = QtConnectBackend(self.window, self.pairing)
            api = ConnectAPI(self.instance_id, self.backend, self.pairing)
            self.server = ConnectServer(api, self.host.text().strip(), DEFAULT_CONNECT_PORT, str(cert), str(key))
            self.server.start()
            host, port = self.server.address
            self.info_origin = f"https://{host}:{port}"
            self.fingerprint = fingerprint
            self.address_label.setText(
                self.info_origin + "\n" + self.tr("fingerprint") + ": " + fingerprint)
            self.status.setText(self.tr("status_running"))
            self.toggle.setText(self.tr("stop"))
            self.offer.setEnabled(True)
            self.copy.setEnabled(True)
            self.new_offer()
        except Exception as exc:
            self.stop()
            QMessageBox.warning(self, self.tr("error_title"), str(exc))

    def new_offer(self):
        if not self.server:
            return
        try:
            import qrcode
            secret = self.pairing.offer()
            self.secret.setText(secret)
            payload = json.dumps({
                "version": 1, "origin": self.info_origin,
                "fingerprint": self.fingerprint, "secret": secret,
            })
            image = qrcode.make(payload)
            buffer = io.BytesIO()
            image.save(buffer, format="PNG")
            pixmap = QPixmap()
            pixmap.loadFromData(buffer.getvalue())
            target = min(200, max(140, self.qr.width() - 20))
            self.qr.setPixmap(pixmap.scaled(
                target, target, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))
            self.copy.setEnabled(True)
            self.expiry.start(120000)
        except Exception as exc:
            self.pairing.invalidate_offer()
            QMessageBox.warning(self, self.tr("error_title"), str(exc))

    def expire_offer(self):
        self.secret.clear()
        self.copy.setEnabled(False)
        self.pairing.invalidate_offer()
        self.qr.setPixmap(QPixmap())
        self.qr.setText(self.tr("qr_expired") if self.server else self.tr("qr_placeholder"))

    def forget_all(self):
        if QMessageBox.question(
                self, self.tr("title_confirm"), self.tr("confirm_forget")
        ) != QMessageBox.StandardButton.Yes:
            return
        try:
            self.pairing.revoke_all()
            self.expire_offer()
            self.refresh_devices()
        except Exception as exc:
            QMessageBox.warning(self, self.tr("error_title"), str(exc))

    def refresh_devices(self):
        if not hasattr(self, "devices") or not self.isVisible():
            return
        selected = self.devices.currentItem()
        selected_id = selected.data(Qt.ItemDataRole.UserRole) if selected else None
        self.devices.clear()
        for device in self.pairing.devices():
            item = QListWidgetItem(device["name"])
            item.setData(Qt.ItemDataRole.UserRole, device["id"])
            self.devices.addItem(item)
            if device["id"] == selected_id:
                self.devices.setCurrentItem(item)
        self.devices_empty.setVisible(self.devices.count() == 0)
        self.devices.setVisible(self.devices.count() > 0)
        self._update_device_actions()

    def _update_device_actions(self):
        self.revoke_button.setEnabled(self.devices.currentItem() is not None)
        self.forget_button.setEnabled(self.devices.count() > 0)

    def revoke_selected(self):
        item = self.devices.currentItem()
        if item and self.pairing.revoke(item.data(Qt.ItemDataRole.UserRole)):
            self.refresh_devices()

    def stop(self):
        self.expiry.stop()
        self.pairing.invalidate_offer()
        if self.server:
            self.server.close()
            self.server = None
        if self.backend:
            self.backend.deleteLater()
            self.backend = None
        self.address_label.clear()
        self.secret.clear()
        self.qr.setPixmap(QPixmap())
        self.qr.setText(self.tr("qr_placeholder"))
        self.offer.setEnabled(False)
        self.copy.setEnabled(False)
        self.status.setText(self.tr("status_stopped"))
        self.toggle.setText(self.tr("start"))
        self.refresh_devices()

    def closeEvent(self, event):
        # The local listener remains active while the dialog is hidden.
        self.expiry.stop()
        self.pairing.invalidate_offer()
        super().closeEvent(event)
