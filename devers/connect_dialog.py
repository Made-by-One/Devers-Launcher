"""Opt-in development controls; user supplies a TLS certificate and key."""
import hashlib
import ssl
import uuid
from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QLineEdit, QPushButton, QFileDialog, QMessageBox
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
        layout.addWidget(QLabel("Select a LAN IPv4 address and an existing PEM certificate/key."))
        self.host = QLineEdit("127.0.0.1")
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
        self.toggle = QPushButton("Start HTTPS server")
        self.toggle.clicked.connect(self.toggle_server)
        layout.addWidget(self.toggle)
        self.offer = QPushButton("New pairing secret")
        self.offer.setEnabled(False)
        self.offer.clicked.connect(self.new_offer)
        layout.addWidget(self.offer)
        revoke = QPushButton("Disconnect all devices / stop server")
        revoke.clicked.connect(self.stop)
        layout.addWidget(revoke)

    def browse(self, field):
        path, _ = QFileDialog.getOpenFileName(self, "Select PEM file")
        if path:
            field.setText(path)

    def toggle_server(self):
        if self.server:
            self.stop()
            return
        try:
            with open(self.cert.text(), encoding="ascii") as source:
                pem = source.read()
            fingerprint = hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest()
            self.pairing = PairingStore()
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
            self.secret.setText(self.pairing.offer())

    def stop(self):
        if self.server:
            self.server.close()
            self.server = None
        if self.backend:
            self.backend.deleteLater()
            self.backend = None
        self.pairing = None
        self.info.clear()
        self.secret.clear()
        self.offer.setEnabled(False)
        self.toggle.setText("Start HTTPS server")

    def closeEvent(self, event):
        self.stop()
        super().closeEvent(event)
