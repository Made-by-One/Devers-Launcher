"""Persistent, non-modal extraction status for all launcher pages."""
import time

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QProgressBar, QPushButton

from ..i18n import L
from ..theme import LINE_STRONG, SURFACE_2, SURFACE_3, TEXT, TEXT_MUTED, WHITE
from ..utils import human_size


class TransferPanel(QFrame):
    cancel_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("TransferPanel")
        self.setStyleSheet(f"""
            QFrame#TransferPanel {{ background: {SURFACE_2}; border-top: 1px solid {LINE_STRONG}; }}
            QProgressBar {{ background: {SURFACE_3}; border: 0; height: 6px; }}
            QProgressBar::chunk {{ background: {WHITE}; }}
        """)
        row = QHBoxLayout(self)
        row.setContentsMargins(20, 10, 20, 10)
        row.setSpacing(14)
        self.name = QLabel()
        self.name.setTextFormat(Qt.TextFormat.PlainText)
        self.name.setStyleSheet(f"color: {TEXT}; font-weight: 700;")
        row.addWidget(self.name, 2)
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setTextVisible(False)
        row.addWidget(self.bar, 3)
        self.detail = QLabel()
        self.detail.setStyleSheet(f"color: {TEXT_MUTED};")
        row.addWidget(self.detail, 2)
        self.cancel = QPushButton(L.t("transfer.cancel"))
        self.cancel.clicked.connect(self.cancel_requested.emit)
        row.addWidget(self.cancel)
        self.hide()

    def begin(self, name):
        self.started = time.monotonic()
        self.name.setText(L.t("launch.extracting", name=name))
        self.bar.setValue(0)
        self.detail.setText("0%")
        self.cancel.setEnabled(True)
        self.cancel.setText(L.t("transfer.cancel"))
        self.show()

    def update_bytes(self, done, total):
        elapsed = max(0.001, time.monotonic() - self.started)
        speed = done / elapsed
        pct = min(100, done * 100 // max(1, total))
        self.bar.setValue(pct)
        self.detail.setText(f"{pct}%  ·  {human_size(done)} / {human_size(total)}  ·  {human_size(speed)}/s")

    def cancelling(self):
        self.cancel.setEnabled(False)
        self.cancel.setText(L.t("transfer.cancelling"))

    def finish(self):
        self.hide()
