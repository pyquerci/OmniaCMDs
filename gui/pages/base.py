from PyQt6.QtWidgets import QVBoxLayout, QWidget

from gui.lang import tr
from gui.widgets import label


class Page(QWidget):
    def __init__(self):
        super().__init__()
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(0, 0, 0, 0)
        self.box.setSpacing(14)

        head = QVBoxLayout()
        head.setSpacing(1)
        self.title = label("", "Title")
        self.subtitle = label("", "Subtitle")
        head.addWidget(self.title)
        head.addWidget(self.subtitle)
        self.box.addLayout(head)

        tr.changed.connect(self.retranslate)

    def retranslate(self):
        pass
