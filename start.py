import os
import sys
import subprocess
import time
import webbrowser
from pathlib import Path

# Inject API key directly into the process environment
os.environ["GEMINI_API_KEY"] = ""

ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
FRONTEND_DIR = ROOT_DIR / "frontend"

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

    time.sleep(2)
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