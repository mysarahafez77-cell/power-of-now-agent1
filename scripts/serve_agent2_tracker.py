"""Local-only HTTP server launcher for standalone agent2-tracker (127.0.0.1:8092)."""

import sys
import webbrowser
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from _secure_http import HardenedStaticHandler  # noqa: E402

HOST = "127.0.0.1"
PORT = 8092
TRACKER_DIR = Path(__file__).resolve().parent.parent / "agent2-tracker"


def main() -> None:
    handler = partial(HardenedStaticHandler, directory=str(TRACKER_DIR))
    server = ThreadingHTTPServer((HOST, PORT), handler)
    url = f"http://{HOST}:{PORT}/"
    print(f"Power of Now OS — Agent 2 Tracker (standalone) running at {url} (Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping agent2-tracker server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
