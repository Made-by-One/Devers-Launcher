"""Explicitly started HTTPS transport. No plaintext fallback."""

DEFAULT_CONNECT_PORT = 52100
import ipaddress
import json
import ssl
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class ConnectServer:
    def __init__(self, api, host, port, certfile, keyfile):
        address = ipaddress.IPv4Address(host)
        if not (address.is_private or address.is_loopback) or address.is_unspecified or address.is_multicast:
            raise ValueError("Select a private IPv4 interface")
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(certfile, keyfile)

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def setup(self):
                self.request.settimeout(5)
                super().setup()

            def do_GET(self):
                self.handle_api("GET")

            def do_POST(self):
                self.handle_api("POST")

            def handle_api(self, method):
                try:
                    body = None
                    if method == "POST":
                        if self.headers.get("Transfer-Encoding"):
                            raise ValueError("Unsupported encoding")
                        length = int(self.headers.get("Content-Length", "0"))
                        if not 0 <= length <= 8192:
                            raise ValueError("Invalid length")
                        body = json.loads(self.rfile.read(length)) if length else {}
                    auth = self.headers.get("Authorization", "")
                    token = auth[7:] if auth.startswith("Bearer ") else None
                    status, payload = api.dispatch(method, self.path, body, token,
                                                   self.headers.get("Idempotency-Key"))
                except (ValueError, UnicodeError):
                    status, payload = api.error(400, "invalid_request")
                except Exception:
                    status, payload = api.error(500, "internal_error")
                data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(data)
                self.close_connection = True

        class Server(ThreadingHTTPServer):
            daemon_threads = True
            def __init__(self, *args):
                self.slots = threading.BoundedSemaphore(16)
                super().__init__(*args)

            def process_request(self, request, address):
                if not self.slots.acquire(blocking=False):
                    self.shutdown_request(request)
                    return
                try:
                    super().process_request(request, address)
                except BaseException:
                    self.slots.release()
                    raise

            def process_request_thread(self, request, address):
                try:
                    request.settimeout(5)
                    with context.wrap_socket(request, server_side=True) as secure:
                        self.finish_request(secure, address)
                except (OSError, ssl.SSLError):
                    pass
                finally:
                    self.shutdown_request(request)
                    self.slots.release()

        self._server = Server((host, port), Handler)
        self._thread = None

    @property
    def address(self):
        return self._server.server_address

    def start(self):
        if self._thread is not None:
            raise RuntimeError("Already started")
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def close(self):
        if self._thread is not None:
            self._server.shutdown()
            self._thread.join()
            self._thread = None
        self._server.server_close()
