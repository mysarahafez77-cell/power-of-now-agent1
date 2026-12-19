"""Local-only HTTP server & auto-sync launcher for pon-hub & pon-academy (127.0.0.1:8090)."""

import sys
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from sync_pon_hub import sync_pon_hub  # noqa: E402

HOST = "127.0.0.1"
PORT = 8090
REPO_ROOT = _SCRIPT_DIR.parent


class PonHubHandler(SimpleHTTPRequestHandler):
    """Serve repo root so /pon-hub/ and /pon-academy/ share relative links seamlessly."""

    def do_GET(self) -> None:  # noqa: N802
        clean = self.path.split("?", 1)[0]
        if clean in ("/", "/index.html"):
            self.send_response(302)
            self.send_header("Location", "/pon-hub/index.html")
            self.end_headers()
            return
        super().do_GET()


def main() -> None:
    sync_pon_hub()
    handler = partial(PonHubHandler, directory=str(REPO_ROOT))
    server = ThreadingHTTPServer((HOST, PORT), handler)
    url = f"http://{HOST}:{PORT}/pon-hub/index.html"
    print(f"Power of Now OS — pon-hub running at {url} (Ctrl+C to stop)")
    print(f"Power of Now OS — pon-academy running at http://{HOST}:{PORT}/pon-academy/index.html")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping pon-hub server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
