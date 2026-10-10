"""Built-in Symbols & Special Characters Panel for Skynotes.

Provides a compact, native desktop interface for browsing, searching, copying,
and inserting curated Unicode symbols and special characters directly into
the active document at the current cursor position.
"""

from dataclasses import dataclass
from typing import Optional, List, Dict
import re

from PyQt6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QPushButton, QToolButton, QScrollArea,
    QFrame, QApplication, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize, QTimer
from PyQt6.QtGui import QFont, QKeySequence, QShortcut

from app.config import config
from app.ui.style import get_tokens, UI
from app.ui.icons import get_fa_icon


@dataclass(frozen=True)
class SymbolItem:
    char: str
    name: str
    code: str
    category: str
    keywords: tuple[str, ...]

    @property
    def hex_code(self) -> str:
        """Hexadecimal part of code point, e.g. '00A9' from 'U+00A9'."""
        return self.code.replace("U+", "").upper()


# Curated catalog of standard Unicode symbols and special characters
SYMBOLS_CATALOG: list[SymbolItem] = [
    # --- Copyright & Legal ---
    SymbolItem("©", "Copyright Sign", "U+00A9", "Copyright", ("copyright", "copr", "c", "circle", "legal", "rights")),
    SymbolItem("®", "Registered Sign", "U+00AE", "Copyright", ("registered", "reg", "r", "trademark", "legal")),
    SymbolItem("™", "Trade Mark Sign", "U+2122", "Copyright", ("trademark", "tm", "trade mark", "brand")),
    SymbolItem("℠", "Service Mark", "U+2120", "Copyright", ("service mark", "sm", "service")),
    SymbolItem("℗", "Sound Recording Copyright", "U+2117", "Copyright", ("phonogram", "recording", "phonorecord", "p")),
    SymbolItem("§", "Section Sign", "U+00A7", "Copyright", ("section", "clause", "paragraph", "legal")),
    SymbolItem("¶", "Pilcrow / Paragraph Sign", "U+00B6", "Copyright", ("pilcrow", "paragraph", "blind p")),
    SymbolItem("⚖", "Scales of Justice", "U+2696", "Copyright", ("scales", "justice", "law", "balance", "court")),

    # --- General Punctuation & Typographic ---
    SymbolItem("•", "Bullet", "U+2022", "General", ("bullet", "dot", "list", "point")),
    SymbolItem("–", "En Dash", "U+2013", "General", ("en dash", "dash", "hyphen", "short dash")),
    SymbolItem("—", "Em Dash", "U+2014", "General", ("em dash", "long dash", "dash", "break")),
    SymbolItem("…", "Horizontal Ellipsis", "U+2026", "General", ("ellipsis", "dots", "three dots", "continuation")),
    SymbolItem("‘", "Left Single Quotation Mark", "U+2018", "General", ("quote", "single quote", "apostrophe", "open quote")),
    SymbolItem("’", "Right Single Quotation Mark", "U+2019", "General", ("quote", "single quote", "apostrophe", "close quote")),
    SymbolItem("“", "Left Double Quotation Mark", "U+201C", "General", ("double quote", "open quote", "quotation")),
    SymbolItem("”", "Right Double Quotation Mark", "U+201D", "General", ("double quote", "close quote", "quotation")),
    SymbolItem("«", "Left-Pointing Double Angle Quotation", "U+00AB", "General", ("guillemet", "chevron", "angle quote", "french quote")),
    SymbolItem("»", "Right-Pointing Double Angle Quotation", "U+00BB", "General", ("guillemet", "chevron", "angle quote", "french quote")),
    SymbolItem("‹", "Single Left-Pointing Angle Quotation", "U+2039", "General", ("single guillemet", "angle quote")),
    SymbolItem("›", "Single Right-Pointing Angle Quotation", "U+203A", "General", ("single guillemet", "angle quote")),
    SymbolItem("¿", "Inverted Question Mark", "U+00BF", "General", ("inverted question", "spanish question", "question")),
    SymbolItem("¡", "Inverted Exclamation Mark", "U+00A1", "General", ("inverted exclamation", "spanish exclamation")),
    SymbolItem("†", "Dagger", "U+2020", "General", ("dagger", "obelisk", "footnote", "cross")),
    SymbolItem("‡", "Double Dagger", "U+2021", "General", ("double dagger", "diesis", "footnote")),
    SymbolItem("№", "Numero Sign", "U+2116", "General", ("numero", "number", "no")),
    SymbolItem("‰", "Per Mille Sign", "U+2030", "General", ("per mille", "permille", "thousandth", "percent")),
    SymbolItem("‱", "Per Ten Thousand / Basis Point", "U+2031", "General", ("per ten thousand", "basis point", "bps")),

    # --- Currency ---
    SymbolItem("$", "Dollar Sign", "U+0024", "Currency", ("dollar", "usd", "buck", "money")),
    SymbolItem("€", "Euro Sign", "U+20AC", "Currency", ("euro", "eur", "europe", "money")),
    SymbolItem("£", "Pound Sign", "U+00A3", "Currency", ("pound", "gbp", "sterling", "quid")),
    SymbolItem("¥", "Yen / Yuan Sign", "U+00A5", "Currency", ("yen", "yuan", "jpy", "cny", "japan", "china")),
    SymbolItem("₹", "Indian Rupee Sign", "U+20B9", "Currency", ("rupee", "inr", "india", "indian rupee")),
    SymbolItem("₿", "Bitcoin Sign", "U+20BF", "Currency", ("bitcoin", "btc", "crypto", "cryptocurrency")),
    SymbolItem("¢", "Cent Sign", "U+00A2", "Currency", ("cent", "cents", "penny")),
    SymbolItem("₩", "Won Sign", "U+20A9", "Currency", ("won", "krw", "korea")),
    SymbolItem("₽", "Russian Ruble Sign", "U+20BD", "Currency", ("ruble", "rouble", "rub", "russia")),
    SymbolItem("₺", "Turkish Lira Sign", "U+20BA", "Currency", ("lira", "try", "turkey")),
    SymbolItem("₴", "Hryvnia Sign", "U+20B4", "Currency", ("hryvnia", "uah", "ukraine")),
    SymbolItem("₱", "Peso Sign", "U+20B1", "Currency", ("peso", "php", "philippines")),
    SymbolItem("₫", "Dong Sign", "U+20AB", "Currency", ("dong", "vnd", "vietnam")),
    SymbolItem("฿", "Thai Baht Sign", "U+0E3F", "Currency", ("baht", "thb", "thailand")),
    SymbolItem("₪", "New Shekel Sign", "U+20AA", "Currency", ("shekel", "ils", "israel")),
    SymbolItem("₸", "Tenge Sign", "U+20B8", "Currency", ("tenge", "kzt", "kazakhstan")),
    SymbolItem("¤", "Generic Currency Sign", "U+00A4", "Currency", ("currency", "generic currency")),

    # --- Math ---
    SymbolItem("±", "Plus-Minus Sign", "U+00B1", "Math", ("plus minus", "pm", "tolerance")),
    SymbolItem("×", "Multiplication Sign", "U+00D7", "Math", ("multiplication", "multiply", "times", "cross")),
    SymbolItem("÷", "Division Sign", "U+00F7", "Math", ("division", "divide", "obelus")),
    SymbolItem("≠", "Not Equal To", "U+2260", "Math", ("not equal", "unequal", "different")),
    SymbolItem("≈", "Almost Equal To", "U+2248", "Math", ("approximate", "approx", "almost equal", "wavy equals")),
    SymbolItem("≡", "Identical To / Equivalent", "U+2261", "Math", ("identical", "equivalent", "congruent", "triple bar")),
    SymbolItem("≤", "Less-Than or Equal To", "U+2264", "Math", ("less than equal", "lte", "smaller")),
    SymbolItem("≥", "Greater-Than or Equal To", "U+2265", "Math", ("greater than equal", "gte", "larger")),
    SymbolItem("√", "Square Root", "U+221A", "Math", ("square root", "radical", "sqrt")),
    SymbolItem("∛", "Cube Root", "U+221B", "Math", ("cube root", "radical")),
    SymbolItem("∞", "Infinity", "U+221E", "Math", ("infinity", "infinite", "forever", "loop")),
    SymbolItem("∑", "N-Ary Summation", "U+2211", "Math", ("sum", "summation", "sigma")),
    SymbolItem("∏", "N-Ary Product", "U+220F", "Math", ("product", "pi", "product sign")),
    SymbolItem("∫", "Integral", "U+222B", "Math", ("integral", "calculus")),
    SymbolItem("∬", "Double Integral", "U+222C", "Math", ("double integral", "calculus")),
    SymbolItem("∂", "Partial Differential", "U+2202", "Math", ("partial", "derivative", "del", "calculus")),
    SymbolItem("∇", "Nabla / Gradient", "U+2207", "Math", ("nabla", "gradient", "del", "vector")),
    SymbolItem("∆", "Increment / Delta", "U+2206", "Math", ("delta", "increment", "change", "triangle")),
    SymbolItem("∈", "Element Of", "U+2208", "Math", ("element", "in", "member", "belongs")),
    SymbolItem("∉", "Not An Element Of", "U+2209", "Math", ("not element", "not in")),
    SymbolItem("⊂", "Subset Of", "U+2282", "Math", ("subset", "set")),
    SymbolItem("⊆", "Subset Of Or Equal To", "U+2286", "Math", ("subset equal", "sub set")),
    SymbolItem("∪", "Union", "U+222A", "Math", ("union", "cup", "set union")),
    SymbolItem("∩", "Intersection", "U+2229", "Math", ("intersection", "cap", "set intersection")),
    SymbolItem("∅", "Empty Set", "U+2205", "Math", ("empty set", "null set", "null")),
    SymbolItem("∀", "For All", "U+2200", "Math", ("for all", "universal quantifier")),
    SymbolItem("∃", "There Exists", "U+2203", "Math", ("there exists", "existential quantifier", "exists")),
    SymbolItem("∄", "There Does Not Exist", "U+2204", "Math", ("does not exist", "not exists")),
    SymbolItem("∠", "Angle", "U+2220", "Math", ("angle", "geometry")),
    SymbolItem("⊥", "Perpendicular / Up Tack", "U+22A5", "Math", ("perpendicular", "orthogonal", "right angle")),
    SymbolItem("∥", "Parallel To", "U+2225", "Math", ("parallel", "geometry")),
    SymbolItem("∝", "Proportional To", "U+221D", "Math", ("proportional", "alpha")),

    # --- Arrows ---
    SymbolItem("←", "Leftwards Arrow", "U+2190", "Arrows", ("left arrow", "back", "previous", "west")),
    SymbolItem("→", "Rightwards Arrow", "U+2192", "Arrows", ("right arrow", "next", "forward", "east")),
    SymbolItem("↑", "Upwards Arrow", "U+2191", "Arrows", ("up arrow", "north", "top")),
    SymbolItem("↓", "Downwards Arrow", "U+2193", "Arrows", ("down arrow", "south", "bottom")),
    SymbolItem("↔", "Left-Right Arrow", "U+2194", "Arrows", ("left right", "horizontal arrow", "bidirectional")),
    SymbolItem("↕", "Up-Down Arrow", "U+2195", "Arrows", ("up down", "vertical arrow")),
    SymbolItem("↖", "North West Arrow", "U+2196", "Arrows", ("up left arrow", "northwest")),
    SymbolItem("↗", "North East Arrow", "U+2197", "Arrows", ("up right arrow", "northeast")),
    SymbolItem("↘", "South East Arrow", "U+2198", "Arrows", ("down right arrow", "southeast")),
    SymbolItem("↙", "South West Arrow", "U+2199", "Arrows", ("down left arrow", "southwest")),
    SymbolItem("⇐", "Leftwards Double Arrow", "U+21D0", "Arrows", ("left double arrow", "implies left")),
    SymbolItem("⇒", "Rightwards Double Arrow", "U+21D2", "Arrows", ("right double arrow", "implies", "then")),
    SymbolItem("⇑", "Upwards Double Arrow", "U+21D1", "Arrows", ("up double arrow")),
    SymbolItem("⇓", "Downwards Double Arrow", "U+21D3", "Arrows", ("down double arrow")),
    SymbolItem("⇔", "Left-Right Double Arrow", "U+21D4", "Arrows", ("equivalent", "iff", "bidirectional double")),
    SymbolItem("➔", "Heavy Rightwards Arrow", "U+2794", "Arrows", ("heavy arrow", "thick arrow", "right")),
    SymbolItem("➜", "Round-Tipped Rightwards Arrow", "U+279C", "Arrows", ("round arrow", "right arrow")),
    SymbolItem("➤", "Black Rightwards Arrowhead", "U+27A4", "Arrows", ("arrowhead", "pointer", "bullet arrow")),
    SymbolItem("↺", "Anticlockwise Open Circle Arrow", "U+21BA", "Arrows", ("undo", "rotate left", "counterclockwise")),
    SymbolItem("↻", "Clockwise Open Circle Arrow", "U+21BB", "Arrows", ("redo", "rotate right", "clockwise")),
    SymbolItem("⇄", "Rightwards Arrow Over Leftwards Arrow", "U+21C4", "Arrows", ("exchange", "swap", "arrows")),
    SymbolItem("⇅", "Upwards Arrow Leftwards of Downwards", "U+21C5", "Arrows", ("up down arrows", "toggle")),

    # --- Units & Measures ---
    SymbolItem("°", "Degree Sign", "U+00B0", "Units", ("degree", "temperature", "angle", "deg")),
    SymbolItem("℃", "Degree Celsius", "U+2103", "Units", ("celsius", "centigrade", "temperature")),
    SymbolItem("℉", "Degree Fahrenheit", "U+2109", "Units", ("fahrenheit", "temperature")),
    SymbolItem("µ", "Micro Sign", "U+00B5", "Units", ("micro", "micron", "mu")),
    SymbolItem("Ω", "Ohm Sign", "U+2126", "Units", ("ohm", "omega", "resistance", "electric")),
    SymbolItem("Å", "Angstrom Sign", "U+212B", "Units", ("angstrom", "wavelength", "length")),
    SymbolItem("′", "Prime", "U+2032", "Units", ("prime", "minutes", "feet")),
    SymbolItem("″", "Double Prime", "U+2033", "Units", ("double prime", "seconds", "inches")),
    SymbolItem("‴", "Triple Prime", "U+2034", "Units", ("triple prime")),
    SymbolItem("ℓ", "Script Small L (Litre)", "U+2113", "Units", ("liter", "litre", "volume")),

    # --- Greek Alphabet ---
    SymbolItem("α", "Greek Small Letter Alpha", "U+03B1", "Greek", ("alpha", "greek a")),
    SymbolItem("β", "Greek Small Letter Beta", "U+03B2", "Greek", ("beta", "greek b")),
    SymbolItem("γ", "Greek Small Letter Gamma", "U+03B3", "Greek", ("gamma", "greek g")),
    SymbolItem("δ", "Greek Small Letter Delta", "U+03B4", "Greek", ("delta", "greek d")),
    SymbolItem("ε", "Greek Small Letter Epsilon", "U+03B5", "Greek", ("epsilon", "greek e")),
    SymbolItem("ζ", "Greek Small Letter Zeta", "U+03B6", "Greek", ("zeta", "greek z")),
    SymbolItem("η", "Greek Small Letter Eta", "U+03B7", "Greek", ("eta", "greek h")),
    SymbolItem("θ", "Greek Small Letter Theta", "U+03B8", "Greek", ("theta", "greek th")),
    SymbolItem("ι", "Greek Small Letter Iota", "U+03B9", "Greek", ("iota", "greek i")),
    SymbolItem("κ", "Greek Small Letter Kappa", "U+03BA", "Greek", ("kappa", "greek k")),
    SymbolItem("λ", "Greek Small Letter Lambda", "U+03BB", "Greek", ("lambda", "greek l")),
    SymbolItem("μ", "Greek Small Letter Mu", "U+03BC", "Greek", ("mu", "greek m", "micro")),
    SymbolItem("ν", "Greek Small Letter Nu", "U+03BD", "Greek", ("nu", "greek n")),
    SymbolItem("ξ", "Greek Small Letter Xi", "U+03BE", "Greek", ("xi", "greek x")),
    SymbolItem("π", "Greek Small Letter Pi", "U+03C0", "Greek", ("pi", "greek p", "circle")),
    SymbolItem("ρ", "Greek Small Letter Rho", "U+03C1", "Greek", ("rho", "greek r")),
    SymbolItem("σ", "Greek Small Letter Sigma", "U+03C3", "Greek", ("sigma", "greek s")),
    SymbolItem("τ", "Greek Small Letter Tau", "U+03C4", "Greek", ("tau", "greek t")),
    SymbolItem("υ", "Greek Small Letter Upsilon", "U+03C5", "Greek", ("upsilon", "greek u")),
    SymbolItem("φ", "Greek Small Letter Phi", "U+03C6", "Greek", ("phi", "greek ph")),
    SymbolItem("χ", "Greek Small Letter Chi", "U+03C7", "Greek", ("chi", "greek ch")),
    SymbolItem("ψ", "Greek Small Letter Psi", "U+03C8", "Greek", ("psi", "greek ps")),
    SymbolItem("ω", "Greek Small Letter Omega", "U+03C9", "Greek", ("omega", "greek w", "last")),
    SymbolItem("Δ", "Greek Capital Letter Delta", "U+0394", "Greek", ("delta capital", "triangle", "change")),
    SymbolItem("Θ", "Greek Capital Letter Theta", "U+0398", "Greek", ("theta capital")),
    SymbolItem("Λ", "Greek Capital Letter Lambda", "U+039B", "Greek", ("lambda capital")),
    SymbolItem("Σ", "Greek Capital Letter Sigma", "U+03A3", "Greek", ("sigma capital", "sum")),
    SymbolItem("Φ", "Greek Capital Letter Phi", "U+03A6", "Greek", ("phi capital")),
    SymbolItem("Ψ", "Greek Capital Letter Psi", "U+03A8", "Greek", ("psi capital")),
    SymbolItem("Ω", "Greek Capital Letter Omega", "U+03A9", "Greek", ("omega capital", "ohm")),

    # --- Shapes, Checks & Badges ---
    SymbolItem("✓", "Check Mark", "U+2713", "Shapes", ("check", "tick", "pass", "yes", "done")),
    SymbolItem("✔", "Heavy Check Mark", "U+2714", "Shapes", ("heavy check", "tick", "verified", "done")),
    SymbolItem("✕", "Multiplication X", "U+2715", "Shapes", ("cross", "close", "delete", "remove", "no", "x")),
    SymbolItem("✖", "Heavy Multiplication X", "U+2716", "Shapes", ("heavy cross", "x mark", "cancel")),
    SymbolItem("★", "Black Star", "U+2605", "Shapes", ("star", "favorite", "rating", "filled star")),
    SymbolItem("☆", "White Star", "U+2606", "Shapes", ("empty star", "outline star", "star")),
    SymbolItem("❤", "Heavy Black Heart", "U+2764", "Shapes", ("heart", "love", "like")),
    SymbolItem("✦", "Black Four Pointed Star", "U+2726", "Shapes", ("sparkle", "star badge", "diamond star")),
    SymbolItem("✧", "White Four Pointed Star", "U+2727", "Shapes", ("sparkle", "glimmer")),
    SymbolItem("▲", "Black Up-Pointing Triangle", "U+25B2", "Shapes", ("triangle up", "arrow up")),
    SymbolItem("▼", "Black Down-Pointing Triangle", "U+25BC", "Shapes", ("triangle down", "arrow down")),
    SymbolItem("◄", "Black Left-Pointing Pointer", "U+25C4", "Shapes", ("pointer left", "triangle left")),
    SymbolItem("►", "Black Right-Pointing Pointer", "U+25BA", "Shapes", ("pointer right", "triangle right")),
    SymbolItem("◆", "Black Diamond", "U+25C6", "Shapes", ("diamond", "rhombus", "filled diamond")),
    SymbolItem("◇", "White Diamond", "U+25C7", "Shapes", ("diamond", "empty diamond")),
    SymbolItem("■", "Black Square", "U+25A0", "Shapes", ("square", "filled square", "block")),
    SymbolItem("□", "White Square", "U+25A1", "Shapes", ("empty square", "checkbox", "box")),
    SymbolItem("●", "Black Circle", "U+25CF", "Shapes", ("circle", "filled circle", "dot")),
    SymbolItem("○", "White Circle", "U+25CB", "Shapes", ("empty circle", "ring")),
    SymbolItem("☺", "White Smiling Face", "U+263A", "Shapes", ("smiley", "happy", "smile", "face")),
    SymbolItem("☼", "White Sun with Rays", "U+263C", "Shapes", ("sun", "sunny", "weather")),
    SymbolItem("☽", "First Quarter Moon", "U+263D", "Shapes", ("moon", "night", "crescent")),
    SymbolItem("♪", "Eighth Note", "U+266A", "Shapes", ("music", "note", "song")),
    SymbolItem("♫", "Beamed Eighth Notes", "U+266B", "Shapes", ("music", "melody", "song", "notes")),
]

# Deduplicated symbols list for 'All'
_SEEN_CHARS = set()
ALL_SYMBOLS: list[SymbolItem] = []
for _item in SYMBOLS_CATALOG:
    if _item.char not in _SEEN_CHARS:
        _SEEN_CHARS.add(_item.char)
        ALL_SYMBOLS.append(_item)

# Categories configuration for Left Rail
CATEGORIES = [
    ("All", "grid"),
    ("General", "pen"),
    ("Currency", "tag"),
    ("Math", "calculator"),
    ("Arrows", "arrows_left_right"),
    ("Copyright", "shield"),
    ("Units", "sliders"),
    ("Greek", "font"),
    ("Shapes", "shapes"),
]


class SymbolCellButton(QPushButton):
    """An individual symbol button in the grid with consistent dimensions and states."""

    symbol_selected = pyqtSignal(object)   # Emits SymbolItem
    symbol_activated = pyqtSignal(object)  # Emits SymbolItem on double-click or Enter

    CELL_SIZE = 38

    def __init__(self, item: SymbolItem, parent=None, theme="dark"):
        super().__init__(item.char, parent)
        self.item = item
        self.theme = theme
        self._is_active = False
        self.setFixedSize(self.CELL_SIZE, self.CELL_SIZE)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(f"{item.name}\n{item.code}")
        self.setAccessibleName(f"{item.name} symbol")
        self.setFont(QFont("Segoe UI Symbol", 15))
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.clicked.connect(self._on_clicked)
        self._apply_style()

    def set_active(self, active: bool):
        if self._is_active != active:
            self._is_active = active
            self._apply_style()

    def set_theme(self, theme: str):
        self.theme = theme
        self._apply_style()

    def _apply_style(self):
        tokens = get_tokens(self.theme)
        if self._is_active:
            self.setStyleSheet(f"""
                QPushButton {{
                    background-color: {tokens.bg_surface_active};
                    border: 2px solid {tokens.accent};
                    border-radius: {UI.RADIUS_MD}px;
                    color: {tokens.text_primary};
                    font-size: 15px;
                }}
            """)
        else:
            self.setStyleSheet(f"""
                QPushButton {{
                    background-color: {tokens.bg_surface};
                    border: 1px solid {tokens.border_medium};
                    border-radius: {UI.RADIUS_MD}px;
                    color: {tokens.text_primary};
                    font-size: 15px;
                }}
                QPushButton:hover {{
                    background-color: {tokens.bg_surface_hover};
                    border-color: {tokens.border_focus};
                }}
                QPushButton:focus {{
                    border: 1.5px solid {tokens.accent};
                }}
            """)

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self.symbol_selected.emit(self.item)

    def _on_clicked(self):
        self.symbol_selected.emit(self.item)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.symbol_activated.emit(self.item)
        super().mouseDoubleClickEvent(event)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.symbol_activated.emit(self.item)
        else:
            super().keyPressEvent(event)


class SymbolsPanel(QDialog):
    """Native built-in Symbols & Special Characters Panel for Skynotes."""

    def __init__(self, editor, parent=None, theme: Optional[str] = None):
        super().__init__(parent)
        self.editor = editor
        self.theme = theme or config.get("theme", "dark")
        self.current_category = "All"
        self.selected_item: Optional[SymbolItem] = ALL_SYMBOLS[0] if ALL_SYMBOLS else None
        self._cell_buttons: list[SymbolCellButton] = []
        self._category_buttons: dict[str, QPushButton] = {}

        self.setWindowTitle("Symbols & Special Characters")
        self.setModal(False)
        self.resize(580, 460)
        self.setMinimumSize(520, 400)

        self._init_ui()
        self.set_theme(self.theme)
        self._populate_symbols()

    def _init_ui(self):
        tokens = get_tokens(self.theme)
        self.setObjectName("symbolsDialog")

        main_vbox = QVBoxLayout(self)
        main_vbox.setContentsMargins(16, 14, 16, 14)
        main_vbox.setSpacing(10)

        # 1. Content Area: Left Rail (Categories) + Right Area (Search & Grid)
        content_hbox = QHBoxLayout()
        content_hbox.setSpacing(14)

        # --- Left Category Rail ---
        rail_frame = QFrame()
        rail_frame.setFixedWidth(118)
        rail_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {tokens.bg_surface_elevated};
                border: 1px solid {tokens.border_medium};
                border-radius: {UI.RADIUS_MD}px;
            }}
        """)
        rail_vbox = QVBoxLayout(rail_frame)
        rail_vbox.setContentsMargins(6, 8, 6, 8)
        rail_vbox.setSpacing(4)

        for cat_name, icon_name in CATEGORIES:
            btn = QPushButton(cat_name)
            btn.setFixedHeight(32)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setIcon(get_fa_icon(icon_name, self.theme, 13))
            btn.setIconSize(QSize(13, 13))
            btn.clicked.connect(lambda checked=False, c=cat_name: self._on_category_clicked(c))
            self._category_buttons[cat_name] = btn
            rail_vbox.addWidget(btn)

        rail_vbox.addStretch()
        content_hbox.addWidget(rail_frame)

        # --- Right Main Area: Search + Symbol Grid ---
        right_vbox = QVBoxLayout()
        right_vbox.setSpacing(8)

        # Search field
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search symbols (e.g. rupee, infinity, ©, U+00A9)...")
        self.search_edit.setFixedHeight(32)
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self._on_search_changed)
        right_vbox.addWidget(self.search_edit)

        # Scrollable grid container
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.grid_container = QWidget()
        self.grid_layout = QGridLayout(self.grid_container)
        self.grid_layout.setContentsMargins(2, 2, 6, 2)
        self.grid_layout.setHorizontalSpacing(4)
        self.grid_layout.setVerticalSpacing(4)
        self.grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.scroll_area.setWidget(self.grid_container)

        # Empty state label
        self.lbl_empty = QLabel("No symbols found matching your search.")
        self.lbl_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_empty.setStyleSheet(f"color: {tokens.text_muted}; font-size: 13px; padding: 40px;")
        self.lbl_empty.hide()

        right_vbox.addWidget(self.scroll_area, 1)
        right_vbox.addWidget(self.lbl_empty, 1)
        content_hbox.addLayout(right_vbox, 1)

        main_vbox.addLayout(content_hbox, 1)

        # 2. Fixed Bottom Selection Strip
        bottom_strip = QFrame()
        bottom_strip.setFixedHeight(54)
        bottom_strip.setStyleSheet(f"""
            QFrame {{
                background-color: {tokens.bg_surface_elevated};
                border: 1px solid {tokens.border_medium};
                border-radius: {UI.RADIUS_MD}px;
            }}
        """)
        bottom_hbox = QHBoxLayout(bottom_strip)
        bottom_hbox.setContentsMargins(10, 6, 12, 6)
        bottom_hbox.setSpacing(10)

        # Large character preview box
        self.preview_box = QLabel()
        self.preview_box.setFixedSize(40, 40)
        self.preview_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_box.setFont(QFont("Segoe UI Symbol", 20))
        bottom_hbox.addWidget(self.preview_box)

        # Metadata labels (Name on top, Unicode code point + category below)
        meta_vbox = QVBoxLayout()
        meta_vbox.setSpacing(1)
        meta_vbox.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        self.lbl_sym_name = QLabel()
        self.lbl_sym_name.setStyleSheet("font-size: 12px; font-weight: 600; background: transparent; border: none;")
        meta_vbox.addWidget(self.lbl_sym_name)

        self.lbl_sym_code = QLabel()
        self.lbl_sym_code.setStyleSheet("font-size: 11px; background: transparent; border: none;")
        meta_vbox.addWidget(self.lbl_sym_code)

        bottom_hbox.addLayout(meta_vbox, 1)

        # Copy button
        self.btn_copy = QPushButton("Copy")
        self.btn_copy.setFixedHeight(32)
        self.btn_copy.setMinimumWidth(72)
        self.btn_copy.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_copy.setIcon(get_fa_icon("copy", self.theme, 13))
        self.btn_copy.setIconSize(QSize(13, 13))
        self.btn_copy.setToolTip("Copy character to clipboard")
        self.btn_copy.clicked.connect(self._on_copy_clicked)
        bottom_hbox.addWidget(self.btn_copy)

        # Insert button
        self.btn_insert = QPushButton("Insert")
        self.btn_insert.setFixedHeight(32)
        self.btn_insert.setMinimumWidth(80)
        self.btn_insert.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_insert.setToolTip("Insert symbol into document (Enter or Double-click)")
        self.btn_insert.clicked.connect(self._on_insert_clicked)
        bottom_hbox.addWidget(self.btn_insert)

        main_vbox.addWidget(bottom_strip)

    def set_theme(self, theme: str):
        self.theme = theme
        tokens = get_tokens(theme)

        self.setStyleSheet(f"""
            QDialog#symbolsDialog {{
                background-color: {tokens.bg_surface};
            }}
            QLineEdit {{
                background-color: {tokens.bg_surface};
                border: 1px solid {tokens.border_medium};
                border-radius: {UI.RADIUS_MD}px;
                color: {tokens.text_primary};
                padding: 0 10px;
                font-size: 12px;
            }}
            QLineEdit:focus {{
                border-color: {tokens.border_focus};
            }}
            QScrollArea {{
                background: transparent;
                border: none;
            }}
            QScrollBar:vertical {{
                background: transparent;
                width: 8px;
                margin: 0;
            }}
            QScrollBar::handle:vertical {{
                background: {tokens.border_medium};
                border-radius: 4px;
                min-height: 24px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {tokens.border_focus};
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
        """)

        # Update preview box & labels
        self.preview_box.setStyleSheet(f"""
            QLabel {{
                background-color: {tokens.bg_surface};
                border: 1px solid {tokens.border_medium};
                border-radius: {UI.RADIUS_MD}px;
                color: {tokens.text_primary};
            }}
        """)
        self.lbl_sym_name.setStyleSheet(f"font-size: 12px; font-weight: 600; color: {tokens.text_primary}; background: transparent; border: none;")
        self.lbl_sym_code.setStyleSheet(f"font-size: 11px; color: {tokens.text_secondary}; background: transparent; border: none;")

        # Update Copy button
        self.btn_copy.setStyleSheet(f"""
            QPushButton {{
                background-color: {tokens.action_secondary_bg};
                color: {tokens.action_secondary_text};
                border: 1px solid {tokens.action_secondary_border};
                border-radius: {UI.RADIUS_MD}px;
                font-size: 12px;
                font-weight: 600;
                padding: 0 12px;
            }}
            QPushButton:hover {{
                background-color: {tokens.action_secondary_hover};
                border-color: {tokens.border_focus};
            }}
        """)

        # Update Insert button
        self.btn_insert.setStyleSheet(f"""
            QPushButton {{
                background-color: {tokens.action_primary_bg};
                color: {tokens.action_primary_text};
                border: 1px solid {tokens.action_primary_border};
                border-radius: {UI.RADIUS_MD}px;
                font-size: 12px;
                font-weight: 600;
                padding: 0 16px;
            }}
            QPushButton:hover {{
                background-color: {tokens.action_primary_hover};
            }}
        """)

        # Update category buttons
        self._update_category_buttons_style()

        # Update symbol cell buttons
        for btn in self._cell_buttons:
            btn.set_theme(theme)

    def _update_category_buttons_style(self):
        tokens = get_tokens(self.theme)
        for cat_name, btn in self._category_buttons.items():
            is_active = (cat_name == self.current_category)
            if is_active:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {tokens.bg_surface_active};
                        border: 1.5px solid {tokens.accent};
                        border-radius: {UI.RADIUS_MD}px;
                        color: {tokens.accent};
                        font-size: 12px;
                        font-weight: 700;
                        text-align: left;
                        padding-left: 8px;
                    }}
                """)
            else:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: transparent;
                        border: 1px solid transparent;
                        border-radius: {UI.RADIUS_MD}px;
                        color: {tokens.text_secondary};
                        font-size: 12px;
                        font-weight: 500;
                        text-align: left;
                        padding-left: 8px;
                    }}
                    QPushButton:hover {{
                        background-color: {tokens.bg_surface_hover};
                        color: {tokens.text_primary};
                    }}
                """)

        self.search_edit.installEventFilter(self)
        self.search_edit.returnPressed.connect(self._on_search_return_pressed)

    def eventFilter(self, watched, event):
        if watched == self.search_edit and event.type() == event.Type.KeyPress:
            if event.key() == Qt.Key.Key_Down and self._cell_buttons:
                self._cell_buttons[0].setFocus()
                return True
        return super().eventFilter(watched, event)

    def _on_search_return_pressed(self):
        if self.selected_item:
            self._insert_symbol(self.selected_item)

    def _on_category_clicked(self, cat_name: str):
        if self.current_category != cat_name:
            self.current_category = cat_name
            self._update_category_buttons_style()
            self._populate_symbols()

    def _on_search_changed(self, text: str):
        self._populate_symbols()

    def _match_symbols(self, pool: list[SymbolItem], query: str) -> list[SymbolItem]:
        clean_code_query = query.replace("u+", "").replace("+", "").strip().upper()
        results = []
        for s in pool:
            if query == s.char.lower():
                results.append(s)
                continue
            if clean_code_query and clean_code_query == s.hex_code:
                results.append(s)
                continue
            if query in s.code.lower():
                results.append(s)
                continue
            if query in s.name.lower():
                results.append(s)
                continue
            if any(query in kw.lower() for kw in s.keywords):
                results.append(s)
                continue
        return results

    def _get_filtered_symbols(self) -> list[SymbolItem]:
        query = self.search_edit.text().strip().lower()

        if self.current_category == "All":
            pool = ALL_SYMBOLS
        else:
            pool = [s for s in SYMBOLS_CATALOG if s.category == self.current_category]

        if not query:
            return pool

        results = self._match_symbols(pool, query)
        if not results and self.current_category != "All":
            results = self._match_symbols(ALL_SYMBOLS, query)

        return results

    def _clear_grid(self):
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self._cell_buttons.clear()

    def _populate_symbols(self):
        self._clear_grid()
        items = self._get_filtered_symbols()

        if not items:
            self.scroll_area.hide()
            query = self.search_edit.text().strip()
            self.lbl_empty.setText(f"No symbols found matching \"{query}\"." if query else "No symbols available in this category.")
            self.lbl_empty.show()
            return

        self.lbl_empty.hide()
        self.scroll_area.show()

        columns = 9  # 9 cells across
        for index, item in enumerate(items):
            row = index // columns
            col = index % columns
            cell_btn = SymbolCellButton(item, parent=self.grid_container, theme=self.theme)
            cell_btn.symbol_selected.connect(self._select_symbol)
            cell_btn.symbol_activated.connect(self._insert_symbol)
            self._cell_buttons.append(cell_btn)
            self.grid_layout.addWidget(cell_btn, row, col)

        # Select first item if current selection is not in filtered list
        if self.selected_item not in items:
            self._select_symbol(items[0])
        else:
            self._select_symbol(self.selected_item)

    def _select_symbol(self, item: SymbolItem):
        self.selected_item = item
        for btn in self._cell_buttons:
            btn.set_active(btn.item == item)

        # Update preview strip
        self.preview_box.setText(item.char)
        self.lbl_sym_name.setText(item.name)
        self.lbl_sym_code.setText(f"{item.code}  •  {item.category}")

    def _on_copy_clicked(self):
        if not self.selected_item:
            return
        QApplication.clipboard().setText(self.selected_item.char)
        original_text = self.btn_copy.text()
        self.btn_copy.setText("Copied!")
        QTimer.singleShot(1200, lambda: self.btn_copy.setText(original_text))

    def _on_insert_clicked(self):
        if self.selected_item:
            self._insert_symbol(self.selected_item)

    def _insert_symbol(self, item: SymbolItem):
        if not hasattr(self, "editor") or not self.editor:
            return
        cursor = self.editor.textCursor()
        cursor.insertText(item.char)
        self.editor.setTextCursor(cursor)
        # Keep dialog open for multiple insertions!

    def open_panel(self):
        """Show and bring the symbols panel to front without losing editor cursor."""
        self.show()
        self.raise_()
        self.activateWindow()
        self.search_edit.setFocus()
        self.search_edit.selectAll()
