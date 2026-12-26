import os
import threading
import time
from datetime import datetime
from pathlib import Path

import keyboard
import pynput
import pyperclip
from PyQt6.QtCore import QObject, pyqtSignal

from core import encryption
from gui import config, paths

NAME = "key_mapper"

MOUSE_SHORT, MOUSE_LONG = 0.2, 1.0
EMPTY_CLIPBOARD = "KM_MODULE_NO_TEXT_IN_CLIPBOARD"
FAILED = "KM_MODULE_DECRYPT_FAILED"
NO_FILE = "KM_MODULE_FILE_NOT_FOUND"
BAD_FILE = "KM_MODULE_FILE_NOT_READABLE"
BAD_SHORTCUT = "KM_MODULE_SHORTCUT_FAILED"
ERRORS = (EMPTY_CLIPBOARD, FAILED, NO_FILE, BAD_FILE, BAD_SHORTCUT)


def _function_keys() -> dict:
    return {getattr(pynput.keyboard.Key, f"f{n}"): f"f{n}" for n in range(1, 13)}


class KeyMapper(QObject):
    play = pyqtSignal(str)
    tool = pyqtSignal(str, str)
    finished = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.running = False
        self.data = {}
        self.group = ""
        self.password = ""

        self._alt = False
        self._writing = False
        self._stop_writing = False
        self._wait = threading.Event()
        self._last_click = 0.0
        self._release = None
        self._press = None
        self._mouse = None
        self._keys = _function_keys()

    def start(self, password="") -> bool:
        if self.running:
            return False
        self.password = password
        self.data = self._decrypted(config.read(NAME))
        self.group = config.value(self.data, "MAIN", "mapping", "group", default="")
        if self.group not in (self.data.get("GROUPS") or {}):
            return False
        self.stop_key = str(config.value(self.data, "MAIN", "shortcuts", "stop",
                                         default="alt+f3")).split("+")[-1].lower()
        self.running = True

        self._release = pynput.keyboard.Listener(on_release=self._on_release)
        self._release.start()
        self._press = pynput.keyboard.Listener(on_press=self._on_press)
        self._press.start()
        threading.Thread(target=self._watch_mouse, daemon=True).start()
        return True

    def stop(self, by_key=False):
        if not self.running:
            return
        self.running = False
        for listener in (self._release, self._press, self._mouse):
            if listener is not None:
                listener.stop()
        self._release = self._press = self._mouse = None
        self.password = ""
        self.data = {}
        if by_key:
            self._sound("stop")
            self.finished.emit()

    def load_group(self, name) -> bool:
        if name not in (self.data.get("GROUPS") or {}):
            return False
        self.group = name
        return True

    def _bindings(self, section) -> dict:
        return (self.data.get("GROUPS", {}).get(self.group, {}).get(section) or {})

    def _delays(self):
        delay = self.data["GROUPS"][self.group].get("delay") or {}
        char = delay.get("character") or {}
        line = delay.get("line") or {}
        unit = lambda kind: 0.001 if kind.get("type") == "ms" else 1
        return (char.get("time", 0) * unit(char), line.get("time", 0) * unit(line),
                bool(delay.get("fast", False)))

    def _on_release(self, key):
        if key == pynput.keyboard.Key.alt_l:
            self._alt = False

    def _on_press(self, key):
        if key == pynput.keyboard.Key.alt_l:
            self._alt = True
            return
        if not self._alt:
            return
        name = self._keys.get(key) if isinstance(key, pynput.keyboard.Key) else key.char
        if not name:
            return
        if name == self.stop_key:
            self.stop(by_key=True)
        else:
            self._press_key(name)

    def _press_key(self, name):
        for shortcut, binding in self._bindings("keyboard").items():
            if name == str(shortcut).split("+")[-1]:
                self._run(binding, shortcut)
                return

    def _watch_mouse(self):
        with pynput.mouse.Listener(on_click=self._on_click) as listener:
            self._mouse = listener
            listener.join()

    def _on_click(self, x, y, button, pressed):
        try:
            if button == pynput.mouse.Button.left and pressed and self._writing:
                self._stop_writing = True
                self._wait.set()
            elif button == pynput.mouse.Button.middle and pressed:
                self._last_click = time.time()
            elif button == pynput.mouse.Button.middle and not pressed:
                self._middle_click()
            elif button == pynput.mouse.Button.x1 and pressed:
                self._run(self._bindings("mouse").get("x1"), "x1")
            elif button == pynput.mouse.Button.x2 and pressed:
                self._run(self._bindings("mouse").get("x2"), "x2")
        except TypeError:
            pass

    def _middle_click(self):
        held = time.time() - self._last_click
        if held <= MOUSE_SHORT:
            name = "mb3"
        elif held <= MOUSE_LONG:
            name = "mb3_1"
        else:
            name = "mb3_2"
        self._run(self._bindings("mouse").get(name), name)

    def _run(self, binding, shortcut):
        if not self.running:
            return
        try:
            self._perform(binding, shortcut)
        except Exception:
            pass

    def _perform(self, binding, shortcut):
        if self._alt:
            keyboard.release("alt")
            self._alt = False
        if isinstance(binding, str):
            self._sound("text" if binding else "none")
            self._write(binding)
            return
        if not isinstance(binding, dict) or not binding:
            self._sound("none")
            return

        command = binding.get("cmd", "")
        if not command:
            self._sound("none")
            return
        self._sound(command)
        if command in ("text", "decrypt"):
            self._write(str(binding.get("str", "")))
        elif command == "load":
            self._write(self._file_text(binding.get("file", "")))
        elif command == "clipboard":
            self._write(pyperclip.paste() or EMPTY_CLIPBOARD)
        elif command in ("screenshot", "tesseract"):
            self.tool.emit(command, str(binding.get("option", "") or "DEFAULT"))
        elif command == "clock":
            keyboard.write(datetime.now().strftime(
                str(binding.get("format", "%Y-%m-%d"))))
        elif command == "start":
            self._open(binding.get("file", ""))
        elif command == "shortcut":
            try:
                keyboard.press_and_release(str(binding.get("shortcut", "")))
            except Exception:
                keyboard.write(BAD_SHORTCUT)

    def _write(self, text):
        if not text:
            return
        if text in ERRORS:
            keyboard.write(text)
            return
        char_delay, line_delay, fast = self._delays()
        if fast:
            keyboard.write(text)
            return
        self._writing = True
        for letter in text:
            if self._stop_writing:
                break
            keyboard.write(letter)
            self._wait.wait(line_delay if letter == "\n" else char_delay)
        self._writing = False
        self._stop_writing = False
        self._wait.clear()

    def _file_text(self, written) -> str:
        path = self._resolve(written)
        if not path.is_file():
            return NO_FILE
        try:
            return path.read_text(encoding="utf-8") or ""
        except Exception:
            return BAD_FILE

    def _open(self, written):
        path = self._resolve(written)
        if path.exists():
            os.startfile(str(path)) if hasattr(os, "startfile") else None

    @staticmethod
    def _resolve(written):
        path = Path(str(written).replace("\\", "/"))
        return path if path.is_absolute() else paths.ROOT / path

    def _decrypted(self, data):
        for group in (data.get("GROUPS") or {}).values():
            for section in ("mouse", "keyboard"):
                for key, binding in (group.get(section) or {}).items():
                    if isinstance(binding, dict) and binding.get("cmd") == "decrypt":
                        binding["str"] = self._plain(str(binding.get("str", "")))
        return data

    def _plain(self, token) -> str:
        try:
            return encryption.decrypt(token, self.password)
        except ValueError:
            return FAILED

    def _sound(self, name):
        data = self.data or config.read(NAME)
        if not config.value(data, "MAIN", "sound", "state", default=False):
            return
        folder = str(config.value(data, "MAIN", "sound", "set", default="default"))
        sound = paths.SOUNDS_DIR / folder / f"{name}.mp3"
        if sound.is_file():
            self.play.emit(str(sound))
