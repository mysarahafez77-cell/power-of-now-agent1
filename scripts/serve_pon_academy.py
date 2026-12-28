"""Local-only HTTP server & auto-sync launcher for standalone pon-academy (127.0.0.1:8091)."""

import sys
import webbrowser
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from _secure_http import HardenedStaticHandler  # noqa: E402
from sync_pon_academy import sync_pon_academy  # noqa: E402

HOST = "127.0.0.1"
PORT = 8091
PON_ACADEMY_DIR = _SCRIPT_DIR.parent / "pon-academy"


def main() -> None:
    sync_pon_academy()
    handler = partial(HardenedStaticHandler, directory=str(PON_ACADEMY_DIR))
    server = ThreadingHTTPServer((HOST, PORT), handler)
    url = f"http://{HOST}:{PORT}/"
    print(f"Power of Now OS — pon-academy (standalone) running at {url} (Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping pon-academy server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
