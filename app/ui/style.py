import os
from dataclasses import dataclass

ASSETS_DIR = os.path.join(os.path.dirname(__file__), "assets").replace("\\", "/")


@dataclass(frozen=True)
class ThemeTokens:
    """Semantic design tokens defining a consistent color system across Skynotes."""
    name: str

    # Window & Surface Backgrounds
    bg_window: str
    bg_toolbar: str
    bg_surface: str
    bg_surface_elevated: str
    bg_surface_hover: str
    bg_surface_active: str
    bg_surface_selected: str

    # Canvas & Document Page
    bg_desk: str
    canvas_dot: str
    bg_page: str
    border_page: str
    shadow_page: str

    # Typography
    text_primary: str
    text_secondary: str
    text_muted: str
    text_disabled: str
    text_on_accent: str

    # Borders & Focus States
    border_subtle: str
    border_medium: str
    border_focus: str
    focus_ring: str

    # Primary Actions
    action_primary_bg: str
    action_primary_hover: str
    action_primary_pressed: str
    action_primary_border: str
    action_primary_text: str

    # Secondary Actions
    action_secondary_bg: str
    action_secondary_hover: str
    action_secondary_pressed: str
    action_secondary_border: str
    action_secondary_text: str

    # Destructive / Danger Actions & States
    danger: str
    danger_subtle: str
    danger_hover: str
    danger_pressed: str
    danger_border: str
    danger_text: str

    # Warning States (Unsaved changes, cautions)
    warning: str
    warning_subtle: str
    warning_hover: str
    warning_border: str
    warning_text: str

    # Success States (Saved changes, confirmations)
    success: str
    success_subtle: str
    success_hover: str
    success_border: str
    success_text: str

    # Information (Highlights, Links, Hints)
    info: str
    info_subtle: str
    info_hover: str
    info_border: str
    info_text: str

    # Selection States
    selection_bg: str
    selection_text: str

    # Entity Icons
    folder_icon: str
    note_icon: str
    note_active_icon: str
    pin_icon: str

    # Input Fields & Form Controls
    bg_input: str
    bg_input_hover: str
    bg_input_focus: str
    border_input: str
    border_input_focus: str

    # Disabled States
    bg_disabled: str
    border_disabled: str

    # Scrollbars
    scrollbar_bg: str
    scrollbar_handle: str
    scrollbar_handle_hover: str

    # Backward-compatibility property aliases
    @property
    def accent(self) -> str:
        return self.action_primary_bg

    @property
    def accent_hover(self) -> str:
        return self.action_primary_hover

    @property
    def accent_pressed(self) -> str:
        return self.action_primary_pressed

    @property
    def accent_subtle(self) -> str:
        return self.bg_surface_selected

    @property
    def accent_border(self) -> str:
        return self.action_primary_border

    @property
    def accent_sky(self) -> str:
        return self.info

    @property
    def sky_hover(self) -> str:
        return self.info_hover

    @property
    def sky_subtle(self) -> str:
        return self.info_subtle

    @property
    def sky_border(self) -> str:
        return self.info_border


class UI:
    """Standard UI metric and typography constants."""
    FONT_FAMILY = "'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, sans-serif"
    FONT_CODE = "'Cascadia Code', Consolas, 'Courier New', monospace"

    # Sizing & Alignment (tiered control heights)
    BUTTON_HEIGHT_COMPACT = 32   # compact controls: toolbar non-square buttons, inputs, comboboxes
    BUTTON_HEIGHT_STANDARD = 36  # standard height: dialog buttons, primary actions
    BUTTON_HEIGHT_LARGE = 40     # large primary CTA
    BUTTON_HEIGHT = 32           # backward-compat alias → compact
    SQUARE_BTN_SIZE = 30         # formatting square buttons — intentionally kept at 30px
    INPUT_HEIGHT = 32
    RADIUS_SM = 4
    RADIUS_MD = 6
    RADIUS_LG = 8

    # Layout
    GRID_GAP = 12
    DIALOG_PADDING = 20

    # Standard Icon Sizes
    ICON_XS = 12
    ICON_SM = 14
    ICON_MD = 16
    ICON_LG = 18


DARK_TOKENS = ThemeTokens(
    name="dark",
    # Surfaces
    bg_window="#0B1018",
    bg_toolbar="#101722",
    bg_surface="#151C28",
    bg_surface_elevated="#1A2230",
    bg_surface_hover="#202A39",
    bg_surface_active="#263448",
    bg_surface_selected="#1D3B68",

    # Canvas & Document Page (Pure White Paper Canvas)
    bg_desk="#0B1018",
    canvas_dot="#31344f",
    bg_page="#ffffff",
    border_page="#283344",
    shadow_page="rgba(0, 0, 0, 0.65)",

    # Typography
    text_primary="#F1F4F8",
    text_secondary="#9BA7B8",
    text_muted="#768397",
    text_disabled="#585b70",
    text_on_accent="#ffffff",

    # Borders & Focus
    border_subtle="#283344",
    border_medium="#283344",
    border_focus="#2563EB",
    focus_ring="#2563EB",

    # Primary Actions
    action_primary_bg="#2563EB",
    action_primary_hover="#1D4ED8",
    action_primary_pressed="#1E40AF",
    action_primary_border="#2563EB",
    action_primary_text="#ffffff",

    # Secondary Actions
    action_secondary_bg="#1A2230",
    action_secondary_hover="#202A39",
    action_secondary_pressed="#263448",
    action_secondary_border="#283344",
    action_secondary_text="#F1F4F8",

    # Destructive / Danger
    danger="#ef4444",
    danger_subtle="#2d1c25",
    danger_hover="#dc2626",
    danger_pressed="#b91c1c",
    danger_border="#f87171",
    danger_text="#ffffff",

    # Warning
    warning="#f59e0b",
    warning_subtle="#2b2218",
    warning_hover="#d97706",
    warning_border="#fbbf24",
    warning_text="#ffffff",

    # Success
    success="#10b981",
    success_subtle="#142921",
    success_hover="#059669",
    success_border="#34d399",
    success_text="#ffffff",

    # Information
    info="#38bdf8",
    info_subtle="#0c2338",
    info_hover="#0284c7",
    info_border="#38bdf8",
    info_text="#ffffff",

    # Selection
    selection_bg="#3b3e66",
    selection_text="#ffffff",

    # Entity Icons
    folder_icon="#f59e0b",
    note_icon="#2563EB",
    note_active_icon="#60A5FA",
    pin_icon="#fbbf24",

    # Inputs
    bg_input="#151C28",
    bg_input_hover="#1A2230",
    bg_input_focus="#1A2230",
    border_input="#283344",
    border_input_focus="#2563EB",

    # Disabled
    bg_disabled="#151C28",
    border_disabled="#283344",

    # Scrollbars
    scrollbar_bg="#101722",
    scrollbar_handle="#283344",
    scrollbar_handle_hover="#3B4A60",
)

LIGHT_TOKENS = ThemeTokens(
    name="light",
    # Surfaces
    bg_window="#F5F6F8",
    bg_toolbar="#ffffff",
    bg_surface="#ffffff",
    bg_surface_elevated="#F8F9FB",
    bg_surface_hover="#EEF2FF",
    bg_surface_active="#E3E9F8",
    bg_surface_selected="#EEF2FF",

    # Canvas & Document Page
    bg_desk="#E9EBEF",
    canvas_dot="#cbd5e1",
    bg_page="#ffffff",
    border_page="#D9DDE4",
    shadow_page="rgba(15, 23, 42, 0.12)",

    # Typography
    text_primary="#17191D",
    text_secondary="#5F6672",
    text_muted="#5F6672",
    text_disabled="#94a3b8",
    text_on_accent="#ffffff",

    # Borders & Focus
    border_subtle="#D9DDE4",
    border_medium="#D9DDE4",
    border_focus="#2563EB",
    focus_ring="#2563EB",

    # Primary Actions
    action_primary_bg="#2563EB",
    action_primary_hover="#1D4ED8",
    action_primary_pressed="#1E40AF",
    action_primary_border="#2563EB",
    action_primary_text="#ffffff",

    # Secondary Actions
    action_secondary_bg="#f8fafc",
    action_secondary_hover="#EEF2FF",
    action_secondary_pressed="#E3E9F8",
    action_secondary_border="#D9DDE4",
    action_secondary_text="#17191D",

    # Destructive / Danger
    danger="#ef4444",
    danger_subtle="#fef2f2",
    danger_hover="#dc2626",
    danger_pressed="#b91c1c",
    danger_border="#fca5a5",
    danger_text="#ffffff",

    # Warning
    warning="#d97706",
    warning_subtle="#fffbeb",
    warning_hover="#b45309",
    warning_border="#fcd34d",
    warning_text="#ffffff",

    # Success
    success="#059669",
    success_subtle="#ecfdf5",
    success_hover="#047857",
    success_border="#6ee7b7",
    success_text="#ffffff",

    # Information
    info="#0284c7",
    info_subtle="#f0f9ff",
    info_hover="#0369a1",
    info_border="#7dd3fc",
    info_text="#ffffff",

    # Selection
    selection_bg="#c7d2fe",
    selection_text="#1e1b4b",

    # Entity Icons
    folder_icon="#d97706",
    note_icon="#2563EB",
    note_active_icon="#1D4ED8",
    pin_icon="#d97706",

    # Inputs
    bg_input="#ffffff",
    bg_input_hover="#EEF2FF",
    bg_input_focus="#ffffff",
    border_input="#D9DDE4",
    border_input_focus="#2563EB",

    # Disabled
    bg_disabled="#f1f5f9",
    border_disabled="#e2e8f0",

    # Scrollbars
    scrollbar_bg="#f1f5f9",
    scrollbar_handle="#cbd5e1",
    scrollbar_handle_hover="#94a3b8",
)


def get_tokens(theme: str = "dark") -> ThemeTokens:
    """Returns the semantic tokens dataclass for the requested theme."""
    return DARK_TOKENS if theme == "dark" else LIGHT_TOKENS


def build_stylesheet(t: ThemeTokens) -> str:
    """Generates the full modern Qt application stylesheet using the unified semantic color system."""
    return f"""
/* =========================================================================
   Skynotes Semantic Color System & Component Styling
   ========================================================================= */

/* Main Application Window */
QMainWindow {{
    background-color: {t.bg_window};
}}

/* Application Menu Bar */
QMenuBar {{
    background-color: {t.bg_toolbar};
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
    text-align: center;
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

/* Consistent desktop icon-button states outside the ribbon */
QToolButton {{
    background-color: transparent;
    color: {t.text_secondary};
    border: 1px solid transparent;
    border-radius: {UI.RADIUS_SM}px;
    padding: 3px;
}}

QToolButton:hover {{
    background-color: {t.bg_surface_hover};
    border-color: {t.border_medium};
    color: {t.text_primary};
}}

QToolButton:pressed {{
    background-color: {t.bg_surface_active};
}}

QToolButton:checked {{
    background-color: {t.bg_surface_selected};
    border-color: {t.border_focus};
    color: {t.action_primary_bg};
}}

QToolButton:focus, QPushButton:focus, QLineEdit:focus,
QPlainTextEdit:focus, QComboBox:focus, QSpinBox:focus,
QDoubleSpinBox:focus {{
    border: 2px solid {t.border_focus};
}}

QToolButton:disabled {{
    color: {t.text_disabled};
    background-color: transparent;
    border-color: transparent;
}}

/* General Scroll Area */
QScrollArea {{
    background: transparent;
    border: none;
}}

QScrollArea > QWidget {{
    background: transparent;
}}

QScrollArea > QWidget > QWidget {{
    background: transparent;
}}

/* Top Ribbon & Toolbars */
QToolBar#ribbonBar {{
    background-color: {t.bg_toolbar};
    border: none;
    border-bottom: 1px solid {t.border_medium};
    padding: 5px 10px;
    spacing: 6px;
    min-height: 44px;
}}

QToolBar::separator {{
    width: 1px;
    height: 20px;
    background-color: {t.border_subtle};
    margin: 4px 6px;
}}

/* Tool Buttons: Unified baseline, perfect square capability */
QToolBar QToolButton {{
    background-color: transparent;
    color: {t.text_primary};
    border: 1px solid transparent;
    border-radius: {UI.RADIUS_MD}px;
    padding: 0px 8px;
    height: {UI.BUTTON_HEIGHT}px;
    min-height: {UI.BUTTON_HEIGHT}px;
    max-height: {UI.BUTTON_HEIGHT}px;
    font-size: 13px;
    font-weight: 500;
}}

QToolBar QToolButton:hover {{
    background-color: {t.bg_surface_hover};
    border: 1px solid {t.border_medium};
    color: {t.text_primary};
}}

QToolBar QToolButton:pressed {{
    background-color: {t.bg_surface_active};
}}

QToolBar QToolButton:checked {{
    background-color: {t.bg_surface_selected};
    border: 1px solid {t.border_focus};
    color: {t.action_primary_bg};
}}

QToolBar QToolButton:focus {{
    border: 1px solid {t.border_focus};
    outline: none;
}}

QToolBar QToolButton:disabled {{
    color: {t.text_disabled};
    background-color: transparent;
    border-color: transparent;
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
    height: {UI.BUTTON_HEIGHT}px;
    min-height: {UI.BUTTON_HEIGHT}px;
    max-height: {UI.BUTTON_HEIGHT}px;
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
    background-color: {t.action_primary_bg};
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
    background-color: {t.action_primary_bg};
    border-color: {t.action_primary_border};
}}

QFrame#fontTextInputFrame QToolButton#btnAddText:pressed {{
    background-color: {t.action_primary_pressed};
}}

QFrame#fontTextInputFrame QToolButton#btnAddText:disabled {{
    background-color: transparent;
    border-color: transparent;
    color: {t.text_disabled};
}}

/* Sidebar Frame & Navigation */
QFrame#sidebarFrame {{
    background-color: {t.bg_surface};
    border: none;
}}

QScrollArea#sidebarScrollArea,
QScrollArea#sidebarScrollArea > QWidget,
QScrollArea#sidebarScrollArea > QWidget > QWidget,
QWidget#sidebarItemsContainer {{
    background-color: transparent;
    background: transparent;
    border: none;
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
    background-color: {t.bg_surface_selected};
    color: {t.action_primary_bg};
    font-weight: 600;
}}

/* AI Panel Frame */
QFrame#aiPanelFrame {{
    background-color: {t.bg_surface};
    border: none;
}}

/* =========================================================================
   Buttons: Primary, Secondary, Destructive, and Standard
   ========================================================================= */

/* Standard Neutral Button */
QPushButton {{
    background-color: {t.bg_surface_hover};
    color: {t.text_primary};
    border: 1px solid {t.border_medium};
    border-radius: {UI.RADIUS_MD}px;
    padding: 5px 12px;
    min-height: {UI.BUTTON_HEIGHT}px;
    font-size: 13px;
    font-weight: 500;
}}

QPushButton:hover {{
    background-color: {t.bg_surface_active};
    border-color: {t.border_focus};
}}

QPushButton:pressed {{
    background-color: {t.action_primary_pressed};
    color: {t.text_on_accent};
}}

QPushButton:focus {{
    border: 1px solid {t.border_focus};
    outline: none;
}}

QPushButton:disabled {{
    background-color: {t.bg_disabled};
    color: {t.text_disabled};
    border: 1px solid {t.border_disabled};
}}

/* Primary Action Button (High Visual Hierarchy) */
QPushButton#primaryButton,
QPushButton.primary {{
    background-color: {t.action_primary_bg};
    color: {t.action_primary_text};
    border: 1px solid {t.action_primary_border};
    font-size: 13px;
    font-weight: 600;
    border-radius: {UI.RADIUS_MD}px;
    padding: 6px 16px;
    min-height: {UI.BUTTON_HEIGHT_STANDARD}px;
}}

QPushButton#primaryButton:hover,
QPushButton.primary:hover {{
    background-color: {t.action_primary_hover};
    border-color: {t.action_primary_border};
}}

QPushButton#primaryButton:pressed,
QPushButton.primary:pressed {{
    background-color: {t.action_primary_pressed};
}}

QPushButton#primaryButton:disabled,
QPushButton.primary:disabled {{
    background-color: {t.bg_disabled};
    color: {t.text_disabled};
    border: 1px solid {t.border_disabled};
}}

QPushButton#primaryButton::menu-indicator,
QPushButton.primary::menu-indicator {{
    image: none;
    width: 0px;
    height: 0px;
    margin: 0px;
    padding: 0px;
}}

/* Secondary Action Button (Calm, Professional) */
QPushButton#secondaryButton,
QPushButton.secondary {{
    background-color: {t.action_secondary_bg};
    color: {t.action_secondary_text};
    border: 1px solid {t.action_secondary_border};
    font-weight: 500;
    border-radius: {UI.RADIUS_MD}px;
    padding: 5px 12px;
}}

QPushButton#secondaryButton:hover,
QPushButton.secondary:hover {{
    background-color: {t.action_secondary_hover};
    border-color: {t.border_focus};
}}

QPushButton#secondaryButton:pressed,
QPushButton.secondary:pressed {{
    background-color: {t.action_secondary_pressed};
}}

QPushButton#secondaryButton:disabled,
QPushButton.secondary:disabled {{
    background-color: {t.bg_disabled};
    color: {t.text_disabled};
    border: 1px solid {t.border_disabled};
}}

/* Destructive / Danger Button (Delete, Discard) */
QPushButton#dangerButton,
QPushButton.danger {{
    background-color: {t.danger};
    color: {t.danger_text};
    border: 1px solid {t.danger_border};
    font-weight: 600;
    border-radius: {UI.RADIUS_MD}px;
    padding: 5px 12px;
}}

QPushButton#dangerButton:hover,
QPushButton.danger:hover {{
    background-color: {t.danger_hover};
    border-color: {t.danger_hover};
}}

QPushButton#dangerButton:pressed,
QPushButton.danger:pressed {{
    background-color: {t.danger_pressed};
}}

QPushButton#dangerButton:disabled,
QPushButton.danger:disabled {{
    background-color: {t.bg_disabled};
    color: {t.text_disabled};
    border: 1px solid {t.border_disabled};
}}

/* AI Action Preset Buttons */
QPushButton#aiActionButton {{
    background-color: {t.bg_surface_elevated};
    color: {t.text_primary};
    border: 1px solid {t.border_medium};
    border-radius: {UI.RADIUS_MD}px;
    padding: 5px 10px;
    text-align: left;
    font-size: 13px;
    min-height: {UI.BUTTON_HEIGHT}px;
}}

QPushButton#aiActionButton:hover {{
    background-color: {t.bg_surface_selected};
    border-color: {t.border_focus};
    color: {t.text_primary};
}}

QPushButton#aiActionButton:pressed {{
    background-color: {t.bg_surface_active};
}}

QPushButton#aiActionButton:disabled {{
    background-color: {t.bg_disabled};
    color: {t.text_disabled};
    border-color: {t.border_disabled};
}}

/* Checkboxes */
QCheckBox {{
    color: {t.text_primary};
    spacing: 6px;
    font-size: 13px;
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
    background-color: {t.action_primary_bg};
    border-color: {t.action_primary_border};
}}

QCheckBox::indicator:disabled {{
    background-color: {t.bg_disabled};
    border-color: {t.border_disabled};
}}

/* Input Fields */
QLineEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox {{
    background-color: {t.bg_input};
    color: {t.text_primary};
    border: 1px solid {t.border_input};
    border-radius: {UI.RADIUS_MD}px;
    padding: 4px 10px;
    font-size: 13px;
    height: {UI.INPUT_HEIGHT}px;
    selection-background-color: {t.selection_bg};
    selection-color: {t.selection_text};
}}

QLineEdit:hover, QSpinBox:hover, QDoubleSpinBox:hover {{
    background-color: {t.bg_input_hover};
    border-color: {t.border_focus};
}}

QLineEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
    border: 1px solid {t.border_focus};
    background-color: {t.bg_input_focus};
}}

QLineEdit:disabled, QPlainTextEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {{
    background-color: {t.bg_disabled};
    color: {t.text_disabled};
    border-color: {t.border_disabled};
}}

/* Comboboxes */
QComboBox, QFontComboBox {{
    background-color: {t.bg_input};
    color: {t.text_primary};
    border: 1px solid {t.border_input};
    border-radius: {UI.RADIUS_MD}px;
    padding: 4px 22px 4px 10px;
    font-size: 13px;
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
    border: 1px solid {t.border_focus};
    background-color: {t.bg_input_focus};
}}

QComboBox QLineEdit,
QFontComboBox QLineEdit {{
    background: transparent;
    border: none;
    padding: 0px;
    margin: 0px;
    color: {t.text_primary};
}}

QComboBox QLineEdit:focus,
QFontComboBox QLineEdit:focus {{
    background: transparent;
    border: none;
    outline: none;
}}

QComboBox:disabled, QFontComboBox:disabled {{
    background-color: {t.bg_disabled};
    color: {t.text_disabled};
    border-color: {t.border_disabled};
}}

/* Main Dropdown Chevron */
QComboBox::drop-down, QFontComboBox::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 18px;
    right: 4px;
    border: none;
    background: transparent;
}}

QComboBox::down-arrow, QFontComboBox::down-arrow {{
    image: none;
    width: 8px;
    height: 8px;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid {t.text_secondary};
}}

QComboBox:hover::down-arrow, QFontComboBox:hover::down-arrow,
QComboBox::down-arrow:hover, QFontComboBox::down-arrow:hover {{
    border-top-color: {t.border_focus};
}}

/* Popup container and menu items */
QComboBoxPrivateContainer {{
    background-color: transparent;
    border: none;
}}

QComboBox QAbstractItemView, QFontComboBox QAbstractItemView {{
    background-color: {t.bg_surface};
    border: 1px solid {t.border_medium};
    border-radius: {UI.RADIUS_LG}px;
    padding: 4px;
    color: {t.text_primary};
    selection-background-color: {t.bg_surface_selected};
    selection-color: {t.action_primary_bg};
    outline: none;
}}

QComboBox QAbstractItemView::item, QFontComboBox QAbstractItemView::item {{
    padding: 6px 10px;
    min-height: 24px;
    border-radius: {UI.RADIUS_SM}px;
}}

QComboBox QAbstractItemView::item:hover, QFontComboBox QAbstractItemView::item:hover,
QComboBox QAbstractItemView::item:selected, QFontComboBox QAbstractItemView::item:selected {{
    background-color: {t.bg_surface_selected};
    color: {t.action_primary_bg};
}}

QComboBox QAbstractItemView QScrollBar:horizontal,
QFontComboBox QAbstractItemView QScrollBar:horizontal {{
    height: 0px;
    width: 0px;
    border: none;
    background: transparent;
}}

/* Font size widget */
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
    background-color: {t.bg_surface_selected};
    color: {t.info};
}}

QToolButton#btnFontBig:pressed, QToolButton#btnFontSmall:pressed {{
    background-color: {t.bg_surface_active};
}}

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
}}

QComboBox#fontSizeSpinBox::down-arrow {{
    image: none;
    width: 0px;
    height: 0px;
    border: none;
}}

/* Document Canvas & Paper Card */
QGraphicsView#documentCanvasView,
QWidget#documentEditorContainer {{
    background-color: {t.bg_desk};
    border: none;
}}

QFrame#pageCard {{
    background-color: transparent;
    background: transparent;
    border: none;
}}

QTextEdit#documentEditor {{
    background-color: transparent;
    background: transparent;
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
    background-color: {t.bg_surface_elevated};
    color: {t.text_primary};
    border: 1px solid {t.border_medium};
    border-radius: 8px;
    padding: 6px;
}}

QMenu::item {{
    padding: 0px 16px;
    margin: 1px 2px;
    border-radius: 6px;
    min-height: 38px;
    font-size: 14px;
    font-weight: 500;
    text-align: left;
}}

QMenu::item:selected {{
    background-color: {"rgba(99, 102, 241, 0.14)" if t.name == "dark" else "rgba(37, 99, 235, 0.10)"};
    color: {t.text_primary};
}}

QMenu::item:pressed {{
    background-color: {"rgba(99, 102, 241, 0.28)" if t.name == "dark" else "rgba(37, 99, 235, 0.18)"};
    color: {t.text_primary};
}}

QMenu::item:disabled {{
    color: {t.text_disabled};
    background-color: transparent;
}}

QMenu::separator {{
    height: 1px;
    background-color: {t.border_subtle};
    margin: 8px 12px;
}}

/* Splitters & Resize Handles */
QSplitter {{
    background-color: transparent;
    border: none;
}}

QSplitter::handle {{
    background-color: {t.border_medium};
}}

QSplitter::handle:horizontal {{
    width: 1px;
}}

QSplitter::handle:vertical {{
    height: 1px;
}}

QSplitter::handle:hover {{
    background-color: {t.border_focus};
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
