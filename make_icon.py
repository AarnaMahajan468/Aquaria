"""Render the existing pixel sprite into the Windows application icon."""
from pathlib import Path
from PySide6.QtWidgets import QApplication
from sprites import companion_icon

app = QApplication([])
path = Path(__file__).resolve().parent / "assets"
path.mkdir(exist_ok=True)
if not companion_icon().pixmap(64, 64).save(str(path / "aquaria.ico"), "ICO"):
    raise SystemExit("Could not write the application icon")
