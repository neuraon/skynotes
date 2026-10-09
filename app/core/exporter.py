from PyQt6.QtGui import (
    QTextDocument, QPageSize, QPageLayout, QPainter, QPen, QColor, QAbstractTextDocumentLayout
)
from PyQt6.QtCore import QMarginsF, QRectF, QLineF, Qt
from PyQt6.QtPrintSupport import QPrinter


class Exporter:
    """Handles exporting notes and rich documents to PDF, HTML, and Markdown."""

    @staticmethod
    def _draw_pdf_border(painter: QPainter, rect: QRectF, border_config: dict, resolution: int):
        if not border_config or not border_config.get("enabled", True):
            return
        style = border_config.get("style", "solid").lower().replace("-", "_")
        if style == "none":
            return

        sides = border_config.get("sides")
        if isinstance(sides, dict):
            if not any(sides.values()):
                return
        else:
            all_s = bool(border_config.get("all_sides", True))
            if not all_s:
                return
            sides = {"top": all_s, "bottom": all_s, "left": all_s, "right": all_s}

        color = QColor(border_config.get("color", "#000000"))
        width_pt = float(border_config.get("width", 1.5))
        # 1 pt = 1/72 inch. HighResolution QPrinter scale
        scale = resolution / 72.0
        line_w = max(1.0, width_pt * scale)

        painter.save()
        painter.setBrush(Qt.BrushStyle.NoBrush)

        pen_style = Qt.PenStyle.SolidLine
        if style == "dotted":
            pen_style = Qt.PenStyle.DotLine
        elif style == "dashed":
            pen_style = Qt.PenStyle.DashLine
        elif style == "dash_dot":
            pen_style = Qt.PenStyle.DashDotLine

        all_enabled = all(sides.values())

        if style == "double":
            pen = QPen(color, max(1.0, 1.0 * scale), Qt.PenStyle.SolidLine)
            painter.setPen(pen)
            gap = max(2.5 * scale, line_w + 1.0 * scale)
            if all_enabled:
                painter.drawRect(rect)
                inner = rect.adjusted(gap, gap, -gap, -gap)
                if inner.width() > 0 and inner.height() > 0:
                    painter.drawRect(inner)
            else:
                if sides.get("top"):
                    painter.drawLine(QLineF(rect.left(), rect.top(), rect.right(), rect.top()))
                    painter.drawLine(QLineF(rect.left(), rect.top() + gap, rect.right(), rect.top() + gap))
                if sides.get("bottom"):
                    painter.drawLine(QLineF(rect.left(), rect.bottom(), rect.right(), rect.bottom()))
                    painter.drawLine(QLineF(rect.left(), rect.bottom() - gap, rect.right(), rect.bottom() - gap))
                if sides.get("left"):
                    painter.drawLine(QLineF(rect.left(), rect.top(), rect.left(), rect.bottom()))
                    painter.drawLine(QLineF(rect.left() + gap, rect.top(), rect.left() + gap, rect.bottom()))
                if sides.get("right"):
                    painter.drawLine(QLineF(rect.right(), rect.top(), rect.right(), rect.bottom()))
                    painter.drawLine(QLineF(rect.right() - gap, rect.top(), rect.right() - gap, rect.bottom()))
        else:
            pen = QPen(color, line_w, pen_style)
            painter.setPen(pen)
            if all_enabled:
                painter.drawRect(rect)
            else:
                if sides.get("top"):
                    painter.drawLine(QLineF(rect.left(), rect.top(), rect.right(), rect.top()))
                if sides.get("bottom"):
                    painter.drawLine(QLineF(rect.left(), rect.bottom(), rect.right(), rect.bottom()))
                if sides.get("left"):
                    painter.drawLine(QLineF(rect.left(), rect.top(), rect.left(), rect.bottom()))
                if sides.get("right"):
                    painter.drawLine(QLineF(rect.right(), rect.top(), rect.right(), rect.bottom()))

        painter.restore()

    @staticmethod
    def export_pdf(
        document: QTextDocument,
        file_path: str,
        page_size_name: str = "A4",
        margins_mm: tuple = (25, 25, 25, 25),
        border_config: dict | None = None
    ) -> bool:
        """Export QTextDocument to PDF format with exact A4/A5 page size, vector margins, and optional border."""
        try:
            printer = QPrinter(QPrinter.PrinterMode.HighResolution)
            printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
            printer.setOutputFileName(file_path)

            size_id = QPageSize.PageSizeId.A5 if page_size_name == "A5" else QPageSize.PageSizeId.A4
            top, bottom, left, right = margins_mm

            layout = QPageLayout(
                QPageSize(size_id),
                QPageLayout.Orientation.Portrait,
                QMarginsF(left, top, right, bottom),
                QPageLayout.Unit.Millimeter
            )
            printer.setPageLayout(layout)

            apply_to = border_config.get("apply_to", "whole_document") if border_config else "whole_document"
            has_border = False
            if border_config and border_config.get("enabled", True):
                b_style = border_config.get("style", "solid").lower().replace("-", "_")
                if b_style != "none":
                    b_sides = border_config.get("sides")
                    if isinstance(b_sides, dict):
                        has_border = any(b_sides.values())
                    else:
                        has_border = bool(border_config.get("all_sides", True))

            if not has_border:
                document.print(printer)
                return True

            res = printer.resolution()
            paint_rect = printer.pageLayout().paintRectPixels(res)
            document.setPageSize(QRectF(paint_rect).size())

            painter = QPainter(printer)
            page_count = max(1, document.pageCount())

            for page_num in range(page_count):
                if page_num > 0:
                    printer.newPage()

                w = painter.window().width()
                h = painter.window().height()

                should_draw_border = has_border and (apply_to != "first_page" or page_num == 0)
                if should_draw_border:
                    pos_mode = border_config.get("position", "page_edge")
                    dist_mm = float(border_config.get("distance_mm", 10.0 if pos_mode == "page_edge" else 2.0))
                    page_w_mm = 148.0 if page_size_name == "A5" else 210.0
                    page_h_mm = 210.0 if page_size_name == "A5" else 297.0
                    mm_to_px = res / 25.4

                    if pos_mode == "text_area":
                        offset_px = dist_mm * mm_to_px
                        border_rect = QRectF(0, 0, w, h).adjusted(-offset_px, -offset_px, offset_px, offset_px)
                    else:
                        bx = -left * mm_to_px + dist_mm * mm_to_px
                        by = -top * mm_to_px + dist_mm * mm_to_px
                        bw = (page_w_mm - 2 * dist_mm) * mm_to_px
                        bh = (page_h_mm - 2 * dist_mm) * mm_to_px
                        border_rect = QRectF(bx, by, bw, bh)

                    Exporter._draw_pdf_border(painter, border_rect, border_config, res)

                painter.save()
                painter.translate(0, -page_num * h)
                ctx = QAbstractTextDocumentLayout.PaintContext()
                ctx.clip = QRectF(0, page_num * h, w, h)
                document.documentLayout().draw(painter, ctx)
                painter.restore()

            painter.end()
            return True
        except Exception as e:
            print(f"[Exporter] Failed to export PDF: {e}")
            return False

    @staticmethod
    def export_html(document: QTextDocument, file_path: str) -> bool:
        """Export QTextDocument to standalone styled HTML file."""
        try:
            html_content = document.toHtml()
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(html_content)
            return True
        except Exception as e:
            print(f"[Exporter] Failed to export HTML: {e}")
            return False

    @staticmethod
    def export_plain_text(document: QTextDocument, file_path: str) -> bool:
        """Export QTextDocument to clean plain text."""
        try:
            text_content = document.toPlainText()
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(text_content)
            return True
        except Exception as e:
            print(f"[Exporter] Failed to export Text: {e}")
            return False
