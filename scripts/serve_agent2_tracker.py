"""Local-only HTTP server launcher for standalone agent2-tracker (127.0.0.1:8092)."""

import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HOST = "127.0.0.1"
PORT = 8092
TRACKER_DIR = Path(__file__).resolve().parent.parent / "agent2-tracker"


def main() -> None:
    handler = partial(SimpleHTTPRequestHandler, directory=str(TRACKER_DIR))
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
