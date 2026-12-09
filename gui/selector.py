from PyQt6.QtCore import QRect, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QGuiApplication, QPainter, QPen
from PyQt6.QtWidgets import QWidget

DIM = QColor(0, 0, 0, 110)
EDGE = QColor(255, 255, 255, 220)


def _scaled(area, factor) -> QRect:
    return QRect(round(area.x() * factor), round(area.y() * factor),
                 round(area.width() * factor), round(area.height() * factor))


class Selector(QWidget):
    chosen = pyqtSignal(QRect)
    dropped = pyqtSignal()

    def __init__(self, picture):
        super().__init__()
        self.picture = picture
        self.origin = None
        self.corner = None
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint
                            | Qt.WindowType.WindowStaysOnTopHint
                            | Qt.WindowType.Tool)
        self.setCursor(Qt.CursorShape.CrossCursor)

    def start(self):
        self.origin = self.corner = None
        screen = QGuiApplication.primaryScreen()
        self.setGeometry(screen.geometry() if screen is not None
                         else self.picture.rect())
        self.showFullScreen()
        self.raise_()
        self.activateWindow()

    def area(self) -> QRect:
        if self.origin is None or self.corner is None:
            return QRect()
        return QRect(self.origin, self.corner).normalized()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            self.give_up()
            return
        self.origin = self.corner = event.position().toPoint()
        self.update()

    def mouseMoveEvent(self, event):
        if self.origin is not None:
            self.corner = event.position().toPoint()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        area = self.area()
        self.hide()
        if area.width() < 4 or area.height() < 4:
            self.dropped.emit()
        else:
            self.chosen.emit(area)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.give_up()

    def give_up(self):
        self.hide()
        self.dropped.emit()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self.picture)
        painter.fillRect(self.rect(), DIM)
        area = self.area()
        if area.isNull():
            return
        painter.drawPixmap(area, self.picture, area)
        painter.setPen(QPen(EDGE, 1))
        painter.drawRect(area.adjusted(0, 0, -1, -1))
