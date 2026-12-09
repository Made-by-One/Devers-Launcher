"""Connect API v1 routing; transport and Qt integration are separate."""
import re
from .connect_auth import PairingStore


class ConnectAPI:
    def __init__(self, instance_id, backend, pairing=None):
        self.instance_id = instance_id
        self.backend = backend
        self.pairing = pairing or PairingStore()

    @staticmethod
    def error(status, code):
        return status, {"error": {"code": code, "message": code.replace("_", " ")}}

    def dispatch(self, method, path, body=None, token=None, idempotency_key=None):
        body = {} if body is None else body
        if not isinstance(body, dict):
            return self.error(400, "invalid_body")
        if method == "GET" and path == "/api/v1/info":
            return 200, {"product": "launcher", "api_version": 1,
                         "instance_id": self.instance_id,
                         "capabilities": list(self.backend.capabilities)}
        if method == "POST" and path == "/api/v1/pair":
            result = self.pairing.request(body.get("secret"), body.get("device_name"))
            if result is None:
                return self.error(403, "pairing_rejected")
            request_id, polling = result
            self.backend.request_approval(request_id, body["device_name"].strip())
            return 202, {"polling_secret": polling}
        if method == "POST" and path == "/api/v1/pair/status":
            result = self.pairing.exchange(body.get("polling_secret"))
            if result is None:
                return 202, {"state": "pending"}
            device_id, credential = result
            return 200, {"device_id": device_id, "token": credential}
        device = self.pairing.authenticate(token)
        if device is None:
            return self.error(401, "unauthorized")
        if method == "POST" and path == "/api/v1/devices/self/revoke":
            if body:
                return self.error(400, "invalid_body")
            self.pairing.revoke(device)
            return 200, {"revoked": True}
        if method == "GET" and path == "/api/v1/games":
            return 200, {"games": self.backend.games()}
        favorite_match = re.fullmatch(r"/api/v1/games/([A-Za-z0-9_-]{1,128})/favorite", path)
        if method == "POST" and favorite_match:
            if set(body) != {"favorite"} or not isinstance(body.get("favorite"), bool):
                return self.error(400, "invalid_body")
            handler = getattr(self.backend, "set_favorite", None)
            if handler is None:
                return self.error(409, "unsupported_operation")
            return handler(device, favorite_match.group(1), body["favorite"])
        if method == "GET" and path == "/api/v1/events":
            return 200, {"events": getattr(self.backend, "events", lambda: [])()}
        if method == "GET" and path == "/api/v1/operations":
            return 200, {"operations": self.backend.operations()}
        cover_match = re.fullmatch(r"/api/v1/games/([A-Za-z0-9_-]{1,128})/cover", path)
        if method == "GET" and cover_match:
            cover = getattr(self.backend, "cover", lambda _: None)(cover_match.group(1))
            return (200, cover) if cover is not None else self.error(404, "not_found")
        match = re.fullmatch(r"/api/v1/games/([A-Za-z0-9_-]{1,128})(/launch)?", path)
        if match:
            game_id, action = match.groups()
            if method == "GET" and action is None:
                game = self.backend.game(game_id)
                return (200, game) if game is not None else self.error(404, "not_found")
            if method == "POST" and action:
                return self._command(device, "launch", game_id, idempotency_key, body)
        stop_match = re.fullmatch(r"/api/v1/games/([A-Za-z0-9_-]{1,128})/stop", path)
        if method == "POST" and stop_match:
            return self._command(device, "stop", stop_match.group(1), idempotency_key, body)
        match = re.fullmatch(r"/api/v1/operations/([A-Za-z0-9_-]{1,128})/cancel", path)
        if method == "POST" and match:
            return self._command(device, "cancel", match.group(1), idempotency_key, body)
        return self.error(404, "not_found")

    def _command(self, device, action, target, key, body):
        if body or not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", key):
            return self.error(400, "invalid_command")
        # Backend must atomically deduplicate, authorize and dispatch on Qt's
        # main thread. It returns a status and a JSON-compatible result.
        return self.backend.command(device, action, target, key)
