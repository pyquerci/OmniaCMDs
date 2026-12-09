import webbrowser

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from gui import icons
from gui import settings
from gui import style
from gui.lang import site, t, tr
from gui.pages.base import Page
from gui.widgets import Card, Group, Segmented, SettingRow, label

LICENCE_URL = "https://www.gnu.org/licenses/gpl-3.0.html"


class AboutPage(Page):
    SUBTITLES = ("about.sub.welcome", "about.sub.details")

    def __init__(self):
        super().__init__()
        self.segment = Segmented()
        self.btn_welcome = self.segment.add_page(self._welcome_tab())
        self.btn_details = self.segment.add_page(self._details_tab())
        self.box.addWidget(self.segment, 1)
        self.segment.switched.connect(self.retranslate)

        tr.changed.connect(self.retranslate)
        style.bus.changed.connect(self._redraw_icons)
        self.retranslate()

    def _welcome_tab(self) -> QWidget:
        tab = QWidget()
        box = QVBoxLayout(tab)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(14)

        card = Card()
        self.welcome = label("", "Body", wrap=True)
        self.copyright = label("", "Faint")
        card.add(self.welcome)
        card.add_space(14)
        card.add(self.copyright)
        box.addWidget(card)

        self.btn_site = self._link("website", "index")
        self.btn_docs = self._link("documentation", "docs")
        self.btn_donate = self._link("support", "donate")
        row = QHBoxLayout()
        row.setSpacing(8)
        for button in (self.btn_site, self.btn_docs, self.btn_donate):
            row.addWidget(button)
        row.addStretch(1)
        box.addLayout(row)
        box.addStretch(1)
        return tab

    def _details_tab(self) -> QWidget:
        tab = QWidget()
        box = QVBoxLayout(tab)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(20)

        self.btn_licence = QPushButton()
        self.btn_licence.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_licence.clicked.connect(lambda: webbrowser.open(LICENCE_URL))
        self.row_version = SettingRow(label(settings.APP_VERSION, "Muted"))
        self.row_author = SettingRow(label("Andrea Querci", "Muted"))
        self.row_licence = SettingRow(self.btn_licence)
        self.group_info = Group([self.row_version, self.row_author, self.row_licence])
        box.addWidget(self.group_info)
        box.addStretch(1)
        return tab

    def _link(self, icon_name, page) -> QPushButton:
        button = QPushButton()
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setIcon(icons.icon(icon_name, 16, style.MUTED))
        button.clicked.connect(lambda: webbrowser.open(site(page)))
        return button

    def _redraw_icons(self):
        for button, name in ((self.btn_site, "website"), (self.btn_docs, "documentation"),
                             (self.btn_donate, "support")):
            button.setIcon(icons.icon(name, 16, style.MUTED))

    def retranslate(self):
        self.title.setText(t("about.page.title"))
        self.subtitle.setText(t(self.SUBTITLES[self.segment.stack.currentIndex()]))
        self.btn_welcome.setText(t("about.tab.welcome"))
        self.btn_details.setText(t("about.tab.details"))
        self.welcome.setText(t("about.welcome").format(app=settings.APP_NAME))
        self.copyright.setText(t("about.copyright"))
        self.group_info.set_title(t("about.info"))
        self.btn_site.setText(t("about.site"))
        self.btn_docs.setText(t("about.docs"))
        self.btn_donate.setText(t("about.donate"))
        self.row_version.set_texts(t("about.version"), t("about.version.desc"))
        self.row_author.set_texts(t("about.author"), t("about.author.desc"))
        self.row_licence.set_texts(
            t("about.licence"),
            t("about.licence.desc").format(app=settings.APP_NAME))
        self.btn_licence.setText(t("about.licence.value"))
        self.segment.refresh_widths()
