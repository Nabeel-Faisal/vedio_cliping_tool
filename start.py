"""Single-file launcher — starts both backend (port 8000) and frontend (port 3000)."""

import os
import subprocess
import sys
import time
import signal
import threading

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")

procs: list[subprocess.Popen] = []


def _stream(proc: subprocess.Popen, prefix: str) -> None:
    """Forward process stdout to the terminal with a prefix label."""
    for line in proc.stdout:
        print(f"[{prefix}] {line}", end="")


def _shutdown(sig, frame) -> None:
    print("\n\nShutting down…")
    for p in procs:
        try:
            p.terminate()
        except Exception:
            pass
    sys.exit(0)


signal.signal(signal.SIGINT, _shutdown)
signal.signal(signal.SIGTERM, _shutdown)


def main() -> None:
    print("\n" + "=" * 60)
    print("  Universal Video Highlight Generator")
    print("=" * 60)

    env = os.environ.copy()
    env["PYTHONPATH"] = BASE_DIR

    print("\n[1/2] Starting FastAPI backend on http://localhost:8000 …")
    backend = subprocess.Popen(
        [
            sys.executable, "-m", "uvicorn",
            "api.main:app",
            "--host", "0.0.0.0",
            "--port", "8000",
            "--reload",
        ],
        cwd=BASE_DIR,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    procs.append(backend)
    threading.Thread(target=_stream, args=(backend, "API"), daemon=True).start()

    time.sleep(2)

    print("[2/2] Starting React frontend on http://localhost:3000 …")
    npm_cmd = "npm.cmd" if sys.platform == "win32" else "npm"
    frontend = subprocess.Popen(
        [npm_cmd, "start"],
        cwd=FRONTEND_DIR,
        env={**env, "BROWSER": "none"},
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    procs.append(frontend)
    threading.Thread(target=_stream, args=(frontend, "UI"), daemon=True).start()

    time.sleep(3)
    print("\n" + "=" * 60)
    print("  App is starting up!")
    print()
    print("  Frontend:  http://localhost:3000")
    print("  Backend:   http://localhost:8000")
    print("  API Docs:  http://localhost:8000/docs")
    print()
    print("  Press Ctrl+C to stop both servers.")
    print("=" * 60 + "\n")

    warned = set()
    while True:
        for i, p in enumerate(procs):
            if p.poll() is not None and i not in warned:
                name = "API" if i == 0 else "UI"
                print(f"\n[WARNING] {name} process exited (code {p.returncode}). Check logs above.")
                warned.add(i)
        if len(warned) == len(procs):
            print("\n[ERROR] Both processes stopped. Exiting.")
            break
        time.sleep(5)


if __name__ == "__main__":
    main()
