"""One-click Python runner for VS Code (press the Run button on this file)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def main() -> None:
    project_dir = Path(__file__).resolve().parent
    app_file = project_dir / "app.py"
    venv_python = project_dir / ".venv" / "Scripts" / "python.exe"
    python_exe = str(venv_python) if venv_python.exists() else sys.executable

    print("Starting NEXATHLETE AI...")
    print(f"Python: {python_exe}")
    print(f"App:    {app_file}")
    print("Open http://localhost:8501 in your browser.\n")

    cmd = [python_exe, "-m", "streamlit", "run", str(app_file)]
    subprocess.run(cmd, cwd=str(project_dir), check=False)


if __name__ == "__main__":
    main()
