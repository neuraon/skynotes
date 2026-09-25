import os
from dataclasses import dataclass
from typing import Dict

ASSETS_DIR = os.path.join(os.path.dirname(__file__), "assets").replace("\\", "/")


@dataclass(frozen=True)
class ThemeTokens:
    """Semantic color variables for Skynotes themes."""
    name: str

    # Window & Surface Backgrounds
    bg_window: str
    bg_surface: str
    bg_surface_elevated: str
    bg_surface_hover: str
    bg_surface_active: str

    # Canvas & Document Page
    bg_desk: str
    bg_page: str
    border_page: str

    # Typography
    text_primary: str
    text_secondary: str
    text_muted: str
    text_on_accent: str

    # Borders & Dividers
    border_subtle: str
    border_medium: str
    border_focus: str

    # Accent (Indigo)
    accent: str
    accent_hover: str
    accent_pressed: str
    accent_subtle: str
    accent_border: str

    # Sky Blue Accent (Font hover & highlights)
    accent_sky: str
    sky_hover: str
    sky_subtle: str
    sky_border: str

    # Semantic Status
    danger: str
    danger_subtle: str
    danger_hover: str
    success: str
    warning: str

    # Input Fields
    bg_input: str
    bg_input_hover: str
    border_input: str

    # Scrollbars
    scrollbar_bg: str
    scrollbar_handle: str
    scrollbar_handle_hover: str


class UI:
    """Standard UI metric and typography constants."""
    FONT_FAMILY = "'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, sans-serif"
    FONT_CODE = "'Cascadia Code', Consolas, 'Courier New', monospace"
    
    # Sizing & Alignment
    BUTTON_HEIGHT = 30
    SQUARE_BTN_SIZE = 30
    INPUT_HEIGHT = 30
    RADIUS_SM = 4
    RADIUS_MD = 6
    RADIUS_LG = 8

    # Standard Icon Sizes
    ICON_XS = 12
    ICON_SM = 13
    ICON_MD = 15
    ICON_LG = 18


DARK_TOKENS = ThemeTokens(
    name="dark",
    bg_window="#11111b",
    bg_surface="#181825",
    bg_surface_elevated="#1e1e2e",
    bg_surface_hover="#313244",
    bg_surface_active="#45475a",
    bg_desk="#11111b",
    bg_page="#ffffff",
    border_page="#cbd5e1",
    text_primary="#cdd6f4",
    text_secondary="#a6adc8",
    text_muted="#6c7086",
    text_on_accent="#ffffff",
    border_subtle="#24273a",
    border_medium="#313244",
    border_focus="#6366f1",
    accent="#4f46e5",
    accent_hover="#4338ca",
    accent_pressed="#3730a3",
    accent_subtle="#2b2d42",
    accent_border="#6366f1",
    accent_sky="#38bdf8",
    sky_hover="#0284c7",
    sky_subtle="#0c2338",
    sky_border="#38bdf8",
    danger="#ef4444",
    danger_subtle="#2d1c25",
    danger_hover="#dc2626",
    success="#10b981",
    warning="#f59e0b",
    bg_input="#1e1e2e",
    bg_input_hover="#24273a",
    border_input="#313244",
    scrollbar_bg="#181825",
    scrollbar_handle="#313244",
    scrollbar_handle_hover="#45475a",
)

LIGHT_TOKENS = ThemeTokens(
    name="light",
    bg_window="#f8fafc",
    bg_surface="#ffffff",
    bg_surface_elevated="#f1f5f9",
    bg_surface_hover="#e2e8f0",
    bg_surface_active="#cbd5e1",
    bg_desk="#e2e8f0",
    bg_page="#ffffff",
    border_page="#cbd5e1",
    text_primary="#0f172a",
    text_secondary="#334155",
    text_muted="#64748b",
    text_on_accent="#ffffff",
    border_subtle="#f1f5f9",
    border_medium="#e2e8f0",
    border_focus="#4f46e5",
    accent="#4f46e5",
    accent_hover="#4338ca",
    accent_pressed="#3730a3",
    accent_subtle="#eef2ff",
    accent_border="#6366f1",
    accent_sky="#0284c7",
    sky_hover="#0ea5e9",
    sky_subtle="#f0f9ff",
    sky_border="#0ea5e9",
    danger="#ef4444",
    danger_subtle="#fef2f2",
    danger_hover="#dc2626",
    success="#10b981",
    warning="#f59e0b",
    bg_input="#ffffff",
    bg_input_hover="#f8fafc",
    border_input="#cbd5e1",
    scrollbar_bg="#f1f5f9",
    scrollbar_handle="#cbd5e1",
    scrollbar_handle_hover="#94a3b8",
)


def get_tokens(theme: str = "dark") -> ThemeTokens:
    """Returns the semantic tokens dataclass for the requested theme."""
    return DARK_TOKENS if theme == "dark" else LIGHT_TOKENS


def build_stylesheet(t: ThemeTokens) -> str:
    """Generates the full modern Qt application stylesheet from structured design variables."""
    return f"""
/* Main Application Window */
QMainWindow {{
    background-color: {t.bg_window};
}}

/* Application Menu Bar */
QMenuBar {{
    background-color: {t.bg_surface};
    color: {t.text_primary};
    border-bottom: 1px solid {t.border_medium};
    padding: 2px 6px;
    font-size: 12px;
}}

QMenuBar::item {{
    background: transparent;
    padding: 4px 8px;
    border-radius: {UI.RADIUS_SM}px;
    color: {t.text_primary};
}}

QMenuBar::item:selected {{
    background-color: {t.bg_surface_hover};
    color: {t.text_primary};
}}

QMenuBar::item:pressed {{
    background-color: {t.bg_surface_active};
}}

/* Dialogs & Message Boxes */
QDialog, QMessageBox {{
    background-color: {t.bg_surface};
    color: {t.text_primary};
}}

QMessageBox QLabel {{
    color: {t.text_primary};
    font-size: 13px;
    background: transparent;
}}

/* Tooltips */
QToolTip {{
    background-color: {t.bg_surface_elevated};
    color: {t.text_primary};
    border: 1px solid {t.border_medium};
    border-radius: 6px;
    padding: 4px 8px;
    font-size: 11px;
}}

QWidget {{
    color: {t.text_primary};
    font-family: {UI.FONT_FAMILY};
    font-size: 13px;
}}

/* Top Ribbon & Toolbars */
QToolBar#ribbonBar {{
    background-color: {t.bg_surface};
    border-bottom: 1px solid {t.border_medium};
    padding: 6px 10px;
    spacing: 6px;
    min-height: 42px;
}}

/* Tool Buttons: Unified 30px baseline, perfect square capability */
QToolBar QToolButton {{
    background-color: transparent;
    color: {t.text_primary};
    border: 1px solid transparent;
    border-radius: {UI.RADIUS_MD}px;
    padding: 0px 6px;
    height: {UI.BUTTON_HEIGHT}px;
    min-height: {UI.BUTTON_HEIGHT}px;
    max-height: {UI.BUTTON_HEIGHT}px;
    font-weight: 500;
}}

/* Perfect Square Tool Button Style */
QToolBar QToolButton[class="squareToolBtn"],
QToolBar QToolButton.squareToolBtn,
QToolBar QToolButton#btnTextColor,
QToolBar QToolButton#btnHighlightColor {{
    width: {UI.SQUARE_BTN_SIZE}px;
    min-width: {UI.SQUARE_BTN_SIZE}px;
    max-width: {UI.SQUARE_BTN_SIZE}px;
    height: {UI.SQUARE_BTN_SIZE}px;
    min-height: {UI.SQUARE_BTN_SIZE}px;
    max-height: {UI.SQUARE_BTN_SIZE}px;
    padding: 0px;
    margin: 0px;
}}

QToolBar QToolButton::menu-indicator,
QToolBar QToolButton[class="squareToolBtn"]::menu-indicator,
QToolBar QToolButton.squareToolBtn::menu-indicator,
QToolBar QToolButton#btnTextColor::menu-indicator,
QToolBar QToolButton#btnHighlightColor::menu-indicator {{
    image: none;
    width: 0px;
    height: 0px;
}}

/* Modern QToolBar Overflow Extension Button */
QToolBarExtension,
QToolBar > QToolButton#qt_toolbar_ext_button,
QToolButton#qt_toolbar_ext_button,
#qt_toolbar_ext_button {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: {UI.RADIUS_SM}px;
    width: 24px;
    min-width: 24px;
    max-width: 24px;
    height: 30px;
    min-height: 30px;
    max-height: 30px;
    margin: 0px 1px;
    padding: 0px;
    color: {t.text_secondary};
}}

QToolBarExtension:hover,
QToolBar > QToolButton#qt_toolbar_ext_button:hover,
QToolButton#qt_toolbar_ext_button:hover,
#qt_toolbar_ext_button:hover {{
    background-color: {t.bg_surface_hover};
    border: 1px solid {t.border_medium};
    color: {t.text_primary};
}}

QToolBarExtension::menu-indicator,
QToolBar > QToolButton#qt_toolbar_ext_button::menu-indicator,
QToolButton#qt_toolbar_ext_button::menu-indicator,
#qt_toolbar_ext_button::menu-indicator {{
    image: none;
    width: 0px;
    height: 0px;
}}

QToolBar QToolButton:hover {{
    background-color: {t.bg_surface_hover};
    border: 1px solid {t.border_medium};
    color: {t.text_primary};
}}

QToolBar QToolButton:pressed,
QToolBar QToolButton:checked {{
    background-color: {t.accent_subtle};
    border: 1px solid {t.accent_border};
    color: {t.accent};
}}

/* Connected Segmented Group Frames */
QFrame.segmentedGroup,
QFrame[class="segmentedGroup"] {{
    background-color: {t.bg_surface_elevated};
    border: 1px solid {t.border_medium};
    border-radius: {UI.RADIUS_MD}px;
    padding: 1px;
}}

QFrame.segmentedGroup QToolButton,
QFrame[class="segmentedGroup"] QToolButton {{
    background-color: transparent;
    border: none;
    border-radius: {UI.RADIUS_SM}px;
    width: {UI.SQUARE_BTN_SIZE - 2}px;
    min-width: {UI.SQUARE_BTN_SIZE - 2}px;
    max-width: {UI.SQUARE_BTN_SIZE - 2}px;
    height: {UI.SQUARE_BTN_SIZE - 2}px;
    min-height: {UI.SQUARE_BTN_SIZE - 2}px;
    max-height: {UI.SQUARE_BTN_SIZE - 2}px;
    padding: 0px;
}}

QFrame.segmentedGroup QToolButton:hover,
QFrame[class="segmentedGroup"] QToolButton:hover {{
    background-color: {t.bg_surface_hover};
    color: {t.text_primary};
}}

QFrame.segmentedGroup QToolButton:checked,
QFrame[class="segmentedGroup"] QToolButton:checked {{
    background-color: {t.accent};
    color: {t.text_on_accent};
}}

/* Modern Font Dropdown & Quick Text Input Control */
QFrame#fontTextInputFrame {{
    background-color: {t.bg_input};
    border: 1px solid {t.border_medium};
    border-radius: 9px;
    padding: 0px;
}}

QFrame#fontTextInputFrame:hover {{
    border-color: {t.border_focus};
}}

QFrame#fontTextInputFrame QToolButton#btnAddText {{
    background-color: {t.bg_surface_elevated};
    border: 1px solid {t.border_medium};
    border-radius: 6px;
    padding: 0px;
    margin: 0px;
    width: 24px;
    min-width: 24px;
    max-width: 24px;
    height: 24px;
    min-height: 24px;
    max-height: 24px;
}}

QFrame#fontTextInputFrame QToolButton#btnAddText:hover {{
    background-color: {t.accent};
    border-color: {t.accent_border};
}}

QFrame#fontTextInputFrame QToolButton#btnAddText:pressed {{
    background-color: {t.accent_pressed};
}}

QFrame#fontTextInputFrame QToolButton#btnAddText:disabled {{
    background-color: transparent;
    border-color: transparent;
    opacity: 0.35;
}}

/* Sidebar Frame & Navigation */
QFrame#sidebarFrame {{
    background-color: {t.bg_surface};
    border-right: 1px solid {t.border_medium};
}}

QListWidget, QTreeWidget {{
    background-color: {t.bg_surface};
    border: none;
    outline: none;
    color: {t.text_primary};
}}

QListWidget#notesList::item {{
    background-color: transparent;
    padding: 0px;
    margin: 2px 4px;
    border-radius: {UI.RADIUS_MD}px;
}}

QListWidget#notesList::item:hover,
QListWidget#notesList::item:selected {{
    background-color: transparent;
}}

QTreeWidget::item {{
    padding: 6px 8px;
    border-radius: {UI.RADIUS_MD}px;
    margin: 1px 4px;
}}

QTreeWidget::item:hover {{
    background-color: {t.bg_surface_hover};
}}

QTreeWidget::item:selected {{
    background-color: {t.accent};
    color: {t.text_on_accent};
    font-weight: 600;
}}

/* AI Panel Frame */
QFrame#aiPanelFrame {{
    background-color: {t.bg_surface};
    border-left: 1px solid {t.border_medium};
}}

/* Standard Push Buttons */
QPushButton {{
    background-color: {t.bg_surface_hover};
    color: {t.text_primary};
    border: 1px solid {t.border_medium};
    border-radius: {UI.RADIUS_MD}px;
    padding: 5px 12px;
    min-height: {UI.BUTTON_HEIGHT}px;
    font-weight: 500;
}}

QPushButton:hover {{
    background-color: {t.bg_surface_active};
    border-color: {t.border_focus};
}}

QPushButton:pressed {{
    background-color: {t.accent_pressed};
    color: {t.text_on_accent};
}}

QPushButton:focus {{
    border: 1.5px solid {t.border_focus};
    outline: none;
}}

/* Checkboxes */
QCheckBox {{
    color: {t.text_primary};
    spacing: 6px;
    font-size: 12px;
}}

QCheckBox::indicator {{
    width: 15px;
    height: 15px;
    border: 1px solid {t.border_input};
    border-radius: 4px;
    background-color: {t.bg_input};
}}

QCheckBox::indicator:hover {{
    border-color: {t.border_focus};
    background-color: {t.bg_input_hover};
}}

QCheckBox::indicator:checked {{
    background-color: {t.accent};
    border-color: {t.accent_border};
}}

QPushButton#primaryButton {{
    background-color: {t.accent};
    color: {t.text_on_accent};
    border: 1px solid {t.accent_border};
    font-weight: 600;
}}

QPushButton#primaryButton:hover {{
    background-color: {t.accent_hover};
}}

QPushButton#primaryButton:pressed {{
    background-color: {t.accent_pressed};
}}

QPushButton#aiActionButton {{
    background-color: {t.bg_surface_elevated};
    color: {t.text_primary};
    border: 1px solid {t.border_medium};
    border-radius: {UI.RADIUS_MD}px;
    padding: 6px 10px;
    text-align: left;
    font-size: 12px;
}}

QPushButton#aiActionButton:hover {{
    background-color: {t.accent_subtle};
    border-color: {t.accent_border};
    color: {t.text_primary};
}}

/* Input Fields: Unified 30px height */
QLineEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox {{
    background-color: {t.bg_input};
    color: {t.text_primary};
    border: 1px solid {t.border_input};
    border-radius: {UI.RADIUS_MD}px;
    padding: 4px 8px;
    font-size: 12px;
    height: {UI.INPUT_HEIGHT}px;
}}

QLineEdit:hover, QSpinBox:hover, QDoubleSpinBox:hover {{
    background-color: {t.bg_input_hover};
    border-color: {t.border_focus};
}}

QLineEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
    border: 1.5px solid {t.border_focus};
    background-color: {t.bg_input_hover};
}}

/* Comboboxes: Clean modern input style with natural dropdown chevron (no box background) */
QComboBox, QFontComboBox {{
    background-color: {t.bg_input};
    color: {t.text_primary};
    border: 1px solid {t.border_input};
    border-radius: {UI.RADIUS_MD}px;
    padding: 4px 22px 4px 8px;
    font-size: 12px;
    height: {UI.INPUT_HEIGHT}px;
    min-height: {UI.INPUT_HEIGHT}px;
    max-height: {UI.INPUT_HEIGHT}px;
    font-weight: 500;
}}

QComboBox:hover, QFontComboBox:hover {{
    background-color: {t.bg_input_hover};
    border: 1px solid {t.border_focus};
    color: {t.text_primary};
}}

QComboBox:focus, QFontComboBox:focus,
QComboBox:on, QFontComboBox:on {{
    border: 1.5px solid {t.border_focus};
    background-color: {t.bg_input_hover};
}}

/* Main Dropdown Chevron: Clean natural icon with NO background box or separator line */
QComboBox::drop-down, QFontComboBox::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 18px;
    right: 4px;
    border: none;
    background: transparent;
    background-color: transparent;
}}

QComboBox::drop-down:hover, QFontComboBox::drop-down:hover,
QComboBox:hover::drop-down, QFontComboBox:hover::drop-down {{
    border: none;
    background: transparent;
    background-color: transparent;
}}

QComboBox::down-arrow, QFontComboBox::down-arrow {{
    image: none;
    width: 8px;
    height: 8px;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid #0ea5e9;
}}

QComboBox:hover::down-arrow, QFontComboBox:hover::down-arrow,
QComboBox::down-arrow:hover, QFontComboBox::down-arrow:hover {{
    border-top-color: #0ea5e9;
}}

/* Popup menu items */
QComboBox QAbstractItemView, QFontComboBox QAbstractItemView {{
    background-color: {t.bg_surface};
    border: 1px solid {t.border_medium};
    border-radius: {UI.RADIUS_LG}px;
    padding: 4px;
    color: {t.text_primary};
    selection-background-color: {t.accent};
    selection-color: {t.text_on_accent};
    outline: none;
}}

QComboBox QAbstractItemView::item, QFontComboBox QAbstractItemView::item {{
    padding: 6px 10px;
    min-height: 24px;
    border-radius: {UI.RADIUS_SM}px;
}}

QComboBox QAbstractItemView::item:hover, QFontComboBox QAbstractItemView::item:hover,
QComboBox QAbstractItemView::item:selected, QFontComboBox QAbstractItemView::item:selected {{
    background-color: {t.accent};
    color: {t.text_on_accent};
}}

/* Hide any horizontal scrollbar on combobox popups */
QComboBox QAbstractItemView QScrollBar:horizontal,
QFontComboBox QAbstractItemView QScrollBar:horizontal {{
    height: 0px;
    width: 0px;
    border: none;
    background: transparent;
}}

/* Font size control shares the font-family picker's bordered capsule style. */
QWidget#fontSizeWidget {{
    background-color: {t.bg_input};
    border: 1px solid {t.border_medium};
    border-radius: 9px;
}}

QWidget#fontSizeWidget:hover {{
    border-color: {t.border_focus};
}}

QToolButton#btnFontBig, QToolButton#btnFontSmall {{
    background-color: transparent;
    color: {t.text_primary};
    border: none;
    border-radius: 6px;
    padding: 0px 3px;
    font-size: 11px;
    font-weight: 600;
    width: 26px;
    min-width: 26px;
    max-width: 26px;
    height: 26px;
    min-height: 26px;
    max-height: 26px;
}}

QToolButton#btnFontBig:hover, QToolButton#btnFontSmall:hover {{
    background-color: {t.accent_subtle};
    color: #0ea5e9;
}}

QToolButton#btnFontBig:pressed, QToolButton#btnFontSmall:pressed {{
    background-color: {t.bg_surface_active};
}}

/* Clean Single-Row Font Size Control */
QSpinBox#fontSizeSpinBox,
QComboBox#fontSizeSpinBox {{
    background-color: transparent;
    color: {t.text_primary};
    border: none;
    border-radius: 6px;
    font-weight: 600;
    font-size: 12px;
    padding: 2px 12px 2px 4px;
    height: 26px;
    min-height: 26px;
    max-height: 26px;
}}

QComboBox#fontSizeSpinBox:hover {{
    background-color: {t.bg_surface_hover};
    border: none;
}}

QComboBox#fontSizeSpinBox::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 14px;
    border: none;
    background: transparent;
    background-color: transparent;
}}

QComboBox#fontSizeSpinBox::down-arrow {{
    image: none;
    width: 0px;
    height: 0px;
    border: none;
}}

QComboBox#fontSizeSpinBox:hover::down-arrow {{
    image: none;
    border: none;
}}

/* Document Canvas & Paper Card */
QScrollArea#documentScrollArea {{
    background-color: transparent;
    border: none;
}}

QScrollArea#documentScrollArea > QWidget > QWidget {{
    background: transparent;
}}

QFrame#pageCard {{
    background-color: {t.bg_page};
    border: 1px solid {t.border_page};
    border-radius: 2px;
}}

QTextEdit#documentEditor {{
    background-color: {t.bg_page};
    color: #1e293b;
    border: none;
    border-radius: 0px;
    selection-background-color: #c7d2fe;
    selection-color: #1e1b4b;
    font-size: 13px;
    line-height: 1.6;
}}

/* Menus & Context Menus */
QMenu {{
    background-color: {t.bg_surface};
    color: {t.text_primary};
    border: 1px solid {t.border_medium};
    border-radius: {UI.RADIUS_LG}px;
    padding: 4px;
}}

QMenu::item {{
    padding: 6px 24px 6px 12px;
    border-radius: {UI.RADIUS_SM}px;
    font-size: 12px;
}}

QMenu::item:selected {{
    background-color: {t.accent};
    color: {t.text_on_accent};
}}

QMenu::separator {{
    height: 1px;
    background-color: {t.border_medium};
    margin: 4px 6px;
}}

/* Splitters & Resize Handles */
QSplitter::handle {{
    background-color: {t.border_medium};
}}

QSplitter::handle:horizontal {{
    width: 2px;
}}

QSplitter::handle:vertical {{
    height: 2px;
}}

QSplitter::handle:hover {{
    background-color: {t.accent};
}}

/* Status Bar */
QStatusBar {{
    background-color: {t.bg_surface};
    color: {t.text_muted};
    border-top: 1px solid {t.border_medium};
    font-size: 11px;
    padding: 2px 8px;
}}

/* Clean Minimal Scrollbars */
QScrollBar:vertical {{
    background-color: {t.scrollbar_bg};
    width: 10px;
    margin: 0px;
    border: none;
}}

QScrollBar::handle:vertical {{
    background-color: {t.scrollbar_handle};
    min-height: 28px;
    border-radius: 5px;
    margin: 2px;
    border: none;
}}

QScrollBar::handle:vertical:hover {{
    background-color: {t.scrollbar_handle_hover};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: none;
    border: none;
    height: 0px;
}}

QScrollBar:horizontal {{
    background-color: {t.scrollbar_bg};
    height: 10px;
    margin: 0px;
    border: none;
}}

QScrollBar::handle:horizontal {{
    background-color: {t.scrollbar_handle};
    min-width: 28px;
    border-radius: 5px;
    margin: 2px;
    border: none;
}}

QScrollBar::handle:horizontal:hover {{
    background-color: {t.scrollbar_handle_hover};
}}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
    background: none;
    border: none;
    width: 0px;
}}
"""


def get_stylesheet(theme: str = "dark") -> str:
    """Returns the generated CSS stylesheet for the requested theme name."""
    tokens = get_tokens(theme)
    return build_stylesheet(tokens)
