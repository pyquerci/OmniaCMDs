from copy import deepcopy

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtWidgets import (QHBoxLayout, QInputDialog, QLineEdit,
                             QPushButton, QStackedWidget, QVBoxLayout, QWidget)

from gui import config, icons, style
from gui.lang import t, tr
from gui.main import screenshot, tesseract
from gui.widgets import (PICKER_WIDTH, REMOVE_COLUMN, UNIT_WIDTH, Banner,
                         FileBar, Group, Line, RowList, SettingRow, Switch,
                         alt_key, combo, label, number, remove_button, steady)

NAME = "key_mapper"

KEYS = [f"f{n}" for n in range(1, 13)] + list("abcdefghijklmnopqrstuvwxyz0123456789")

MOUSE_BUTTONS = {"mb3": "MB3", "mb3_1": "MB3-1", "mb3_2": "MB3-2",
                 "x1": "X1", "x2": "X2"}

SYNONYMS = {"milliseconds": "ms", "seconds": "sec", "minutes": "min"}
KEEP = "DEFAULT"
EMPTY_GROUP = {"mouse": {name: {} for name in ("mb3", "mb3_1", "mb3_2", "x1", "x2")},
               "keyboard": {},
               "delay": {"character": {"type": "ms", "time": 0},
                         "line": {"type": "ms", "time": 0}, "fast": True}}

NONE = "n/a"

BUTTON_COLUMN = 110

ARGUMENT = {"": None, "text": "str", "decrypt": "str", "clipboard": None,
            "shortcut": "shortcut", "tesseract": "option", "screenshot": "option",
            "clock": "format", "start": "file", "load": "file", "mouse": None}
KM_COMMANDS = tuple(k for k in ARGUMENT if k != "mouse")

HINTS = {"text": "Nel mezzo del cammin di nostra vita...",
         "decrypt": "Z0FBQUFBQnFlZFQwbTEzQz...",
         "shortcut": "Win + Shift + S",
         "clock": "%Y-%m-%d_%H:%M:%S:%f",
         "start": r".\data\style\sounds\default\km_start.mp3",
         "load": r".\data\tmp\example.txt"}

WITH_OPTIONS = ("tesseract", "screenshot")
OPTIONS = {"tesseract": [], "screenshot": []}


def _fill_list(box, names):
    chosen = box.currentText()
    box.blockSignals(True)
    box.clear()
    for name in names:
        box.addItem(name, name)
    box.blockSignals(False)
    _select_text(box, chosen)


def _select_text(box, text):
    if text and box.findText(text) < 0:
        box.addItem(text, text)
    index = box.findText(text) if text else -1
    box.setCurrentIndex(index if index >= 0 else 0)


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


def _pair(left, right) -> QWidget:
    box = QWidget()
    row = QHBoxLayout(box)
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(8)
    row.addWidget(left)
    row.addWidget(right)
    return box


def _select(box, value):
    index = box.findData(str(value)) if value is not None else -1
    box.setCurrentIndex(index if index >= 0 else 0)


def _key_of(shortcut) -> str:
    return str(shortcut).split("+")[-1].strip().lower()


def _unit(box, written):
    chosen = box.currentData()
    return written if SYNONYMS.get(written, written) == chosen else chosen


def _fill_sets(box):
    chosen = box.currentData()
    box.blockSignals(True)
    box.clear()
    for name in style.available_sound_sets() or ["default"]:
        box.addItem(name.replace("_", " ").title(), name)
    _select(box, chosen)
    box.blockSignals(False)


ESCAPES = (("\\", "\\\\"), ("\n", "\\n"), ("\t", "\\t"), ("\r", "\\r"))
TYPED = ("text", "clock")


def _shown(command, text) -> str:
    if command not in TYPED:
        return text
    for real, written in ESCAPES:
        text = text.replace(real, written)
    return text


def _real(command, text) -> str:
    if command not in TYPED:
        return text
    out, i = [], 0
    while i < len(text):
        if text[i] == "\\" and i + 1 < len(text):
            pair = text[i:i + 2]
            found = [real for real, written in ESCAPES if written == pair]
            if found:
                out.append(found[0])
                i += 2
                continue
        out.append(text[i])
        i += 1
    return "".join(out)


def _read_binding(value):
    if isinstance(value, dict):
        command = str(value.get("cmd", "") or "")
        key = ARGUMENT.get(command)
        return command, str(value.get(key, "") or "") if key else "", False
    text = str(value or "")
    return ("text" if text else ""), text, True


def _write_binding(command, argument, short, blank=False):
    if not command:
        return "" if short else {}
    if short and command == "text":
        return argument
    key = ARGUMENT.get(command)
    if not key or blank:
        return {"cmd": command}
    return {"cmd": command, key: argument}


class Binding(QWidget):
    def __init__(self, with_key=False, commands=KM_COMMANDS):
        super().__init__()
        self.short = False
        self.blank = False
        box = QHBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(8)

        self.key = combo([("none", "")] + [(k.upper(), k) for k in KEYS],
                         width=BUTTON_COLUMN)
        self.key.setFixedWidth(BUTTON_COLUMN)
        if with_key:
            box.addWidget(self.key)
        else:
            self.key.hide()

        self.command = combo([(c or "none", c) for c in commands], width=130)
        self.command.setFixedWidth(130)
        self.command.currentIndexChanged.connect(self._show_argument)
        box.addWidget(self.command)

        self.argument = QLineEdit()
        self.options = combo([])
        self.slot = QStackedWidget()
        self.slot.setFixedHeight(style.ROW_H)
        self.slot.addWidget(self.argument)
        self.slot.addWidget(self.options)
        box.addWidget(self.slot, 1)

        self.command.activated.connect(self._reset_argument)
        self.options.activated.connect(self._option_chosen)
        self._show_argument()

    def _show_argument(self):
        command = self.command.currentData()
        if command in WITH_OPTIONS:
            self.slot.setCurrentWidget(self.options)
            _fill_list(self.options, OPTIONS[command])
            return
        self.slot.setCurrentWidget(self.argument)
        key = ARGUMENT.get(command)
        self.argument.setPlaceholderText(HINTS.get(command, NONE))
        self.argument.setEnabled(bool(key))
        if not key:
            self.argument.clear()

    def _option_chosen(self):
        self.blank = False

    def _reset_argument(self):
        self.short = False
        self.blank = False
        self.argument.clear()
        if self.options.count():
            self.options.setCurrentIndex(0)

    def set_binding(self, value):
        command, argument, short = _read_binding(value)
        self.short = short
        self.blank = command in WITH_OPTIONS and not argument
        index = self.command.findData(command)
        self.command.setCurrentIndex(index if index >= 0 else 0)
        self._show_argument()
        if command in WITH_OPTIONS:
            _select_text(self.options, argument)
        else:
            self.argument.setText(_shown(command, argument))

    def binding(self):
        command = self.command.currentData()
        argument = (self.options.currentText() if command in WITH_OPTIONS
                    else _real(command, self.argument.text()))
        return _write_binding(command, argument, self.short, self.blank)


class KeyboardRow(Binding):
    changed = pyqtSignal()
    removed = pyqtSignal()

    def __init__(self):
        super().__init__(with_key=True)
        self.btn_remove = remove_button()
        self.btn_remove.clicked.connect(self.removed)
        self.layout().addWidget(self.btn_remove)
        self.key.currentIndexChanged.connect(self.changed)
        self.command.currentIndexChanged.connect(self.changed)
        self.command.activated.connect(self.changed)
        self.argument.textChanged.connect(self.changed)
        self.options.currentIndexChanged.connect(self.changed)
        self.options.activated.connect(self.changed)

    def set_value(self, value):
        name, binding = value
        self.set_key(str(name))
        self.set_binding(binding)

    def set_key(self, name):
        key = _key_of(name)
        if self.key.findData(key) < 0:
            self.key.addItem(key.upper(), key)
        _select(self.key, key)

    def value(self):
        key = self.key.currentData()
        return (f"alt+{key}" if key else ""), self.binding()


def _icon_button(name, action) -> QPushButton:
    button = QPushButton()
    button.setIcon(icons.icon(name, 16))
    button.setIconSize(QSize(16, 16))
    button.setFixedWidth(style.ROW_H)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.clicked.connect(action)
    return button


class KeyMapperPage(QWidget):
    saved = pyqtSignal()

    def __init__(self):
        super().__init__()
        self._data = {}
        self._group = None
        self._char_written = "ms"
        self._line_written = "ms"
        self._loading = False
        self._locked = False
        self.headers = []

        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(20)

        box.addWidget(self._general_group())
        box.addWidget(self._group_picker())
        box.addWidget(self._mouse_group())
        box.addWidget(self._keyboard_group())
        box.addWidget(self._delay_group())

        box.addStretch(1)

        self.locked = Banner("warning")
        self.locked.setVisible(False)
        self.changes = Banner("save")
        self.changes.setVisible(False)
        self.btn_save = self.changes.add_button()
        self.btn_save.clicked.connect(self.save)
        self.btn_restore = self.changes.add_button()
        self.btn_restore.clicked.connect(self.restore)
        self.top = _top_bar(self.locked, self.changes)

        tr.changed.connect(self.retranslate)
        self.retranslate()
        self.load()
        self._watch()
        self._remember()

    def _general_group(self) -> Group:
        self.key_close = combo([(k.upper(), k) for k in KEYS])
        self.row_close = SettingRow(alt_key(self.key_close))
        self.active_group = combo([], width=PICKER_WIDTH)
        self.row_active = SettingRow(self.active_group)
        self.sounds = Switch()
        self.row_sounds = SettingRow(self.sounds)
        self.sound_set = combo([], width=PICKER_WIDTH)
        self.row_sound_set = SettingRow(self.sound_set)
        self.group_general = Group([self.row_close, self.row_active,
                                    self.row_sounds, self.row_sound_set])
        return self.group_general

    def _group_picker(self) -> Group:
        self.edited_group = combo([], width=PICKER_WIDTH)
        self.edited_group.currentIndexChanged.connect(self._switch_group)
        self.btn_group_add = _icon_button("add", self._add_group)
        self.btn_group_rename = _icon_button("edit", self._rename_group)
        self.btn_group_remove = _icon_button("clear", self._remove_group)
        picker = QWidget()
        line = QHBoxLayout(picker)
        line.setContentsMargins(0, 0, 0, 0)
        line.setSpacing(8)
        line.addWidget(self.edited_group)
        for button in (self.btn_group_add, self.btn_group_rename,
                       self.btn_group_remove):
            line.addWidget(button)
        self.row_edited = SettingRow(picker)
        self.group_choose = Group([self.row_edited])
        return self.group_choose

    def _groups(self) -> dict:
        return self._data.setdefault("GROUPS", {})

    def _ask_name(self, current="") -> str:
        name, ok = QInputDialog.getText(self, t("km.group.name"),
                                        t("km.group.name.label"), text=current)
        name = name.strip().replace(" ", "_")
        if not ok or not name or name in self._groups():
            return ""
        return name

    def _add_group(self):
        name = self._ask_name()
        if not name:
            return
        self._collect_group()
        self._groups()[name] = deepcopy(EMPTY_GROUP)
        self._refill_groups(name)

    def _rename_group(self):
        old = self.edited_group.currentData()
        if not old or old == KEEP:
            return
        name = self._ask_name(old)
        if not name:
            return
        self._collect_group()
        groups = self._groups()
        self._data["GROUPS"] = {name if key == old else key: value
                                for key, value in groups.items()}
        if self.active_group.currentData() == old:
            self._rename_active(old, name)
        self._refill_groups(name)

    def _remove_group(self):
        name = self.edited_group.currentData()
        if not name or name == KEEP or len(self._groups()) <= 1:
            return
        self._collect_group()
        self._groups().pop(name, None)
        rest = list(self._groups())
        if self.active_group.currentData() == name:
            self._rename_active(name, rest[0])
        self._refill_groups(rest[0])

    def _guard_default(self):
        name = self.edited_group.currentData()
        self.btn_group_remove.setEnabled(len(self._groups()) > 1 and name != KEEP)
        self.btn_group_rename.setEnabled(bool(name) and name != KEEP)

    def _rename_active(self, old, new):
        self.active_group.blockSignals(True)
        index = self.active_group.findData(old)
        if index >= 0:
            self.active_group.setItemText(index, new)
            self.active_group.setItemData(index, new)
        self.active_group.blockSignals(False)

    def _refill_groups(self, chosen):
        self._group = None
        for box in (self.active_group, self.edited_group):
            keep = box.currentData()
            box.blockSignals(True)
            box.clear()
            for name in self._groups():
                box.addItem(name, name)
            index = box.findData(chosen if box is self.edited_group else keep)
            box.setCurrentIndex(index if index >= 0 else 0)
            box.blockSignals(False)
        self._show_group(self.edited_group.currentData())
        self._guard_default()
        self._changed()

    def _columns(self, first_key: str) -> QWidget:
        head = QWidget()
        box = QHBoxLayout(head)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(8)
        first = label("", "Caption")
        first.setFixedWidth(BUTTON_COLUMN)
        command = label("", "Caption")
        command.setFixedWidth(130)
        option = label("", "Caption")
        box.addWidget(first)
        box.addWidget(command)
        box.addWidget(option, 1)
        box.addSpacing(REMOVE_COLUMN)
        head.labels = (first, command, option)
        head.first_key = first_key
        self.headers.append(head)

        titled = QWidget()
        column = QVBoxLayout(titled)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(10)
        column.addWidget(head)
        column.addWidget(Line())
        return titled

    def _mouse_group(self) -> Group:
        self.mouse_rows = {}
        rows = [self._columns("km.col.button")]
        for name, shown in MOUSE_BUTTONS.items():
            binding = Binding()
            self.mouse_rows[name] = binding
            row = QWidget()
            box = QHBoxLayout(row)
            box.setContentsMargins(0, 2, 0, 2)
            box.setSpacing(8)
            title = QLineEdit(shown)
            title.setEnabled(False)
            title.setFixedWidth(BUTTON_COLUMN)
            box.addWidget(title)
            box.addWidget(binding, 1)
            box.addSpacing(REMOVE_COLUMN)
            rows.append(row)
        self.group_mouse = Group(rows, lines=False)
        return self.group_mouse

    def _keyboard_group(self) -> Group:
        self.keyboard = RowList(KeyboardRow)
        self.group_keyboard = Group([self._columns("km.col.key"), self.keyboard],
                                    lines=False)
        return self.group_keyboard

    def _delay_group(self) -> Group:
        self.char_time = number()
        self.char_unit = combo([(t("ai.unit.ms"), "ms"), (t("ai.unit.sec"), "sec")],
                                width=UNIT_WIDTH)
        self.char_unit.setFixedWidth(UNIT_WIDTH)
        self.line_time = number()
        self.line_unit = combo([(t("ai.unit.ms"), "ms"), (t("ai.unit.sec"), "sec")],
                                width=UNIT_WIDTH)
        self.line_unit.setFixedWidth(UNIT_WIDTH)
        self.fast = Switch()
        self.row_char = SettingRow(_pair(self.char_time, self.char_unit))
        self.row_line = SettingRow(_pair(self.line_time, self.line_unit))
        self.row_fast = SettingRow(self.fast)
        self.group_delay = Group([self.row_char, self.row_line, self.row_fast])
        return self.group_delay

    def load(self):
        self._loading = True
        self.top.bar.set_file(config.path(NAME))
        self._data = config.read(NAME)
        groups = list((self._data.get("GROUPS") or {}).keys())

        for box in (self.active_group, self.edited_group):
            box.blockSignals(True)
            box.clear()
            for name in groups:
                box.addItem(name, name)
            box.blockSignals(False)

        OPTIONS["screenshot"] = screenshot.options_of()
        OPTIONS["tesseract"] = tesseract.options_of()

        _select(self.key_close, _key_of(config.value(self._data, "MAIN", "shortcuts",
                                                     "stop", default="alt+f3")))
        _select(self.active_group, config.value(self._data, "MAIN", "mapping", "group"))
        self.sounds.setChecked(bool(config.value(self._data, "MAIN", "sound", "state",
                                                 default=False)))
        _fill_sets(self.sound_set)
        _select(self.sound_set, config.value(self._data, "MAIN", "sound", "set",
                                             default="default"))
        self._group = None
        if groups:
            self.edited_group.setCurrentIndex(0)
            self._show_group(groups[0])
        self._guard_default()

        self._loading = False

    def refresh_options(self):
        OPTIONS["screenshot"] = screenshot.options_of()
        OPTIONS["tesseract"] = tesseract.options_of()
        for binding in list(self.mouse_rows.values()) + list(self.keyboard.rows):
            binding._show_argument()

    def _show_group(self, name):
        self._loading = True
        self._group = name
        group = (self._data.get("GROUPS") or {}).get(name) or {}
        mouse = group.get("mouse") or {}
        for button, binding in self.mouse_rows.items():
            binding.set_binding(mouse.get(button, ""))
        self.keyboard.set_values(list((group.get("keyboard") or {}).items()))
        delay = group.get("delay") or {}
        self.char_time.setValue(int(config.value(delay, "character", "time", default=0)))
        self._char_written = str(config.value(delay, "character", "type", default="ms"))
        _select(self.char_unit, SYNONYMS.get(self._char_written, self._char_written))
        self.line_time.setValue(int(config.value(delay, "line", "time", default=0)))
        self._line_written = str(config.value(delay, "line", "type", default="ms"))
        _select(self.line_unit, SYNONYMS.get(self._line_written, self._line_written))
        self.fast.setChecked(bool(delay.get("fast", False)))
        self._show_delays()
        self._loading = False

    def _show_delays(self):
        slow = not self.fast.isChecked()
        for row in (self.row_char, self.row_line):
            row.setEnabled(slow)

    def _switch_group(self):
        self._guard_default()
        name = self.edited_group.currentData()
        if name and name != self._group:
            self._collect_group()
            self._show_group(name)

    def _collect_group(self):
        if not self._group:
            return
        group = self._data.setdefault("GROUPS", {}).setdefault(self._group, {})
        group["mouse"] = {name: b.binding() for name, b in self.mouse_rows.items()}
        group["keyboard"] = {name: binding for name, binding in self.keyboard.values()
                             if name}
        group["delay"] = {"character": {"type": _unit(self.char_unit, self._char_written),
                                        "time": self.char_time.value()},
                          "line": {"type": _unit(self.line_unit, self._line_written),
                                   "time": self.line_time.value()},
                          "fast": self.fast.isChecked()}

    def collect(self) -> dict:
        self._collect_group()

        main = self._data.setdefault("MAIN", {})
        main.setdefault("mapping", {})["group"] = self.active_group.currentData() or ""
        main.setdefault("shortcuts", {})["stop"] = f"alt+{self.key_close.currentData()}"
        main.setdefault("sound", {})["state"] = self.sounds.isChecked()
        main["sound"]["set"] = self.sound_set.currentData() or "default"

        return {"MAIN": dict(main), "GROUPS": dict(self._data.get("GROUPS") or {})}

    def save(self):
        config.write(NAME, self.collect(), replace=(("GROUPS",),))
        self._remember()
        self.saved.emit()

    def restore(self):
        self.load()
        self._remember()

    def _remember(self):
        self._saved = deepcopy(self.collect())
        self.changes.setVisible(False)

    def _watch(self):
        for box in (self.key_close, self.active_group, self.sound_set,
                    self.char_unit, self.line_unit):
            box.currentIndexChanged.connect(self._changed)
        for box in (self.char_time, self.line_time):
            box.valueChanged.connect(self._changed)
        for switch in (self.sounds, self.fast):
            switch.toggled.connect(self._changed)
        self.fast.toggled.connect(self._show_delays)
        for binding in self.mouse_rows.values():
            binding.command.currentIndexChanged.connect(self._changed)
            binding.command.activated.connect(self._changed)
            binding.argument.textChanged.connect(self._changed)
            binding.options.currentIndexChanged.connect(self._changed)
            binding.options.activated.connect(self._changed)
        self.keyboard.changed.connect(self._changed)

    def _changed(self, *_):
        steady(self, lambda: self._apply_changed())

    def _apply_changed(self):
        if not self._loading and not self._locked:
            self.changes.setVisible(self.collect() != self._saved)

    def show_locked(self, locked: bool):
        self.locked.setVisible(locked)
        self.locked.set_text(f"{t('mod.' + NAME)} \u2014 {t('set.locked')}")

    def set_locked(self, locked: bool):
        self._locked = locked
        for group in (self.group_general, self.group_choose, self.group_mouse,
                      self.group_keyboard, self.group_delay):
            group.setEnabled(not locked)
        self.group_choose.setEnabled(True)
        for button in (self.btn_group_add, self.btn_group_rename,
                       self.btn_group_remove):
            button.setEnabled(not locked)
        if not locked:
            self._guard_default()

    def retranslate(self):
        for head in self.headers:
            first, command, option = head.labels
            first.setText(t(head.first_key))
            command.setText(t("km.col.command"))
            option.setText(t("km.col.option"))
        self.group_general.set_title(t("km.group.general"))
        self.group_choose.set_title(t("km.group.choose"))
        self.group_mouse.set_title(t("km.group.mouse"))
        self.group_keyboard.set_title(t("km.group.keyboard"))
        self.group_delay.set_title(t("ai.group.delay"))
        self.row_close.set_texts(t("km.close"), t("km.close.desc"))
        self.row_active.set_texts(t("km.active"), t("km.active.desc"))
        self.row_sounds.set_texts(t("ai.sound"), t("ai.sound.desc"))
        self.row_sound_set.set_texts(t("ai.sound.set"), t("ai.sound.set.desc"))
        self.row_edited.set_texts(t("km.edited"), t("km.edited.desc"))
        self.row_char.set_texts(t("ai.delay.character"), t("ai.delay.character.desc"))
        self.row_line.set_texts(t("ai.delay.line"), t("ai.delay.line.desc"))
        self.row_fast.set_texts(t("km.fast"), t("km.fast.desc"))
        self.changes.set_text(t("cfg.changed"))
        self.btn_save.setText(t("cfg.save"))
        self.btn_restore.setText(t("cfg.restore"))
