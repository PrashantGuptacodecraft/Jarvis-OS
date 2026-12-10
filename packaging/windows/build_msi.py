"""Run from the repository root in an isolated Windows build venv."""
from pathlib import Path
import sys

from cx_Freeze import Executable, setup


root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))
setup(
    name="JARVIS Desktop",
    version="0.3.0",
    executables=[Executable(
        str(root / "desktop.py"), base="gui", target_name="JARVIS.exe",
        shortcut_name="JARVIS Desktop", shortcut_dir="ProgramMenuFolder",
    )],
    options={
        "build_exe": {
            "packages": ["jarvis", "uvicorn", "anyio", "webview", "pythonnet", "clr_loader",
                         "pydantic", "PIL", "docx", "pypdf"],
            "include_files": [(str(root / "jarvis/static"), "lib/jarvis/static")],
            "excludes": ["tkinter", "unittest.test", "pytest", "PyQt5", "PyQt6", "PySide6"],
            "include_msvcr": True,
        },
        "bdist_msi": {
            "all_users": False,
            "upgrade_code": "{127F8A0A-9F5A-4C67-B37A-4220334C3883}",
            "initial_target_dir": r"[LocalAppDataFolder]Programs\JARVIS Desktop",
            "output_name": "JARVIS-Desktop-0.3.0-x64.msi",
        },
    },
)
