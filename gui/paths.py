import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    ROOT = Path(sys.executable).resolve().parent
else:
    ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = ROOT / "data"
LANGUAGES_DIR = DATA_DIR / "languages"
STYLE_DIR = DATA_DIR / "style"
ICONS_DIR = STYLE_DIR / "icons"
SOUNDS_DIR = STYLE_DIR / "sounds"
APP_ICON = ROOT / "icon.svg"

CONFIG_DIR = ROOT / "config"
SETTINGS_FILE = CONFIG_DIR / "app.ini"
DEFAULTS_DIR = Path(__file__).resolve().parent / "defaults"

TMP_DIR = DATA_DIR / "tmp"
SCREENSHOT_DIR = TMP_DIR / "screenshot"


def prepare() -> None:
    for folder in (CONFIG_DIR, SCREENSHOT_DIR):
        folder.mkdir(parents=True, exist_ok=True)


prepare()
