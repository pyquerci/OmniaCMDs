from PyQt6.QtCore import (QEasingCurve, QPoint, QPropertyAnimation, QRect,
                          QRectF, QSize, Qt, QTimer, pyqtProperty, pyqtSignal)
import os
from pathlib import Path

from PyQt6.QtGui import QColor, QFontMetrics, QPainter, QPen
from PyQt6.QtWidgets import (QAbstractButton, QButtonGroup, QComboBox, QFrame,
                             QGraphicsDropShadowEffect,
                             QGridLayout, QHBoxLayout, QLabel, QListView,
                             QLineEdit, QListWidget, QListWidgetItem, QPushButton,
                             QScrollArea, QSizePolicy, QSpinBox, QStackedWidget,
                             QStyle, QStyledItemDelegate, QStyleOptionViewItem,
                             QVBoxLayout, QWidget)

from gui import icons, paths
from gui import style
from gui.lang import t, tr


STOPPED, RUNNING, PAUSED = "stopped", "running", "paused"

HAND = Qt.CursorShape.PointingHandCursor


CAPTION_W = 96
ALT_W = 48
PLUS_W = 20
KEY_W = 84

EXPANDED, COLLAPSED = 224, 56
SIDEBAR_INSET = 8


def label(text="", name=None, wrap=False) -> QLabel:
    lab = QLabel(text)
    if name:
        lab.setObjectName(name)
    lab.setWordWrap(wrap)
    return lab


class Line(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("Line")
        self.setFixedHeight(1)


class Card(QFrame):
    def __init__(self, padding=style.CARD_PAD, spacing=style.CARD_SPACING):
        super().__init__()
        self.setObjectName("Card")
        box = QVBoxLayout(self)
        box.setContentsMargins(padding, padding, padding, padding)
        box.setSpacing(spacing)

    def add(self, item, stretch=0):
        if isinstance(item, QWidget):
            self.layout().addWidget(item, stretch)
        else:
            self.layout().addLayout(item, stretch)

    def add_space(self, pixels):
        self.layout().addSpacing(pixels)


class IconButton(QPushButton):
    def __init__(self, name, tooltip="", size=26, icon_size=15, color=None, light=False):
        super().__init__()
        self.setObjectName("Icon" if light else "IconLight")
        self.setFixedSize(size, size)
        self.setIconSize(QSize(icon_size, icon_size))
        self.setIcon(icons.icon(name, icon_size, color or (style.NAV_TEXT if light else style.MUTED)))
        self.setCursor(HAND)
        self.setToolTip(tooltip)


class ModuleIcon(QLabel):
    def __init__(self, name, size=style.ICON_SIZE):
        super().__init__()
        self.name, self.size = name, size
        self.setFixedSize(size + 4, size + 4)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.redraw()
        style.bus.changed.connect(self.redraw)

    def redraw(self, *_):
        self.setPixmap(icons.pixmap(self.name, self.size, style.TEXT))


class StatusPill(QLabel):
    def __init__(self):
        super().__init__()
        self.setObjectName("StatusPill")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)

    def set_state(self, state):
        self.setProperty("state", state)
        self.setText(t(f"state.{state}"))
        self.style().unpolish(self)
        self.style().polish(self)


class KeyCap(QLabel):
    def __init__(self, text, width=KEY_W, fixed=False):
        super().__init__(text.upper())
        self.setObjectName("KeyCapAlt" if fixed else "KeyCap")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFixedHeight(style.ROW_H)
        self.setMinimumWidth(width)


class HotkeyList(QWidget):
    MAX_KEYS = 2
    RIGHE_MIN = 2

    def __init__(self, rows):
        super().__init__()
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setHorizontalSpacing(0)
        self.grid.setVerticalSpacing(5)
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)

        self.grid.setColumnMinimumWidth(0, CAPTION_W)

        self.setMinimumHeight(self.RIGHE_MIN * style.ROW_H
                              + (self.RIGHE_MIN - 1) * self.grid.verticalSpacing())
        self.grid.setRowStretch(self.MAX_KEYS, 1)
        for i in range(self.MAX_KEYS):
            self.grid.setColumnMinimumWidth(1 + i * 2, ALT_W)
            if i:
                self.grid.setColumnMinimumWidth(i * 2, PLUS_W)

        self.captions = {}
        self._keys = {}
        for row, (key, keys) in enumerate(rows):
            caption = label("", "Caption")
            self.grid.addWidget(caption, row, 0, Qt.AlignmentFlag.AlignVCenter)
            self.captions[key] = caption
            self._keys[key] = row
            self.set_keys(key, keys)

    def set_keys(self, which, keys):
        row = self._keys[which]
        for col in range(1, self.MAX_KEYS * 2):
            item = self.grid.itemAtPosition(row, col)
            if item and item.widget():
                old = item.widget()
                self.grid.removeWidget(old)
                old.setParent(None)
                old.deleteLater()
        col = 1
        for i, key in enumerate(keys[:self.MAX_KEYS]):
            if i:
                plus = label("+", "Faint")
                plus.setAlignment(Qt.AlignmentFlag.AlignCenter)
                self.grid.addWidget(plus, row, col)
                col += 1
            self.grid.addWidget(KeyCap(key, ALT_W, fixed=i == 0), row, col)
            col += 1

    def set_caption(self, which, text):
        self.captions[which].setText(text)


class Switch(QAbstractButton):
    def __init__(self):
        super().__init__()
        self.setCheckable(True)
        self.setCursor(HAND)
        self.setFixedSize(40, 20)
        self._pos = 0.0
        self._anim = QPropertyAnimation(self, b"knob", self)
        self._anim.setDuration(130)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.toggled.connect(self._animate)

    def get_knob(self):
        return self._pos

    def set_knob(self, v):
        self._pos = v
        self.update()

    knob = pyqtProperty(float, fget=get_knob, fset=set_knob)

    def _animate(self, checked):
        self._anim.stop()
        self._anim.setStartValue(self._pos)
        self._anim.setEndValue(1.0 if checked else 0.0)
        self._anim.start()

    def sizeHint(self):
        return QSize(40, 20)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        on = self.isChecked()
        live = self.isEnabled()
        body = (style.ACCENT if on else style.FIELD) if live else style.BG
        edge = (style.ACCENT if on else style.BORDER_DARK) if live else style.BORDER
        p.setBrush(QColor(body))
        p.setPen(QPen(QColor(edge), 1))
        p.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1, self.height() - 1), 9, 9)

        r = 6.0
        x = 4.0 + self._pos * (self.width() - 8 - r * 2)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(("#FFFFFF" if on else style.MUTED) if live else style.FAINT))
        p.drawEllipse(QRectF(x, self.height() / 2 - r, r * 2, r * 2))
        p.end()


class Segmented(QWidget):
    switched = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(12)

        self.bar = QFrame()
        self.bar.setObjectName("Segment")
        self._bar_lay = QHBoxLayout(self.bar)
        self._bar_lay.setContentsMargins(0, 0, 0, 0)
        self._bar_lay.setSpacing(7)

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.bar)
        row.addStretch(1)

        self.stack = QStackedWidget()
        self.stack.currentChanged.connect(self.switched)
        self.buttons = []
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        box.addLayout(row)
        box.addWidget(self.stack, 1)

    def add_pill(self, checkable=True, first=False) -> QPushButton:
        btn = QPushButton()
        btn.setObjectName("Seg")
        btn.setCheckable(checkable)
        btn.setCursor(HAND)
        self._group.addButton(btn)
        if first:
            self._bar_lay.insertWidget(0, btn)
        else:
            self._bar_lay.addWidget(btn)
        return btn

    def add_page(self, widget, header=None) -> QPushButton:
        index = self.stack.count()
        btn = self.add_pill()
        btn.clicked.connect(lambda _, i=index: self.stack.setCurrentIndex(i))
        if index == 0:
            btn.setChecked(True)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setSizePolicy(QSizePolicy.Policy.Preferred,
                             QSizePolicy.Policy.Ignored)
        scroll.setWidget(widget)

        widget.setAutoFillBackground(False)

        if header is None:
            self.stack.addWidget(scroll)
        else:
            container = QWidget()
            column = QVBoxLayout(container)
            column.setContentsMargins(0, 0, 0, 0)
            column.setSpacing(12)
            column.addWidget(header)
            column.addWidget(scroll, 1)
            self.stack.addWidget(container)

        self.buttons.append(btn)
        return btn

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh_widths()

    def refresh_widths(self):
        for btn in self.buttons:
            width = QFontMetrics(btn.font()).horizontalAdvance(btn.text())
            btn.setMinimumWidth(width + 38)


class _ComboDelegate(QStyledItemDelegate):
    def __init__(self, combo):
        super().__init__(combo)
        self.combo = combo

    def sizeHint(self, option, index):
        size = super().sizeHint(option, index)
        size.setHeight(36)
        return size

    def paint(self, painter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(option.rect).adjusted(2, 1, -2, -1)
        current = index.row() == self.combo.currentIndex()
        sopra = bool(option.state & QStyle.StateFlag.State_MouseOver)

        if current or sopra:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(style.NAV_SEL if current else style.NAV_HOVER))
            painter.drawRoundedRect(rect, 4, 4)
        if current:
            painter.setBrush(QColor(style.ACCENT))
            h = rect.height() * 0.5
            painter.drawRoundedRect(QRectF(rect.left() + 3, rect.center().y() - h / 2, 3, h), 1.5, 1.5)

        painter.setPen(QColor(style.TEXT))
        painter.drawText(rect.adjusted(14, 0, -8, 0),
                         int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft),
                         index.data())
        painter.restore()


class ComboBox(QComboBox):
    def __init__(self):
        super().__init__()
        self.setCursor(HAND)
        view = QListView()
        view.setMouseTracking(True)
        view.setSpacing(0)
        self.setView(view)
        self.setItemDelegate(_ComboDelegate(self))
        self._chevron = icons.pixmap("chevron", 14, style.MUTED)
        style.bus.changed.connect(self._redraw_chevron)

    def _redraw_chevron(self):
        self._chevron = icons.pixmap("chevron", 14, style.MUTED)
        self.update()

    def wheelEvent(self, event):
        event.ignore()

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        p.drawPixmap(self.width() - 22, (self.height() - 14) // 2, self._chevron)
        p.end()


class SpinBox(QSpinBox):
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(style.ROW_H)

    def wheelEvent(self, event):
        event.ignore()


class SettingRow(QWidget):
    def __init__(self, control):
        super().__init__()
        box = QHBoxLayout(self)
        box.setContentsMargins(0, 2, 0, 2)
        box.setSpacing(16)

        texts = QVBoxLayout()
        texts.setSpacing(1)
        self.title = label("", "RowTitle")
        self.desc = label("", "Caption", wrap=True)
        texts.addWidget(self.title)
        texts.addWidget(self.desc)

        box.addLayout(texts, 1)

        self.state = None
        if isinstance(control, Switch):
            self.state = label("", "Caption")
            self.state.setMinimumWidth(78)
            self.state.setAlignment(Qt.AlignmentFlag.AlignRight
                                    | Qt.AlignmentFlag.AlignVCenter)
            control.toggled.connect(self._aggiorna_stato)
            box.addWidget(self.state, 0, Qt.AlignmentFlag.AlignTop)

        box.addWidget(control, 0, Qt.AlignmentFlag.AlignTop)
        self.control = control
        self._aggiorna_stato()

    def _aggiorna_stato(self, *_):
        if self.state is not None:
            self.state.setText(t("toggle.on" if self.control.isChecked()
                                 else "toggle.off"))

    def set_texts(self, title, desc):
        self.title.setText(title)
        self.desc.setText(desc)
        self._aggiorna_stato()


class Pair(QWidget):
    def __init__(self, left, right):
        super().__init__()
        box = QHBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(8)
        box.addWidget(left)
        box.addWidget(right)
        self.left, self.right = left, right


class _NumberDelegate(QStyledItemDelegate):
    WIDTH = 30

    def paint(self, painter, option, index):
        painter.save()
        painter.setPen(QColor(style.FAINT))
        numbers = QRect(option.rect.left() + 4, option.rect.top(),
                       self.WIDTH - 8, option.rect.height())
        painter.drawText(numbers, int(Qt.AlignmentFlag.AlignRight
                                     | Qt.AlignmentFlag.AlignVCenter),
                         str(index.row() + 1))
        painter.restore()

        shifted = QStyleOptionViewItem(option)
        shifted.rect = option.rect.adjusted(self.WIDTH, 0, 0, 0)
        super().paint(painter, shifted, index)

    def updateEditorGeometry(self, editor, option, index):
        super().updateEditorGeometry(editor, option, index)
        editor.setGeometry(option.rect.adjusted(self.WIDTH, 0, 0, 0))


class EditableList(QWidget):
    changed = pyqtSignal()

    def __init__(self, height=110, numbered=False):
        super().__init__()
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(LIST_GAP)

        self.list_widget = QListWidget()
        self.list_widget.setMinimumHeight(height)
        self.list_widget.itemChanged.connect(self.changed)
        if numbered:
            self.list_widget.setItemDelegate(_NumberDelegate(self.list_widget))
        box.addWidget(self.list_widget)

        buttons_row = QHBoxLayout()
        buttons_row.setSpacing(8)
        self.btn_add = QPushButton()
        self.btn_add.setCursor(HAND)
        self.btn_add.setIcon(icons.icon("add", 16))
        self.btn_add.clicked.connect(self._add)
        self.btn_del = QPushButton()
        self.btn_del.setCursor(HAND)
        self.btn_del.setIcon(icons.icon("clear", 16))
        self.btn_del.clicked.connect(self._remove)
        buttons_row.addWidget(self.btn_add)
        buttons_row.addWidget(self.btn_del)
        buttons_row.addStretch(1)
        box.addLayout(buttons_row)

        tr.changed.connect(self.retranslate)
        self.retranslate()

    def _add(self):
        item = QListWidgetItem(t("lista.nuova"))
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
        self.list_widget.addItem(item)
        self.list_widget.editItem(item)
        self.changed.emit()

    def _remove(self):
        for item in self.list_widget.selectedItems():
            self.list_widget.takeItem(self.list_widget.row(item))
        self.changed.emit()

    def set_items(self, items):
        self.list_widget.clear()
        for text in items or []:
            item = QListWidgetItem(str(text))
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
            self.list_widget.addItem(item)

    def items(self) -> list:
        return [self.list_widget.item(i).text() for i in range(self.list_widget.count())]

    def retranslate(self):
        self.btn_add.setText(t("lista.aggiungi"))
        self.btn_del.setText(t("lista.rimuovi"))


LIST_GAP = 16
ROW_GAP = 16
REMOVE_COLUMN = 40
UNIT_WIDTH = 132
PICKER_WIDTH = 160
CARD_FIELD = 200


def combo(items, width=96) -> "ComboBox":
    box = ComboBox()
    for text, data in items:
        box.addItem(text, data)
    box.setMinimumWidth(width)
    return box


def number(maximum=100000, width=96) -> "SpinBox":
    box = SpinBox()
    box.setRange(0, maximum)
    box.setFixedWidth(width)
    box.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    return box


def steady(anchor, action):
    area = anchor
    while area is not None and not isinstance(area, QScrollArea):
        area = area.parentWidget()
    if area is None or area.widget() is None:
        action()
        return
    bar = area.verticalScrollBar()
    if getattr(bar, "held", False):
        action()
        return
    window = area.window()
    place = anchor.mapTo(window, QPoint(0, 0)).y() - bar.value()
    bar.held = True

    def settle(*_):
        bar.setValue(anchor.mapTo(window, QPoint(0, 0)).y() - place)

    def done():
        try:
            bar.rangeChanged.disconnect(settle)
        except TypeError:
            pass
        bar.held = False

    action()
    bar.rangeChanged.connect(settle)
    QTimer.singleShot(0, settle)
    QTimer.singleShot(120, done)


class RowList(QWidget):
    changed = pyqtSignal()

    def __init__(self, factory):
        super().__init__()
        self._factory = factory
        self.rows = []

        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(LIST_GAP)

        self._holder = QWidget()
        self._rows_box = QVBoxLayout(self._holder)
        self._rows_box.setContentsMargins(0, 0, 0, 0)
        self._rows_box.setSpacing(ROW_GAP)
        self._rows_box.setAlignment(Qt.AlignmentFlag.AlignTop)

        box.addWidget(self._holder)

        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        self.btn_add = QPushButton()
        self.btn_add.setCursor(HAND)
        self.btn_add.setIcon(icons.icon("add", 16))
        self.btn_add.clicked.connect(self._added)
        buttons.addWidget(self.btn_add)
        buttons.addStretch(1)
        box.addLayout(buttons)

        tr.changed.connect(self.retranslate)
        self.retranslate()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)

    def _added(self):
        steady(self, lambda: (self.add_row(), self.changed.emit()))

    def add_row(self, value=None):
        row = self._factory()
        if value is not None:
            row.set_value(value)
        row.changed.connect(self.changed)
        row.removed.connect(lambda: self._remove(row))
        self.rows.append(row)
        self._rows_box.addWidget(row)
        self._guard_last()
        return row

    def _remove(self, row, keep_last=True):
        if keep_last and len(self.rows) <= 1:
            return
        if keep_last:
            steady(self, lambda: self._drop(row))
            self.changed.emit()
            return
        self._drop(row)

    def _drop(self, row):
        self.rows.remove(row)
        row.setParent(None)
        row.deleteLater()
        self._guard_last()

    def _guard_last(self):
        alone = len(self.rows) <= 1
        for row in self.rows:
            if hasattr(row, "btn_remove"):
                row.btn_remove.setEnabled(not alone)

    def set_values(self, values):
        while self.rows:
            self._remove(self.rows[-1], keep_last=False)
        for value in values:
            self.add_row(value)

    def values(self) -> list:
        return [r.value() for r in self.rows]

    def retranslate(self):
        self.btn_add.setText(t("list.add"))


class FileBar(QLabel):
    def __init__(self):
        super().__init__()
        self.setObjectName("Faint")

    def set_file(self, file):
        file = Path(file)
        try:
            self.setText("." + os.sep + str(file.relative_to(paths.ROOT)))
        except ValueError:
            self.setText(str(file))


def alt_key(box) -> QWidget:
    row = QWidget()
    line = QHBoxLayout(row)
    line.setContentsMargins(0, 0, 0, 0)
    line.setSpacing(8)
    fixed = QLineEdit("ALT")
    fixed.setEnabled(False)
    fixed.setAlignment(Qt.AlignmentFlag.AlignCenter)
    fixed.setFixedWidth(ALT_W)
    plus = label("+", "Muted")
    plus.setFixedWidth(PICKER_WIDTH - ALT_W - KEY_W - 16)
    plus.setAlignment(Qt.AlignmentFlag.AlignCenter)
    box.setFixedWidth(KEY_W)
    line.addWidget(fixed)
    line.addWidget(plus)
    line.addWidget(box)
    return row


class SectionTitle(QWidget):
    def __init__(self):
        super().__init__()
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(8)
        self.title = label("", "SectionTitle")
        box.addWidget(self.title)
        box.addWidget(Line())

    def set_title(self, text):
        self.title.setText(text)


def remove_button() -> QPushButton:
    button = QPushButton()
    button.setIcon(icons.icon("clear", 16))
    button.setIconSize(QSize(16, 16))
    button.setFixedWidth(style.ROW_H)
    button.setCursor(HAND)
    return button


class Banner(QFrame):
    clicked = pyqtSignal()

    def __init__(self, icon=None):
        super().__init__()
        self.setObjectName("Banner")
        box = QHBoxLayout(self)
        box.setContentsMargins(12, 8, 12, 8)
        box.setSpacing(10)
        self.icon = QLabel()
        self._icon_name = icon
        if icon:
            self.icon.setPixmap(icons.pixmap(icon, 16, style.YELLOW))
            box.addWidget(self.icon, 0, Qt.AlignmentFlag.AlignVCenter)
        self.text = QLabel()
        self.text.setWordWrap(True)
        box.addWidget(self.text, 1)
        self._buttons = QHBoxLayout()
        self._buttons.setSpacing(8)
        box.addLayout(self._buttons)

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        self.clicked.emit()

    def add_button(self) -> QPushButton:
        button = QPushButton()
        button.setObjectName("BannerButton")
        button.setCursor(HAND)
        self._buttons.addWidget(button)
        return button

    def add_widget(self, widget):
        self._buttons.addWidget(widget)

    def set_state(self, state):
        self.setProperty("state", state)
        colour = {RUNNING: style.GREEN, PAUSED: style.YELLOW}.get(state, style.MUTED)
        if self._icon_name:
            self.icon.setPixmap(icons.pixmap(self._icon_name, 16, colour))
        self.style().unpolish(self)
        self.style().polish(self)

    def set_text(self, text):
        self.text.setText(text)


class Group(QWidget):
    def __init__(self, righe, lines=True):
        super().__init__()
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(8)

        self.title = label("", "GroupTitle")
        box.addWidget(self.title)

        card = Card()
        for i, row in enumerate(righe):
            if i and lines:
                card.add(Line())
            card.add(row)
        box.addWidget(card)

    def set_title(self, text):
        self.title.setText(text)


class ModuleCard(Card):
    started = pyqtSignal()
    paused = pyqtSignal()
    resumed = pyqtSignal()
    stopped = pyqtSignal()
    state_changed = pyqtSignal(str)

    group_chosen = pyqtSignal(str)

    def __init__(self, key, pausable=True, password=False, groups=False):
        super().__init__()
        self.key = key
        self.pausable = pausable
        self._state = STOPPED
        self.password = None
        self.groups = None
        self._secret = ""

        lay = self.layout()

        self.desc = label("", "Caption", wrap=True)
        lay.addWidget(self.desc)
        lay.addSpacing(4)

        bottom = QHBoxLayout()
        bottom.setSpacing(12)

        rows = ([("startpause", ["Alt", "F9"]), ("stop", ["Alt", "F10"])]
                if pausable else [("stop", ["Alt", "F10"])])
        self.hotkeys = HotkeyList(rows)
        bottom.addWidget(self.hotkeys, 0, Qt.AlignmentFlag.AlignTop)
        bottom.addStretch(1)

        self.btn_main = self._pill("SegPrimary")
        self.btn_main.clicked.connect(self._main_clicked)
        self.btn_stop = self._pill("SegState")
        self.btn_stop.clicked.connect(self._stop_clicked)

        buttons = QHBoxLayout()
        buttons.setSpacing(7)
        buttons.addWidget(self.btn_main)
        buttons.addWidget(self.btn_stop)
        bottom.addLayout(buttons)
        bottom.setAlignment(buttons, Qt.AlignmentFlag.AlignTop)

        lay.addLayout(bottom)

        if groups:
            lay.addWidget(Line())
            lay.addLayout(self._groups_row())
        if password:
            lay.addWidget(Line())
            lay.addLayout(self._password_row())

        tr.changed.connect(self.retranslate)
        style.bus.changed.connect(lambda: self.set_state(self._state))
        self.retranslate()
        self.set_state(STOPPED)

    def _groups_row(self) -> QHBoxLayout:
        self.groups = ComboBox()
        self.groups.setFixedWidth(CARD_FIELD + style.ROW_H + 8)
        self.groups.activated.connect(
            lambda: self.group_chosen.emit(self.groups.currentText()))
        row = QHBoxLayout()
        row.setSpacing(8)
        self.groups_label = label("", "Caption")
        row.addWidget(self.groups_label)
        row.addStretch(1)
        row.addWidget(self.groups)
        return row

    def set_groups(self, names, current=""):
        self.groups.blockSignals(True)
        self.groups.clear()
        self.groups.addItems(list(names))
        index = self.groups.findText(current)
        self.groups.setCurrentIndex(index if index >= 0 else 0)
        self.groups.blockSignals(False)

    def _password_row(self) -> QHBoxLayout:
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.setFixedWidth(CARD_FIELD)
        self.btn_eye = QPushButton()
        self.btn_eye.setCheckable(True)
        self.btn_eye.setCursor(HAND)
        self.btn_eye.setFixedWidth(style.ROW_H)
        self.btn_eye.setIconSize(QSize(16, 16))
        self.btn_eye.toggled.connect(self._show_key)
        self._show_key(False)

        row = QHBoxLayout()
        row.setSpacing(8)
        self.password_label = label("", "Caption")
        row.addWidget(self.password_label)
        row.addStretch(1)
        row.addWidget(self.password)
        row.addWidget(self.btn_eye)
        return row

    def _show_key(self, visible):
        self.password.setEchoMode(QLineEdit.EchoMode.Normal if visible
                                  else QLineEdit.EchoMode.Password)
        self.btn_eye.setIcon(icons.icon("eye_off" if visible else "eye", 16,
                                        style.MUTED))

    def _key_hint(self, running) -> str:
        if not running:
            return t("enc.key.ph")
        return t("km.key.loaded" if self._secret else "km.key.none")

    def secret(self) -> str:
        return self._secret

    def _pill(self, name) -> QPushButton:
        btn = QPushButton()
        btn.setObjectName(name)
        btn.setCursor(HAND)
        return btn

    def _main_clicked(self):
        if self._state == STOPPED:
            self.set_state(RUNNING)
            self.started.emit()
        elif self._state == RUNNING:
            self.set_state(PAUSED)
            self.paused.emit()
        else:
            self.set_state(RUNNING)
            self.resumed.emit()

    def _stop_clicked(self):
        self.set_state(STOPPED)
        self.stopped.emit()

    def state(self):
        return self._state

    def set_state(self, state):
        changed_state = state != self._state
        self._state = state

        if self.pausable and state == RUNNING:
            self.btn_main.setText(t("act.pause"))
        elif self.pausable and state == PAUSED:
            self.btn_main.setText(t("act.resume"))
        else:
            self.btn_main.setText(t("act.start"))
        if self.groups is not None:
            self.groups.setEnabled(state != STOPPED)
        if self.password is not None:
            running = state != STOPPED
            self.password.setEnabled(not running)
            self.btn_eye.setEnabled(not running)
            if running and self.password.text():
                self._secret = self.password.text()
                self.password.blockSignals(True)
                self.password.clear()
                self.password.blockSignals(False)
            elif not running:
                self._secret = ""
            self.password.setPlaceholderText(self._key_hint(running))
        self.btn_main.setEnabled(self.pausable or state == STOPPED)
        self.btn_stop.setEnabled(state != STOPPED)

        if changed_state:
            self.state_changed.emit(state)

    def set_hotkey(self, which, keys):
        if which in self.hotkeys.captions:
            self.hotkeys.set_keys(which, keys)

    def retranslate(self):
        self.desc.setText(t(f"mod.{self.key}.desc"))
        for which in self.hotkeys.captions:
            self.hotkeys.set_caption(which, t(f"hk.{which}"))
        self.btn_stop.setText(t("act.stop"))
        if self.groups is not None:
            self.groups_label.setText(t("km.group.active"))
        if self.password is not None:
            self.password_label.setText(t("enc.key"))
            self.password.setPlaceholderText(
                self._key_hint(self._state != STOPPED))
        self._fit_pills()
        self.set_state(self._state)

    WORDS = ("act.start", "act.resume", "act.pause", "act.stop")

    def _fit_pills(self):
        needed = 0
        for btn in (self.btn_main, self.btn_stop):
            shown = btn.text()
            for key in self.WORDS:
                btn.setText(t(key))
                needed = max(needed, btn.sizeHint().width())
            btn.setText(shown)
        for btn in (self.btn_main, self.btn_stop):
            btn.setFixedWidth(needed)


class NavButton(QPushButton):
    def __init__(self, icon_name, key, checkable=True):
        super().__init__()
        self.setObjectName("Nav")
        self.key = key
        self.icon_name = icon_name
        self.setCheckable(checkable)
        self.setCursor(HAND)
        self.setIconSize(QSize(style.ICON_SIZE, style.ICON_SIZE))
        self._paint_icon()
        style.bus.changed.connect(self._paint_icon)

    def _paint_icon(self, *_):
        color = style.NAV_COLORS.get(self.key, style.MUTED)
        self.setIcon(icons.icon(self.icon_name, style.ICON_SIZE, color))

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.isChecked():
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(style.ACCENT))
        h = max(12, int(self.height() * 0.46))
        p.drawRoundedRect(QRectF(3, (self.height() - h) / 2, 3, h), 1.5, 1.5)
        p.end()

    def set_collapsed(self, collapsed: bool):
        self.setProperty("collapsed", "true" if collapsed else "false")
        self.style().unpolish(self)
        self.style().polish(self)


class Block(QWidget):
    def __init__(self, icon, panel, closed=False):
        super().__init__()
        self.panel = panel
        self.banner = Banner(icon)
        self.banner.setCursor(HAND)
        self.banner.set_state(STOPPED)
        self.banner.clicked.connect(self.toggle)

        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(8)
        box.addWidget(self.banner, 0, Qt.AlignmentFlag.AlignTop)
        box.addWidget(self.panel)
        self.panel.setVisible(not closed)

    def toggle(self):
        self.panel.setVisible(not self.panel.isVisible())


class Sidebar(QFrame):
    navigate = pyqtSignal(str)
    external = pyqtSignal(str)
    width_changed = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setObjectName("Sidebar")
        self.setFixedWidth(COLLAPSED)
        self.open = False
        self.floating = True

        box = QVBoxLayout(self)
        box.setContentsMargins(SIDEBAR_INSET, 10, SIDEBAR_INSET, 10)
        box.setSpacing(2)

        self.toggle_btn = NavButton("menu_close", "menu", checkable=False)
        self.toggle_btn.clicked.connect(self.toggle)
        box.addWidget(self.toggle_btn)
        box.addSpacing(10)

        self.buttons = []
        group = QButtonGroup(self)
        group.setExclusive(True)
        for icon_name, key in (("dashboard", "dashboard"),
                               ("settings", "settings"),
                               ("tools", "tools"),
                               ("about", "about")):
            btn = NavButton(icon_name, key)
            btn.clicked.connect(lambda _, k=key: self.navigate.emit(k))
            group.addButton(btn)
            box.addWidget(btn)
            self.buttons.append(btn)
        self.buttons[0].setChecked(True)

        box.addStretch(1)

        self.links = []
        for icon_name, key in (("open", "root"), ("support", "donate"),
                               ("website", "website")):
            btn = NavButton(icon_name, key, checkable=False)
            btn.clicked.connect(lambda _, k=key: self.external.emit(k))
            box.addWidget(btn)
            self.links.append(btn)

        self._shadow = QGraphicsDropShadowEffect(self)
        self._shadow.setBlurRadius(26)
        self._shadow.setOffset(3, 0)
        self._shadow.setColor(QColor(0, 0, 0, 60))
        self.setGraphicsEffect(self._shadow)
        self._shadow.setEnabled(False)

        self._anim = QPropertyAnimation(self, b"minimumWidth", self)
        self._anim.setDuration(170)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._grow)

        tr.changed.connect(self.retranslate)
        self.retranslate()

    def _grow(self, value):
        self.setFixedWidth(int(value))
        self.width_changed.emit()

    def select(self, key):
        for btn in self.buttons:
            btn.setChecked(btn.key == key)

    def toggle(self):
        self.open = not self.open
        self._shadow.setEnabled(self.open and self.floating)

        self.toggle_btn.icon_name = "menu_open" if self.open else "menu_close"
        self.toggle_btn._paint_icon()
        self._anim.stop()
        self._anim.setStartValue(self.width())
        self._anim.setEndValue(EXPANDED if self.open else COLLAPSED)
        self._anim.start()
        self.width_changed.emit()
        self.retranslate()

    def retranslate(self):
        self.toggle_btn.setText("")
        self.toggle_btn.setToolTip(t("nav.collapse") if self.open else t("nav.expand"))
        self.toggle_btn.set_collapsed(not self.open)
        for btn in self.buttons + self.links:
            text = t(f"nav.{btn.key}")
            btn.setText("  " + text if self.open else "")
            btn.setToolTip("" if self.open else text)
            btn.set_collapsed(not self.open)
