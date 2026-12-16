"""Local-only HTTP server for Power of Now OS Dashboard (127.0.0.1:8080)."""

import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HOST = "127.0.0.1"
PORT = 8080
DASHBOARD_DIR = Path(__file__).resolve().parent.parent / "dashboard"


def main() -> None:
    handler = partial(SimpleHTTPRequestHandler, directory=str(DASHBOARD_DIR))
    server = ThreadingHTTPServer((HOST, PORT), handler)
    url = f"http://{HOST}:{PORT}/"
    print(f"Power of Now OS Local Dashboard running at {url} (Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping local dashboard server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
