"""Transport-independent primitives for Devers Connect API v1.

No listener is started by this module. Integrate only with pinned TLS,
desktop approval and a Qt main-thread command dispatcher.
"""
import hashlib
import json
import os
import tempfile
from pathlib import Path
import secrets
import threading
import time


class PairingStore:
    """Ephemeral, single-use pairing and revocable device credentials."""

    def __init__(self, clock=time.monotonic, storage=None):
        self._clock = clock
        self._lock = threading.Lock()
        self._offer = None
        self._pending = {}
        self._devices = {}
        self._storage = Path(storage) if storage is not None else None
        if self._storage is not None and self._storage.exists():
            raw = json.loads(self._storage.read_text(encoding='utf-8'))
            for key, value in raw.items():
                digest = bytes.fromhex(value['digest'])
                if len(digest) != 32 or not isinstance(value['name'], str):
                    raise ValueError('Invalid Connect device storage')
                self._devices[key] = (value['name'], digest)

    def _save(self, devices):
        if self._storage is not None:
            self._storage.parent.mkdir(parents=True, exist_ok=True)
            fd, name = tempfile.mkstemp(dir=self._storage.parent)
            try:
                with os.fdopen(fd, 'w', encoding='utf-8') as stream:
                    json.dump({k: {'name': v[0], 'digest': v[1].hex()} for k, v in devices.items()}, stream)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(name, self._storage)
            finally:
                if os.path.exists(name):
                    os.unlink(name)
        self._devices = devices

    @staticmethod
    def _digest(value):
        return hashlib.sha256(value.encode("utf-8")).digest()

    def offer(self):
        with self._lock:
            secret = secrets.token_urlsafe(16)
            self._offer = (self._digest(secret), self._clock() + 120)
            return secret

    def invalidate_offer(self):
        with self._lock:
            self._offer = None

    def request(self, secret, name):
        if not isinstance(secret, str) or not isinstance(name, str):
            return None
        if not 1 <= len(name.strip()) <= 80 or len(secret) > 128:
            return None
        with self._lock:
            now = self._clock()
            self._pending = {k: v for k, v in self._pending.items() if v[2] > now}
            if len(self._pending) >= 16 or self._offer is None:
                return None
            digest, expires = self._offer
            if now >= expires or not secrets.compare_digest(digest, self._digest(secret)):
                return None
            self._offer = None
            request_id = secrets.token_urlsafe(16)
            polling = secrets.token_urlsafe(32)
            self._pending[request_id] = (name.strip(), self._digest(polling), now + 120, False)
            return request_id, polling

    def approve(self, request_id):
        with self._lock:
            item = self._pending.get(request_id)
            if item is None or self._clock() >= item[2]:
                return False
            self._pending[request_id] = (*item[:3], True)
            return True

    def exchange(self, polling):
        if not isinstance(polling, str) or len(polling) > 128:
            return None
        digest = self._digest(polling)
        with self._lock:
            for request_id, item in list(self._pending.items()):
                name, expected, expires, approved = item
                if self._clock() >= expires:
                    del self._pending[request_id]
                    continue
                if approved and secrets.compare_digest(digest, expected):
                    del self._pending[request_id]
                    token = secrets.token_urlsafe(32)
                    device_id = secrets.token_urlsafe(16)
                    self._save({**self._devices, device_id: (name, self._digest(token))})
                    return device_id, token
            return None

    def authenticate(self, token):
        if not isinstance(token, str) or len(token) > 128:
            return None
        digest = self._digest(token)
        with self._lock:
            for device_id, (_, expected) in self._devices.items():
                if secrets.compare_digest(digest, expected):
                    return device_id
            return None

    def devices(self):
        with self._lock:
            return [{"id": key, "name": value[0]} for key, value in self._devices.items()]

    def revoke_all(self):
        with self._lock:
            self._save({})
            self._pending.clear()
            self._offer = None

    def revoke(self, device_id):
        with self._lock:
            if device_id not in self._devices:
                return False
            self._save({k: v for k, v in self._devices.items() if k != device_id})
            return True
