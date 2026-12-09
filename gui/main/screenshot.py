from copy import deepcopy

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtWidgets import (QFileDialog, QHBoxLayout, QInputDialog, QLineEdit,
                             QPushButton, QVBoxLayout, QWidget)

from pathlib import Path

from core import snipping
from gui import config, icons, paths, style
from gui.lang import t, tr
from gui.widgets import (PICKER_WIDTH, Banner, FileBar, Group, SettingRow,
                         Switch, combo, remove_button, steady)

NAME = "screenshot"

KEEP = "DEFAULT"
EMPTY_SHOT = {"full_screen": False, "folder": "", "file_name": ""}
REQUIRED = {"SCREENSHOT": ("folder", "file_name")}


def _written(folder: Path) -> str:
    try:
        return ".\\" + str(folder.relative_to(paths.ROOT)).replace("/", "\\")
    except ValueError:
        return str(folder)


def options_of() -> list:
    return list(config.value(config.read(NAME), "SCREENSHOT", "OPTIONS",
                             default={}) or {})


class ReplaceRow(QWidget):
    changed = pyqtSignal()
    removed = pyqtSignal()

    def __init__(self):
        super().__init__()
        box = QHBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(8)
        self.source = QLineEdit()
        self.source.setPlaceholderText("Hi")
        self.target = QLineEdit()
        self.target.setPlaceholderText("Ciao")
        for field in (self.source, self.target):
            field.textChanged.connect(self.changed)
            box.addWidget(field, 1)
        self.btn_remove = remove_button()
        self.btn_remove.clicked.connect(self.removed)
        box.addWidget(self.btn_remove)

    def set_value(self, value):
        pair = list(value) + ["", ""]
        self.source.setText(str(pair[0] or ""))
        self.target.setText(str(pair[1] or ""))

    def value(self):
        return [self.source.text(), self.target.text()]


class OptionPicker(QWidget):
    switched = pyqtSignal(str)
    listed = pyqtSignal()
    renamed = pyqtSignal(str, str)

    def __init__(self):
        super().__init__()
        box = QHBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(8)

        self.box = combo([], width=PICKER_WIDTH)
        self.box.currentIndexChanged.connect(self._chosen)
        self.btn_add = self._icon_button("add", self._add)
        self.btn_rename = self._icon_button("edit", self._rename)
        self.btn_remove = remove_button()
        self.btn_remove.clicked.connect(self._remove)

        box.addWidget(self.box)
        for button in (self.btn_add, self.btn_rename, self.btn_remove):
            box.addWidget(button)

    @staticmethod
    def _icon_button(name, action) -> QPushButton:
        button = QPushButton()
        button.setIcon(icons.icon(name, 16))
        button.setIconSize(QSize(16, 16))
        button.setFixedWidth(style.ROW_H)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(action)
        return button

    def _chosen(self):
        self._guard()
        self.switched.emit(self.current())

    def _guard(self):
        name = self.current()
        self.btn_remove.setEnabled(self.box.count() > 1 and name != KEEP)
        self.btn_rename.setEnabled(bool(name) and name != KEEP)

    def names(self) -> list:
        return [self.box.itemData(i) for i in range(self.box.count())]

    def current(self) -> str:
        return self.box.currentData() or ""

    def fill(self, names, chosen=None):
        self.box.blockSignals(True)
        self.box.clear()
        for name in names:
            self.box.addItem(name, name)
        index = self.box.findData(chosen) if chosen else 0
        self.box.setCurrentIndex(index if index >= 0 else 0)
        self.box.blockSignals(False)
        self._guard()

    def _rename(self):
        old = self.current()
        if not old or old == KEEP:
            return
        name = self._ask(old)
        if not name:
            return
        self.renamed.emit(old, name)
        self.fill([name if x == old else x for x in self.names()], name)
        self.listed.emit()

    def _ask(self, current="") -> str:
        name, ok = QInputDialog.getText(self, t("sn.add.title"),
                                        t("sn.add.label"), text=current)
        name = name.strip().replace(" ", "_")
        if not ok or not name or name == current or name in self.names():
            return ""
        return name

    def _add(self):
        name = self._ask()
        if not name:
            return
        self.fill(self.names() + [name], name)
        self.listed.emit()
        self.switched.emit(name)

    def _remove(self):
        name = self.current()
        if self.box.count() <= 1 or not name or name == KEEP:
            return
        rest = [x for x in self.names() if x != name]
        self.fill(rest, rest[0])
        self.listed.emit()
        self.switched.emit(rest[0])


class ScreenshotPage(QWidget):
    saved = pyqtSignal()

    def __init__(self):
        super().__init__()
        self._data = {}
        self._shot = None
        self._loading = False

        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(20)

        box.addWidget(self._sound_group())
        box.addWidget(self._shot_group())

        box.addStretch(1)

        self.changes = Banner("save")
        self.changes.setVisible(False)
        self.btn_save = self.changes.add_button()
        self.btn_save.clicked.connect(self.save)
        self.btn_restore = self.changes.add_button()
        self.btn_restore.clicked.connect(self.restore)
        self.top = _top_bar(self.changes)

        tr.changed.connect(self.retranslate)
        self.retranslate()
        self.load()
        self._watch()
        self._remember()

    def _sound_group(self) -> Group:
        self.hide_gui = Switch()
        self.row_hide = SettingRow(self.hide_gui)
        self.sound_state = Switch()
        self.row_sound_state = SettingRow(self.sound_state)
        self.sound_file = QLineEdit()
        self.sound_file.setPlaceholderText(r".\data\style\sounds\default\snipping.mp3")
        self.sound_file.setMinimumWidth(260)
        self.row_sound_file = SettingRow(self.sound_file)
        self.group_sound = Group([self.row_hide, self.row_sound_state,
                                  self.row_sound_file])
        return self.group_sound

    def _shot_group(self) -> Group:
        self.shot_option = OptionPicker()
        self.shot_option.switched.connect(self._switch_shot)
        self.shot_option.listed.connect(self._changed)
        self.shot_option.renamed.connect(self._rename_shot)
        self.row_shot_option = SettingRow(self.shot_option)
        self.full_screen = Switch()
        self.row_full = SettingRow(self.full_screen)
        self.shot_folder = QLineEdit()
        self.shot_folder.setPlaceholderText(r".\data\screenshots")
        self.shot_folder.setMinimumWidth(200)
        self.btn_folder = QPushButton()
        self.btn_folder.setIcon(icons.icon("open", 16))
        self.btn_folder.setIconSize(QSize(16, 16))
        self.btn_folder.setFixedWidth(style.ROW_H)
        self.btn_folder.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_folder.clicked.connect(self._pick_folder)
        folder_row = QWidget()
        line = QHBoxLayout(folder_row)
        line.setContentsMargins(0, 0, 0, 0)
        line.setSpacing(8)
        line.addWidget(self.shot_folder)
        line.addWidget(self.btn_folder)
        self.row_shot_folder = SettingRow(folder_row)
        self.shot_file = QLineEdit()
        self.shot_file.setPlaceholderText("_screenshot.png")
        self.shot_file.setMinimumWidth(200)
        self.row_shot_file = SettingRow(self.shot_file)
        self.group_shot = Group([self.row_shot_option, self.row_full,
                                 self.row_shot_folder, self.row_shot_file])
        return self.group_shot

    def load(self):
        self._loading = True
        self.top.bar.set_file(config.path(NAME))
        self._data = config.read(NAME)

        self.hide_gui.setChecked(bool(config.value(self._data, "SCREENSHOT",
                                                   "hide_gui", default=True)))
        self.sound_state.setChecked(bool(config.value(self._data, "SCREENSHOT",
                                                      "sound", "state", default=False)))
        self.sound_file.setText(str(config.value(self._data, "SCREENSHOT", "sound",
                                                 "file", default="")))
        self.shot_option.fill(list(config.value(self._data, "SCREENSHOT",
                                                "OPTIONS", default={}) or {}))
        self._shot = None
        self._show_shot(self.shot_option.current())

        self._loading = False

    def _options(self, section: str) -> dict:
        return self._data.setdefault(section, {}).setdefault("OPTIONS", {})

    def _show_shot(self, name):
        self._loading = True
        self._shot = name
        values = self._options("SCREENSHOT").get(name) or dict(EMPTY_SHOT)
        self.full_screen.setChecked(bool(values.get("full_screen", False)))
        self.shot_folder.setText(str(values.get("folder", "") or ""))
        self.shot_file.setText(str(values.get("file_name", "") or ""))
        self._loading = False

    def _rename_shot(self, old, new):
        options = self._options("SCREENSHOT")
        self._data["SCREENSHOT"]["OPTIONS"] = {new if k == old else k: v
                                               for k, v in options.items()}
        if self._shot == old:
            self._shot = new

    def _switch_shot(self, name):
        if name != self._shot:
            self._collect_shot()
            self._show_shot(name)

    def _collect_shot(self):
        if not self._shot:
            return
        values = self._options("SCREENSHOT").setdefault(self._shot, dict(EMPTY_SHOT))
        values["full_screen"] = self.full_screen.isChecked()
        values["folder"] = self.shot_folder.text()
        values["file_name"] = self.shot_file.text()

    def collect(self) -> dict:
        self._collect_shot()
        shot = self._options("SCREENSHOT")
        return {"SCREENSHOT": {"hide_gui": self.hide_gui.isChecked(),
                               "sound": {"state": self.sound_state.isChecked(),
                                        "file": self.sound_file.text()},
                               "OPTIONS": {n: shot.get(n) or dict(EMPTY_SHOT)
                                           for n in self.shot_option.names()}}}

    def save(self):
        config.write(NAME, self.collect(), replace=(("SCREENSHOT", "OPTIONS"),))
        self._remember()
        self.saved.emit()

    def restore(self):
        self.load()
        self._remember()

    def _remember(self):
        self._saved = deepcopy(self.collect())
        self._changed()

    def _pick_folder(self):
        start = snipping.resolve(self.shot_folder.text() or ".")
        chosen = QFileDialog.getExistingDirectory(self, t("sc.folder"), str(start))
        if chosen:
            self.shot_folder.setText(_written(Path(chosen)))

    def _watch(self):
        self.sound_state.toggled.connect(self._changed)
        self.hide_gui.toggled.connect(self._changed)
        for field in (self.sound_file, self.shot_folder, self.shot_file):
            field.textChanged.connect(self._changed)
        self.full_screen.toggled.connect(self._changed)

    def _changed(self, *_):
        if self._loading:
            return
        steady(self, lambda: self._apply_changed())

    def _apply_changed(self):
        self.sound_file.setEnabled(self.sound_state.isChecked())
        self.changes.setVisible(self.collect() != self._saved)

    def retranslate(self):
        self.group_sound.set_title(t("km.group.general"))
        self.row_hide.set_texts(t("sn.hide"), t("sn.hide.desc"))
        self.row_sound_state.set_texts(t("sn.sound.state"), t("sn.sound.state.desc"))
        self.row_sound_file.set_texts(t("sn.sound"), t("sn.sound.desc"))
        self.group_shot.set_title(t("km.group.option"))
        self.row_shot_option.set_texts(t("km.option"), t("km.option.desc"))
        self.row_full.set_texts(t("sc.full"), t("sc.full.desc"))
        self.row_shot_folder.set_texts(t("sc.folder"), t("sc.folder.desc"))
        self.row_shot_file.set_texts(t("sc.file"), t("sc.file.desc"))
        self.changes.set_text(t("cfg.changed"))
        self.btn_save.setText(t("cfg.save"))
        self.btn_restore.setText(t("cfg.restore"))


def _top_bar(changes) -> QWidget:
    box = QWidget()
    column = QVBoxLayout(box)
    column.setContentsMargins(0, 0, 0, 0)
    column.setSpacing(12)
    box.bar = FileBar()
    column.addWidget(box.bar)
    column.addWidget(changes)
    return box
