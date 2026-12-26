import random
import threading as th
import time
from datetime import datetime
from pathlib import Path

import keyboard
import pyautogui
import pygetwindow
import pynput
from PyQt6.QtCore import QObject, pyqtSignal

from gui import config, paths

NAME = "anti_idle"
NO_FILE = "AI_MODULE_FILE_NOT_FOUND"
BAD_FILE = "AI_MODULE_FILE_NOT_READABLE"
BAD_SHORTCUT = "AI_MODULE_SHORTCUT_FAILED"
ERRORS = (NO_FILE, BAD_FILE, BAD_SHORTCUT)


def _commands(written) -> list:
    if isinstance(written, dict):
        return [dict(written[key]) if isinstance(written[key], dict)
                else {"cmd": "text", "str": str(written[key])}
                for key in sorted(written, key=lambda k: int(k))]
    return [{"cmd": "text", "str": str(x)} for x in (written or [])]
HIDDEN_CHRS = ("\u200b\u200c\u200d\u200e\u200f\u202a\u202b\u202c\u202d\u202e"
               "\u2060\u2061\u2062\u2063\u2064\u2066\u2067\u2068\u2069"
               "\u206a\u206b\u206c\u206d\uFEFF")
pyautogui.FAILSAFE = False


class AntiIdle(QObject):
    play = pyqtSignal(str)
    state = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.ai_config = {}

        self.status = "close"
        self.wait_event_focus = th.Event()
        self.focus = False
        self.wait_event_stop = th.Event()
        self.wait_event_start = th.Event()
        self.wait_event_element = th.Event()
        self.wait_event_rt = th.Event()

        self.keyboard_monitoring_variable = th.Event()
        self.emulated_user_input_variable = th.Event()
        self.alt_pressed = False

        self.dic_fx_keys = {getattr(pynput.keyboard.Key, f"f{n}"): f"f{n}"
                            for n in range(1, 13)}

    def _times(self):
        repeat_delay = self._delay(0)
        char_line_elem_delay = self._delay(1)

        self.ct = self.ai_config["INPUT"]["delay"]["character"]["time"] * char_line_elem_delay[0]
        self.lt = self.ai_config["INPUT"]["delay"]["line"]["time"] * char_line_elem_delay[1]
        self.et = self.ai_config["INPUT"]["delay"]["element"]["time"] * char_line_elem_delay[2]

        self.rt = self.ai_config["MAIN"]["repeat"]["time"] * repeat_delay

    def _delay(self, mode):
        if mode == 0:
            n = 60 if self.ai_config["MAIN"]["repeat"]["type"] == "min" else 1
            return n
        c = 0.001 if self.ai_config["INPUT"]["delay"]["character"]["type"] == "ms" else 1
        l = 0.001 if self.ai_config["INPUT"]["delay"]["line"]["type"] == "ms" else 1
        e = 0.001 if self.ai_config["INPUT"]["delay"]["element"]["type"] == "ms" else 1
        return c, l, e

    def _send_sound(self, name):
        if not self.ai_config["MAIN"]["sound"]["state"]:
            return
        folder = str(self.ai_config["MAIN"]["sound"].get("set", "default"))
        sound = paths.SOUNDS_DIR / folder / f"{name}.mp3"
        if sound.is_file():
            self.play.emit(str(sound))

    def start(self) -> bool:
        if self.status != "close":
            return False
        self.ai_config = config.read(NAME)
        if not self.ai_config.get("INPUT") or not self.ai_config.get("MAIN"):
            return False
        self.emulated_user_input_variable.set()
        self.x_max, self.y_max = self._screen_corners_coordinates()
        self._times()

        self.start_stop_value = self.ai_config["MAIN"]["shortcuts"]["resume/pause"].split("+")[1].lower()
        self.close_value = self.ai_config["MAIN"]["shortcuts"]["stop"].split("+")[1].lower()
        self._start()

        self.on_release_listener = pynput.keyboard.Listener(on_release=self._keyboard_monitoring_1)
        self.on_release_listener.start()
        self.on_press_listener = pynput.keyboard.Listener(on_press=self._keyboard_monitoring_2)
        self.on_press_listener.start()

        self.t1 = th.Thread(target=self._focus_status, daemon=True)
        self.t1.start()

        self.t2 = th.Thread(target=self._emulated_user_input, daemon=True)
        self.t2.start()
        return True

    def _start(self, via_keyboard=False):
        self.wait_event_element.clear()
        self.wait_event_stop.set()
        self.wait_event_start.clear()

        self.wait_event_rt.clear()
        self.keyboard_monitoring_variable.set()

        if self.status == "stop":
            if via_keyboard:
                self._send_sound("start")
            self.state.emit("running")

        self.status = "start"

    def _stop(self, via_keyboard=False):
        self.wait_event_stop.clear()
        self.wait_event_start.set()

        self.wait_event_rt.set()
        self.keyboard_monitoring_variable.clear()
        if via_keyboard:
            self._send_sound("pause")
        self.state.emit("paused")

        self.status = "stop"

    def close(self, via_keyboard=False):
        if self.status == "close":
            return
        self.on_release_listener.stop()
        self.on_press_listener.stop()

        self.wait_event_element.set()
        self.keyboard_monitoring_variable.set()
        self.emulated_user_input_variable.clear()
        self.wait_event_stop.set()
        self.wait_event_rt.set()
        self.status = "close"
        if via_keyboard:
            self._send_sound("stop")
            self.state.emit("stopped")
        self.wait_event_focus.set()

    def resume(self):
        if self.status == "stop":
            self._start()

    def pause(self):
        if self.status == "start":
            self._stop()

    def _keyboard_monitoring_1(self, key):
        if key == pynput.keyboard.Key.alt_l:
            self.alt_pressed = False

    def _keyboard_monitoring_2(self, key):
        if key == pynput.keyboard.Key.alt_l:
            self.alt_pressed = True
            return
        if not self.alt_pressed:
            return
        if isinstance(key, pynput.keyboard.Key):
            name = self.dic_fx_keys.get(key)
        else:
            name = getattr(key, "char", None)
        if name not in (self.start_stop_value, self.close_value):
            return
        keyboard.release("alt")
        self.alt_pressed = False
        if name == self.start_stop_value:
            if self.keyboard_monitoring_variable.is_set():
                self._stop(via_keyboard=True)
            else:
                self._start(via_keyboard=True)
        else:
            self.close(via_keyboard=True)

    def _screen_corners_coordinates(self):
        screen_width, screen_height = pyautogui.size()
        return screen_width, screen_height

    def new_coordinates(self, delta):
        coordinates = pyautogui.position()
        x = coordinates[0] + random.randrange(-delta, delta)
        y = coordinates[1] + random.randrange(-delta, delta)
        if x < 0:
            x = delta
        elif x > self.x_max:
            x = self.x_max - delta
        if y < 0:
            y = delta
        elif y > self.y_max:
            y = self.y_max - delta
        return x, y

    def _remove_invisible_characters(self, string):
        return string.translate(str.maketrans("", "", HIDDEN_CHRS))

    def _right_window(self, ls):
        active_window = pygetwindow.getActiveWindow()
        for name in ls:
            if active_window:
                all_name = active_window.title
                win_name = self._remove_invisible_characters(all_name.split(" - ")[-1])
                if self.ai_config["MAIN"]["focus"]["window_title_check"] == "name":
                    if name == win_name:
                        return True
                else:
                    if name in all_name:
                        return True
        return False

    def _focus_status(self):
        if not self.ai_config["MAIN"]["focus"]["window_titles"]:
            self.wait_event_focus.set()
            self.focus = True
        else:
            while self.status != "close":
                if self._right_window(self.ai_config["MAIN"]["focus"]["window_titles"]):
                    self.wait_event_focus.set()
                    self.focus = True

                    self.wait_event_element.clear()
                    self.wait_event_rt.clear()
                else:
                    self.wait_event_focus.clear()
                    self.focus = False

                    self.wait_event_element.set()
                    self.wait_event_rt.set()

                self.wait_event_stop.wait()
                time.sleep(0.2)

    def _action(self):
        self.wait_event_focus.wait()
        commands = _commands(self.ai_config["INPUT"]["send"])
        elements = len(commands)
        for i, binding in enumerate(commands, start=1):
            cmd = str(binding.get("cmd", "") or "")
            if not cmd:
                pass
            elif cmd == "text":
                if not self._write(str(binding.get("str", "") or "")):
                    return
            elif cmd == "load":
                if not self._write(self._file_text(binding.get("file", ""))):
                    return
            else:
                self.wait_event_stop.wait()
                if self.status == "close":
                    return
                if not self.focus:
                    return
                if cmd == "mouse":
                    pyautogui.moveTo(self.new_coordinates(500), duration=0.5,
                                     tween=pyautogui.easeInOutQuad)
                elif cmd == "clock":
                    keyboard.write(datetime.now().strftime(
                        str(binding.get("format", "%H:%M:%S"))))
                elif cmd == "shortcut":
                    try:
                        keyboard.press_and_release(str(binding.get("shortcut", "")))
                    except Exception:
                        keyboard.write(BAD_SHORTCUT)

            if self.focus and elements - i > 0:
                self.wait_event_element.wait(self.et)
            else:
                return

    def _write(self, text) -> bool:
        if text in ERRORS:
            keyboard.write(text)
            return True
        for char in text:
            delay = self.lt if char == "\n" else self.ct
            self.wait_event_stop.wait()
            if self.status == "close":
                return False
            if not self.focus:
                return False
            keyboard.write(char)
            self.wait_event_start.wait(delay)
        return True

    def _file_text(self, written) -> str:
        path = Path(str(written).replace("\\", "/"))
        path = path if path.is_absolute() else paths.ROOT / path
        if not path.is_file():
            return NO_FILE
        try:
            return path.read_text(encoding="utf-8") or ""
        except Exception:
            return BAD_FILE

    def _emulated_user_input(self):
        while self.emulated_user_input_variable.is_set():
            self._action()
            if not self.emulated_user_input_variable.is_set():
                break
            if self.focus:
                if self.ai_config["MAIN"]["repeat"]["random"]:
                    self.wait_event_rt.wait(random.randint(1, self.rt))
                else:
                    self.wait_event_rt.wait(self.rt)
