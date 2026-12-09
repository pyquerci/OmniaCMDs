from PyQt6.QtCore import QEvent
from PyQt6.QtGui import QFontMetrics
from PyQt6.QtWidgets import QVBoxLayout, QWidget

from gui import config
from gui.lang import t
from gui.pages.base import Page
from gui.widgets import (PAUSED, RUNNING, STOPPED, Block, ModuleCard,
                         StatusPill)

PILL_SIDES = 26


class Module(QWidget):
    def __init__(self, key, card):
        super().__init__()
        self.key = key
        self.card = card
        self.pill = StatusPill()
        self.block = Block(key, card, closed=True)
        self.block.banner.add_widget(self.pill)
        self.banner = self.block.banner
        card.state_changed.connect(self.set_state)

        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.addWidget(self.block)
        self.set_state(STOPPED)

    def set_state(self, state):
        self.banner.set_state(state)
        self.banner.set_text(t(f"mod.{self.key}"))
        self.pill.set_state(state)
        self._fit_pill()

    def changeEvent(self, event):
        """The screen may change scale under the window, and with it the font."""
        super().changeEvent(event)
        if event.type() == QEvent.Type.FontChange:
            self._fit_pill()

    def _fit_pill(self):
        """Wide enough for the longest word in this language, so the pill keeps
        its size as the state changes. The height is left to the font."""
        metrics = QFontMetrics(self.pill.font())
        widest = max(metrics.horizontalAdvance(t(f"state.{state}"))
                     for state in (RUNNING, PAUSED, STOPPED))
        self.pill.setMinimumWidth(widest + PILL_SIDES)


class Dashboard(Page):
    def __init__(self):
        super().__init__()
        self.antiidle = Module("anti_idle", ModuleCard("anti_idle", pausable=True))
        self.keymapper = Module("key_mapper",
                                ModuleCard("key_mapper", pausable=False,
                                           password=True, groups=True))
        self.box.setSpacing(16)
        for module in (self.antiidle, self.keymapper):
            self.box.addWidget(module)
        self.box.addStretch(1)
        self.update_hotkeys()
        self.retranslate()

    def update_hotkeys(self):
        anti_idle = config.read("anti_idle")
        self.antiidle.card.set_hotkey("startpause", _keys(config.value(
            anti_idle, "MAIN", "shortcuts", "resume/pause", default="alt+f9")))
        self.antiidle.card.set_hotkey("stop", _keys(config.value(
            anti_idle, "MAIN", "shortcuts", "stop", default="alt+f10")))
        self.keymapper.card.set_hotkey("stop", _keys(config.value(
            config.read("key_mapper"), "MAIN", "shortcuts", "stop", default="alt+f3")))

    def retranslate(self):
        self.title.setText(t("dash.title"))
        self.subtitle.setText(t("dash.subtitle"))
        for module in (self.antiidle, self.keymapper):
            module.set_state(module.banner.property("state"))


def _keys(shortcut) -> list:
    return [part.strip().upper() for part in str(shortcut).split("+") if part.strip()]
