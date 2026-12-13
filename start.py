import os
import sys
import subprocess
import time
import webbrowser
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
FRONTEND_DIR = ROOT_DIR / "frontend"


def load_env(env_path: Path) -> None:
    """Load key=value pairs from a .env file into os.environ if not already set."""
    if not env_path.is_file():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()

        if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
            value = value[1:-1]
        elif "#" in value:
            value = value.split("#", 1)[0].strip()

        if key:
            os.environ.setdefault(key, value)


load_env(ROOT_DIR / ".env")

def main():
    print("Launching GraphRAG Backend and Frontend...")

    backend = subprocess.Popen(
        ["uv", "run", "uvicorn", "server.main:app", "--reload", "--port", "8000"],
        cwd=str(BACKEND_DIR),
        env=os.environ.copy()  # Passes GEMINI_API_KEY to uvicorn
    )

    frontend = subprocess.Popen(
        [sys.executable, "-m", "http.server", "3000", "--directory", str(FRONTEND_DIR)],
        cwd=str(ROOT_DIR)
    )

    print("Waiting for backend models to load...")
    import urllib.request
    while True:
        try:
            with urllib.request.urlopen("http://localhost:8000/status", timeout=1):
                break
        except Exception:
            time.sleep(0.5)
            
    webbrowser.open("http://localhost:3000")

    print("\nRunning at http://localhost:3000. Press Ctrl+C to terminate.")
    try:
        backend.wait()
        frontend.wait()
    except KeyboardInterrupt:
        backend.terminate()
        frontend.terminate()

if __name__ == "__main__":
    main()