import sys

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QPalette
from PyQt6.QtWidgets import QApplication

from gui import config, icons, settings, style
from gui.lang import tr
from gui.window import MainWindow


def main() -> int:
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(settings.APP_NAME)

    app = QApplication(sys.argv)
    app.setApplicationName(settings.APP_NAME)

    app.setStyle("windows11")

    app.setFont(QFont("Segoe UI Variable Text"))

    accent = app.palette().color(QPalette.ColorRole.Highlight)
    if accent.saturation() > 60:
        style.set_accent(accent.name().upper())

    config.ensure()
    icons.use_set(settings.read("icon_set", "default"))

    hints = app.styleHints()
    style.set_dark(hints.colorScheme() == Qt.ColorScheme.Dark)
    hints.colorSchemeChanged.connect(
        lambda scheme: style.set_dark(scheme == Qt.ColorScheme.Dark))

    style.bus.changed.connect(lambda: app.setStyleSheet(style.QSS))
    app.setStyleSheet(style.QSS)
    app.setQuitOnLastWindowClosed(False)

    tr.set_language(settings.read("language", "en"))

    window = MainWindow()
    window.show()
    return app.exec()
