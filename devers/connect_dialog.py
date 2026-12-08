"""Opt-in development controls; user supplies a TLS certificate and key."""
import hashlib
import socket
import json
import io
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import QTimer, Qt
from .connect_identity import ensure_identity
from .paths import SAVE_DIR
import ssl
import uuid
from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QLineEdit, QPushButton, QFileDialog, QMessageBox, QListWidget, QListWidgetItem
from .connect_auth import PairingStore
from .connect_api import ConnectAPI
from .connect_qt import QtConnectBackend
from .connect_transport import ConnectServer


class ConnectDialog(QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.setWindowTitle("Devers Connect — development")
        self.server = None
        self.backend = None
        self.pairing = None
        self.instance_id = uuid.uuid4().hex
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Select your LAN IPv4 address. A local certificate is generated automatically."))
        self.host = QLineEdit(self.local_address())
        layout.addWidget(self.host)
        self.cert = QLineEdit()
        self.key = QLineEdit()
        for field, label in ((self.cert, "Certificate"), (self.key, "Private key")):
            field.setPlaceholderText(label)
            layout.addWidget(field)
            button = QPushButton("Browse " + label)
            button.clicked.connect(lambda checked=False, f=field: self.browse(f))
            layout.addWidget(button)
        self.info = QLineEdit()
        self.info.setReadOnly(True)
        layout.addWidget(self.info)
        self.secret = QLineEdit()
        self.secret.setReadOnly(True)
        layout.addWidget(self.secret)
        self.qr = QLabel()
        layout.addWidget(self.qr)
        self.toggle = QPushButton("Start HTTPS server")
        self.toggle.clicked.connect(self.toggle_server)
        layout.addWidget(self.toggle)
        self.offer = QPushButton("New pairing secret")
        self.offer.setEnabled(False)
        self.offer.clicked.connect(self.new_offer)
        self.expiry = QTimer(self)
        self.expiry.setSingleShot(True)
        self.expiry.timeout.connect(self.expire_offer)
        layout.addWidget(self.offer)
        self.devices = QListWidget()
        layout.addWidget(self.devices)
        remove = QPushButton("Revoke selected device")
        remove.clicked.connect(self.revoke_selected)
        layout.addWidget(remove)
        self.refresh = QTimer(self)
        self.refresh.timeout.connect(self.refresh_devices)
        self.refresh.start(1500)
        revoke = QPushButton("Forget all paired devices")
        revoke.clicked.connect(self.forget_all)
        layout.addWidget(revoke)

    def forget_all(self):
        if QMessageBox.question(self, "Devers Connect", "Revoke access for all paired devices?") != QMessageBox.StandardButton.Yes:
            return
        try:
            store = self.pairing or PairingStore(storage=SAVE_DIR / "connect" / "devices.json")
            store.revoke_all()
            self.expire_offer()
            self.refresh_devices()
        except Exception as exc:
            QMessageBox.warning(self, "Devers Connect", str(exc))

    def refresh_devices(self):
        if not self.isVisible():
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

    @staticmethod
    def local_address():
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.connect(("192.0.2.1", 9))
                return sock.getsockname()[0]
        except OSError:
            return "127.0.0.1"

    def browse(self, field):
        path, _ = QFileDialog.getOpenFileName(self, "Select PEM file")
        if path:
            field.setText(path)

    def begin_pairing(self):
        """Opening pairing is the explicit opt-in to a local listener."""
        if self.server is None:
            self.toggle_server()
        else:
            self.new_offer()

    def expire_offer(self):
        self.secret.clear()
        self.qr.clear()

    def toggle_server(self):
        if self.server:
            self.stop()
            return
        try:
            if not self.cert.text() and not self.key.text():
                cert, key = ensure_identity(SAVE_DIR / "connect")
                self.cert.setText(str(cert))
                self.key.setText(str(key))
            with open(self.cert.text(), encoding="ascii") as source:
                pem = source.read()
            fingerprint = hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest()
            self.pairing = PairingStore(storage=SAVE_DIR / "connect" / "devices.json")
            self.backend = QtConnectBackend(self.parent(), self.pairing)
            api = ConnectAPI(self.instance_id, self.backend, self.pairing)
            self.server = ConnectServer(api, self.host.text().strip(), 0, self.cert.text(), self.key.text())
            self.server.start()
            host, port = self.server.address
            self.info.setText(f"https://{host}:{port} | {fingerprint}")
            self.toggle.setText("Stop server")
            self.offer.setEnabled(True)
            self.new_offer()
        except Exception as exc:
            self.stop()
            QMessageBox.warning(self, "Devers Connect", str(exc))

    def new_offer(self):
        if self.pairing:
            import qrcode
            secret = self.pairing.offer()
            self.secret.setText(secret)
            origin, fingerprint = self.info.text().split(" | ", 1)
            payload = json.dumps({"version": 1, "origin": origin, "fingerprint": fingerprint, "secret": secret})
            image = qrcode.make(payload)
            buffer = io.BytesIO()
            image.save(buffer, format="PNG")
            pixmap = QPixmap()
            pixmap.loadFromData(buffer.getvalue())
            self.qr.setPixmap(pixmap)
            self.expiry.start(120000)


    def stop(self):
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
        self.info.clear()
        self.secret.clear()
        self.qr.clear()
        self.offer.setEnabled(False)
        self.toggle.setText("Start HTTPS server")

    def closeEvent(self, event):
        # Closing pairing controls must not disconnect an already paired phone.
        self.expiry.stop()
        self.expire_offer()
        if self.pairing:
            self.pairing.invalidate_offer()
        super().closeEvent(event)
