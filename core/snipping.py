from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QRect, QUrl
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer

from gui import config, paths

NAME = "screenshot"
HELP_TESSERACT = "https://github.com/UB-Mannheim/tesseract/wiki"
STAMP = "%Y-%m-%d_%H-%M-%S_"

_player = None
_audio = None


def option(name: str) -> dict:
    options = config.value(config.read(NAME), "SCREENSHOT", "OPTIONS", default={}) or {}
    return dict(options.get(name) or {})


def full_screen(name: str) -> bool:
    return bool(option(name).get("full_screen", False))


def _file_of(mode: str):
    return ("tesseract", "TESSERACT") if mode == "tesseract" else (NAME, "SCREENSHOT")


def hide_gui(mode: str = "screenshot") -> bool:
    name, section = _file_of(mode)
    return bool(config.value(config.read(name), section, "hide_gui", default=True))


def grab_screen():
    screen = QGuiApplication.primaryScreen()
    return screen.grabWindow(0) if screen is not None else None


def piece(picture, area):
    scale = picture.devicePixelRatio()
    if scale == 1:
        return picture.copy(area)
    wide = QRect(round(area.x() * scale), round(area.y() * scale),
                 round(area.width() * scale), round(area.height() * scale))
    cut = picture.copy(wide)
    cut.setDevicePixelRatio(scale)
    return cut


def where(name: str) -> Path:
    values = option(name)
    folder = resolve(str(values.get("folder", "") or "."))
    tail = str(values.get("file_name", "") or ".png")
    return folder / (datetime.now().strftime(STAMP) + tail.lstrip("_ "))


def save(picture, name: str):
    target = where(name)
    if not target.parent.is_dir():
        return None
    picture.save(str(target))
    return target


def play_file(sound) -> None:
    global _player, _audio
    if _player is None:
        _player = QMediaPlayer()
        _audio = QAudioOutput()
        _player.setAudioOutput(_audio)
    _player.setSource(QUrl.fromLocalFile(str(sound)))
    _player.play()


def play(mode: str = "screenshot") -> None:
    name, section = _file_of(mode)
    data = config.read(name)
    if not config.value(data, section, "sound", "state", default=False):
        return
    sound = resolve(str(config.value(data, section, "sound", "file", default="")))
    if sound.is_file():
        play_file(sound)


def resolve(written: str) -> Path:
    path = Path(written.replace("\\", "/"))
    return path if path.is_absolute() else paths.ROOT / path
