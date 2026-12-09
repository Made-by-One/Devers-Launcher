"""Friendly, localized Devers Connect setup and device management."""
import hashlib
import socket
import json
import io
import ssl
import uuid
from pathlib import Path

from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QApplication, QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QLineEdit,
    QPushButton, QFileDialog, QMessageBox, QListWidget, QListWidgetItem,
    QTabWidget, QWidget, QGroupBox, QCheckBox
)

from .connect_identity import ensure_identity
from .paths import SAVE_DIR
from .i18n import L
from .connect_auth import PairingStore
from .connect_api import ConnectAPI
from .connect_qt import QtConnectBackend
from .connect_transport import ConnectServer


class ConnectDialog(QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.server = None
        self.backend = None
        self.pairing = None
        self.instance_id = uuid.uuid4().hex
        self.setMinimumSize(520, 610)
        self.setWindowTitle(L.t("connect.title"))
        self.setObjectName("connectDialog")

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(14)

        header = QHBoxLayout()
        mark = QLabel("✦")
        mark.setObjectName("connectMark")
        heading = QVBoxLayout()
        title = QLabel(L.t("connect.title"))
        title.setObjectName("connectTitle")
        subtitle = QLabel(L.t("connect.subtitle"))
        subtitle.setObjectName("connectSubtitle")
        heading.addWidget(title)
        heading.addWidget(subtitle)
        header.addWidget(mark)
        header.addLayout(heading, 1)
        root.addLayout(header)

        self.tabs = QTabWidget()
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

    def tr(self, key):
        return L.t("connect." + key)

    def _build_pairing_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 16, 8, 8)
        layout.setSpacing(12)

        self.status = QLabel(self.tr("status_stopped"))
        self.status.setObjectName("connectStatus")
        layout.addWidget(self.status)

        self.address_label = QLabel()
        self.address_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.address_label.setObjectName("connectAddress")
        layout.addWidget(self.address_label)

        self.toggle = QPushButton(self.tr("start"))
        self.toggle.setObjectName("connectPrimary")
        self.toggle.setMinimumHeight(46)
        self.toggle.clicked.connect(self.toggle_server)
        layout.addWidget(self.toggle)

        self.qr = QLabel(self.tr("qr_placeholder"))
        self.qr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.qr.setMinimumSize(210, 210)
        self.qr.setObjectName("connectQr")
        layout.addWidget(self.qr, 1)

        self.secret = QLineEdit()
        self.secret.setReadOnly(True)
        self.secret.setPlaceholderText(self.tr("secret_placeholder"))
        layout.addWidget(self.secret)

        actions = QHBoxLayout()
        self.offer = QPushButton(self.tr("new_qr"))
        self.offer.setEnabled(False)
        self.offer.clicked.connect(self.new_offer)
        actions.addWidget(self.offer)
        self.copy = QPushButton(self.tr("copy_secret"))
        self.copy.setEnabled(False)
        self.copy.clicked.connect(lambda: QApplication.clipboard().setText(self.secret.text()))
        actions.addWidget(self.copy)
        layout.addLayout(actions)

        devices_group = QGroupBox(self.tr("paired_devices"))
        devices_layout = QVBoxLayout(devices_group)
        self.devices = QListWidget()
        self.devices.setMaximumHeight(110)
        devices_layout.addWidget(self.devices)
        revoke_row = QHBoxLayout()
        self.revoke_button = QPushButton(self.tr("revoke_selected"))
        self.revoke_button.clicked.connect(self.revoke_selected)
        self.forget_button = QPushButton(self.tr("forget_all"))
        self.forget_button.clicked.connect(self.forget_all)
        revoke_row.addWidget(self.revoke_button)
        revoke_row.addWidget(self.forget_button)
        devices_layout.addLayout(revoke_row)
        layout.addWidget(devices_group)
        self.tabs.addTab(page, self.tr("tab_connect"))

    def _build_settings_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 16, 8, 8)
        layout.setSpacing(14)

        network = QGroupBox(self.tr("network"))
        form = QFormLayout(network)
        self.host = QLineEdit(self.local_address())
        self.host.setPlaceholderText("192.168.1.10")
        form.addRow(self.tr("lan_address"), self.host)
        hint = QLabel(self.tr("lan_hint"))
        hint.setWordWrap(True)
        hint.setObjectName("connectHint")
        form.addRow("", hint)
        layout.addWidget(network)

        self.advanced = QCheckBox(self.tr("advanced_tls"))
        layout.addWidget(self.advanced)
        self.tls_group = QGroupBox(self.tr("certificate_group"))
        tls_form = QFormLayout(self.tls_group)
        self.cert = QLineEdit()
        self.key = QLineEdit()
        self.cert.setPlaceholderText(self.tr("auto_generated"))
        self.key.setPlaceholderText(self.tr("auto_generated"))
        cert_row = QHBoxLayout()
        cert_row.addWidget(self.cert, 1)
        cert_browse = QPushButton(self.tr("browse"))
        cert_browse.clicked.connect(lambda: self.browse(self.cert))
        cert_row.addWidget(cert_browse)
        key_row = QHBoxLayout()
        key_row.addWidget(self.key, 1)
        key_browse = QPushButton(self.tr("browse"))
        key_browse.clicked.connect(lambda: self.browse(self.key))
        key_row.addWidget(key_browse)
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

        self.tabs.addTab(page, self.tr("tab_settings"))

    def _style(self):
        self.setStyleSheet("""
            QDialog#connectDialog { background: #17171b; color: #eeeaf2; }
            QLabel { color: #eeeaf2; }
            QLabel#connectMark { color: #eeeaf2; font-size: 34px; padding-right: 8px; }
            QLabel#connectTitle { font-size: 20px; font-weight: 650; }
            QLabel#connectSubtitle, QLabel#connectHint { color: #aaa5b1; }
            QLabel#connectStatus { background: #242329; border-radius: 10px; padding: 11px 14px; font-weight: 600; }
            QLabel#connectAddress { color: #c9c4d0; padding: 3px 4px; }
            QLabel#connectQr { background: #f5f3f7; color: #28252c; border-radius: 16px; padding: 12px; }
            QTabWidget::pane { border: 1px solid #39363f; border-radius: 12px; top: -1px; }
            QTabBar::tab { background: transparent; color: #aaa5b1; padding: 11px 18px; }
            QTabBar::tab:selected { color: #fff; border-bottom: 2px solid #d9c9f3; }
            QLineEdit, QListWidget { background: #222127; color: #eeeaf2; border: 1px solid #45414c; border-radius: 9px; padding: 9px; }
            QGroupBox { border: 1px solid #39363f; border-radius: 12px; margin-top: 12px; padding: 12px; font-weight: 600; }
            QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 5px; }
            QPushButton { background: #29272f; color: #eeeaf2; border: 1px solid #48434f; border-radius: 9px; padding: 10px 13px; }
            QPushButton:hover { background: #37333e; }
            QPushButton:disabled { color: #77727d; }
            QPushButton#connectPrimary { background: #eeeaf2; color: #17171b; border: none; font-weight: 700; }
            QPushButton#connectPrimary:hover { background: #d8cde5; }
            QCheckBox { color: #eeeaf2; spacing: 9px; }
        """)

    @staticmethod
    def local_address():
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.connect(("192.0.2.1", 9))
                return sock.getsockname()[0]
        except OSError:
            return "127.0.0.1"

    def browse(self, field):
        path, _ = QFileDialog.getOpenFileName(self, self.tr("select_pem"), "", "PEM files (*.pem *.crt *.key);;All files (*)")
        if path:
            field.setText(path)

    def begin_pairing(self):
        # Opening the dialog is informational only; the user explicitly starts the local listener.
        self.refresh_devices()

    def toggle_server(self):
        if self.server:
            self.stop()
            return
        try:
            connect_dir = SAVE_DIR / "connect"
            if self.cert.text().strip() or self.key.text().strip():
                if not self.cert.text().strip() or not self.key.text().strip():
                    raise ValueError(self.tr("cert_key_both"))
                cert, key = Path(self.cert.text().strip()), Path(self.key.text().strip())
            else:
                cert, key = ensure_identity(connect_dir)
                self.cert.setText(str(cert))
                self.key.setText(str(key))
            pem = cert.read_text(encoding="ascii")
            fingerprint = hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest()
            self.pairing = PairingStore(storage=connect_dir / "devices.json")
            self.backend = QtConnectBackend(self.window, self.pairing)
            api = ConnectAPI(self.instance_id, self.backend, self.pairing)
            self.server = ConnectServer(api, self.host.text().strip(), 0, str(cert), str(key))
            self.server.start()
            host, port = self.server.address
            self.info_origin = f"https://{host}:{port}"
            self.fingerprint = fingerprint
            self.address_label.setText(self.info_origin + "\n" + self.tr("fingerprint") + ": " + fingerprint)
            self.status.setText(self.tr("status_running"))
            self.toggle.setText(self.tr("stop"))
            self.offer.setEnabled(True)
            self.copy.setEnabled(True)
            self.new_offer()
        except Exception as exc:
            self.stop()
            QMessageBox.warning(self, self.tr("error_title"), str(exc))

    def new_offer(self):
        if self.pairing:
            import qrcode
            secret = self.pairing.offer()
            self.secret.setText(secret)
            payload = json.dumps({
                "version": 1, "origin": self.info_origin,
                "fingerprint": self.fingerprint, "secret": secret
            })
            image = qrcode.make(payload)
            buffer = io.BytesIO()
            image.save(buffer, format="PNG")
            pixmap = QPixmap()
            pixmap.loadFromData(buffer.getvalue())
            self.qr.setPixmap(pixmap.scaled(
                230, 230, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            ))
            self.expiry.start(120000)

    def _ensure_timer(self):
        if not hasattr(self, "expiry"):
            self.expiry = QTimer(self)
            self.expiry.setSingleShot(True)
            self.expiry.timeout.connect(self.expire_offer)

    def expire_offer(self):
        self.secret.clear()
        self.qr.setText(self.tr("qr_expired"))
        self.qr.setPixmap(QPixmap())

    def forget_all(self):
        if QMessageBox.question(self, self.tr("title_confirm"), self.tr("confirm_forget")) != QMessageBox.StandardButton.Yes:
            return
        try:
            store = self.pairing or PairingStore(storage=SAVE_DIR / "connect" / "devices.json")
            store.revoke_all()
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
        for device in self.pairing.devices() if self.pairing else []:
            item = QListWidgetItem(device["name"])
            item.setData(Qt.ItemDataRole.UserRole, device["id"])
            self.devices.addItem(item)
            if device["id"] == selected_id:
                self.devices.setCurrentItem(item)

    def revoke_selected(self):
        item = self.devices.currentItem()
        if self.pairing and item:
            self.pairing.revoke(item.data(Qt.ItemDataRole.UserRole))
            self.refresh_devices()

    def stop(self):
        if hasattr(self, "expiry"):
            self.expiry.stop()
        if self.pairing:
            self.pairing.invalidate_offer()
        if self.server:
            self.server.close()
            self.server = None
        if self.backend:
            self.backend.deleteLater()
            self.backend = None
        self.pairing = None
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
        # Closing settings does not disconnect a paired phone or stop the local service.
        if hasattr(self, "expiry"):
            self.expiry.stop()
        self.expire_offer()
        if self.pairing:
            self.pairing.invalidate_offer()
        super().closeEvent(event)
