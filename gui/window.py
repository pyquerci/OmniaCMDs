import webbrowser

from PyQt6.QtCore import QEvent, QSize, Qt, QTimer, QUrl
from PyQt6.QtGui import QAction, QDesktopServices, QPalette
from PyQt6.QtWidgets import (QApplication, QHBoxLayout, QMainWindow, QMenu,
                             QMessageBox, QScrollArea, QSizePolicy,
                             QSpacerItem, QStackedWidget, QSystemTrayIcon,
                             QVBoxLayout, QWidget)

from gui import config
from gui import icons
from gui import paths
from gui import settings
from gui import style
from gui.lang import site, t, tr
from gui.pages import AboutPage
from core import encryption, snipping, tesseract
from core.anti_idle import AntiIdle
from core.key_mapper import KeyMapper
from gui.selector import Selector
from gui.pages import Dashboard, Settings, Tools
from gui.widgets import COLLAPSED, SIDEBAR_INSET, Sidebar


MIN_OVERLAY = 620
MIN_FIXED = 820
MIN_HEIGHT = 560


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(settings.APP_NAME)
        self.setWindowIcon(icons.app_icon())
        self.resize(settings.read_int("window/width", MIN_OVERLAY),
                    settings.read_int("window/height", MIN_HEIGHT))
        self.setMinimumSize(QSize(MIN_OVERLAY, MIN_HEIGHT))

        root = QWidget()
        root.setObjectName("Root")
        row = QHBoxLayout(root)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)

        self.sidebar = Sidebar()
        self.sidebar.navigate.connect(self.go_to)
        self.sidebar.navigate.connect(self._close_sidebar)
        self.sidebar.external.connect(self.open_link)
        self.sidebar.setParent(root)
        self._rail = QSpacerItem(COLLAPSED, 0)
        row.addSpacerItem(self._rail)

        self.dashboard = Dashboard()
        self.settings = Settings()
        self.tools = Tools()
        self.about = AboutPage()

        self.encryption = self.tools.encryption

        self.pages = QStackedWidget()
        for page in (self.dashboard, self.settings, self.tools, self.about):
            self.pages.addWidget(page)

        self.pages.currentChanged.connect(self._only_visible_page)

        content = QWidget()
        content.setObjectName("Root")
        box = QVBoxLayout(content)
        box.setContentsMargins(style.PAGE_MARGIN - SIDEBAR_INSET, 18,
                               style.PAGE_MARGIN, 18)
        box.addWidget(self.pages)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)

        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setWidget(content)
        row.addWidget(scroll, 1)

        self._root = root
        self.setCentralWidget(root)
        self.sidebar.raise_()
        self.set_sidebar_overlay(settings.read("sidebar", "overlay") == "overlay")
        self.sidebar.width_changed.connect(self._place_sidebar)
        QApplication.instance().installEventFilter(self)
        self._only_visible_page(0)

        self.dashboard.antiidle.card.state_changed.connect(
            lambda state: self.settings.set_locked("anti_idle", state != "stopped"))
        self.dashboard.keymapper.card.state_changed.connect(
            lambda state: self.settings.set_locked("key_mapper", state != "stopped"))

        self.settings.sidebar_changed.connect(self._sidebar_mode_chosen)
        for page in (self.settings.antiidle_page, self.settings.keymapper_page):
            page.saved.connect(self.dashboard.update_hotkeys)
        self.settings.screenshot_page.saved.connect(self.tools.snipping.reload)
        self.settings.screenshot_page.saved.connect(
            self.settings.keymapper_page.refresh_options)
        self.settings.tesseract_page.saved.connect(self.tools.snipping.reload)
        self.settings.tesseract_page.saved.connect(
            self.settings.keymapper_page.refresh_options)

        self.idle = AntiIdle()
        self.idle.play.connect(self._play)
        self.idle.state.connect(self._idle_state)
        idle_card = self.dashboard.antiidle.card
        idle_card.started.connect(lambda: self._start_idle(idle_card))
        idle_card.paused.connect(self.idle.pause)
        idle_card.resumed.connect(self.idle.resume)
        idle_card.stopped.connect(self.idle.close)

        self.module = KeyMapper()
        self.module.tool.connect(self._capture)
        self.module.play.connect(self._play)
        self.module.finished.connect(
            lambda: self.dashboard.keymapper.card.set_state("stopped"))
        card = self.dashboard.keymapper.card
        card.started.connect(lambda: self._start_module(card))
        card.stopped.connect(lambda: self._show_groups(card))
        self.settings.keymapper_page.saved.connect(
            lambda: self._show_groups(card) if not self.module.running else None)
        card.group_chosen.connect(self.module.load_group)
        self.module.finished.connect(lambda: self._show_groups(card))
        self._show_groups(card)
        card.stopped.connect(self.module.stop)

        self.tools.snipping.capture.connect(self._capture)
        self.tools.encryption.encrypt_requested.connect(self._encrypt)
        self.tools.encryption.decrypt_requested.connect(self._decrypt)

        self.settings.language_changed.connect(tr.set_language)
        tr.changed.connect(self.retranslate)

        self._build_tray()
        self._tray_hint_shown = False
        self._capturing = None

    def _show_groups(self, card):
        data = config.read("key_mapper")
        card.set_groups(list(data.get("GROUPS") or {}),
                        config.value(data, "MAIN", "mapping", "group", default=""))

    def _start_idle(self, card):
        self.repaint()
        QTimer.singleShot(0, lambda: self.idle.start() or card.set_state("stopped"))

    def _idle_state(self, state):
        self.dashboard.antiidle.card.set_state(state)

    def _start_module(self, card):
        self._show_groups(card)
        secret = card.secret()
        self.repaint()
        QTimer.singleShot(0, lambda: self.module.start(secret)
                          or card.set_state("stopped"))

    def _play(self, sound):
        QTimer.singleShot(0, lambda: snipping.play_file(sound))

    def _capture(self, mode, option):
        if self._capturing is not None:
            return
        self._capturing = snipping.hide_gui(mode) and self.isVisible() and not self.isMinimized()
        if not self._capturing:
            self._take(mode, option)
            return
        self.hide()
        QTimer.singleShot(140, lambda: self._take(mode, option))

    def _take(self, mode, option):
        picture = snipping.grab_screen()
        if picture is None:
            self._back()
            return
        if mode == "screenshot" and snipping.full_screen(option):
            self._store(picture, option)
            return
        self._selector = Selector(picture)
        self._selector.chosen.connect(
            lambda area: self._use(snipping.piece(picture, area), mode, option))
        self._selector.dropped.connect(self._back)
        self._selector.start()

    def _use(self, picture, mode, option):
        if mode == "tesseract":
            self._read(picture, option)
        else:
            self._store(picture, option)

    def _store(self, picture, option):
        snipping.save(picture, option)
        snipping.play("screenshot")
        self._back()

    def _read(self, picture, option):
        tesseract.to_clipboard(tesseract.read(picture, option))
        snipping.play("tesseract")
        self._back()

    def _back(self):
        if self._capturing:
            self.show()
        self._capturing = None

    def _encrypt(self, text, password):
        self._run(encryption.encrypt, text, password)

    def _decrypt(self, text, password):
        self._run(encryption.decrypt, text, password)

    def _run(self, action, text, password):
        try:
            self.tools.encryption.set_output(action(text, password))
        except ValueError as problem:
            key = "enc.missing" if str(problem) == encryption.MISSING else "enc.failed"
            self.tools.encryption.set_output(t(key))

    def _sidebar_mode_chosen(self, overlay):
        self.set_sidebar_overlay(overlay)
        if self.sidebar.open != (not overlay):
            self.sidebar.toggle()

    def set_sidebar_overlay(self, overlay):
        self.sidebar.floating = overlay
        self.setMinimumWidth(MIN_OVERLAY if overlay else MIN_FIXED)
        self._place_sidebar()

    def _close_sidebar(self, *_):
        if self.sidebar.floating and self.sidebar.open:
            self.sidebar.toggle()

    def _place_sidebar(self):
        root = self._root
        if root is None:
            return
        self.sidebar.setGeometry(0, 0, self.sidebar.width(), root.height())
        rail = COLLAPSED if self.sidebar.floating else self.sidebar.width()
        self._rail.changeSize(rail, 0)
        root.layout().invalidate()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._place_sidebar()

    def eventFilter(self, watched, event):
        if (event.type() == QEvent.Type.MouseButtonPress and self.sidebar.open
                and self.sidebar.floating and self.isActiveWindow()):
            where = self.sidebar.mapFromGlobal(event.globalPosition().toPoint())
            if not self.sidebar.rect().contains(where):
                self.sidebar.toggle()
        return super().eventFilter(watched, event)

    def changeEvent(self, event):
        if event.type() == QEvent.Type.ApplicationPaletteChange:
            accent = QApplication.palette().color(QPalette.ColorRole.Highlight)
            if accent.saturation() > 60:
                style.set_accent(accent.name().upper())
        super().changeEvent(event)

    def _only_visible_page(self, index):
        for i in range(self.pages.count()):
            page = self.pages.widget(i)
            page.setSizePolicy(
                QSizePolicy.Policy.Preferred,
                QSizePolicy.Policy.Preferred if i == index else QSizePolicy.Policy.Ignored)
        self.pages.currentWidget().adjustSize()

    def go_to(self, key: str):
        self.pages.setCurrentIndex({"dashboard": 0, "settings": 1, "tools": 2, "about": 3}[key])
        self.sidebar.select(key)

    def open_link(self, key: str):
        if key == "root":
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(paths.ROOT)))
            return
        webbrowser.open(site("donate" if key == "donate" else "index"))

    def _build_tray(self):
        self.tray = QSystemTrayIcon(icons.app_icon(), self)
        menu = QMenu()

        self.act_show = QAction(icons.icon("dashboard", 16, style.MUTED), "", self)
        self.act_settings = QAction(icons.icon("settings", 16, style.MUTED), "", self)
        self.act_website = QAction(icons.icon("website", 16, style.MUTED), "", self)
        self.act_quit = QAction(icons.icon("close", 16, style.MUTED), "", self)

        self.act_show.triggered.connect(self.restore)
        self.act_settings.triggered.connect(lambda: (self.restore(), self.go_to("settings")))
        self.act_website.triggered.connect(lambda: self.open_link("website"))
        self.act_quit.triggered.connect(self.quit_app)

        menu.addAction(self.act_show)
        menu.addAction(self.act_settings)
        menu.addAction(self.act_website)
        menu.addSeparator()
        menu.addAction(self.act_quit)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._tray_clicked)

        self.settings.tray_switch.toggled.connect(self.tray.setVisible)
        self.tray.setVisible(self.settings.tray_switch.isChecked())
        style.bus.changed.connect(self._redraw_tray_icons)
        self.retranslate()

    def _redraw_tray_icons(self):
        for action, name in ((self.act_show, "dashboard"), (self.act_settings, "settings"),
                             (self.act_website, "website"), (self.act_quit, "close")):
            action.setIcon(icons.icon(name, 16, style.MUTED))

    def _tray_clicked(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.DoubleClick,
                      QSystemTrayIcon.ActivationReason.Trigger):
            self.restore()

    def restore(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _save_size(self):
        settings.write("window/width", self.width())
        settings.write("window/height", self.height())

    def running_modules(self) -> list:
        return [t(f"mod.{module.key}")
                for module in (self.dashboard.antiidle, self.dashboard.keymapper)
                if module.card.state() != "stopped"]

    def _warn_running(self, names) -> None:
        box = QMessageBox(self)
        box.setWindowTitle(settings.APP_NAME)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setText(t("quit.running.title"))
        joined = f" {t('list.and')} ".join(names)
        box.setInformativeText(t("quit.running.body").format(names=joined))
        box.addButton(t("quit.running.ok"), QMessageBox.ButtonRole.AcceptRole)
        box.exec()

    def quit_app(self):
        running = self.running_modules()
        if running:
            self.show()
            self.raise_()
            self.go_to("dashboard")
            self._warn_running(running)
            return
        self._save_size()
        self.module.stop()
        self.idle.close()
        self.tray.hide()
        QApplication.instance().quit()

    def closeEvent(self, event):
        self._save_size()
        running = self.running_modules()
        if running and not (self.settings.tray_switch.isChecked()
                            and self.tray.isSystemTrayAvailable()):
            event.ignore()
            self.go_to("dashboard")
            self._warn_running(running)
            return
        if self.settings.tray_switch.isChecked() and self.tray.isSystemTrayAvailable():
            event.ignore()
            self.hide()
            if not self._tray_hint_shown:
                self.tray.showMessage(t("tray.hidden.title").format(app=settings.APP_NAME),
                                      t("tray.hidden.body"),
                                      icons.app_icon(), 4000)
                self._tray_hint_shown = True
            return

        event.accept()
        self.quit_app()

    def retranslate(self):
        self.setWindowTitle(settings.APP_NAME)
        self.act_show.setText(t("tray.show"))
        self.act_settings.setText(t("tray.settings"))
        self.act_website.setText(t("tray.website"))
        self.act_quit.setText(t("tray.quit"))
        self.tray.setToolTip(f"{settings.APP_NAME} - {t('app.tagline')}")
