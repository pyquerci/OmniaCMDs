import io

import pyperclip
import pytesseract
from PIL import Image
from PyQt6.QtCore import QBuffer, QIODevice

from core.snipping import resolve
from gui import config

NAME = "tesseract"
FAILED = "TESSERACT_COPY_FAILED"
NO_EXE = "TESSERACT_COPY_FAILED_EXE_NOT_FOUND"


def settings() -> dict:
    return dict(config.value(config.read(NAME), "TESSERACT", "config", default={}) or {})


def option(name: str) -> dict:
    options = config.value(config.read(NAME), "TESSERACT", "OPTIONS", default={}) or {}
    return dict(options.get(name) or {})


def read(picture, name: str) -> str:
    text = _read(picture)
    if text in (FAILED, NO_EXE):
        return text
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    return _fixed(lines[0] if len(lines) == 1 else text.strip(), name)


def to_clipboard(text: str) -> None:
    pyperclip.copy(text)


def _read(picture) -> str:
    values = settings()
    pytesseract.pytesseract.tesseract_cmd = str(resolve(values.get("exe", "")))
    try:
        text = pytesseract.image_to_string(_pillow(picture),
                                           lang=str(values.get("language", "eng")),
                                           config=str(values.get("command", "")))
        return text if text.strip() else FAILED
    except pytesseract.pytesseract.TesseractNotFoundError:
        return NO_EXE
    except Exception:
        return FAILED


def _fixed(text: str, name: str) -> str:
    values = option(name)
    if not values:
        return text
    for old, new in (values.get("replace") or []):
        text = text.replace(str(old), str(new))
    return f'{values.get("header", "") or ""}{text}{values.get("trail", "") or ""}'


def _pillow(picture):
    store = QBuffer()
    store.open(QIODevice.OpenModeFlag.WriteOnly)
    picture.save(store, "PNG")
    return Image.open(io.BytesIO(store.data().data()))
