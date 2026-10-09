import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from app.core import nt_format
from app.core.nt_format import (
    FORMAT_ID, MIMETYPE, NTDocument, NTFormatError, UnsupportedNTVersion,
    load_nt, save_nt, with_nt_extension,
)


class NTFormatTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_nt_rich_content_and_page_settings_round_trip(self):
        html = ('<h1>Title</h1><p style="text-align: center"><b>Bold</b> '
                '<i>italic</i> <u>underlined</u> <span style="color: #ff0000; background-color: #ffff00; '
                'font-family: Arial; font-size: 18pt">styled</span> '
                '<a href="https://example.com">link</a></p><ul><li>item</li></ul>'
                '<table><tr><td>cell</td></tr></table><p style="page-break-before: always">next</p>')
        path = save_nt(self.root / "Notes", NTDocument("Notes", html, "A5", (12, 13, 14, 15)))

        loaded = load_nt(path)

        self.assertEqual(path.name, "Notes.nt")
        self.assertEqual(loaded.title, "Notes")
        self.assertEqual(loaded.page_size, "A5")
        self.assertEqual(loaded.margins_mm, (12, 13, 14, 15))
        for retained in ("<h1>", "<b>", "<i>", "<u>", "font-family: Arial", "18pt",
                         "color: #ff0000", "background-color: #ffff00", "https://example.com",
                         "<ul>", "<table>", "<td>", "page-break-before: always"):
            self.assertIn(retained, loaded.html)

    def test_nt_has_explicit_version_and_no_ai_chat_payload(self):
        path = save_nt(self.root / "doc.nt", NTDocument("Doc", "<p>body</p>"))
        with zipfile.ZipFile(path) as package:
            self.assertEqual(package.namelist()[0], "mimetype")
            self.assertEqual(package.read("mimetype").decode(), MIMETYPE)
            manifest = json.loads(package.read("nt/manifest.json"))
            self.assertEqual(manifest["format"], FORMAT_ID)
            self.assertEqual(manifest["version"], 1)
            self.assertEqual(set(package.namelist()), nt_format.EXPECTED)
            self.assertNotIn("chat", package.read("nt/metadata.json").decode().lower())

    def test_extension_is_added_once(self):
        self.assertEqual(with_nt_extension(self.root / "doc").name, "doc.nt")
        self.assertEqual(with_nt_extension(self.root / "doc.NT").name, "doc.NT")

    def test_corrupt_and_non_nt_archives_fail_safely(self):
        corrupt = self.root / "corrupt.nt"
        corrupt.write_bytes(b"not a zip")
        with self.assertRaises(NTFormatError):
            load_nt(corrupt)
        wrong = self.root / "wrong.nt"
        with zipfile.ZipFile(wrong, "w") as package:
            package.writestr("mimetype", "text/html")
        with self.assertRaises(NTFormatError):
            load_nt(wrong)

    def test_future_version_is_rejected(self):
        path = self.root / "future.nt"
        with zipfile.ZipFile(path, "w") as package:
            package.writestr("mimetype", MIMETYPE, compress_type=zipfile.ZIP_STORED)
            package.writestr("nt/manifest.json", json.dumps({"format": FORMAT_ID, "version": 99,
                                                               "document": "nt/document.html", "metadata": "nt/metadata.json"}))
            package.writestr("nt/metadata.json", json.dumps({"title": "Future", "page": {"size": "A4", "margins_mm": [25] * 4}}))
            package.writestr("nt/document.html", "<p>safe</p>")
        with self.assertRaises(UnsupportedNTVersion):
            load_nt(path)

    def test_malicious_html_is_sanitized_on_open(self):
        path = save_nt(self.root / "input.nt", NTDocument("Safe", '<p>ok</p><script>alert(1)</script><a href="javascript:run()">x</a>'))
        loaded = load_nt(path)
        self.assertNotIn("script", loaded.html.lower())
        self.assertNotIn("javascript:", loaded.html.lower())
        self.assertIn("ok", loaded.html)

    def test_invalid_page_border_is_rejected(self):
        with self.assertRaises(NTFormatError):
            save_nt(
                self.root / "bad_border.nt",
                NTDocument(
                    "Bad Border",
                    "<p>content</p>",
                    page_border={"enabled": True, "style": "solid", "color": "#000000", "all_sides": True, "width": "invalid"},
                ),
            )

        path = self.root / "bad_border_open.nt"
        with zipfile.ZipFile(path, "w") as package:
            package.writestr("mimetype", MIMETYPE, compress_type=zipfile.ZIP_STORED)
            package.writestr("nt/manifest.json", json.dumps({"format": FORMAT_ID, "version": 1, "document": "nt/document.html", "metadata": "nt/metadata.json"}))
            package.writestr("nt/metadata.json", json.dumps({"title": "Bad", "page": {"size": "A4", "margins_mm": [25, 25, 25, 25], "border": {"enabled": True, "style": "solid", "color": "#000000", "all_sides": True, "width": "invalid"}}}))
            package.writestr("nt/document.html", "<p>safe</p>")
        with self.assertRaises(NTFormatError):
            load_nt(path)

    def test_failed_replace_keeps_previous_valid_document(self):
        path = save_nt(self.root / "stable.nt", NTDocument("Original", "<p>original</p>"))
        previous_bytes = path.read_bytes()
        with patch.object(nt_format.os, "replace", side_effect=PermissionError("file locked")):
            with self.assertRaises(NTFormatError):
                save_nt(path, NTDocument("Changed", "<p>changed</p>"))
        self.assertEqual(path.read_bytes(), previous_bytes)
        self.assertEqual(load_nt(path).title, "Original")
        self.assertEqual(list(self.root.glob("*.tmp")), [])


if __name__ == "__main__":
    unittest.main()
