"""Start the FluxCore page with: python -m webapp"""
import argparse
import os
import webbrowser

# These grids are too small to share between threads: handing out the work takes
# longer than doing it. This must be set before NumPy is loaded.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from .server import HOST, create_server


def main():
    parser = argparse.ArgumentParser(description="FluxCore in your browser")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--no-browser", action="store_true",
                        help="do not open the browser automatically")
    options = parser.parse_args()
    try:
        server = create_server(options.port)
    except OSError:
        parser.exit(1, f"Port {options.port} is in use. Try: python -m webapp --port 8010\n")
    address = f"http://{HOST}:{server.server_port}"
    print(f"FluxCore is running at {address}\nPress Ctrl+C to stop.", flush=True)
    if not options.no_browser:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        for simulation, _ in server.simulators.values():
            simulation.stop()
        server.cad.stop()
        server.server_close()


if __name__ == "__main__":
    main()
