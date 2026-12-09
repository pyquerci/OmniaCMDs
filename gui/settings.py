from PyQt6.QtCore import QSettings

from gui import paths

APP_NAME = "OmniaCMDs"
APP_VERSION = "1.0.0"

DIR = paths.ROOT
SCREENSHOTS = paths.SCREENSHOT_DIR
FILE = paths.SETTINGS_FILE
prepare = paths.prepare

TEMPLATE = paths.DEFAULTS_DIR / "app.ini"


def ensure() -> bool:
    paths.prepare()
    if FILE.is_file():
        probe = QSettings(str(FILE), QSettings.Format.IniFormat)
        if probe.status() == QSettings.Status.NoError and probe.allKeys():
            return False
    if not TEMPLATE.is_file():
        return False
    FILE.write_text(TEMPLATE.read_text(encoding="utf-8"), encoding="utf-8")
    return True


ensure()
_store = QSettings(str(FILE), QSettings.Format.IniFormat)


def read(key: str, default=None):
    return _store.value(key, default)


def read_bool(key: str, default: bool = True) -> bool:
    value = _store.value(key, default)
    if isinstance(value, bool):
        return value
    return str(value).lower() in ("true", "1", "yes")


def read_int(key: str, default: int) -> int:
    try:
        return int(_store.value(key, default))
    except (TypeError, ValueError):
        return default


def write(key: str, value) -> None:
    _store.setValue(key, value)
    _store.sync()
