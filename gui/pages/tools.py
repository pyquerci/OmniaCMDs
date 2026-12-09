from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtWidgets import (QApplication, QHBoxLayout, QLineEdit,
                             QPlainTextEdit, QPushButton, QSizePolicy,
                             QVBoxLayout, QWidget)

from gui import icons, style
from gui.lang import t, tr
from gui.pages.base import Page
from gui.main import screenshot, tesseract
from gui.widgets import (PICKER_WIDTH, Card, Group, Segmented, SettingRow,
                         combo, label)


CIPHER = "Fernet · SHA-256 · base64"


def _elastic(edit, least=64):
    edit.setMinimumHeight(least)
    edit.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)


class EncryptionConfig(QWidget):
    def __init__(self):
        super().__init__()
        self.note = label("", "Faint", wrap=True)

        self.method = QLineEdit(CIPHER)
        self.method.setEnabled(False)
        self.method.setMinimumWidth(220)
        self.method.setMinimumHeight(style.ROW_H)
        self.row_method = SettingRow(self.method)
        self.group = Group([self.row_method])

        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(12)
        box.addWidget(self.note)
        box.addWidget(self.group)

        tr.changed.connect(self.retranslate)
        self.retranslate()

    def retranslate(self):
        self.note.setText(t("enc.nofile"))
        self.group.set_title(t("km.group.general"))
        self.row_method.set_texts(t("enc.method"), t("enc.method.desc"))


class EncryptionTab(QWidget):
    encrypt_requested = pyqtSignal(str, str)
    decrypt_requested = pyqtSignal(str, str)

    def __init__(self):
        super().__init__()
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(0, 0, 0, 0)
        tr.changed.connect(self.retranslate)
        card = Card()

        key_row = QHBoxLayout()
        key_row.setSpacing(7)
        self.key_label = label("", "Caption")
        self.key_label.setFixedWidth(48)
        self.key_edit = QLineEdit()
        self.key_edit.setMinimumHeight(style.ROW_H)
        self.key_edit.setEchoMode(QLineEdit.EchoMode.Password)

        self.btn_eye = QPushButton()
        self.btn_eye.setCheckable(True)
        self.btn_eye.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_eye.setFixedWidth(style.ROW_H)
        self.btn_eye.setIconSize(QSize(16, 16))
        self.btn_eye.toggled.connect(self._update_eye)
        self._update_eye(False)
        self.btn_eye.toggled.connect(lambda on: self.key_edit.setEchoMode(
            QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password))
        key_row.addWidget(self.key_label)
        key_row.addWidget(self.key_edit, 1)
        key_row.addWidget(self.btn_eye)
        card.add(key_row)

        self.input_label = label("", "Caption")
        self.input_edit = QPlainTextEdit()
        _elastic(self.input_edit)
        card.add(self.input_label)
        card.add(self.input_edit, 1)

        actions = QHBoxLayout()
        actions.setSpacing(7)
        self.btn_encrypt = QPushButton()
        self.btn_encrypt.setIcon(icons.icon("encrypt", 16, style.MUTED))
        self.btn_decrypt = QPushButton()
        self.btn_decrypt.setIcon(icons.icon("decrypt", 16, style.MUTED))
        self.btn_copy = QPushButton()
        self.btn_copy.setIcon(icons.icon("copy", 16, style.MUTED))
        self.btn_copy.clicked.connect(self._copy)
        self.btn_clear = QPushButton()
        self.btn_clear.setIcon(icons.icon("clear", 16, style.MUTED))
        for btn in (self.btn_encrypt, self.btn_decrypt, self.btn_copy, self.btn_clear):
            btn.setMinimumHeight(style.ROW_H)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_encrypt.clicked.connect(
            lambda: self.encrypt_requested.emit(self.input_text(), self.key()))
        self.btn_decrypt.clicked.connect(
            lambda: self.decrypt_requested.emit(self.input_text(), self.key()))
        self.btn_clear.clicked.connect(self.clear)
        actions.addWidget(self.btn_encrypt)
        actions.addWidget(self.btn_decrypt)
        actions.addWidget(self.btn_copy)
        actions.addStretch(1)
        actions.addWidget(self.btn_clear)

        self.output_label = label("", "Caption")
        self.output_edit = QPlainTextEdit()
        _elastic(self.output_edit)
        self.output_edit.setReadOnly(True)
        card.add(self.output_label)
        card.add(self.output_edit, 1)

        card.add(actions)

        self.box.addWidget(card, 1)
        style.bus.changed.connect(self._redraw_icons)
        self.key_edit.textChanged.connect(self._check_ready)
        self.input_edit.textChanged.connect(self._check_ready)
        self._check_ready()
        self.retranslate()

    def _check_ready(self, *_):
        ready = bool(self.key_edit.text().strip()
                     and self.input_edit.toPlainText().strip())
        self.btn_encrypt.setEnabled(ready)
        self.btn_decrypt.setEnabled(ready)

    def _update_eye(self, visible):
        self.btn_eye.setIcon(icons.icon("eye_off" if visible else "eye", 16, style.MUTED))

    def _redraw_icons(self):
        for button, name in ((self.btn_encrypt, "encrypt"), (self.btn_decrypt, "decrypt"),
                               (self.btn_copy, "copy"), (self.btn_clear, "clear")):
            button.setIcon(icons.icon(name, 16, style.MUTED))

    def input_text(self) -> str:
        return self.input_edit.toPlainText()

    def key(self) -> str:
        return self.key_edit.text()

    def set_output(self, text: str):
        self.output_edit.setPlainText(text)

    def clear(self):
        self.input_edit.clear()
        self.output_edit.clear()

    def _copy(self):
        QApplication.clipboard().setText(self.output_edit.toPlainText())

    def retranslate(self):
        self.key_label.setText(t("enc.key"))
        self.key_edit.setPlaceholderText(t("enc.key.ph"))
        self.btn_eye.setToolTip(t("enc.reveal"))
        self.input_label.setText(t("enc.input"))
        self.input_edit.setPlaceholderText(t("enc.input.ph"))
        self.output_label.setText(t("enc.output"))
        self.output_edit.setPlaceholderText(t("enc.output.ph"))
        self.btn_encrypt.setText(t("enc.encrypt"))
        self.btn_decrypt.setText(t("enc.decrypt"))
        self.btn_copy.setText(t("enc.copy"))
        self.btn_clear.setText(t("enc.clear"))


class SnippingTab(QWidget):
    capture = pyqtSignal(str, str)

    def __init__(self):
        super().__init__()
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(0, 0, 0, 0)
        card = Card()

        self.mode_label = label("", "Caption")
        self.mode = combo([], width=PICKER_WIDTH)
        self.mode.currentIndexChanged.connect(self._fill_options)
        card.add(self.mode_label)
        card.add(self.mode)

        self.option_label = label("", "Caption")
        self.option = combo([], width=PICKER_WIDTH)
        card.add(self.option_label)
        card.add(self.option)

        card.add_space(4)
        self.btn_capture = QPushButton()
        self.btn_capture.setIcon(icons.icon("snipping", 16, style.MUTED))
        self.btn_capture.setMinimumHeight(style.ROW_H)
        self.btn_capture.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_capture.clicked.connect(
            lambda: self.capture.emit(self.mode.currentData(), self.option.currentText()))
        actions = QHBoxLayout()
        actions.setSpacing(8)
        actions.addWidget(self.btn_capture)
        actions.addStretch(1)
        card.add(actions)

        self.box.addWidget(card)
        self.box.addStretch(1)

        tr.changed.connect(self.retranslate)
        style.bus.changed.connect(self._redraw_icons)
        self.retranslate()
        self.reload()

    def reload(self):
        self._fill_options()

    def _fill_options(self):
        chosen = self.option.currentText()
        self.option.clear()
        names = (screenshot.options_of() if self.mode.currentData() == "screenshot"
                 else tesseract.options_of())
        for name in names:
            self.option.addItem(name, name)
        index = self.option.findText(chosen)
        self.option.setCurrentIndex(index if index >= 0 else 0)

    def _redraw_icons(self):
        self.btn_capture.setIcon(icons.icon("snipping", 16, style.MUTED))

    def retranslate(self):
        chosen = self.mode.currentData()
        self.mode.blockSignals(True)
        self.mode.clear()
        self.mode.addItem(t("sn.mode.screenshot"), "screenshot")
        self.mode.addItem(t("sn.mode.tesseract"), "tesseract")
        index = self.mode.findData(chosen)
        self.mode.setCurrentIndex(index if index >= 0 else 0)
        self.mode.blockSignals(False)
        self.mode_label.setText(t("sn.mode"))
        self.option_label.setText(t("sn.option"))
        self.btn_capture.setText(t("sn.capture"))


class Tools(Page):
    SUBTITLES = ("tools.sub.encryption", "tools.sub.snipping")

    def __init__(self):
        super().__init__()
        self.segment = Segmented()
        self.encryption = EncryptionTab()
        self.snipping = SnippingTab()
        self.btn_encryption = self.segment.add_page(self.encryption)
        self.btn_snipping = self.segment.add_page(self.snipping)
        self.box.addWidget(self.segment, 1)
        self.segment.switched.connect(self.retranslate)
        self.retranslate()

    def retranslate(self):
        self.title.setText(t("tools.page.title"))
        self.subtitle.setText(t(self.SUBTITLES[self.segment.stack.currentIndex()]))
        self.btn_encryption.setText(t("tools.tab.encryption"))
        self.btn_snipping.setText(t("set.tab.snipping"))
        self.segment.refresh_widths()
