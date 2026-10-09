"""Versioned, portable Skynotes native document package (.nt).

The package is a ZIP container with an explicit media marker and manifest.
Only inert document data is stored; files are never extracted when opened.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import json
import os
import re
from pathlib import Path
import tempfile
import zipfile

from app.core.rich_text_security import sanitize_rich_html

MIMETYPE = "application/vnd.neuraon.skynotes"
FORMAT_ID = "org.neuraon.skynotes.document"
CURRENT_VERSION = 1
MAX_ENTRIES = 8
MAX_HTML_BYTES = 64 * 1024 * 1024
MAX_METADATA_BYTES = 256 * 1024
MAX_TOTAL_BYTES = MAX_HTML_BYTES + MAX_METADATA_BYTES + 1024 * 1024
EXPECTED = {"mimetype", "nt/manifest.json", "nt/document.html", "nt/metadata.json"}
VALID_BORDER_STYLES = {"solid", "dotted", "dashed", "double", "dash_dot", "dash-dot", "none"}
VALID_BORDER_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?$")


class NTFormatError(ValueError):
    """The selected file is not a valid or supported Skynotes document."""


class UnsupportedNTVersion(NTFormatError):
    pass


@dataclass(frozen=True)
class NTDocument:
    title: str
    html: str
    page_size: str = "A4"
    margins_mm: tuple[int, int, int, int] = (25, 25, 25, 25)
    page_border: dict | None = None
    ai_context: dict | None = None
    format_version: int = CURRENT_VERSION


def _normalize_page_border(border: dict | None) -> dict | None:
    if border is None:
        return None
    if not isinstance(border, dict):
        raise NTFormatError("The document page border settings are invalid.")

    raw_style = border.get("style", "solid")
    if not isinstance(raw_style, str) or raw_style.lower() not in VALID_BORDER_STYLES:
        raise NTFormatError("The document page border settings are invalid.")
    style = raw_style.lower().replace("-", "_")

    color = border.get("color", "#000000")
    if not isinstance(color, str) or not VALID_BORDER_COLOR_RE.fullmatch(color.strip()):
        raise NTFormatError("The document page border settings are invalid.")

    width = border.get("width", 1.5)
    if type(width) not in {int, float} or not math.isfinite(float(width)) or float(width) <= 0:
        raise NTFormatError("The document page border settings are invalid.")

    apply_to = border.get("apply_to", "whole_document")
    if not isinstance(apply_to, str) or apply_to.lower() not in {"whole_document", "first_page"}:
        apply_to = "whole_document"
    else:
        apply_to = apply_to.lower()

    raw_sides = border.get("sides")
    if isinstance(raw_sides, dict):
        sides = {
            "top": bool(raw_sides.get("top", True)),
            "bottom": bool(raw_sides.get("bottom", True)),
            "left": bool(raw_sides.get("left", True)),
            "right": bool(raw_sides.get("right", True)),
        }
    else:
        all_s = bool(border.get("all_sides", True))
        sides = {"top": all_s, "bottom": all_s, "left": all_s, "right": all_s}

    all_sides = all(sides.values())
    any_sides = any(sides.values())
    enabled = bool(border.get("enabled", True))
    if style == "none" or not any_sides:
        enabled = False

    position = border.get("position", "page_edge")
    if not isinstance(position, str) or position.lower() not in {"page_edge", "text_area"}:
        position = "page_edge"

    distance_mm = border.get("distance_mm", 10.0 if position == "page_edge" else 2.0)
    if type(distance_mm) not in {int, float} or not math.isfinite(float(distance_mm)) or float(distance_mm) < 0:
        distance_mm = 10.0 if position == "page_edge" else 2.0

    return {
        "enabled": enabled,
        "style": style,
        "color": color.strip(),
        "all_sides": all_sides,
        "sides": sides,
        "width": float(width),
        "apply_to": apply_to,
        "position": position.lower(),
        "distance_mm": float(distance_mm),
    }


def with_nt_extension(path: str | os.PathLike) -> Path:
    result = Path(path)
    if result.suffix.lower() != ".nt":
        result = result.with_name(result.name + ".nt")
    return result


def _document_parts(document: NTDocument):
    if not isinstance(document.title, str) or len(document.title) > 4096:
        raise NTFormatError("The document title is invalid.")
    if not isinstance(document.html, str) or len(document.html.encode("utf-8")) > MAX_HTML_BYTES:
        raise NTFormatError("The document content is too large or invalid.")
    if document.page_size not in {"A4", "A5"}:
        raise NTFormatError("This page size is not supported by this Skynotes version.")
    margins = tuple(document.margins_mm)
    if len(margins) != 4 or any(type(v) is not int or not 0 <= v <= 100 for v in margins):
        raise NTFormatError("The document margins are invalid.")
    context = document.ai_context or {}
    if not isinstance(context, dict):
        raise NTFormatError("Document AI context must be an object.")
    html_data = document.html.encode("utf-8")
    page_meta = {"size": document.page_size, "margins_mm": list(margins)}
    border = _normalize_page_border(document.page_border)
    if border is not None:
        page_meta["border"] = border
    metadata = {
        "title": document.title,
        "page": page_meta,
        "ai_context": context,
    }
    metadata_data = json.dumps(metadata, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
    if len(metadata_data) > MAX_METADATA_BYTES:
        raise NTFormatError("Document metadata is too large.")
    manifest_data = json.dumps({"format": FORMAT_ID, "version": CURRENT_VERSION,
                                "document": "nt/document.html", "metadata": "nt/metadata.json"},
                               separators=(",", ":")).encode("utf-8")
    return html_data, metadata_data, manifest_data


def save_nt(path: str | os.PathLike, document: NTDocument) -> Path:
    """Atomically write, reopen-validate, and replace an NT package."""
    target = with_nt_extension(path)
    target.parent.mkdir(parents=False, exist_ok=True)
    temporary = None
    try:
        fd, temp_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=target.parent)
        temporary = Path(temp_name)
        with os.fdopen(fd, "wb") as stream:
            _write_package_to_stream(stream, document)
            stream.flush()
            os.fsync(stream.fileno())
        load_nt(temporary)  # Verify the completed package before replacing a good file.
        os.replace(temporary, target)
        temporary = None
        return target
    except NTFormatError:
        raise
    except (OSError, zipfile.BadZipFile, RuntimeError, ValueError) as exc:
        raise NTFormatError(f"Could not safely save this document: {exc}") from exc
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass


def _write_package_to_stream(stream, document: NTDocument) -> None:
    html_data, metadata_data, manifest_data = _document_parts(document)
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        archive.writestr("mimetype", MIMETYPE, compress_type=zipfile.ZIP_STORED)
        archive.writestr("nt/manifest.json", manifest_data)
        archive.writestr("nt/metadata.json", metadata_data)
        archive.writestr("nt/document.html", html_data)


def _decode_json(raw: bytes):
    def reject_constant(value):
        raise ValueError(f"Invalid JSON constant: {value}")
    return json.loads(raw.decode("utf-8"), parse_constant=reject_constant)


def load_nt(path: str | os.PathLike) -> NTDocument:
    """Read and validate an NT package without extracting or executing files."""
    try:
        with zipfile.ZipFile(path, "r") as archive:
            infos = archive.infolist()
            names = [item.filename for item in infos]
            if len(infos) > MAX_ENTRIES or len(set(names)) != len(names) or set(names) != EXPECTED:
                raise NTFormatError("The NT document package has an invalid file structure.")
            if any(item.is_dir() or item.filename.startswith(("/", "\\")) or ".." in Path(item.filename).parts for item in infos):
                raise NTFormatError("The NT document contains an unsafe file path.")
            if names[0] != "mimetype" or infos[0].compress_type != zipfile.ZIP_STORED:
                raise NTFormatError("The NT document marker is missing or malformed.")
            limits = {"mimetype": 128, "nt/manifest.json": 16_384,
                      "nt/metadata.json": MAX_METADATA_BYTES, "nt/document.html": MAX_HTML_BYTES}
            total = 0
            for item in infos:
                if item.file_size > limits[item.filename]:
                    raise NTFormatError("The NT document exceeds safe size limits.")
                total += item.file_size
                if item.file_size and item.compress_size == 0:
                    raise NTFormatError("The NT document has invalid compressed data.")
                if item.compress_size and item.file_size / item.compress_size > 500:
                    raise NTFormatError("The NT document uses an unsafe compression ratio.")
            if total > MAX_TOTAL_BYTES:
                raise NTFormatError("The NT document exceeds safe size limits.")
            if archive.read("mimetype").decode("ascii") != MIMETYPE:
                raise NTFormatError("This file is not a Skynotes NT document.")
            manifest = _decode_json(archive.read("nt/manifest.json"))
            if not isinstance(manifest, dict) or manifest.get("format") != FORMAT_ID:
                raise NTFormatError("The NT document manifest is invalid.")
            version = manifest.get("version")
            if type(version) is not int:
                raise NTFormatError("The NT document version is invalid.")
            if version > CURRENT_VERSION:
                raise UnsupportedNTVersion(f"This document uses NT version {version}, which this version of Skynotes cannot open yet.")
            if version < 1:
                raise UnsupportedNTVersion(f"NT version {version} is not supported.")
            if set(manifest) != {"format", "version", "document", "metadata"}:
                raise NTFormatError("The NT document manifest contains unsupported version 1 fields.")
            if manifest.get("document") != "nt/document.html" or manifest.get("metadata") != "nt/metadata.json":
                raise NTFormatError("The NT document manifest references invalid content.")
            metadata = _decode_json(archive.read("nt/metadata.json"))
            if (not isinstance(metadata, dict) or not {"title", "page", "ai_context"}.issubset(metadata)
                    or set(metadata) - {"title", "page", "ai_context"}
                    or not isinstance(metadata.get("title"), str) or len(metadata["title"]) > 4096):
                raise NTFormatError("The NT document metadata is invalid.")
            page = metadata.get("page", {})
            if not isinstance(page, dict) or not {"size", "margins_mm"}.issubset(set(page)) or not set(page).issubset({"size", "margins_mm", "border"}):
                raise NTFormatError("The NT document page settings are invalid.")
            size = page.get("size") if isinstance(page, dict) else None
            margins = page.get("margins_mm") if isinstance(page, dict) else None
            if size not in {"A4", "A5"} or not isinstance(margins, list) or len(margins) != 4:
                raise NTFormatError("The NT document page settings are invalid.")
            if any(type(v) is not int or not 0 <= v <= 100 for v in margins):
                raise NTFormatError("The NT document margins are invalid.")
            border_data = page.get("border")
            if border_data is not None:
                border_data = _normalize_page_border(border_data)
            ai_context = metadata.get("ai_context", {})
            if not isinstance(ai_context, dict):
                raise NTFormatError("The NT document AI context is invalid.")
            raw_html = archive.read("nt/document.html").decode("utf-8")
            if len(raw_html.encode("utf-8")) > MAX_HTML_BYTES:
                raise NTFormatError("The NT document content exceeds safe size limits.")
            return NTDocument(metadata["title"], sanitize_rich_html(raw_html), size, tuple(margins), border_data, ai_context, version)
    except NTFormatError:
        raise
    except (OSError, zipfile.BadZipFile, zipfile.LargeZipFile, UnicodeError, json.JSONDecodeError, KeyError,
            RuntimeError, NotImplementedError, RecursionError) as exc:
        raise NTFormatError("This NT document appears damaged or invalid and could not be opened safely.") from exc
