from copy import deepcopy

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtWidgets import (QFileDialog, QHBoxLayout, QLineEdit, QPushButton,
                             QVBoxLayout, QWidget)

from core import snipping as tool
from gui import config, icons, style
from gui.lang import t, tr
from gui.main.screenshot import OptionPicker, ReplaceRow
from gui.widgets import (REMOVE_COLUMN, Banner, FileBar, Group, RowList,
                         SettingRow, Switch, label, steady)

NAME = "tesseract"
EMPTY = {"replace": [], "header": "", "trail": ""}


def options_of() -> list:
    return list(config.value(config.read(NAME), "TESSERACT", "OPTIONS", default={}) or {})


class TesseractPage(QWidget):
    saved = pyqtSignal()

    def __init__(self):
        super().__init__()
        self._data = {}
        self._option = None
        self._loading = False

        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(20)
        box.addWidget(self._tool_group())
        box.addWidget(self._general_group())
        box.addWidget(self._option_group())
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

    def _tool_group(self) -> Group:
        self.hide_gui = Switch()
        self.row_hide = SettingRow(self.hide_gui)
        self.sound_state = Switch()
        self.row_sound_state = SettingRow(self.sound_state)
        self.sound_file = QLineEdit()
        self.sound_file.setPlaceholderText(r".\data\style\sounds\default\snipping.mp3")
        self.sound_file.setMinimumWidth(260)
        self.row_sound_file = SettingRow(self.sound_file)
        self.group_tool = Group([self.row_hide, self.row_sound_state,
                                 self.row_sound_file])
        return self.group_tool

    def _general_group(self) -> Group:
        self.language = QLineEdit()
        self.language.setPlaceholderText("eng")
        self.language.setFixedWidth(120)
        self.row_language = SettingRow(self.language)
        self.command = QLineEdit()
        self.command.setPlaceholderText("--psm 3 --oem 3")
        self.command.setMinimumWidth(200)
        self.row_command = SettingRow(self.command)

        self.exe = QLineEdit()
        self.exe.setPlaceholderText(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
        self.exe.setMinimumWidth(200)
        self.btn_exe = QPushButton()
        self.btn_exe.setIcon(icons.icon("open", 16))
        self.btn_exe.setIconSize(QSize(16, 16))
        self.btn_exe.setFixedWidth(style.ROW_H)
        self.btn_exe.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_exe.clicked.connect(self._pick_exe)
        exe_row = QWidget()
        line = QHBoxLayout(exe_row)
        line.setContentsMargins(0, 0, 0, 0)
        line.setSpacing(8)
        line.addWidget(self.exe)
        line.addWidget(self.btn_exe)
        self.row_exe = SettingRow(exe_row)
        self.row_exe.desc.setOpenExternalLinks(True)
        self.group_general = Group([self.row_language, self.row_command, self.row_exe])
        return self.group_general

    def _option_group(self) -> Group:
        self.option = OptionPicker()
        self.option.switched.connect(self._switch)
        self.option.listed.connect(self._listed)
        self.option.renamed.connect(self._rename)
        self.row_option = SettingRow(self.option)
        self.header = QLineEdit()
        self.header.setPlaceholderText("header_")
        self.header.setMinimumWidth(200)
        self.row_header = SettingRow(self.header)
        self.trail = QLineEdit()
        self.trail.setPlaceholderText("_trail")
        self.trail.setMinimumWidth(200)
        self.row_trail = SettingRow(self.trail)
        self.replace = RowList(ReplaceRow)
        self.group_option = Group([self.row_option, self.row_header, self.row_trail,
                                   self._replace_columns(), self.replace])
        return self.group_option

    def _replace_columns(self) -> QWidget:
        head = QWidget()
        box = QVBoxLayout(head)
        box.setContentsMargins(0, 2, 0, 2)
        box.setSpacing(10)
        texts = QVBoxLayout()
        texts.setSpacing(1)
        self.replace_title = label("", "RowTitle")
        self.replace_desc = label("", "Caption", wrap=True)
        texts.addWidget(self.replace_title)
        texts.addWidget(self.replace_desc)
        box.addLayout(texts)
        columns = QHBoxLayout()
        columns.setSpacing(8)
        self.col_source = label("", "Caption")
        self.col_target = label("", "Caption")
        columns.addWidget(self.col_source, 1)
        columns.addWidget(self.col_target, 1)
        columns.addSpacing(REMOVE_COLUMN)
        box.addLayout(columns)
        return head

    def load(self):
        self._loading = True
        self.top.bar.set_file(config.path(NAME))
        self._data = config.read(NAME)
        self.hide_gui.setChecked(bool(config.value(self._data, "TESSERACT",
                                                   "hide_gui", default=True)))
        self.sound_state.setChecked(bool(config.value(self._data, "TESSERACT", "sound",
                                                      "state", default=False)))
        self.sound_file.setText(str(config.value(self._data, "TESSERACT", "sound",
                                                 "file", default="")))
        self.language.setText(str(config.value(self._data, "TESSERACT", "config",
                                               "language", default="")))
        self.command.setText(str(config.value(self._data, "TESSERACT", "config",
                                              "command", default="")))
        self.exe.setText(str(config.value(self._data, "TESSERACT", "config", "exe",
                                          default="")))
        self.option.fill(options_of())
        self._option = None
        self._show(self.option.current())
        self._loading = False

    def _options(self) -> dict:
        return self._data.setdefault("TESSERACT", {}).setdefault("OPTIONS", {})

    def _show(self, name):
        self._loading = True
        self._option = name
        values = self._options().get(name) or dict(EMPTY)
        self.header.setText(str(values.get("header", "") or ""))
        self.trail.setText(str(values.get("trail", "") or ""))
        self.replace.set_values([list(p) for p in (values.get("replace") or [["", ""]])])
        self._loading = False

    def _rename(self, old, new):
        options = self._options()
        self._data["TESSERACT"]["OPTIONS"] = {new if k == old else k: v
                                              for k, v in options.items()}
        if self._option == old:
            self._option = new

    def _switch(self, name):
        if name != self._option:
            self._collect_option()
            self._show(name)

    def _listed(self):
        options = self._options()
        for name in [n for n in options if n not in self.option.names()]:
            del options[name]
        self._changed()

    def _collect_option(self):
        if self._option not in self.option.names():
            return
        values = self._options().setdefault(self._option, dict(EMPTY))
        values["replace"] = self.replace.values()
        values["header"] = self.header.text()
        values["trail"] = self.trail.text()

    def collect(self) -> dict:
        self._collect_option()
        settings = self._data.setdefault("TESSERACT", {}).setdefault("config", {})
        settings["language"] = self.language.text()
        settings["command"] = self.command.text()
        settings["exe"] = self.exe.text()
        held = self._options()
        return {"TESSERACT": {"hide_gui": self.hide_gui.isChecked(),
                              "sound": {"state": self.sound_state.isChecked(),
                                        "file": self.sound_file.text()},
                              "config": dict(settings),
                              "OPTIONS": {n: held.get(n) or dict(EMPTY)
                                          for n in self.option.names()}}}

    def save(self):
        config.write(NAME, self.collect(), replace=(("TESSERACT", "OPTIONS"),))
        self._remember()
        self.saved.emit()

    def restore(self):
        self.load()
        self._remember()

    def _remember(self):
        self._saved = deepcopy(self.collect())
        self._changed()

    def _pick_exe(self):
        path, _ = QFileDialog.getOpenFileName(self, t("ts.exe"), "", t("ts.exe.filter"))
        if path:
            self.exe.setText(path)

    def _watch(self):
        for field in (self.language, self.command, self.exe, self.header,
                      self.trail, self.sound_file):
            field.textChanged.connect(self._changed)
        for switch in (self.hide_gui, self.sound_state):
            switch.toggled.connect(self._changed)
        self.replace.changed.connect(self._changed)

    def _changed(self, *_):
        if self._loading:
            return
        steady(self, lambda: self._apply_changed())

    def _apply_changed(self):
        self.changes.setVisible(self.collect() != self._saved)

    def retranslate(self):
        self.group_tool.set_title(t("sn.mode.tesseract"))
        self.row_hide.set_texts(t("sn.hide"), t("sn.hide.desc"))
        self.row_sound_state.set_texts(t("sn.sound.state"), t("sn.sound.state.desc"))
        self.row_sound_file.set_texts(t("sn.sound"), t("sn.sound.desc"))
        self.group_general.set_title(t("km.group.general"))
        self.group_option.set_title(t("km.group.option"))
        self.row_language.set_texts(t("ts.language"), t("ts.language.desc"))
        self.row_command.set_texts(t("ts.command"), t("ts.command.desc"))
        self.row_option.set_texts(t("km.option"), t("km.option.desc"))
        self.row_header.set_texts(t("ts.header"), t("ts.header.desc"))
        self.row_trail.set_texts(t("ts.trail"), t("ts.trail.desc"))
        self.replace_title.setText(t("ts.replace"))
        self.replace_desc.setText(t("ts.replace.desc"))
        self.col_source.setText(t("ts.replace.source"))
        self.col_target.setText(t("ts.replace.target"))
        self.changes.set_text(t("cfg.changed"))
        self.btn_save.setText(t("cfg.save"))
        self.btn_restore.setText(t("cfg.restore"))
        self.row_exe.set_texts(t("ts.exe"),
                               t("ts.exe.desc").format(url=tool.HELP_TESSERACT))


def _top_bar(changes) -> QWidget:
    box = QWidget()
    column = QVBoxLayout(box)
    column.setContentsMargins(0, 0, 0, 0)
    column.setSpacing(12)
    box.bar = FileBar()
    column.addWidget(box.bar)
    column.addWidget(changes)
    return box
