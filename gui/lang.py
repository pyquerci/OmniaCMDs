import json
from PyQt6.QtCore import QObject, pyqtSignal

from gui import paths

DIR = paths.LANGUAGES_DIR

TEMPLATE = paths.DEFAULTS_DIR / "en.json"


def ensure() -> bool:
    DIR.mkdir(parents=True, exist_ok=True)
    file = DIR / TEMPLATE.name
    if file.is_file():
        try:
            if isinstance(json.loads(file.read_text(encoding="utf-8")), dict):
                return False
        except (json.JSONDecodeError, OSError, ValueError):
            pass
    if not TEMPLATE.is_file():
        return False
    file.write_text(TEMPLATE.read_text(encoding="utf-8"), encoding="utf-8")
    return True


def _load() -> dict:
    languages = {}
    if DIR.is_dir():
        for file in sorted(DIR.glob("*.json")):
            try:
                data = json.loads(file.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError, ValueError):
                continue
            if isinstance(data, dict):
                name = data.pop("_name", file.stem.upper())
                languages[file.stem] = (name, data)
    return languages


ensure()
LANGUAGES = _load()


class _Tr(QObject):
    changed = pyqtSignal()

    def __init__(self):
        super().__init__()

        self.code = "en" if "en" in LANGUAGES else next(iter(LANGUAGES), "")

    def set_language(self, code: str):
        if code in LANGUAGES and code != self.code:
            self.code = code
            self.changed.emit()


tr = _Tr()


SITE = "https://omniacmds.querci.ovh"
SITE_LANGUAGES = ("en", "it", "es")


def site(page: str = "index") -> str:
    code = tr.code if tr.code in SITE_LANGUAGES else "en"
    return f"{SITE}/languages/{code}/{page}.html"


def t(key: str) -> str:
    for code in (tr.code, *LANGUAGES):
        item = LANGUAGES.get(code)
        if item and key in item[1]:
            return item[1][key]
    return key
