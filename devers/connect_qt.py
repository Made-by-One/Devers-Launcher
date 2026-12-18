"""Qt bridge for Connect. Instantiate on the GUI thread only."""
from .ecosystem import public_fields
import hashlib
import base64
import threading
import uuid
from collections import OrderedDict
from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot, Qt, QBuffer, QIODevice
from PyQt6.QtGui import QImageReader
from PyQt6.QtWidgets import QMessageBox


class QtConnectBackend(QObject):
    capabilities = ("games", "launch", "stop", "favorites", "operations", "cancel", "mods.read", "catalog.identity")
    _dispatch = pyqtSignal(object)
    _approval = pyqtSignal(str, str)

    def __init__(self, window, pairing):
        super().__init__(window)
        self.window = window
        self.pairing = pairing
        self._seen = OrderedDict()
        self._dispatch.connect(self._execute, Qt.ConnectionType.QueuedConnection)
        self._approval.connect(self._approve, Qt.ConnectionType.QueuedConnection)

    def request_approval(self, request_id, name):
        self._approval.emit(request_id, name)

    @pyqtSlot(str, str)
    def _approve(self, request_id, name):
        if getattr(self.window, "_shutting_down", False):
            return
        box = QMessageBox(self.window)
        box.setWindowTitle("Devers Connect")
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText("Allow this device to control your library?\n" + name)
        box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        box.setDefaultButton(QMessageBox.StandardButton.No)
        if box.exec() == QMessageBox.StandardButton.Yes:
            self.pairing.approve(request_id)

    def _call(self, fn):
        done = threading.Event()
        lock = threading.Lock()
        job = {"fn": fn, "done": done, "lock": lock, "state": "queued"}
        self._dispatch.emit(job)
        if not done.wait(8):
            with lock:
                if job["state"] == "queued":
                    job["state"] = "cancelled"
            raise TimeoutError("GUI response timed out")
        if "error" in job:
            raise job["error"]
        return job["result"]

    @pyqtSlot(object)
    def _execute(self, job):
        with job["lock"]:
            if job["state"] != "queued":
                return
            job["state"] = "running"
        try:
            if getattr(self.window, "_shutting_down", False):
                raise RuntimeError("Launcher closing")
            job["result"] = job["fn"]()
        except Exception as exc:
            job["error"] = exc
        finally:
            job["done"].set()

    @staticmethod
    def _id(key):
        return hashlib.sha256(str(key).encode("utf-8")).hexdigest()

    def _games(self):
        w = self.window
        favorites = set(w.config.get("favorites", []))
        times = w.stats.get("play_times", {})
        counts = w.stats.get("launch_counts", {})
        last_played = w.stats.get("last_played", {})
        return [{
            **public_fields(meta, w.config),
            "id": self._id(key),
            "title": str(meta.get("name", "Game")),
            "favorite": key in favorites,
            "playtime_seconds": int(times.get(key, 0)),
            "launch_count": int(counts.get(key, 0)),
            "last_played": int(last_played.get(key, 0)),
            "type": str(meta.get("type", "game"))[:32],
            "size_bytes": max(0, int(meta.get("size", 0) or 0)),
            "description": str(meta.get("description", ""))[:1200],
            "state": "extracting" if key == w.active_game_key and w._extract_pending
            else "running" if key == w.active_game_key and w.game_start_time else "idle",
            "cover_available": bool(meta.get("cover_path") or meta.get("cover_url")),
            "cover_version": self._cover_version(meta),
        } for key, meta in w.manifests.items() if not meta.get("error")]

    @staticmethod
    def _cover_version(meta):
        from pathlib import Path
        from .covers import _cover_cache_file
        paths = []
        if meta.get("cover_path"):
            paths.append(Path(meta["cover_path"]))
        if meta.get("cover_url"):
            paths.append(_cover_cache_file(meta["cover_url"]))
        for path in paths:
            try:
                if path.is_file():
                    return int(path.stat().st_mtime)
            except OSError:
                continue
        return 0

    def games(self):
        return self._call(self._games)

    def game(self, game_id):
        return self._call(lambda: next((g for g in self._games() if g["id"] == game_id), None))

    def cover(self, game_id):
        from .covers import _cover_cache_file
        def locate():
            for key, meta in self.window.manifests.items():
                if self._id(key) == game_id and not meta.get("error"):
                    return meta.get("cover_path"), meta.get("cover_url")
            return None
        source = self._call(locate)
        if not source:
            return None
        from pathlib import Path
        local, url = source
        for path in ([Path(local)] if local else []) + ([_cover_cache_file(url)] if url else []):
            if not path.is_file():
                continue
            reader = QImageReader(str(path))
            size = reader.size()
            if not size.isValid() or size.width() * size.height() > 40000000:
                continue
            size.scale(480, 480, Qt.AspectRatioMode.KeepAspectRatio)
            reader.setScaledSize(size)
            image = reader.read()
            if image.isNull():
                continue
            buffer = QBuffer()
            buffer.open(QIODevice.OpenModeFlag.WriteOnly)
            if image.save(buffer, "JPEG", 80):
                data = bytes(buffer.data())
                if len(data) <= 262144:
                    return {"mime": "image/jpeg", "data": base64.b64encode(data).decode("ascii")}
        return None

    def set_favorite(self, device, game_id, favorite):
        def apply():
            w = self.window
            key = next((k for k, m in w.manifests.items()
                        if self._id(k) == game_id and not m.get("error")), None)
            if key is None:
                return (404, {"error": {"code": "not_found", "message": "not found"}})
            favorites = set(w.config.get("favorites", []))
            if favorite:
                favorites.add(key)
            else:
                favorites.discard(key)
            w.config["favorites"] = sorted(favorites)
            w._save_config()
            w.library_page.render(w.manifests)
            w._render_favorites()
            w._refresh_home()
            page = w.game_pages.get(key)
            if page is not None:
                page.set_favorite(favorite)
            return (200, {"id": game_id, "favorite": favorite})
        return self._call(apply)

    def events(self):
        return self._call(lambda: list(getattr(self.window, "_connect_events", [])))

    def operations(self):
        return self._call(self._operations)

    def _operations(self):
        w = self.window
        if not w._extract_pending or not w.active_game_key:
            return []
        done, total = getattr(w, "_connect_transfer_bytes", (0, 0))
        return [{"id": w._connect_operation_id, "game_id": self._id(w.active_game_key),
                 "state": "extracting", "bytes_done": done, "bytes_total": total,
                 "error_code": None}]

    def command(self, device, action, target, key):
        return self._call(lambda: self._command(device, action, target, key))

    def _command(self, device, action, target, key):
        from .connect_api import ConnectAPI
        w = self.window
        identity = (device, key)
        if identity in self._seen:
            old_action, old_target, result = self._seen[identity]
            return result if (action, target) == (old_action, old_target) else ConnectAPI.error(409, "key_conflict")
        if action == "cancel":
            if not w._extract_pending or not w.active_game_key or target != getattr(w, "_connect_operation_id", None):
                return ConnectAPI.error(404, "not_found")
            if not w.extract_worker or not w.extract_worker.isRunning():
                return ConnectAPI.error(409, "unsupported_operation")
            w._cancel_extraction()
            result = (202, {"operation_id": target})
            self._seen[identity] = (action, target, result)
            if len(self._seen) > 1024:
                self._seen.popitem(last=False)
            return result
        if action not in ("launch", "stop"):
            return ConnectAPI.error(409, "unsupported_operation")
        game_key = next((k for k, m in w.manifests.items() if self._id(k) == target and not m.get("error")), None)
        if game_key is None:
            return ConnectAPI.error(404, "not_found")
        if action == "stop":
            if w.active_game_key != game_key or not w.game_start_time:
                return ConnectAPI.error(409, "not_running")
            result = (202, {"game_id": target, "state": "stopping"})
            self._seen[identity] = (action, target, result)
            if len(self._seen) > 1024:
                self._seen.popitem(last=False)
            if not w.stop_game(key=game_key, confirm=False):
                self._seen.pop(identity, None)
                return ConnectAPI.error(409, "stop_failed")
            return result
        if w._extract_pending or w.active_game_key or getattr(w, "_profile_change", None):
            return ConnectAPI.error(409, "launcher_busy")
        result = (202, {"operation_id": uuid.uuid4().hex})
        self._seen[identity] = (action, target, result)
        if len(self._seen) > 1024:
            self._seen.popitem(last=False)
        # Existing launch path owns validation and process lifecycle.
        w.play_by_key(game_key, operation_id=result[1]["operation_id"])
        return result
