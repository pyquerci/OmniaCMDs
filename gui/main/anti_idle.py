from copy import deepcopy

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QComboBox, QHBoxLayout, QVBoxLayout, QWidget

from gui import config, style
from gui.lang import t, tr
from gui.main.key_mapper import Binding
from gui.widgets import (PICKER_WIDTH, REMOVE_COLUMN, UNIT_WIDTH, Banner,
                         EditableList, FileBar, Group, Line, Pair, RowList,
                         SettingRow, SpinBox, Switch, alt_key, label,
                         remove_button, steady)


def _top_bar(locked, changes) -> QWidget:
    box = QWidget()
    column = QVBoxLayout(box)
    column.setContentsMargins(0, 0, 0, 0)
    column.setSpacing(12)
    box.bar = FileBar()
    column.addWidget(box.bar)
    column.addWidget(locked)
    column.addWidget(changes)
    return box

NAME = "anti_idle"


ESCAPES = {"\n": "\\n", "\t": "\\t", "\r": "\\r"}


def _to_display(text) -> str:
    text = str(text).replace("\\", "\\\\")
    for real, written in ESCAPES.items():
        text = text.replace(real, written)
    return text


def _to_real(text: str) -> str:
    result, i = [], 0
    while i < len(text):
        if text[i] == "\\" and i + 1 < len(text):
            following = text[i + 1]
            decoded = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\"}.get(following)
            if decoded is not None:
                result.append(decoded)
                i += 2
                continue
        result.append(text[i])
        i += 1
    return "".join(result)


TASTI = [f"f{n}" for n in range(1, 13)] + list("abcdefghijklmnopqrstuvwxyz0123456789")


def _unit(items) -> QComboBox:
    box = _combo(items)
    box.setFixedWidth(UNIT_WIDTH)
    return box


def _combo(items) -> QComboBox:
    from gui.widgets import ComboBox
    c = ComboBox()
    for text, dato in items:
        c.addItem(text, dato)
    c.setMinimumWidth(96)
    return c


def _number(massimo=100000) -> SpinBox:
    box = SpinBox()
    box.setRange(0, massimo)
    box.setFixedWidth(96)
    box.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    return box


AI_COMMANDS = ("text", "shortcut", "clock", "load", "mouse")


def _commands(written) -> list:
    if isinstance(written, dict):
        return [written[key] for key in sorted(written, key=lambda k: int(k))]
    return [{"cmd": "text", "str": str(x)} for x in (written or [])]


class CommandRow(Binding):
    changed = pyqtSignal()
    removed = pyqtSignal()

    def __init__(self):
        super().__init__(with_key=False, commands=AI_COMMANDS)
        self.btn_remove = remove_button()
        self.btn_remove.clicked.connect(self.removed)
        self.layout().addWidget(self.btn_remove)
        self.command.currentIndexChanged.connect(self.changed)
        self.command.activated.connect(self.changed)
        self.argument.textChanged.connect(self.changed)

    def set_value(self, value):
        self.set_binding(value)

    def value(self):
        return self.binding()


class AntiIdlePage(QWidget):
    saved = pyqtSignal()

    def __init__(self):
        super().__init__()
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(20)

        self.key_start = _combo([(k.upper(), k) for k in TASTI])
        self.key_close = _combo([(k.upper(), k) for k in TASTI])
        self.row_start = SettingRow(alt_key(self.key_start))
        self.row_close = SettingRow(alt_key(self.key_close))
        self.group_shortcuts = Group([self.row_start, self.row_close])

        self.interval = _number(86400)
        self.interval_unit = _unit([(t("ai.unit.sec"), "sec"), (t("ai.unit.min"), "min")])
        self.row_interval = SettingRow(Pair(self.interval, self.interval_unit))
        self.random_switch = Switch()
        self.row_random = SettingRow(self.random_switch)
        self.group_repeat = Group([self.row_interval, self.row_random])

        self.title_match = _combo([(t("ai.focus.name"), "name"),
                                        (t("ai.focus.include"), "include")])
        self.row_match = SettingRow(self.title_match)
        self.titles = EditableList(numbered=True)
        self.group_focus = Group([self.row_match, self.titles])

        self.sounds_switch = Switch()
        self.row_sounds = SettingRow(self.sounds_switch)
        self.sound_set = _combo([])
        self.sound_set.setFixedWidth(PICKER_WIDTH)
        self._fill_sound_sets()
        self.row_sound_set = SettingRow(self.sound_set)
        self.group_sound = Group([self.row_sounds, self.row_sound_set])

        self.send_list = RowList(CommandRow)
        self.group_send = Group([self._send_columns(), self.send_list],
                                lines=False)

        self.char_delay = _number()
        self.char_unit = _unit([(t("ai.unit.ms"), "ms"), (t("ai.unit.sec"), "sec")])
        self.line_delay = _number()
        self.line_unit = _unit([(t("ai.unit.ms"), "ms"), (t("ai.unit.sec"), "sec")])
        self.entry_delay = _number()
        self.entry_unit = _unit([(t("ai.unit.sec"), "sec"), (t("ai.unit.min"), "min")])
        self.row_char = SettingRow(Pair(self.char_delay, self.char_unit))
        self.row_line = SettingRow(Pair(self.line_delay, self.line_unit))
        self.row_entry = SettingRow(Pair(self.entry_delay, self.entry_unit))
        self.group_delay = Group([self.row_char, self.row_line, self.row_entry])

        self.locked = Banner("warning")
        self.locked.setVisible(False)
        self.changes = Banner("save")
        self.changes.setVisible(False)
        self.btn_save = self.changes.add_button()
        self.btn_save.clicked.connect(self.save)
        self.btn_restore = self.changes.add_button()
        self.btn_restore.clicked.connect(self.restore)
        self.top = _top_bar(self.locked, self.changes)

        self._groups = (self.group_shortcuts, self.group_repeat,
                        self.group_focus, self.group_sound,
                        self.group_send, self.group_delay)
        for group in self._groups:
            box.addWidget(group)

        box.addStretch(1)

        self._loading = False
        self._locked = False

        tr.changed.connect(self.retranslate)
        self.retranslate()
        self.load()
        self._watch()
        self._remember()

    def _send_columns(self) -> QWidget:
        head = QWidget()
        box = QHBoxLayout(head)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(8)
        self.col_command = label("", "Caption")
        self.col_command.setFixedWidth(130)
        self.col_option = label("", "Caption")
        box.addWidget(self.col_command)
        box.addWidget(self.col_option, 1)
        box.addSpacing(REMOVE_COLUMN)

        titled = QWidget()
        column = QVBoxLayout(titled)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(10)
        column.addWidget(head)
        column.addWidget(Line())
        return titled

    def load(self):
        self.top.bar.set_file(config.path(NAME))
        self._loading = True
        d = config.read(NAME)
        v = lambda *c, default=None: config.value(d, *c, default=default)

        self._select(self.key_start, self._key_of(v("MAIN", "shortcuts", "resume/pause",
                                                     default="alt+f1")))
        self._select(self.key_close, self._key_of(v("MAIN", "shortcuts", "stop",
                                                        default="alt+f2")))
        self.interval.setValue(int(v("MAIN", "repeat", "time", default=30)))
        self._select(self.interval_unit, v("MAIN", "repeat", "type", default="sec"))
        self.random_switch.setChecked(bool(v("MAIN", "repeat", "random", default=False)))

        self._select(self.title_match,
                     v("MAIN", "focus", "window_title_check", default="include"))
        self.titles.set_items(v("MAIN", "focus", "window_titles", default=[]))

        self.sounds_switch.setChecked(bool(v("MAIN", "sound", "state", default=False)))
        self._fill_sound_sets()
        self._select(self.sound_set, v("MAIN", "sound", "set", default="default"))

        self.send_list.set_values(_commands(v("INPUT", "send", default={})))
        for box, unita, key, fallback in (
                (self.char_delay, self.char_unit, "character", "ms"),
                (self.line_delay, self.line_unit, "line", "ms"),
                (self.entry_delay, self.entry_unit, "element", "sec")):
            box.setValue(int(v("INPUT", "delay", key, "time", default=0)))
            self._select(unita, v("INPUT", "delay", key, "type", default=fallback))

        self._loading = False

    def collect(self) -> dict:
        return {
            "MAIN": {
                "shortcuts": {
                    "resume/pause": f"alt+{self.key_start.currentData()}",
                    "stop": f"alt+{self.key_close.currentData()}",
                },
                "repeat": {
                    "type": self.interval_unit.currentData(),
                    "time": self.interval.value(),
                    "random": self.random_switch.isChecked(),
                },
                "focus": {
                    "window_title_check": self.title_match.currentData(),
                    "window_titles": self.titles.items(),
                },
                "sound": {
                    "state": self.sounds_switch.isChecked(),
                    "set": self.sound_set.currentData() or "default",
                },
            },
            "INPUT": {
                "send": {n: value for n, value in
                         enumerate([v for v in self.send_list.values() if v],
                                   start=1)},
                "delay": {
                    "character": {"type": self.char_unit.currentData(),
                                  "time": self.char_delay.value()},
                    "line": {"type": self.line_unit.currentData(),
                             "time": self.line_delay.value()},
                    "element": {"type": self.entry_unit.currentData(),
                                "time": self.entry_delay.value()},
                },
            },
        }

    def save(self):
        config.write(NAME, self.collect(), replace=(("INPUT", "send"),))
        self._remember()
        self.saved.emit()

    def restore(self):
        self.load()
        self._remember()

    def _remember(self):
        self._saved = deepcopy(self.collect())
        self.changes.setVisible(False)

    def show_locked(self, locked: bool):
        self.locked.setVisible(locked)
        self.locked.set_text(f"{t('mod.' + NAME)} \u2014 {t('set.locked')}")

    def set_locked(self, locked: bool):
        self._locked = locked
        for group in self._groups:
            group.setEnabled(not locked)

    def _watch(self):
        for combo in (self.key_start, self.key_close, self.interval_unit,
                        self.title_match, self.sound_set, self.char_unit,
                        self.line_unit, self.entry_unit):
            combo.currentIndexChanged.connect(self._changed)
        for box in (self.interval, self.char_delay,
                        self.line_delay, self.entry_delay):
            box.valueChanged.connect(self._changed)
        for switch in (self.random_switch, self.sounds_switch):
            switch.toggled.connect(self._changed)
        self.send_list.changed.connect(self._changed)
        for list_control in (self.titles,):
            list_control.changed.connect(self._changed)

    def _changed(self, *_):
        steady(self, lambda: self._apply_changed())

    def _apply_changed(self):
        if not self._loading and not self._locked:
            self.changes.setVisible(self.collect() != self._saved)

    def _fill_sound_sets(self):
        chosen = self.sound_set.currentData()
        self.sound_set.blockSignals(True)
        self.sound_set.clear()
        for name in style.available_sound_sets() or ["default"]:
            self.sound_set.addItem(name.replace("_", " ").title(), name)
        self._select(self.sound_set, chosen)
        self.sound_set.blockSignals(False)

    @staticmethod
    def _key_of(scorciatoia: str) -> str:
        return str(scorciatoia).split("+")[-1].strip().lower()

    @staticmethod
    def _select(combo: QComboBox, dato):
        index = combo.findData(str(dato)) if dato is not None else -1
        combo.setCurrentIndex(index if index >= 0 else 0)

    def retranslate(self):
        self.group_shortcuts.set_title(t("ai.group.shortcuts"))
        self.group_repeat.set_title(t("ai.group.repeat"))
        self.group_focus.set_title(t("ai.group.focus"))
        self.group_sound.set_title(t("ai.group.sound"))
        self.group_send.set_title(t("ai.group.send"))
        self.col_command.setText(t("km.col.command"))
        self.col_option.setText(t("km.col.option"))
        self.group_delay.set_title(t("ai.group.delay"))

        self.row_start.set_texts(t("ai.shortcut.start"), t("ai.shortcut.start.desc"))
        self.row_close.set_texts(t("ai.shortcut.close"), t("ai.shortcut.close.desc"))
        self.row_interval.set_texts(t("ai.interval"), t("ai.interval.desc"))
        self.row_random.set_texts(t("ai.random"), t("ai.random.desc"))
        self.row_match.set_texts(t("ai.check"), t("ai.check.desc"))
        self.row_sounds.set_texts(t("ai.sound"), t("ai.sound.desc"))
        self.row_sound_set.set_texts(t("ai.sound.set"), t("ai.sound.set.desc"))
        self.row_char.set_texts(t("ai.delay.character"), t("ai.delay.character.desc"))
        self.row_line.set_texts(t("ai.delay.line"), t("ai.delay.line.desc"))
        self.row_entry.set_texts(t("ai.delay.element"), t("ai.delay.element.desc"))
        self.changes.set_text(t("cfg.changed"))
        self.btn_save.setText(t("cfg.save"))
        self.btn_restore.setText(t("cfg.restore"))

        for combo, items in ((self.interval_unit, [("ai.unit.sec", "sec"), ("ai.unit.min", "min")]),
                              (self.char_unit, [("ai.unit.ms", "ms"), ("ai.unit.sec", "sec")]),
                              (self.line_unit, [("ai.unit.ms", "ms"), ("ai.unit.sec", "sec")]),
                              (self.entry_unit, [("ai.unit.sec", "sec"), ("ai.unit.min", "min")]),
                              (self.title_match, [("ai.focus.name", "name"),
                                                       ("ai.focus.include", "include")])):
            for i, (key, _) in enumerate(items):
                combo.setItemText(i, t(key))
