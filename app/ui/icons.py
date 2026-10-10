"""Font Awesome modern vector icon manager for Skynotes.

Renders authentic Font Awesome Free SVG icons into high-DPI QIcon instances
with dark/light theme awareness and interactive active/checked states.
Zero external pip dependency required; built directly with PyQt6.
"""

from typing import Optional, Tuple
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor, QPen, QFont
from PyQt6.QtCore import Qt, QSize, QByteArray, QRectF, QPointF
from app.ui.style import get_tokens

try:
    from PyQt6.QtSvg import QSvgRenderer
    HAS_SVG = True
except ImportError:
    HAS_SVG = False


FA_ICONS = {
    "bold": ("0 0 384 512", "M0 64C0 46.3 14.3 32 32 32l160 0c70.7 0 128 57.3 128 128c0 31.3-11.3 60.1-30 82.3c37.1 22.4 62 63.1 62 109.7c0 70.7-57.3 128-128 128L32 480c-17.7 0-32-14.3-32-32L0 64zm96 64l0 96 80 0c26.5 0 48-21.5 48-48s-21.5-48-48-48l-80 0zm0 192l0 96 96 0c26.5 0 48-21.5 48-48s-21.5-48-48-48l-96 0z"),
    "italic": ("0 0 384 512", "M128 64c0-17.7 14.3-32 32-32l160 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-49.1 0-82.7 320 65.8 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L64 480c-17.7 0-32-14.3-32-32s14.3-32 32-32l49.1 0 82.7-320L160 96c-17.7 0-32-14.3-32-32z"),
    "underline": ("0 0 448 512", "M32 32c17.7 0 32 14.3 32 32l0 160c0 88.4 71.6 160 160 160s160-71.6 160-160l0-160c0-17.7 14.3-32 32-32s32 14.3 32 32l0 160c0 123.7-100.3 224-224 224S0 347.7 0 224L0 64C0 46.3 14.3 32 32 32zM32 448l384 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 512c-17.7 0-32-14.3-32-32s14.3-32 32-32z"),
    "strikethrough": ("0 0 512 512", "M272 64c0-17.7-14.3-32-32-32s-32 14.3-32 32l0 48.7c-40.4 4.5-73.8 23.3-95.9 49.9c-11.4 13.7-9.6 34 4.1 45.4s34 9.6 45.4-4.1c13.7-16.5 35.1-28.7 61.8-31.5l0 49.6L32 256c-17.7 0-32 14.3-32 32s14.3 32 32 32l176 0 0 28.5c0 23.5 13.6 44.9 33.3 54.8c12.3 6.1 26.2 9.2 40.7 9.2c35.8 0 65.5-18.7 80.5-44.5c8.9-15.3 3.7-34.9-11.6-43.8s-34.9-3.7-43.8 11.6c-4.4 7.5-12.7 12.7-25.1 12.7c-4.8 0-9.2-1-12.7-2.7c-3.1-1.6-5.3-4.5-5.3-8.8l0-17.5 192 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-192 0 0-48.5c29.4-4.7 54.4-18.1 71.9-37.4c12-13.2 11.1-33.4-2.1-45.4s-33.4-11.1-45.4 2.1c-9.8 10.8-24.9 18.7-44.4 20.8L272 64z"),
    "subscript": ("0 0 512 512", "M163.8 0c17.7 0 32 14.3 32 32l0 128L323.8 160c17.7 0 32 14.3 32 32s-14.3 32-32 32l-128 0 0 128c0 17.7-14.3 32-32 32s-32-14.3-32-32l0-128-128 0c-17.7 0-32-14.3-32-32s14.3-32 32-32l128 0 0-128c0-17.7 14.3-32 32-32zm204.2 320c-17.7 0-32 14.3-32 32s14.3 32 32 32l32 0 0 32-64 0c-17.7 0-32 14.3-32 32s14.3 32 32 32l96 0c17.7 0 32-14.3 32-32l0-64c0-35.3-28.7-64-64-64l-32 0z"),
    "superscript": ("0 0 512 512", "M163.8 128c17.7 0 32 14.3 32 32l0 128 128 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-128 0 0 128c0 17.7-14.3 32-32 32s-32-14.3-32-32l0-128-128 0c-17.7 0-32-14.3-32-32s14.3-32 32-32l128 0 0-128c0-17.7 14.3-32 32-32zm204.2-96c-17.7 0-32 14.3-32 32s14.3 32 32 32l32 0 0 32-64 0c-17.7 0-32 14.3-32 32s14.3 32 32 32l96 0c17.7 0 32-14.3 32-32l0-64c0-35.3-28.7-64-64-64l-32 0z"),
    "align_left": ("0 0 448 512", "M0 64C0 46.3 14.3 32 32 32l384 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 96C14.3 96 0 81.7 0 64zm0 128c0-17.7 14.3-32 32-32l256 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 224c-17.7 0-32-14.3-32-32zm0 128c0-17.7 14.3-32 32-32l384 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 352c-17.7 0-32-14.3-32-32zm0 128c0-17.7 14.3-32 32-32l256 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 480c-17.7 0-32-14.3-32-32z"),
    "align_center": ("0 0 448 512", "M32 32l384 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 96C14.3 96 0 81.7 0 64S14.3 32 32 32zm64 128l256 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L96 224c-17.7 0-32-14.3-32-32s14.3-32 32-32zM32 288l384 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 352c-17.7 0-32-14.3-32-32s14.3-32 32-32zm64 128l256 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L96 480c-17.7 0-32-14.3-32-32s14.3-32 32-32z"),
    "align_right": ("0 0 448 512", "M32 32l384 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 96C14.3 96 0 81.7 0 64S14.3 32 32 32zm128 128l256 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L160 224c-17.7 0-32-14.3-32-32s14.3-32 32-32zM32 288l384 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 352c-17.7 0-32-14.3-32-32s14.3-32 32-32zm128 128l256 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L160 480c-17.7 0-32-14.3-32-32s14.3-32 32-32z"),
    "align_justify": ("0 0 448 512", "M0 64C0 46.3 14.3 32 32 32l384 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 96C14.3 96 0 81.7 0 64zm0 128c0-17.7 14.3-32 32-32l384 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 224c-17.7 0-32-14.3-32-32zm0 128c0-17.7 14.3-32 32-32l384 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 352c-17.7 0-32-14.3-32-32zm0 128c0-17.7 14.3-32 32-32l384 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 480c-17.7 0-32-14.3-32-32z"),
    "list_ul": ("0 0 512 512", "M64 144a48 48 0 1 0 0-96 48 48 0 1 0 0 96zM192 64c-17.7 0-32 14.3-32 32s14.3 32 32 32l288 0c17.7 0 32-14.3 32-32s-14.3-32-32-32L192 64zm0 160c-17.7 0-32 14.3-32 32s14.3 32 32 32l288 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-288 0zm0 160c-17.7 0-32 14.3-32 32s14.3 32 32 32l288 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-288 0zM64 304a48 48 0 1 0 0-96 48 48 0 1 0 0 96zm48 112a48 48 0 1 0 -96 0 48 48 0 1 0 96 0z"),
    "list_ol": ("0 0 512 512", "M64 32C46.3 32 32 46.3 32 64s14.3 32 32 32l16 0 0 48c0 17.7 14.3 32 32 32s32-14.3 32-32l0-80c0-17.7-14.3-32-32-32L64 32zM192 64c-17.7 0-32 14.3-32 32s14.3 32 32 32l288 0c17.7 0 32-14.3 32-32s-14.3-32-32-32L192 64zm0 160c-17.7 0-32 14.3-32 32s14.3 32 32 32l288 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-288 0zm0 160c-17.7 0-32 14.3-32 32s14.3 32 32 32l288 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-288 0zM32 240c0-26.5 21.5-48 48-48l16 0c26.5 0 48 21.5 48 48c0 15.3-7.2 29.4-19.3 38.4L105.4 292.8 128 292.8c17.7 0 32 14.3 32 32s-14.3 32-32 32l-64 0c-17.7 0-32-14.3-32-32c0-8.5 3.4-16.6 9.4-22.6l45.3-45.3c3.3-3.3 5.3-7.8 5.3-12.9 0-9.9-8.1-18-18-18l-16 0c-9.9 0-18 8.1-18 18c0 17.7-14.3 32-32 32s-32-14.3-32-32z"),
    "list_check": ("0 0 512 512", "M152.1 236.2c-6.2-6.2-16.4-6.2-22.6 0L80 285.7l-21.5-21.5c-6.2-6.2-16.4-6.2-22.6 0s-6.2 16.4 0 22.6l32.8 32.8c6.2 6.2 16.4 6.2 22.6 0L152.1 258.8c6.2-6.2 6.2-16.4 0-22.6zM0 96C0 78.3 14.3 64 32 64l448 0c17.7 0 32 14.3 32 32s-14.3 32-32 32L32 128C14.3 128 0 113.7 0 96zm256 128c-17.7 0-32 14.3-32 32s14.3 32 32 32l224 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-224 0zm0 160c-17.7 0-32 14.3-32 32s14.3 32 32 32l224 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-224 0zM152.1 396.2c-6.2-6.2-16.4-6.2-22.6 0L80 445.7l-21.5-21.5c-6.2-6.2-16.4-6.2-22.6 0s-6.2 16.4 0 22.6l32.8 32.8c6.2 6.2 16.4 6.2 22.6 0L152.1 418.8c6.2-6.2 6.2-16.4 0-22.6z"),
    "list_alpha": ("0 0 512 512", "M32 112c0-26.5 21.5-48 48-48l16 0c26.5 0 48 21.5 48 48l0 48c0 17.7-14.3 32-32 32s-32-14.3-32-32l0-16-16 0 0 16c0 17.7-14.3 32-32 32s-32-14.3-32-32l0-48zm32 0l48 0 0-16-48 0 0 16zM192 64c-17.7 0-32 14.3-32 32s14.3 32 32 32l288 0c17.7 0 32-14.3 32-32s-14.3-32-32-32L192 64zm0 160c-17.7 0-32 14.3-32 32s14.3 32 32 32l288 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-288 0zm0 160c-17.7 0-32 14.3-32 32s14.3 32 32 32l288 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-288 0zM80 320c-26.5 0-48 21.5-48 48s21.5 48 48 48l32 0c8.8 0 16-7.2 16-16l0-64c0-8.8-7.2-16-16-16l-32 0zm32 64l-32 0c-8.8 0-16-7.2-16-16s7.2-16 16-16l32 0 0 32z"),
    "undo": ("0 0 512 512", "M48.5 224L40 224c-22.1 0-40-17.9-40-40L0 72C0 49.9 17.9 32 40 32s40 17.9 40 40l0 40.5C125.1 63.9 186.4 32 256 32c123.7 0 224 100.3 224 224s-100.3 224-224 224c-50.4 0-97-16.7-134.4-44.8-14.1-10.6-16.9-30.7-6.3-44.8s30.7-16.9 44.8-6.3C185.3 404.9 219.2 416 256 416c88.4 0 160-71.6 160-160s-71.6-160-160-160c-55.9 0-105.1 28.7-133.7 72L168 168c17.7 0 32 14.3 32 32s-14.3 32-32 32l-119.5 0z"),
    "redo": ("0 0 512 512", "M463.5 224l-119.5 0c-17.7 0-32-14.3-32-32s14.3-32 32-32l45.7 0c-28.6-43.3-77.8-72-133.7-72C167.6 88 96 159.6 96 248s71.6 160 160 160c36.8 0 70.7-11.1 98.9-30.1c14.1-10.6 34.2-7.8 44.8 6.3s7.8 34.2-6.3 44.8C356 463.3 309.4 480 256 480 132.3 480 32 379.7 32 256S132.3 32 256 32c69.6 0 130.9 31.9 176 80.5L432 72c0-22.1 17.9-40 40-40s40 17.9 40 40l0 112c0 22.1-17.9 40-40 40l-8.5 0z"),
    "outdent": ("0 0 448 512", "M448 64c0-17.7-14.3-32-32-32L32 32C14.3 32 0 46.3 0 64S14.3 96 32 96l384 0c17.7 0 32-14.3 32-32zm0 384c0-17.7-14.3-32-32-32L32 416c-17.7 0-32 14.3-32 32s14.3 32 32 32l384 0c17.7 0 32-14.3 32-32zM224 160c-17.7 0-32 14.3-32 32s14.3 32 32 32l192 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-192 0zm0 128c-17.7 0-32 14.3-32 32s14.3 32 32 32l192 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-192 0zM12.7 273.9c-9.4-9.4-9.4-24.6 0-33.9l96-96c9.4-9.4 24.6-9.4 33.9 0s9.4 24.6 0 33.9L67.9 256l74.7 74.7c9.4 9.4 9.4 24.6 0 33.9s-24.6 9.4-33.9 0l-96-96z"),
    "indent": ("0 0 448 512", "M448 64c0-17.7-14.3-32-32-32L32 32C14.3 32 0 46.3 0 64S14.3 96 32 96l384 0c17.7 0 32-14.3 32-32zm0 384c0-17.7-14.3-32-32-32L32 416c-17.7 0-32 14.3-32 32s14.3 32 32 32l384 0c17.7 0 32-14.3 32-32zM224 160c-17.7 0-32 14.3-32 32s14.3 32 32 32l192 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-192 0zm0 128c-17.7 0-32 14.3-32 32s14.3 32 32 32l192 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-192 0zM140.7 273.9l-96 96c-9.4 9.4-24.6 9.4-33.9 0s-9.4-24.6 0-33.9l74.7-74.7L10.7 186.7c-9.4-9.4-9.4-24.6 0-33.9s24.6-9.4 33.9 0l96 96c9.4 9.4 9.4 24.6 0 33.9z"),
    "table": ("0 0 512 512", "M64 32C28.7 32 0 60.7 0 96l0 320c0 35.3 28.7 64 64 64l384 0c35.3 0 64-28.7 64-64l0-320c0-35.3-28.7-64-64-64L64 32zm0 64l128 0 0 80L64 176 64 96zm192 0l192 0 0 80-192 0 0-80zM64 240l128 0 0 80L64 320l0-80zm192 0l192 0 0 80-192 0 0-80zM64 384l128 0 0 32-128 0 0-32zm192 32l0-32 192 0 0 32-192 0z"),
    "link": ("0 0 640 512", "M579.8 267.7c56.5-56.5 56.5-148 0-204.5c-50-50-128.8-56.5-186.3-15.4l-1.6 1.1c-14.4 10.3-17.7 30.3-7.4 44.6s30.3 17.7 44.6 7.4l1.6-1.1c32.1-22.9 76-19.3 103.8 8.6c31.5 31.5 31.5 82.5 0 114L422.3 334.8c-31.5 31.5-82.5 31.5-114 0c-27.9-27.9-31.5-71.8-8.6-103.8l1.1-1.6c10.3-14.4 6.9-34.4-7.4-44.6s-34.4-6.9-44.6 7.4l-1.1 1.6C206.5 251.2 213 330 263 380c56.5 56.5 148 56.5 204.5 0L579.8 267.7zM60.2 244.3c-56.5 56.5-56.5 148 0 204.5c50 50 128.8 56.5 186.3 15.4l1.6-1.1c14.4-10.3 17.7-30.3 7.4-44.6s-30.3-17.7-44.6-7.4l-1.6 1.1c-32.1 22.9-76 19.3-103.8-8.6c-31.5-31.5-31.5-82.5 0-114l112.2-112.4c31.5-31.5 82.5-31.5 114 0c27.9 27.9 31.5 71.8 8.6 103.8l-1.1 1.6c-10.3 14.4-6.9 34.4 7.4 44.6s34.4 6.9 44.6-7.4l1.1-1.6C433.5 260.8 427 182 377 132c-56.5-56.5-148-56.5-204.5 0L60.2 244.3z"),
    "eraser": ("0 0 576 512", "M290.7 57.4L57.4 290.7c-25 25-25 65.5 0 90.5l80 80c12 12 28.3 18.7 45.3 18.7L480 480c17.7 0 32-14.3 32-32s-14.3-32-32-32l-181.5 0L518.6 195.9c25-25 25-65.5 0-90.5L428.1 15.2c-25-25-65.5-25-90.5 0L290.7 57.4zM207.7 416L182.7 416l-80-80 150-150 105 105L207.7 416z"),
    "highlighter": ("0 0 512 512", "M417.4 224l-96-96 32-32c12.5-12.5 32.8-12.5 45.3 0l50.7 50.7c12.5 12.5 12.5 32.8 0 45.3l-32 32zM289.4 160L96 353.4 96 416l62.6 0 193.4-193.4-62.6-62.6zM64 448c-17.7 0-32 14.3-32 32s14.3 32 32 32l384 0c17.7 0 32-14.3 32-32s-14.3-32-32-32L64 448z"),
    "quote_left": ("0 0 448 512", "M0 216C0 149.7 53.7 96 120 96l8 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-8 0c-30.9 0-56 25.1-56 56l0 8 64 0c35.3 0 64 28.7 64 64l0 64c0 35.3-28.7 64-64 64l-64 0c-35.3 0-64-28.7-64-64l0-136zm256 0c0-66.3 53.7-120 120-120l8 0c17.7 0 32 14.3 32 32s-14.3 32-32 32l-8 0c-30.9 0-56 25.1-56 56l0 8 64 0c35.3 0 64 28.7 64 64l0 64c0 35.3-28.7 64-64 64l-64 0c-35.3 0-64-28.7-64-64l0-136z"),
    "code": ("0 0 640 512", "M392.8 1.2c-17-4.9-34.7 5-39.6 22l-128 448c-4.9 17 5 34.7 22 39.6s34.7-5 39.6-22l128-448c4.9-17-5-34.7-22-39.6zm74.5 218.1l83.9 83.9c12.5 12.5 12.5 32.8 0 45.3l-83.9 83.9c-12.5 12.5-32.8 12.5-45.3 0s-12.5-32.8 0-45.3l61.3-61.3-61.3-61.3c-12.5-12.5-12.5-32.8 0-45.3s32.8-12.5 45.3 0zm-294.6 0c12.5-12.5 32.8-12.5 45.3 0s12.5 32.8 0 45.3L156.7 326l61.3 61.3c12.5 12.5 12.5 32.8 0 45.3s-32.8 12.5-45.3 0l-83.9-83.9c-12.5-12.5-12.5-32.8 0-45.3l83.9-83.9z"),
    "minus": ("0 0 448 512", "M432 256c0 17.7-14.3 32-32 32L48 288c-17.7 0-32-14.3-32-32s14.3-32 32-32l352 0c17.7 0 32 14.3 32 32z"),
    "calendar": ("0 0 448 512", "M128 0c17.7 0 32 14.3 32 32l0 32 128 0 0-32c0-17.7 14.3-32 32-32s32 14.3 32 32l0 32 32 0c35.3 0 64 28.7 64 64l0 320c0 35.3-28.7 64-64 64L64 512c-35.3 0-64-28.7-64-64L0 128C0 92.7 28.7 64 64 64l32 0 0-32c0-17.7 14.3-32 32-32zM48 224l352 0 0 224c0 8.8-7.2 16-16 16L64 464c-8.8 0-16-7.2-16-16l0-224z"),
    "folder": ("0 0 512 512", "M64 480H448c35.3 0 64-28.7 64-64V160c0-35.3-28.7-64-64-64H288L224 32H64C28.7 32 0 60.7 0 96V416c0 35.3 28.7 64 64 64z"),
    "folder_open": ("0 0 576 512", "M88.7 224l398.5 0c17 0 32.1 10.7 37.6 26.8l47.5 137.6c1.8 5.2 2.7 10.7 2.7 16.2 0 26.5-21.5 48-48 48L72 452.6c-26.5 0-48-21.5-48-48l0-276.6c0-26.5 21.5-48 48-48l112 0c14.7 0 28.6 6.7 37.8 18.2l26.2 32.8 116 0c26.5 0 48 21.5 48 48l0 45.1L88.7 224z"),
    "sparkles": ("0 0 512 512", "M32 0C19.7 0 9.2 8 5.6 19.8s2.2 24.3 12.8 30.5L78.6 86.8l36.5 60.2c6.2 10.6 18.7 17 30.5 13.4s19.8-14.1 19.8-26.4l0-32.8 60.2-36.5c10.6-6.2 17-18.7 13.4-30.5S225 0 212.7 0L32 0zM160 256c-17.7 0-32 14.3-32 32l0 160c0 17.7 14.3 32 32 32s32-14.3 32-32l0-160c0-17.7-14.3-32-32-32zm202.9-74.9c-9.4-9.4-24.6-9.4-33.9 0L241 269c-9.4 9.4-9.4 24.6 0 33.9s24.6 9.4 33.9 0l88-88c9.4-9.4 9.4-24.6 0-33.9z"),
    "plus": ("0 0 448 512", "M256 80c0-17.7-14.3-32-32-32s-32 14.3-32 32l0 144L48 256c-17.7 0-32 14.3-32 32s14.3 32 32 32l144 0 0 144c0 17.7 14.3 32 32 32s32-14.3 32-32l0-144 144 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-144 0 0-144z"),
    "search": ("0 0 512 512", "M416 208c0 45.9-14.9 88.3-40 122.7L502.6 457.4c12.5 12.5 12.5 32.8 0 45.3s-32.8 12.5-45.3 0L330.7 376c-34.4 25.2-76.8 40-122.7 40C93.1 416 0 322.9 0 208S93.1 0 208 0s208 93.1 208 208zM208 352a144 144 0 1 0 0-288 144 144 0 1 0 0 288z"),
    "trash": ("0 0 448 512", "M135.2 17.7L128 32 32 32C14.3 32 0 46.3 0 64S14.3 96 32 96l416 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-96 0-7.2-14.3C307.4 6.8 296.3 0 284.2 0L163.8 0c-12.1 0-23.2 6.8-28.6 17.7zM416 128L32 128 53.2 467c1.6 25.3 22.6 45 47.9 45l245.8 0c25.3 0 46.3-19.7 47.9-45L416 128z"),
    "chevron_left": ("0 0 320 512", "M9.4 233.4c-12.5 12.5-12.5 32.8 0 45.3l192 192c12.5 12.5 32.8 12.5 45.3 0s12.5-32.8 0-45.3L77.3 256 246.6 86.6c12.5-12.5 12.5-32.8 0-45.3s-32.8-12.5-45.3 0l-192 192z"),
    "gear": ("0 0 512 512", "M495.9 166.6c3.2 8.7 .5 18.4-6.4 24.6l-43.3 39.4c1.1 8.3 1.7 16.8 1.7 25.4s-.6 17.1-1.7 25.4l43.3 39.4c6.9 6.2 9.6 15.9 6.4 24.6c-4.4 11.9-9.7 23.3-15.8 34.3l-4.7 8.1c-6.6 11-14 21.4-22.1 31.2c-5.9 7.2-15.7 10.7-24.7 8.1l-57-16c-13.4 9.6-28.1 17.5-43.7 23.4l-11.2 59c-1.8 9.3-9 16.7-18.4 18.3c-12.7 2.2-25.7 3.3-39 3.3s-26.3-1.1-39-3.3c-9.4-1.6-16.6-9-18.4-18.3l-11.2-59c-15.6-5.9-30.3-13.8-43.7-23.4l-57 16c-9 2.5-18.8-1-24.7-8.1c-8.1-9.8-15.5-20.2-22.1-31.2l-4.7-8.1c-6.1-11-11.4-22.4-15.8-34.3c-3.2-8.7-.5-18.4 6.4-24.6l43.3-39.4C64.6 273.1 64 264.6 64 256s.6-17.1 1.7-25.4L22.4 191.2c-6.9-6.2-9.6-15.9-6.4-24.6c4.4-11.9 9.7-23.3 15.8-34.3l4.7-8.1c6.6-11 14-21.4 22.1-31.2c5.9-7.2 15.7-10.7 24.7-8.1l57 16c13.4-9.6 28.1-17.5 43.7-23.4l11.2-59c1.8-9.3 9-16.7 18.4-18.3c12.7-2.2 25.7-3.3 39-3.3s26.3 1.1 39 3.3c9.4 1.6 16.6 9 18.4 18.3l11.2 59c15.6 5.9 30.3 13.8 43.7 23.4l57-16c9-2.5 18.8 1 24.7 8.1c8.1 9.8 15.5 20.2 22.1 31.2l4.7 8.1c6.1 11 11.4 22.4 15.8 34.3zM256 336a80 80 0 1 0 0-160 80 80 0 1 0 0 160z"),
    "xmark": ("0 0 384 512", "M342.6 150.6c12.5-12.5 12.5-32.8 0-45.3s-32.8-12.5-45.3 0L192 210.7 86.6 105.4c-12.5-12.5-32.8-12.5-45.3 0s-12.5 32.8 0 45.3L146.7 256 41.4 361.4c-12.5 12.5-12.5 32.8 0 45.3s32.8 12.5 45.3 0L192 301.3 297.4 406.6c12.5 12.5 32.8 12.5 45.3 0s12.5-32.8 0-45.3L237.3 256 342.6 150.6z"),
    "robot": ("0 0 640 512", "M320 0c17.7 0 32 14.3 32 32l0 64 80 0c53 0 96 43 96 96l0 192c0 53-43 96-96 96L208 480c-53 0-96-43-96-96l0-192c0-53 43-96 96-96l80 0 0-64c0-17.7 14.3-32 32-32zM208 208a48 48 0 1 0 0 96 48 48 0 1 0 0-96zm224 48a48 48 0 1 0 -96 0 48 48 0 1 0 96 0zM192 384l256 0c17.7 0 32-14.3 32-32s-14.3-32-32-32L192 320c-17.7 0-32 14.3-32 32s14.3 32 32 32z"),
    "cloud": ("0 0 640 512", "M0 336c0 79.5 64.5 144 144 144l368 0c70.7 0 128-57.3 128-128c0-61.9-44-113.6-102.4-125.4C524.4 144.3 451.2 80 361.6 80c-71.5 0-132.8 41.5-161.6 102.2C188.7 178.6 176.7 176 164 176c-90.6 0-164 73.4-164 160z"),
    "font": ("0 0 448 512", "M254 52.8c-7-17-23.4-28.8-41.9-28.8s-34.9 11.8-41.9 28.8L4.4 420.8c-7.3 17.7-.2 38.3 16.5 47.1s37.7 3.5 47.1-13.7L109.9 368l228.2 0 41.9 86.2c9.4 17.2 30.4 22.5 47.1 13.7s23.8-29.4 16.5-47.1L254 52.8zM141.1 304l82.9-170.8 82.9 170.8-165.8 0z"),
    "shapes": ("0 0 512 512", "M448 256c0-106-86-192-192-192S64 150 64 256s86 192 192 192 192-86 192-192zM0 256a256 256 0 1 1 512 0A256 256 0 1 1 0 256zm256 80a80 80 0 1 0 0-160 80 80 0 1 0 0 160z"),
    "copy": ("0 0 448 512", "M384 336l-192 0c-8.8 0-16-7.2-16-16l0-256c0-8.8 7.2-16 16-16l140.1 0L384 96.1 384 320c0 8.8-7.2 16-16 16zM192 0C165.5 0 144 21.5 144 48l0 272c0 26.5 21.5 48 48 48l192 0c26.5 0 48-21.5 48-48l0-229.5c0-12.7-5.1-24.9-14.1-33.9L366.1 14.1C357.1 5.1 344.9 0 332.1 0L192 0zM64 128c-35.3 0-64 28.7-64 64L0 448c0 35.3 28.7 64 64 64l192 0c35.3 0 64-28.7 64-64l0-32-48 0 0 32c0 8.8-7.2 16-16 16L64 464c-8.8 0-16-7.2-16-16l0-256c0-8.8 7.2-16 16-16l32 0 0-48-32 0z"),
    "paper_plane": ("0 0 512 512", "M498.1 5.6c10.1 7 15.4 19.1 13.5 31.2l-64 416c-1.5 9.7-7.4 18.2-16 23s-18.9 5.4-28 1.6L284 427.7l-68.5 74.1c-8.9 9.7-22.9 12.9-35.2 8.1S160 493.2 160 480l0-83.6c0-4 1.5-7.8 4.2-10.8L331.8 202.8c5.8-6.3 5.6-16-.4-22s-15.7-6.2-22-.4L108.8 348.6 15.2 299.7C5.3 294.6-.7 284.5.1 273.4s7.5-20.7 17.8-24.7l448-176c11.3-4.4 24.1-2.4 33.2 5.6z"),
    "square": ("0 0 448 512", "M0 96C0 60.7 28.7 32 64 32l320 0c35.3 0 64 28.7 64 64l0 320c0 35.3-28.7 64-64 64L64 480c-35.3 0-64-28.7-64-64L0 96z"),
    "arrow_down": ("0 0 384 512", "M169.4 470.6c12.5 12.5 32.8 12.5 45.3 0l160-160c12.5-12.5 12.5-32.8 0-45.3s-32.8-12.5-45.3 0L224 370.8 224 64c0-17.7-14.3-32-32-32s-32 14.3-32 32l0 306.7L54.6 265.4c-12.5-12.5-32.8-12.5-45.3 0s-12.5 32.8 0 45.3l160 160z"),
    "pen": ("0 0 512 512", "M362.7 19.3L314.3 67.7 444.3 197.7l48.4-48.4c25-25 25-65.5 0-90.5L453.3 19.3c-25-25-65.5-25-90.5 0zm-71 71L58.6 323.5c-10.4 10.4-18 23.3-22.2 37.4L1 481.2C-1 487.9 1 495.1 6.2 500.3s12.4 7.2 19.1 5.2l120.3-35.4c14.1-4.2 27-11.8 37.4-22.2L421.7 210.3 291.7 90.3z"),
    "file": ("0 0 384 512", "M0 64C0 28.7 28.7 0 64 0L224 0l160 160 0 288c0 35.3-28.7 64-64 64L64 512c-35.3 0-64-28.7-64-64L0 64zm224 16l0 112c0 17.7 14.3 32 32 32l112 0L224 80z"),
    "chevron_down": ("0 0 512 512", "M233.4 406.6c12.5 12.5 32.8 12.5 45.3 0l192-192c12.5-12.5 12.5-32.8 0-45.3s-32.8-12.5-45.3 0L256 338.7 86.6 169.4c-12.5-12.5-32.8-12.5-45.3 0s-12.5 32.8 0 45.3l192 192z"),
    "check": ("0 0 448 512", "M438.6 105.4c12.5 12.5 12.5 32.8 0 45.3l-256 256c-12.5 12.5-32.8 12.5-45.3 0l-128-128c-12.5-12.5-12.5-32.8 0-45.3s32.8-12.5 45.3 0L160 338.7 393.4 105.4c12.5-12.5 32.8-12.5 45.3 0z"),
    "ellipsis_vertical": ("0 0 128 512", "M64 360a56 56 0 1 0 0 112 56 56 0 1 0 0-112zm0-160a56 56 0 1 0 0 112 56 56 0 1 0 0-112zm0-160a56 56 0 1 0 0 112 56 56 0 1 0 0-112z"),
    "sliders": ("0 0 512 512", "M0 416c0 17.7 14.3 32 32 32l54.7 0c12.3 28.3 40.5 48 73.3 48s61-19.7 73.3-48L480 448c17.7 0 32-14.3 32-32s-14.3-32-32-32l-246.7 0c-12.3-28.3-40.5-48-73.3-48s-61 19.7-73.3 48L32 384c-17.7 0-32 14.3-32 32zm128 0a32 32 0 1 1 64 0 32 32 0 1 1 -64 0zM320 256a32 32 0 1 1 64 0 32 32 0 1 1 -64 0zm32-80c-32.8 0-61 19.7-73.3 48L32 224c-17.7 0-32 14.3-32 32s14.3 32 32 32l246.7 0c12.3 28.3 40.5 48 73.3 48s61-19.7 73.3-48l54.7 0c17.7 0 32-14.3 32-32s-14.3-32-32-32l-54.7 0c-12.3-28.3-40.5-48-73.3-48zM0 96C0 113.7 14.3 128 32 128l54.7 0c12.3 28.3 40.5 48 73.3 48s61-19.7 73.3-48L480 128c17.7 0 32-14.3 32-32s-14.3-32-32-32l-318.7 0c-12.3-28.3-40.5-48-73.3-48s-61 19.7-73.3 48L32 64C14.3 64 0 78.3 0 96zm128 0a32 32 0 1 1 64 0 32 32 0 1 1 -64 0z"),
    "print": ("0 0 512 512", "M128 0C92.7 0 64 28.7 64 64l0 96 64 0 0-96 256 0 0 96 64 0 0-96c0-35.3-28.7-64-64-64L128 0zM19.2 192C8.6 192 0 200.6 0 211.2l0 144c0 10.6 8.6 19.2 19.2 19.2l44.8 0 0 78.4c0 24.3 19.7 44 44 44l296 0c24.3 0 44-19.7 44-44l0-78.4 44.8 0c10.6 0 19.2-8.6 19.2-19.2l0-144c0-10.6-8.6-19.2-19.2-19.2L19.2 192zM128 368l256 0 0 80c0 8.8-7.2 16-16 16l-224 0c-8.8 0-16-7.2-16-16l0-80zm288-128a24 24 0 1 1 0 48 24 24 0 1 1 0-48z"),
    "file_pdf": ("0 0 512 512", "M0 64C0 28.7 28.7 0 64 0L224 0l160 160 0 288c0 35.3-28.7 64-64 64L64 512c-35.3 0-64-28.7-64-64L0 64zm224 16l0 112c0 17.7 14.3 32 32 32l112 0L224 80zM73.5 352.4c-4.4 7.6-6.8 16.4-6.8 25.3c0 28.5 23.1 51.6 51.6 51.6c13.7 0 26.8-5.4 36.5-15.1l36.5-36.5c-20.9-10.9-46.3-20.8-75.1-29.4c-14.7 1.6-29.3 9.4-42.7 24.1z"),
    "text_height": ("0 0 512 512", "M256 32c14.2 0 27.3 7.5 34.5 19.8l128 224c7.3 12.8 7.1 28.5-.6 41.1s-21.4 19.1-36.1 19.1l-49.8 0-80 0-49.8 0c-14.7 0-28.4-6.5-36.1-19.1s-7.9-28.3-.6-41.1l128-224C228.7 39.5 241.8 32 256 32zM32 96c0-17.7 14.3-32 32-32s32 14.3 32 32l0 320c0 17.7-14.3 32-32 32s-32-14.3-32-32L32 96zm416 0c0-17.7 14.3-32 32-32s32 14.3 32 32l0 320c0 17.7-14.3 32-32 32s-32-14.3-32-32l0-320z"),
    "magnifying_glass": ("0 0 512 512", "M416 208c0 45.9-14.9 88.3-40 122.7L502.6 457.4c12.5 12.5 12.5 32.8 0 45.3s-32.8 12.5-45.3 0L330.7 376c-34.4 25.2-76.8 40-122.7 40C93.1 416 0 322.9 0 208S93.1 0 208 0s208 93.1 208 208zM208 352a144 144 0 1 0 0-288 144 144 0 1 0 0 288z"),
    "sun": ("0 0 512 512", "M361.5 1.2c5 2.1 8.6 6.6 9.6 11.9L391 121l107.9 19.8c5.3 1 9.8 4.6 11.9 9.6s1 10.9-2.8 14.9L440.6 237l67.4 81.7c3.8 4 4.9 9.9 2.8 14.9s-6.6 8.6-11.9 9.6L391 363l-19.9 107.9c-1 5.3-4.6 9.8-9.6 11.9s-10.9 1-14.9-2.8L265 412.6l-81.7 67.4c-4 3.8-9.9 4.9-14.9 2.8s-8.6-6.6-9.6-11.9L139 363l-107.9-19.9c-5.3-1-9.8-4.6-11.9-9.6s-1-10.9 2.8-14.9L89.4 237l-67.4-81.7c-3.8-4-4.9-9.9-2.8-14.9s6.6-8.6 11.9-9.6L139 111l19.9-107.9c1-5.3 4.6-9.8 9.6-11.9s10.9-1 14.9 2.8L265 61.4l81.7-67.4c4-3.8 9.9-4.9 14.9-2.8zM256 128a128 128 0 1 0 0 256 128 128 0 1 0 0-256z"),
    "moon": ("0 0 384 512", "M223.5 32C100 32 0 132.3 0 256S100 480 223.5 480c60.6 0 115.5-24.2 155.8-63.4c5-4.9 6.3-12.5 3.1-18.7s-10.1-9.7-17-8.5c-9.8 1.7-19.8 2.6-30.1 2.6c-96.9 0-175.5-78.8-175.5-176c0-65.8 36-123.1 89.3-153.3c6.1-3.5 9.2-10.5 7.7-17.3s-7.3-11.9-14.3-12.5c-6.3-.5-12.6-.8-19-.8z"),
    "arrow_down_a_z": ("0 0 576 512", "M448 64c0-17.7-14.3-32-32-32s-32 14.3-32 32l0 288-70.6-70.6c-12.5-12.5-32.8-12.5-45.3 0s-12.5 32.8 0 45.3l128 128c12.5 12.5 32.8 12.5 45.3 0l128-128c12.5-12.5 12.5-32.8 0-45.3s-32.8-12.5-45.3 0L448 352l0-288zM64 64C46.3 64 32 78.3 32 96s14.3 32 32 32l128 0c17.7 0 32-14.3 32-32s-14.3-32-32-32L64 64zm0 128c-17.7 0-32 14.3-32 32s14.3 32 32 32l192 0c17.7 0 32-14.3 32-32s-14.3-32-32-32L64 192zm0 128c-17.7 0-32 14.3-32 32s14.3 32 32 32l128 0c17.7 0 32-14.3 32-32s-14.3-32-32-32L64 320z"),
}

# Small, purpose-built glyphs that were missing from the original icon set.
FA_ICONS.update({
    # Compact Material-style history controls: recognizable curved arrows
    # with a clear direction at toolbar sizes.
    "undo": ("0 0 24 24", "M12.5 8c-2.65 0-5.05 1-6.9 2.6L2 7v9h9l-3.6-3.6c1.4-1.2 3.2-1.9 5.1-1.9 3.3 0 6.1 2.1 7.1 5l2.4-.8c-1.3-4-5.1-6.7-9.5-6.7z"),
    "redo": ("0 0 24 24", "M18.4 10.6C16.55 9 14.15 8 11.5 8c-4.4 0-8.2 2.7-9.5 6.7l2.4.8c1-2.9 3.8-5 7.1-5 1.9 0 3.7.7 5.1 1.9L13 16h9V7l-3.6 3.6z"),
    "info": ("0 0 512 512", "M224 96h64v64h-64zM224 192h64v224h-64z"),
    "grid": ("0 0 512 512", "M32 32h128v128H32zM192 32h128v128H192zM352 32h128v128H352zM32 192h128v128H32zM192 192h128v128H192zM352 192h128v128H352zM32 352h128v128H32zM192 352h128v128H192zM352 352h128v128H352z"),
    "bookmark": ("0 0 384 512", "M56 0C25.1 0 0 25.1 0 56v400c0 21.3 23.6 32.8 39.8 19.4L192 354.8l152.2 120.6c16.2 13.4 39.8 1.9 39.8-19.4V56c0-30.9-25.1-56-56-56H56z"),
    "clipboard": ("0 0 512 512", "M192 32h128v64H192zM64 128h384v32H64zM64 160h32v256H64zM416 160h32v256h-32zM64 384h384v32H64zM144 224h224v24H144zM144 288h224v24H144zM144 352h160v24H144z"),
    "scissors": ("0 0 512 512", "M80 48a64 64 0 1 0 0 128 64 64 0 1 0 0-128zM80 336a64 64 0 1 0 0 128 64 64 0 1 0 0-128zM124 148l252 252 48-48L172 100zm0 200l252-252 48 48-252 252z"),
    "list": ("0 0 512 512", "M40 48C26.7 48 16 58.7 16 72l0 48c0 13.3 10.7 24 24 24l432 0c13.3 0 24-10.7 24-24l0-48c0-13.3-10.7-24-24-24L40 48zM16 232l0 48c0 13.3 10.7 24 24 24l432 0c13.3 0 24-10.7 24-24l0-48c0-13.3-10.7-24-24-24L40 208c-13.3 0-24 10.7-24 24zM40 368c-13.3 0-24 10.7-24 24l0 48c0 13.3 10.7 24 24 24l432 0c13.3 0 24-10.7 24-24l0-48c0-13.3-10.7-24-24-24L40 368z"),
    "chevron_right": ("0 0 320 512", "M310.6 233.4c12.5 12.5 12.5 32.8 0 45.3l-192 192c-12.5 12.5-32.8 12.5-45.3 0s-12.5-32.8 0-45.3L242.7 256 73.4 86.6c-12.5-12.5-12.5-32.8 0-45.3s32.8-12.5 45.3 0l192 192z"),
    "arrow_left": ("0 0 448 512", "M9.4 233.4c-12.5 12.5-12.5 32.8 0 45.3l160 160c12.5 12.5 32.8 12.5 45.3 0s12.5-32.8 0-45.3L109.2 288 416 288c17.7 0 32-14.3 32-32s-14.3-32-32-32l-306.7 0L214.6 118.6c12.5-12.5 12.5-32.8 0-45.3s-32.8-12.5-45.3 0l-160 160z"),
    "folder_plus": ("0 0 512 512", "M512 416c0 35.3-28.7 64-64 64H64c-35.3 0-64-28.7-64-64V96C0 60.7 28.7 32 64 32h160l64 64h160c35.3 0 64 28.7 64 64v256zm-192-80v-48h-48c-8.8 0-16-7.2-16-16s7.2-16 16-16h48v-48c0-8.8 7.2-16 16-16s16 7.2 16 16v48h48c8.8 0 16 7.2 16 16s-7.2 16-16 16h-48v48c0 8.8-7.2 16-16 16s-16-7.2-16-16z"),
    "arrow_turn_right": ("0 0 512 512", "M502.6 278.6c12.5-12.5 12.5-32.8 0-45.3l-128-128c-12.5-12.5-32.8-12.5-45.3 0s-12.5 32.8 0 45.3L402.7 224 192 224c-53 0-96 43-96 96l0 128c0 17.7 14.3 32 32 32s32-14.3 32-32l0-128c0-17.7 14.3-32 32-32l210.7 0-73.4 73.4c-12.5 12.5-12.5 32.8 0 45.3s32.8 12.5 45.3 0l128-128z"),
    "house": ("0 0 576 512", "M575.8 255.5c0 18-15 32.1-32 32.1h-32l.7 160.2c0 17-14 32.2-32 32.2h-64c-17 0-32-15-32-32V320H192v128c0 17-15 32-32 32H96c-18 0-32-15.2-32-32.2L64.7 288H32c-18 0-32-14-32-32.1 0-9 4-17 10-24L266.4 8c7-7 15-8 22-8s15 2 21 7l256.4 224.5c6 7 10 15 10 24z"),
})

FA_ICONS["arrow_rotate_right"] = FA_ICONS["redo"]
FA_ICONS["arrows_left_right"] = (
    "0 0 512 512",
    "M32 256 160 128v80h192v-80l128 128-128 128v-80H160v80L32 256z",
)
FA_ICONS["ellipsis"] = (
    "0 0 512 512",
    "M112 208a48 48 0 1 0 0 96 48 48 0 1 0 0-96zm144 0a48 48 0 1 0 0 96 48 48 0 1 0 0-96zm144 0a48 48 0 1 0 0 96 48 48 0 1 0 0-96z",
)
FA_ICONS["calculator"] = (
    "0 0 384 512",
    "M64 0C28.7 0 0 28.7 0 64L0 448c0 35.3 28.7 64 64 64l256 0c35.3 0 64-28.7 64-64l0-384c0-35.3-28.7-64-64-64L64 0zM96 64l192 0c17.7 0 32 14.3 32 32l0 32c0 17.7-14.3 32-32 32L96 160c-17.7 0-32-14.3-32-32l0-32c0-17.7 14.3-32 32-32zm32 160a32 32 0 1 1 0 64 32 32 0 1 1 0-64zM96 352a32 32 0 1 1 64 0 32 32 0 1 1 -64 0zm128-128a32 32 0 1 1 0 64 32 32 0 1 1 0-64zm0 96a32 32 0 1 1 0 64 32 32 0 1 1 0-64zm64-96a32 32 0 1 1 64 0 32 32 0 1 1 -64 0zm0 96a32 32 0 1 1 64 0 32 32 0 1 1 -64 0z",
)
FA_ICONS["tag"] = (
    "0 0 512 512",
    "M345 8c12.5-12.5 32.8-12.5 45.3 0l114 114c12.5 12.5 12.5 32.8 0 45.3L268.3 403.3c-12.5 12.5-32.8 12.5-45.3 0l-114-114c-12.5-12.5-12.5-32.8 0-45.3L345 8zM416 144a32 32 0 1 0 -64 0 32 32 0 1 0 64 0zM0 416c0 53 43 96 96 96l160 0c17.7 0 32-14.3 32-32s-14.3-32-32-32L96 448c-17.7 0-32-14.3-32-32l0-160c0-17.7-14.3-32-32-32S0 238.3 0 256L0 416z",
)
FA_ICONS["shield"] = (
    "0 0 512 512",
    "M256 0c4.6 0 9.2 1 13.4 2.9L457.7 82.8c22 9.3 38.4 31 38.3 57.2c-.5 99.2-41.3 280.7-213.6 363.2c-16.7 8-36.1 8-52.8 0C57.3 420.7 16.5 239.2 16 140c-.1-26.2 16.3-47.9 38.3-57.2L242.6 2.9C246.8 1 251.4 0 256 0z",
)


def _render_pixmap(viewbox: str, path_d: str, size: int, color_hex: str) -> QPixmap:
    """Renders a Font Awesome SVG path into a sharp, optically balanced square QPixmap."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    if HAS_SVG:
        try:
            parts = [float(p) for p in viewbox.split()]
            if len(parts) == 4:
                min_x, min_y, vb_w, vb_h = parts
                max_dim = max(vb_w, vb_h)
                # Compute centering translations inside uniform square
                ox = (max_dim - vb_w) / 2.0 - min_x
                oy = (max_dim - vb_h) / 2.0 - min_y
                svg_xml = (
                    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {max_dim} {max_dim}" width="{size}" height="{size}">'
                    f'<g transform="translate({ox}, {oy})">'
                    f'<path fill="{color_hex}" d="{path_d}"/>'
                    f'</g>'
                    f'</svg>'
                )
            else:
                svg_xml = (
                    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{viewbox}" width="{size}" height="{size}">'
                    f'<path fill="{color_hex}" d="{path_d}"/>'
                    f'</svg>'
                )
        except Exception:
            svg_xml = (
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{viewbox}" width="{size}" height="{size}">'
                f'<path fill="{color_hex}" d="{path_d}"/>'
                f'</svg>'
            )

        renderer = QSvgRenderer(QByteArray(svg_xml.encode("utf-8")))
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        renderer.render(painter)
        painter.end()
    return pixmap


def get_fa_icon(
    name: str,
    theme: str = "dark",
    size: int = 16,
    custom_color: Optional[str] = None
) -> QIcon:
    """Returns a high-DPI QIcon from Font Awesome vector paths with automatic states."""
    if name in ("text_case", "change_case"):
        return get_text_case_icon(theme, size, custom_color)

    if name not in FA_ICONS:
        return QIcon()

    viewbox, path_d = FA_ICONS[name]

    tokens = get_tokens(theme)
    if custom_color:
        normal_col = custom_color
        active_col = custom_color
    else:
        normal_col = tokens.text_primary
        active_col = tokens.text_primary

    # Multi-resolution pixmaps for crisp scaling
    icon = QIcon()
    for s in (size, size * 2):
        pix_normal = _render_pixmap(viewbox, path_d, s, normal_col)
        pix_active = _render_pixmap(viewbox, path_d, s, active_col)

        icon.addPixmap(pix_normal, QIcon.Mode.Normal, QIcon.State.Off)
        icon.addPixmap(pix_active, QIcon.Mode.Normal, QIcon.State.On)
        icon.addPixmap(pix_active, QIcon.Mode.Active)
        icon.addPixmap(pix_active, QIcon.Mode.Selected)

    return icon


def get_zoom_icon(theme: str = "dark", operation: str = "in", size: int = 16) -> QIcon:
    """Draws a magnifier with a clear plus/minus badge for zoom menu actions."""
    icon = QIcon()
    badge_color = QColor(get_tokens(theme).action_primary_bg)
    symbol_color = QColor("#ffffff")
    for dimension in (size, size * 2):
        canvas = QPixmap(dimension, dimension)
        canvas.fill(Qt.GlobalColor.transparent)
        painter = QPainter(canvas)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        base = get_fa_icon("magnifying_glass", theme, dimension).pixmap(dimension, dimension)
        painter.drawPixmap(0, 0, base)

        badge_size = max(7, int(dimension * 0.48))
        badge_x = dimension - badge_size
        badge_y = dimension - badge_size
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(badge_color)
        painter.drawEllipse(QRectF(badge_x, badge_y, badge_size, badge_size))

        inset = max(2, int(badge_size * 0.28))
        center_x = badge_x + badge_size / 2
        center_y = badge_y + badge_size / 2
        painter.setPen(QPen(symbol_color, max(1.2, dimension / 9), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(QPointF(badge_x + inset, center_y), QPointF(badge_x + badge_size - inset, center_y))
        if operation == "in":
            painter.drawLine(QPointF(center_x, badge_y + inset), QPointF(center_x, badge_y + badge_size - inset))
        painter.end()
        icon.addPixmap(canvas, QIcon.Mode.Normal, QIcon.State.Off)
        icon.addPixmap(canvas, QIcon.Mode.Active, QIcon.State.Off)
    return icon


def get_list_icon(kind: str, theme: str = "dark", size: int = 16) -> QIcon:
    """Draw a consistent, standard list mark with three aligned text rows."""
    if kind not in {"bullet", "number", "check", "alpha"}:
        return QIcon()

    normal = get_tokens(theme).text_primary
    icon = QIcon()
    for icon_color, state in ((normal, QIcon.State.Off), (normal, QIcon.State.On)):
        for dimension in (size, size * 2):
            pixmap = QPixmap(dimension, dimension)
            pixmap.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.scale(dimension / 16.0, dimension / 16.0)
            painter.setPen(QPen(QColor(icon_color), 1.35, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            painter.setBrush(QColor(icon_color))

            rows = (3.5, 8.0, 12.5)
            if kind == "bullet":
                for y in rows:
                    painter.drawEllipse(QPointF(2.1, y), 0.85, 0.85)
                for y in rows:
                    painter.drawLine(QPointF(5.1, y), QPointF(14.2, y))
            elif kind == "check":
                for y in rows:
                    painter.drawLine(QPointF(1.0, y), QPointF(2.0, y + 1.0))
                    painter.drawLine(QPointF(2.0, y + 1.0), QPointF(4.0, y - 1.3))
                    painter.drawLine(QPointF(6.0, y), QPointF(14.5, y))
            else:
                labels = ("1", "2", "3") if kind == "number" else ("A", "B", "C")
                label_font = QFont("Segoe UI", 6)
                label_font.setPixelSize(5)
                label_font.setWeight(QFont.Weight.DemiBold)
                painter.setFont(label_font)
                for label, y in zip(labels, rows):
                    painter.drawText(QRectF(0.0, y - 2.5, 5.0, 5.0), Qt.AlignmentFlag.AlignCenter, label)
                    painter.drawLine(QPointF(6.0, y), QPointF(14.5, y))

            painter.end()
            icon.addPixmap(pixmap, QIcon.Mode.Normal, state)
            icon.addPixmap(pixmap, QIcon.Mode.Active, state)
    return icon


def get_line_spacing_icon(theme: str = "dark", size: int = 16) -> QIcon:
    """Draw the standard paragraph-spacing mark: text lines with a vertical arrow."""
    normal = get_tokens(theme).text_primary
    icon = QIcon()
    for icon_color, state in ((normal, QIcon.State.Off), (normal, QIcon.State.On)):
        for dimension in (size, size * 2):
            pixmap = QPixmap(dimension, dimension)
            pixmap.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.scale(dimension / 16.0, dimension / 16.0)
            painter.setPen(QPen(QColor(icon_color), 1.35, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))

            # Text rows on the right, with an up/down spacing arrow at the left.
            for y, end_x in ((4.0, 14.5), (8.0, 12.5), (12.0, 14.5)):
                painter.drawLine(QPointF(7.0, y), QPointF(end_x, y))
            painter.drawLine(QPointF(3.5, 3.0), QPointF(3.5, 13.0))
            painter.drawLine(QPointF(1.5, 5.0), QPointF(3.5, 3.0))
            painter.drawLine(QPointF(3.5, 3.0), QPointF(5.5, 5.0))
            painter.drawLine(QPointF(1.5, 11.0), QPointF(3.5, 13.0))
            painter.drawLine(QPointF(3.5, 13.0), QPointF(5.5, 11.0))

            painter.end()
            icon.addPixmap(pixmap, QIcon.Mode.Normal, state)
            icon.addPixmap(pixmap, QIcon.Mode.Active, state)
    return icon


def get_text_case_icon(theme: str = "dark", size: int = 16, custom_color: Optional[str] = None) -> QIcon:
    """Draws the standard typographic Change Case (Aa) icon matching toolbar icon styling."""
    normal = custom_color or get_tokens(theme).text_primary

    icon = QIcon()
    for icon_color, state in ((normal, QIcon.State.Off), (normal, QIcon.State.On)):
        for dimension in (size, size * 2):
            pixmap = QPixmap(dimension, dimension)
            pixmap.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.scale(dimension / 16.0, dimension / 16.0)
            painter.setPen(QColor(icon_color))

            # Capital 'A'
            font_cap = QFont("Segoe UI", 11)
            font_cap.setPixelSize(11)
            font_cap.setBold(True)
            painter.setFont(font_cap)
            painter.drawText(QRectF(0.0, 1.0, 9.0, 14.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, "A")

            # Small 'a'
            font_small = QFont("Segoe UI", 9)
            font_small.setPixelSize(9)
            font_small.setBold(True)
            painter.setFont(font_small)
            painter.drawText(QRectF(8.5, 3.0, 7.5, 12.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, "a")

            painter.end()
            icon.addPixmap(pixmap, QIcon.Mode.Normal, state)
            icon.addPixmap(pixmap, QIcon.Mode.Active, state)
    return icon


def create_color_bar_icon(
    icon_name: str,
    color: Optional[QColor],
    theme: str = "dark",
    size: int = 15
) -> QIcon:
    """Renders a Font Awesome icon with an active color indicator bar beneath it.

    Similar to Microsoft Word and Google Docs, this provides immediate visual
    feedback of the currently active text color or highlight color.
    """
    if icon_name not in FA_ICONS:
        return QIcon()

    viewbox, path_d = FA_ICONS[icon_name]
    normal_glyph_col = "#cdd6f4" if theme == "dark" else "#334155"
    active_glyph_col = "#ffffff"

    def _render_composite(s: int, glyph_col: str) -> QPixmap:
        pix = QPixmap(s, s)
        pix.fill(Qt.GlobalColor.transparent)

        glyph_h = max(8, int(s * 0.70))
        sub_pix = _render_pixmap(viewbox, path_d, glyph_h, glyph_col)

        painter = QPainter(pix)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Draw glyph centered horizontally
        gx = (s - sub_pix.width()) // 2
        painter.drawPixmap(gx, 0, sub_pix)

        # Draw color bar at the bottom
        bar_h = max(2, int(s * 0.20))
        bar_y = s - bar_h - 1
        bar_w = s - 2
        bar_x = 1
        bar_rect = QRectF(float(bar_x), float(bar_y), float(bar_w), float(bar_h))
        radius = 1.0 if s <= 16 else 2.0

        if color and color.isValid() and color.alpha() > 0:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color)
            painter.drawRoundedRect(bar_rect, radius, radius)

            # Contrast border for very light or very dark colors
            lum = color.red() * 0.299 + color.green() * 0.587 + color.blue() * 0.114
            if lum > 215 and theme != "dark":
                painter.setPen(QPen(QColor(0, 0, 0, 50), 0.6))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRoundedRect(bar_rect, radius, radius)
            elif lum < 50 and theme == "dark":
                painter.setPen(QPen(QColor(255, 255, 255, 75), 0.6))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRoundedRect(bar_rect, radius, radius)
        else:
            # Transparent / No Color indicator: subtle border with a red diagonal strike
            painter.setPen(QPen(QColor("#94a3b8"), 0.8))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(bar_rect, radius, radius)

            # Red slash
            painter.setPen(QPen(QColor("#ef4444"), 1.2))
            painter.drawLine(
                int(bar_rect.left() + 2), int(bar_rect.bottom() - 1),
                int(bar_rect.right() - 2), int(bar_rect.top() + 1)
            )

        painter.end()
        return pix

    icon = QIcon()
    for s in (size, size * 2):
        pix_normal = _render_composite(s, normal_glyph_col)
        pix_active = _render_composite(s, active_glyph_col)

        icon.addPixmap(pix_normal, QIcon.Mode.Normal, QIcon.State.Off)
        icon.addPixmap(pix_active, QIcon.Mode.Normal, QIcon.State.On)
        icon.addPixmap(pix_active, QIcon.Mode.Active)
        icon.addPixmap(pix_active, QIcon.Mode.Selected)

    return icon
