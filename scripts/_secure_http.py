"""Hardened local-only static HTTP handler for Power of Now OS UI servers."""

from __future__ import annotations

from http.server import SimpleHTTPRequestHandler
from urllib.parse import unquote, urlsplit

DEFAULT_CSP = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline'; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com data:; "
    "img-src 'self' data: blob:; "
    "connect-src 'self' https://rgxpoeslvulyhrpztfwv.supabase.co; "
    "frame-ancestors 'none'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'"
)


def _is_blocked_path(raw_path: str) -> bool:
    """Reject dotfiles (.env, .git, etc.) and path traversal attempts."""
    decoded = unquote(urlsplit(raw_path).path or "/")
    if "\\" in decoded or "\x00" in decoded:
        return True
    parts = [p for p in decoded.split("/") if p]
    for part in parts:
        if part.startswith(".") or part == "..":
            return True
    return False


class HardenedStaticHandler(SimpleHTTPRequestHandler):
    """Static file handler blocking dotfiles, directory listings, and leaking headers."""

    server_version = "PoN-Local"
    sys_version = ""

    def end_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=(), usb=()")
        self.send_header("Content-Security-Policy", DEFAULT_CSP)
        super().end_headers()

    def send_error(self, code: int, message: str | None = None, explain: str | None = None) -> None:
        """Sanitize error responses so internal paths or details are never exposed."""
        safe_messages = {
            403: "Forbidden",
            404: "Not Found",
            400: "Bad Request",
        }
        body = safe_messages.get(code, "Error").encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_GET(self) -> None:
        if _is_blocked_path(self.path):
            self.send_error(404)
            return
        super().do_GET()

    def do_HEAD(self) -> None:
        if _is_blocked_path(self.path):
            self.send_error(404)
            return
        super().do_HEAD()

    def list_directory(self, path: str):
        self.send_error(403)
        return None
