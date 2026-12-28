"""Local-only HTTP server & auto-sync launcher for standalone pon-hub (127.0.0.1:8090)."""

import sys
import webbrowser
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from _secure_http import HardenedStaticHandler  # noqa: E402
from sync_pon_hub import sync_pon_hub  # noqa: E402

HOST = "127.0.0.1"
PORT = 8090
PON_HUB_DIR = _SCRIPT_DIR.parent / "pon-hub"


def main() -> None:
    sync_pon_hub()
    handler = partial(HardenedStaticHandler, directory=str(PON_HUB_DIR))
    server = ThreadingHTTPServer((HOST, PORT), handler)
    url = f"http://{HOST}:{PORT}/"
    print(f"Power of Now OS — pon-hub (standalone) running at {url} (Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping pon-hub server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
