from PyQt6.QtGui import (
    QTextDocument, QPageSize, QPageLayout, QPainter, QPen, QColor, QAbstractTextDocumentLayout
)
from PyQt6.QtCore import QMarginsF, QRectF, Qt
from PyQt6.QtPrintSupport import QPrinter


class Exporter:
    """Handles exporting notes and rich documents to PDF, HTML, and Markdown."""

    @staticmethod
    def _draw_pdf_border(painter: QPainter, rect: QRectF, border_config: dict, resolution: int):
        if not border_config or not border_config.get("enabled", True) or not border_config.get("all_sides", True):
            return
        style = border_config.get("style", "solid").lower()
        color = QColor(border_config.get("color", "#000000"))
        scale = resolution / 96.0

        painter.save()
        painter.setBrush(Qt.BrushStyle.NoBrush)

        if style == "dotted":
            pen = QPen(color, max(1.0, 1.5 * scale), Qt.PenStyle.DotLine)
            painter.setPen(pen)
            painter.drawRect(rect)
        elif style == "dashed":
            pen = QPen(color, max(1.0, 1.5 * scale), Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.drawRect(rect)
        elif style == "double":
            pen = QPen(color, max(1.0, 1.0 * scale), Qt.PenStyle.SolidLine)
            painter.setPen(pen)
            painter.drawRect(rect)
            gap = 3.0 * scale
            inner = rect.adjusted(gap, gap, -gap, -gap)
            if inner.width() > 0 and inner.height() > 0:
                painter.drawRect(inner)
        else:  # solid
            pen = QPen(color, max(1.0, 1.5 * scale), Qt.PenStyle.SolidLine)
            painter.setPen(pen)
            painter.drawRect(rect)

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

            has_border = bool(
                border_config
                and border_config.get("enabled", True)
                and border_config.get("all_sides", True)
            )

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
