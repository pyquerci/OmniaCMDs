from PyQt6.QtCore import QObject, pyqtSignal

from gui import paths


SOUNDS_DIR = paths.SOUNDS_DIR


class _Bus(QObject):
    changed = pyqtSignal()


bus = _Bus()


LIGHT = {
    "BG": "#F3F3F3",
    "CARD": "#FFFFFF",
    "CARD_HOVER": "#F6F6F6",
    "FIELD": "#FDFDFD",
    "BORDER": "#E5E5E5",
    "BORDER_MID": "#E0E0E0",
    "BORDER_DARK": "#CFCFCF",
    "TEXT": "#1B1B1B",
    "BODY": "#242424",
    "MUTED": "#5D5D5D",
    "FAINT": "#767676",
    "NAV_HOVER": "#EDEDED",
    "NAV_SEL": "#EAEAEA",
    "NAV_SEL_HOVER": "#E4E4E4",
    "GREEN": "#0F7B0F",
    "YELLOW": "#9D5D00",
    "RED": "#C42B1C",
    "GREEN_BG": "#C6F4C4",
    "YELLOW_BG": "#F9E8AF",
    "NEUTRAL_BG": "#E8E8E8",
    "GREEN_EDGE": "#93D092",
    "YELLOW_EDGE": "#D4C176",
    "STRIPE_OFF": "#B0B0B0",
    "NAV_COLORS": {"dashboard": "#0F6CBD", "settings": "#8764B8", "tools": "#0F7B0F", "monitoring": "#8764B8", "about": "#5D5D5D", "root": "#7A7574",
                   "donate": "#C42B1C", "website": "#0F6CBD", "menu": "#5D5D5D"},
}


DARK = {
    "BG": "#202020",
    "CARD": "#2B2B2B",
    "CARD_HOVER": "#333333",
    "FIELD": "#2D2D2D",
    "BORDER": "#383838",
    "BORDER_MID": "#454545",
    "BORDER_DARK": "#4F4F4F",
    "TEXT": "#FFFFFF",
    "BODY": "#E4E4E4",
    "MUTED": "#C5C5C5",
    "FAINT": "#9A9A9A",
    "NAV_HOVER": "#2D2D2D",
    "NAV_SEL": "#333333",
    "NAV_SEL_HOVER": "#383838",
    "GREEN": "#6CCB5F",
    "YELLOW": "#FCE100",
    "RED": "#FF99A4",
    "GREEN_BG": "#243D24",
    "YELLOW_BG": "#433519",
    "NEUTRAL_BG": "#333333",
    "GREEN_EDGE": "#3E6B3E",
    "YELLOW_EDGE": "#6B5426",
    "STRIPE_OFF": "#4D4D4D",
    "NAV_COLORS": {"dashboard": "#4CA0E8", "settings": "#B392E8", "tools": "#5FC96A", "monitoring": "#B392E8", "about": "#C5C5C5", "root": "#BDB9B8",
                   "donate": "#F0868C", "website": "#4CA0E8", "menu": "#C5C5C5"},
}


METRICS = {
    "FONT_SIZE": 14,
    "FONT_SMALL": 12,
    "FONT_TITLE": 28,
    "RADIUS": 5,
    "RADIUS_SMALL": 4,
    "ROW_H": 32,
    "CARD_PAD": 16,
    "CARD_SPACING": 12,
    "PAGE_MARGIN": 24,
    "ICON_SIZE": 20,
    "NAV_ROW_H": 40,
}
# la riga di una striscia cresce col testo, cosi' ogni striscia resta alta uguale
METRICS["BANNER_ROW"] = METRICS["FONT_SIZE"] + 26

FONT_UI = '"Segoe UI Variable Text", "Segoe UI", sans-serif'
FONT_DISPLAY = ('"Segoe UI Variable Display Semib", "Segoe UI Semibold", '
                '"Segoe UI", sans-serif')


_dark = False
_accent = "#005FB8"


def available_sound_sets() -> list:
    if not SOUNDS_DIR.is_dir():
        return []
    return sorted(c.name for c in SOUNDS_DIR.iterdir() if c.is_dir())


def is_dark() -> bool:
    return _dark


def _shift(colour: str, amount: float) -> str:
    try:
        r, g, b = (int(colour[i:i + 2], 16) for i in (1, 3, 5))
    except (ValueError, IndexError):
        return colour
    if amount < 0:
        r, g, b = (int(c * (1 + amount)) for c in (r, g, b))
    else:
        r, g, b = (int(c + (255 - c) * amount) for c in (r, g, b))
    return f"#{r:02X}{g:02X}{b:02X}"


def _apply() -> None:
    global ACCENT, ACCENT_HOVER, ACCENT_DOWN, ACCENT_SOFT, QSS
    globals().update(DARK if _dark else LIGHT)
    globals().update(METRICS)

    direction = 1 if _dark else -1
    ACCENT = _shift(_accent, 0.18 * direction)
    ACCENT_HOVER = _shift(_accent, 0.26 * direction)
    ACCENT_DOWN = _shift(_accent, 0.34 * direction)
    ACCENT_SOFT = _shift(_accent, 0.90 if not _dark else -0.65)

    QSS = _build()
    bus.changed.emit()


def set_dark(dark: bool) -> None:
    global _dark
    if dark != _dark:
        _dark = dark
        _apply()


def set_accent(colour: str) -> None:
    global _accent
    if colour != _accent:
        _accent = colour
        _apply()


def _build() -> str:
    return f"""
QWidget {{
    color: {BODY};
    font-family: {FONT_UI};
    font-size: {FONT_SIZE}px;
}}
QMainWindow, #Root {{ background: {BG}; }}
QToolTip {{
    background: {CARD}; color: {TEXT};
    border: 1px solid {BORDER_MID};
    border-radius: {RADIUS_SMALL}px;
    padding: 4px 7px;
}}

/* ---------- barra laterale ---------- */
#Sidebar {{ background: {BG}; border: none; }}

QPushButton#Nav {{
    min-height: {NAV_ROW_H - 10}px;   /* + i 10 px di margine = NAV_ROW_H */
    text-align: left;
    padding: 5px 12px 5px 16px;   /* spazio a left per la barretta blu */
    border: none;
    border-radius: 5px;
    background: transparent;
    color: {TEXT};
}}
QPushButton#Nav:hover   {{ background: {NAV_HOVER}; }}
QPushButton#Nav:checked {{ background: {NAV_SEL}; }}
QPushButton#Nav:checked:hover {{ background: {NAV_SEL_HOVER}; }}
QPushButton#Nav[collapsed="true"] {{ padding: 5px 0px 5px 18px; }}

QPushButton#Icon, QPushButton#IconLight {{
    border: none; border-radius: {RADIUS_SMALL}px; background: transparent;
}}
QPushButton#Icon:hover, QPushButton#IconLight:hover {{ background: {NAV_HOVER}; }}

/* ---------- card ---------- */
#Card {{
    background: {CARD};
    border: 1px solid {BORDER};
    border-radius: {RADIUS}px;
}}
#Line {{ background: {BORDER}; border: none; }}

/* notice in evidenza, come le InfoBar di Windows: fondo tenue e text
   dello stesso colore dello state "in funzione" */
/* una sola altezza per ogni striscia, qualunque cosa contenga */
#Banner {{
    background: {YELLOW_BG};
    border: 1px solid {YELLOW_EDGE};
    border-radius: {RADIUS}px;
    min-height: {BANNER_ROW}px;
}}

#Banner QLabel {{ color: {YELLOW}; }}
QPushButton#BannerButton {{ padding: 2px 12px; min-height: 0px; }}
/* il banner di uno strumento porta il colore del suo state */
#Banner[state="running"] {{ background: {GREEN_BG}; border-color: {GREEN_EDGE}; }}
#Banner[state="running"] QLabel {{ color: {GREEN}; }}
#Banner[state="stopped"] {{ background: {NEUTRAL_BG}; border-color: {BORDER}; }}
#Banner[state="stopped"] QLabel {{ color: {MUTED}; }}

/* ---------- testi ---------- */
#Title     {{ color: {TEXT}; font-size: {FONT_TITLE}px; font-weight: normal;
              font-family: {FONT_DISPLAY}; }}
#Subtitle  {{ color: {MUTED}; font-size: {FONT_SMALL}px; }}
#CardTitle {{ color: {TEXT}; font-size: {FONT_SIZE}px; }}
#GroupTitle {{ color: {TEXT}; font-size: {FONT_SIZE}px; }}
#SectionTitle {{ color: {TEXT}; font-size: 20px; font-family: {FONT_DISPLAY};
                 font-weight: normal; }}
#RowTitle  {{ color: {TEXT}; font-size: {FONT_SIZE}px; }}
#Caption   {{ color: {MUTED}; font-size: {FONT_SMALL}px; }}
#Faint     {{ color: {FAINT}; font-size: {FONT_SMALL}px; }}

/* tasti delle scorciatoie */
#KeyCap {{
    background: {FIELD}; color: {BODY};
    border: 1px solid {BORDER_MID};
    border-bottom: 2px solid {BORDER_DARK};
    border-radius: {RADIUS_SMALL}px;
    padding: 0px 5px;
}}
/* ALT non si sceglie: si legge come un campo spento */
#KeyCapAlt {{
    background: {BG}; color: {FAINT};
    border: 1px solid {BORDER};
    border-radius: {RADIUS_SMALL}px;
    padding: 0px 5px;
}}

/* pastiglia di state */
#StatusBar {{ background: {CARD}; border-top: 1px solid {BORDER}; }}
#StatusPill {{ background: {NEUTRAL_BG}; color: {MUTED}; border-radius: 10px;
               padding: 3px 12px; }}
#StatusPill[state="running"] {{ background: {GREEN_BG};  color: {GREEN}; }}
#StatusPill[state="paused"]  {{ background: {YELLOW_BG}; color: {YELLOW}; }}

/* ---------- buttons_row ---------- */
QPushButton {{
    background: {FIELD};
    border: 1px solid {BORDER_MID};
    border-bottom: 1px solid {BORDER_DARK};
    border-radius: {RADIUS_SMALL}px;
    padding: 4px 14px;
    min-height: {ROW_H - 10}px;
    color: {BODY};
}}
QPushButton:hover    {{ background: {CARD_HOVER}; }}
QPushButton:pressed  {{ background: {NAV_SEL}; color: {MUTED};
                        border-bottom: 1px solid {BORDER_MID}; }}
QPushButton:disabled {{ background: {BG}; border-color: {BORDER}; color: {FAINT}; }}

/* ---------- campi ---------- */
QLineEdit, QPlainTextEdit {{
    background: {FIELD};
    border: 1px solid {BORDER_MID};
    border-bottom: 2px solid {BORDER_DARK};
    border-radius: {RADIUS_SMALL}px;
    padding: 4px 10px;
    min-height: {ROW_H - 11}px;
    color: {BODY};
    selection-background-color: {ACCENT};
    selection-color: #FFFFFF;
}}
QLineEdit:focus, QPlainTextEdit:focus {{ border-bottom: 2px solid {ACCENT}; }}
/* tutto cio' che e' spento si legge come spento: sfondo piatto e text tenue */
QLineEdit:disabled, QPlainTextEdit:disabled, QComboBox:disabled,
QSpinBox:disabled, QListWidget:disabled {{
    background: {BG}; color: {FAINT}; border-color: {BORDER};
    border-bottom-color: {BORDER};
}}
/* le regole con l'identificativo hanno la precedenza su QLabel:disabled,
   quindi lo state spento va dichiarato anche per loro */
QLabel:disabled, #RowTitle:disabled, #CardTitle:disabled, #GroupTitle:disabled,
#Caption:disabled, #Muted:disabled, #Faint:disabled, #KeyCap:disabled {{
    color: {FAINT};
}}
#LogView {{ font-family: "Cascadia Mono", "Consolas", monospace;
            font-size: {FONT_SMALL}px; }}

QListWidget {{
    background: {FIELD};
    border: 1px solid {BORDER_MID};
    border-radius: {RADIUS_SMALL}px;
    padding: 3px;
    outline: none;
}}
QListWidget::item {{ padding: 4px 6px; border-radius: 3px; color: {BODY}; }}
QListWidget::item:selected {{ background: {NAV_SEL}; color: {TEXT}; }}
QComboBox {{
    background: {FIELD};
    border: 1px solid {BORDER_MID};
    border-bottom: 1px solid {BORDER_DARK};
    border-radius: {RADIUS_SMALL}px;
    padding: 4px 11px;
    min-height: {ROW_H - 10}px;
    color: {BODY};
}}
QComboBox:hover {{ background: {CARD_HOVER}; }}
/* una tendina scrivibile ha dentro un campo che non eredita nulla */
QComboBox QLineEdit {{
    background: transparent; border: none; padding: 0px;
    margin: 0px; min-height: 0px; color: {BODY};
}}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox::down-arrow {{ image: none; width: 0px; height: 0px; }}
QComboBox QAbstractItemView {{
    background: {CARD};
    border: 1px solid {BORDER_MID};
    border-radius: 8px;
    padding: 4px;
    outline: none;
}}

/* ---------- sezioni ---------- */
#Segment {{ background: transparent; border: none; }}
QPushButton#Seg, QPushButton#SegState {{
    background: {FIELD};
    border: 1px solid {BORDER_MID};
    border-bottom: 1px solid {BORDER_DARK};
    border-radius: {RADIUS_SMALL}px;
    padding: 4px 16px;
    min-height: {ROW_H - 10}px;
    color: {BODY};
}}
QPushButton#Seg:hover, QPushButton#SegState:hover {{ background: {CARD_HOVER}; }}
/* le pillole di stato stanno in fila con le scorciatoie: meno respiro ai lati */
QPushButton#SegState {{ padding: 4px 10px; }}
QPushButton#SegState:disabled {{ background: {BG}; border-color: {BORDER};
                                 color: {FAINT}; }}
/* l'azione principale di un modulo: accesa come una pillola scelta */
QPushButton#SegPrimary {{
    background: {ACCENT}; color: #FFFFFF;
    border: 1px solid {ACCENT};
    border-bottom: 1px solid {ACCENT_DOWN};
    border-radius: {RADIUS_SMALL}px;
    padding: 4px 10px;
    min-height: {ROW_H - 10}px;
}}
QPushButton#SegPrimary:hover {{ background: {ACCENT_HOVER}; border-color: {ACCENT_HOVER}; }}
QPushButton#SegPrimary:disabled {{ background: {BG}; border-color: {BORDER};
                                   color: {FAINT}; }}
QPushButton#Seg:checked, QPushButton#SegState:checked {{
    background: {ACCENT};
    border: 1px solid {ACCENT};
    border-bottom: 1px solid {ACCENT_DOWN};
    color: #FFFFFF;
}}

/* ---------- dialoghi e menu ---------- */
QMessageBox {{ background: {BG}; }}
QMessageBox QLabel {{ color: {BODY}; }}
QMessageBox QPushButton {{ min-width: 78px; }}

QMenu {{
    background: {CARD};
    border: 1px solid {BORDER_MID};
    border-radius: {RADIUS}px;
    padding: 4px;
}}
QMenu::item {{ padding: 6px 22px 6px 10px; border-radius: {RADIUS_SMALL}px; }}
QMenu::item:selected {{ background: {NAV_SEL}; color: {TEXT}; }}
QMenu::separator {{ height: 1px; background: {BORDER}; margin: 3px 6px; }}

/* ---------- barre di scroll ---------- */
QScrollArea {{ border: none; background: transparent; }}
#Rows, #RowsView {{ background: transparent; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 9px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {BORDER_DARK}; border-radius: 4px; min-height: 26px; }}
QScrollBar::handle:vertical:hover {{ background: {FAINT}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QScrollBar:horizontal {{ background: transparent; height: 9px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {BORDER_DARK}; border-radius: 4px; min-width: 26px; }}
"""


_apply()
