from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget

from gui import icons, settings, style
from gui.lang import LANGUAGES, t, tr
from gui.main.anti_idle import AntiIdlePage
from gui.main.key_mapper import KeyMapperPage
from gui.pages.base import Page
from gui.main.screenshot import ScreenshotPage
from gui.main.tesseract import TesseractPage
from gui.pages.tools import EncryptionConfig
from gui.widgets import (Banner, Block, Card, ComboBox, FileBar, Group, Segmented,
                         SettingRow, Switch, label)


def _stack(blocks) -> QWidget:
    box = QWidget()
    column = QVBoxLayout(box)
    column.setContentsMargins(0, 0, 0, 0)
    column.setSpacing(16)
    for block in blocks:
        column.addWidget(block)
    column.addStretch(1)
    return box


def _framed(page) -> QWidget:
    box = QWidget()
    column = QVBoxLayout(box)
    column.setContentsMargins(0, 0, 0, 0)
    column.setSpacing(12)
    column.addWidget(page.top)
    column.addWidget(page)
    return box


class Settings(Page):
    language_changed = pyqtSignal(str)
    sidebar_changed = pyqtSignal(bool)

    SUBTITLES = ("set.sub.misc", "set.sub.anti_idle", "set.sub.key_mapper",
                 "set.sub.commands")

    def __init__(self):
        super().__init__()
        self.segment = Segmented()

        general = QWidget()
        gbox = QVBoxLayout(general)
        gbox.setContentsMargins(0, 0, 0, 0)
        gbox.setSpacing(20)

        self.combo_language = ComboBox()
        for code, (name, _) in LANGUAGES.items():
            self.combo_language.addItem(name, code)

        self.combo_language.setCurrentIndex(max(0, self.combo_language.findData(tr.code)))
        self.combo_language.currentIndexChanged.connect(self._change_language)
        self.row_language = SettingRow(self.combo_language)

        self.sidebar_switch = Switch()
        self.sidebar_switch.setChecked(settings.read("sidebar", "overlay") == "overlay")
        self.sidebar_switch.toggled.connect(self._change_sidebar)
        self.row_sidebar = SettingRow(self.sidebar_switch)

        self.tray_switch = Switch()
        self.tray_switch.setChecked(settings.read_bool("tray", True))
        self.tray_switch.toggled.connect(lambda v: settings.write("tray", v))
        self.row_tray = SettingRow(self.tray_switch)

        self.combo_icons = ComboBox()
        self._fill_icon_sets()
        self.combo_icons.currentIndexChanged.connect(self._change_icon_set)
        self.row_icons = SettingRow(self.combo_icons)

        self.group_appearance = Group([self.row_icons, self.row_sidebar, self.row_tray])
        self.group_misc = Group([self.row_language])
        gbox.addWidget(self.group_misc)
        gbox.addWidget(self.group_appearance)
        gbox.addStretch(1)

        self.btn_general = self.segment.add_page(general, header=self._file_bar())
        self.antiidle_page = AntiIdlePage()
        self.btn_antiidle = self.segment.add_page(self.antiidle_page,
                                                  header=self.antiidle_page.top)
        self.keymapper_page = KeyMapperPage()
        self.btn_keymapper = self.segment.add_page(self.keymapper_page,
                                                   header=self.keymapper_page.top)

        self.screenshot_page = ScreenshotPage()
        self.tesseract_page = TesseractPage()
        self.encryption_config = EncryptionConfig()
        self.blocks = [Block("decrypt", self.encryption_config, closed=True),
                       Block("screenshot", _framed(self.screenshot_page), closed=True),
                       Block("tesseract", _framed(self.tesseract_page), closed=True)]
        self.commands_locked = Banner("warning")
        self.commands_locked.setVisible(False)
        self.btn_commands = self.segment.add_page(_stack(self.blocks),
                                                  header=self.commands_locked)

        self.box.addWidget(self.segment, 1)
        self.segment.switched.connect(self.retranslate)
        self.retranslate()

    def _fill_icon_sets(self):
        self.combo_icons.blockSignals(True)
        self.combo_icons.clear()
        sets = icons.available_sets()
        if sets:
            for name in sets:
                self.combo_icons.addItem(name.replace("_", " ").title(), name)
            self.combo_icons.setCurrentIndex(
                max(0, self.combo_icons.findData(icons.current_set())))
        else:
            self.combo_icons.addItem(t("set.icons.builtin"), "")
        self.combo_icons.blockSignals(False)

    def _change_icon_set(self):
        name = self.combo_icons.currentData()
        settings.write("icon_set", name)
        icons.use_set(name)

    def set_locked(self, key, locked):
        page = self.antiidle_page if key == "anti_idle" else self.keymapper_page
        page.set_locked(locked)
        page.show_locked(locked)
        if key == "key_mapper":
            self._lock_commands(locked)

    def _lock_commands(self, locked):
        for block in self.blocks:
            block.panel.setEnabled(not locked)
        self.commands_locked.setVisible(locked)
        self.commands_locked.set_text(f"{t('mod.key_mapper')} \u2014 {t('set.locked')}")

    def _file_bar(self) -> FileBar:
        self.file_bar = FileBar()
        self.file_bar.set_file(settings.FILE)
        return self.file_bar

    def _change_sidebar(self, overlay):
        settings.write("sidebar", "overlay" if overlay else "fixed")
        self.sidebar_changed.emit(overlay)

    def _change_language(self):
        code = self.combo_language.currentData()
        settings.write("language", code)
        self.language_changed.emit(code)

    def retranslate(self):
        self.title.setText(t("set.title"))
        self.subtitle.setText(t(self.SUBTITLES[self.segment.stack.currentIndex()]))
        self.row_language.set_texts(t("set.language"), t("set.language.desc"))
        self.group_appearance.set_title(t("set.group.appearance"))
        self.group_misc.set_title(t("set.group.misc"))
        self.row_icons.set_texts(t("set.icons"), t("set.icons.desc"))
        self.row_sidebar.set_texts(t("set.sidebar"), t("set.sidebar.desc"))
        self.row_tray.set_texts(t("set.tray"), t("set.tray.desc"))
        self.btn_general.setText(t("set.tab.misc"))
        self.btn_antiidle.setText(t("mod.anti_idle"))
        self.btn_keymapper.setText(t("mod.key_mapper"))
        self.btn_commands.setText(t("set.tab.commands"))
        for block, key in zip(self.blocks, ("cmd.decrypt", "cmd.snipping",
                                            "cmd.tesseract")):
            block.banner.set_text(t(key))
        self.segment.refresh_widths()


class _Placeholder(QWidget):
    def __init__(self, icon_name):
        super().__init__()
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)

        card = Card(padding=26, spacing=6)
        pic = QLabel()
        pic.setPixmap(icons.pixmap(icon_name, 22, style.FAINT))
        pic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.text = label("", "Caption")
        self.text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card.layout().addStretch(1)
        card.add(pic)
        card.add(self.text)
        card.layout().addStretch(1)

        box.addWidget(card)
        tr.changed.connect(self.retranslate)
        self.retranslate()

    def retranslate(self):
        self.text.setText(t("set.soon"))
