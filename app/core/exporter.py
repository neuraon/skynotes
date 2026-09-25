from pathlib import Path
from PyQt6.QtGui import QTextDocument, QPageSize, QPageLayout
from PyQt6.QtCore import QMarginsF
from PyQt6.QtPrintSupport import QPrinter


class Exporter:
    """Handles exporting notes and rich documents to PDF, HTML, and Markdown."""

    @staticmethod
    def export_pdf(
        document: QTextDocument,
        file_path: str,
        page_size_name: str = "A4",
        margins_mm: tuple = (25, 25, 25, 25)
    ) -> bool:
        """Export QTextDocument to PDF format with exact A4/A5 page size and vector margins."""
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
            document.print(printer)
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
