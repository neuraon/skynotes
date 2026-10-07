"""Small allowlist sanitizer for HTML entering the rich-text document.

QTextEdit does not execute JavaScript, but imported HTML can still carry unsafe
links, resource references, and misleading content. Keep only formatting the
editor supports and validate every link before it reaches the document.
"""

from html import escape
from html.parser import HTMLParser
import re
from urllib.parse import urlsplit

from PyQt6.QtGui import QColor, QTextCharFormat, QTextCursor


ALLOWED_TAGS = {
    "a", "b", "strong", "i", "em", "u", "s", "strike", "del",
    "sub", "sup", "br", "hr", "p", "div", "span", "ul", "ol", "li",
    "blockquote", "pre", "code", "h1", "h2", "h3", "h4", "h5", "h6",
    "table", "thead", "tbody", "tfoot", "tr", "td", "th", "colgroup", "col",
}
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
DROP_CONTENT_TAGS = {"script", "style", "iframe", "object", "embed", "svg", "math", "template", "noscript"}


def safe_link_url(value: str) -> str | None:
    """Return a safe absolute web/mail URL, or None for unsafe/malformed input."""
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not value or len(value) > 4096 or "\\" in value or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return None
    try:
        parsed = urlsplit(value)
        scheme = parsed.scheme.lower()
        if scheme not in {"http", "https", "mailto"}:
            return None
        if scheme in {"http", "https"}:
            if not parsed.hostname or parsed.username is not None or parsed.password is not None:
                return None
            if any(ch.isspace() for ch in parsed.netloc):
                return None
            _ = parsed.port  # Reject malformed/out-of-range ports.
        elif not parsed.path or parsed.netloc:
            return None
    except (ValueError, UnicodeError):
        return None
    return value


def insert_safe_link(editor, display_text: str, url: str) -> bool:
    """Insert/update a hyperlink without HTML interpolation or losing selection styling."""
    safe_url = safe_link_url(url)
    if editor is None or not safe_url:
        return False
    cursor = editor.textCursor()
    display_text = display_text or cursor.selectedText() or safe_url
    if not cursor.hasSelection() or cursor.selectedText() != display_text:
        cursor.insertText(display_text)
        end = cursor.position()
        length = len(display_text.encode("utf-16-le")) // 2
        cursor.setPosition(max(0, end - length))
        cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
    link_format = QTextCharFormat()
    link_format.setAnchor(True)
    link_format.setAnchorHref(safe_url)
    link_format.setFontUnderline(True)
    cursor.mergeCharFormat(link_format)
    editor.setTextCursor(cursor)
    return True


def _safe_style(raw: str) -> str:
    """Keep a small set of inert inline formatting properties."""
    declarations = []
    for declaration in raw.split(";"):
        if ":" not in declaration:
            continue
        name, value = (part.strip() for part in declaration.split(":", 1))
        name = name.lower()
        value = value.strip()
        low = value.lower()
        if not value or len(value) > 120 or any(ch in value for ch in "{}<>\\") or "url(" in low or "expression" in low:
            continue
        if name in {"color", "background-color"}:
            if low == "transparent" or QColor(value).isValid():
                declarations.append(f"{name}: {value}")
        elif name == "font-weight" and re.fullmatch(r"(?:normal|bold|[1-9]00)", low):
            declarations.append(f"{name}: {low}")
        elif name == "font-style" and low in {"normal", "italic", "oblique"}:
            declarations.append(f"{name}: {low}")
        elif name == "text-decoration" and re.fullmatch(r"(?:none|underline|line-through)(?:\s+(?:underline|line-through))*", low):
            declarations.append(f"{name}: {low}")
        elif name == "font-size" and re.fullmatch(r"(?:\d{1,3}(?:\.\d{1,2})?)(?:pt|px|%)", low):
            number = float(re.match(r"[\d.]+", low).group())
            limit = 200 if low.endswith("pt") else (266 if low.endswith("px") else 1000)
            if 1 <= number <= limit:
                declarations.append(f"{name}: {low}")
        elif name == "font-family" and re.fullmatch(r"[A-Za-z0-9 _,'-]{1,100}", value):
            declarations.append(f"{name}: {value}")
        elif name == "text-align" and low in {"left", "right", "center", "justify"}:
            declarations.append(f"{name}: {low}")
        elif name in {
            "margin", "margin-top", "margin-right", "margin-bottom", "margin-left",
            "padding", "padding-top", "padding-right", "padding-bottom", "padding-left",
            "text-indent",
        }:
            parts = low.split()
            if 1 <= len(parts) <= (4 if name in {"margin", "padding"} else 1):
                if all(re.fullmatch(r"-?\d{1,4}(?:\.\d{1,2})?(?:px|pt|mm|cm|in|em|ex|%)?", part) for part in parts):
                    if all(-200 <= float(re.match(r"-?[\d.]+", part).group()) <= 1000 for part in parts):
                        declarations.append(f"{name}: {' '.join(parts)}")
        elif name in {"page-break-before", "page-break-after"} and low in {"always", "avoid", "auto"}:
            declarations.append(f"{name}: {low}")
        elif name in {"-qt-block-indent", "-qt-list-indent"} and re.fullmatch(r"\d{1,3}", low) and int(low) <= 100:
            declarations.append(f"{name}: {low}")
        elif name in {"-qt-line-height-type", "-qt-line-height"} and re.fullmatch(r"\d{1,4}(?:\.\d{1,2})?", low):
            if float(low) <= 1000:
                declarations.append(f"{name}: {low}")
        elif name == "list-style-type" and low in {
            "disc", "circle", "square", "decimal", "lower-alpha", "upper-alpha",
            "lower-roman", "upper-roman",
        }:
            declarations.append(f"{name}: {low}")
        elif name == "white-space" and low in {"normal", "pre", "pre-wrap", "pre-line"}:
            declarations.append(f"{name}: {low}")
        elif name in {"border", "border-left", "border-right", "border-top", "border-bottom"}:
            parts = value.split()
            width = next((part.lower() for part in parts if re.fullmatch(r"(?:\d{1,3}(?:\.\d{1,2})?)(?:px|pt)", part.lower())), None)
            style_part = next((part.lower() for part in parts if part.lower() in {"none", "solid", "dashed", "dotted", "double"}), None)
            color = next((part for part in parts if QColor(part).isValid()), None)
            if width and style_part and color and float(re.match(r"[\d.]+", width).group()) <= 100:
                declarations.append(f"{name}: {width} {style_part} {color}")
        elif name == "border-radius" and re.fullmatch(r"\d{1,2}(?:\.\d{1,2})?px", low):
            declarations.append(f"{name}: {low}")
    return "; ".join(declarations)


class _RichTextSanitizer(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.output = []
        self.open_tags = []
        self.drop_stack = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if self.drop_stack:
            if tag not in VOID_TAGS:
                self.drop_stack.append(tag)
            return
        if tag in DROP_CONTENT_TAGS:
            if tag not in VOID_TAGS:
                self.drop_stack.append(tag)
            return
        if tag not in ALLOWED_TAGS:
            return
        attributes = dict(attrs)
        rendered = []
        if tag == "a":
            href = safe_link_url(attributes.get("href", ""))
            if href:
                rendered.append(f'href="{escape(href, quote=True)}"')
            title = attributes.get("title")
            if title and len(title) <= 256:
                rendered.append(f'title="{escape(title, quote=True)}"')
        elif tag == "ol":
            list_type = attributes.get("type", "")
            if list_type in {"1", "a", "A", "i", "I"}:
                rendered.append(f'type="{list_type}"')
            start = attributes.get("start", "")
            if re.fullmatch(r"\d{1,6}", start):
                rendered.append(f'start="{start}"')
        elif tag == "li":
            value = attributes.get("value", "")
            if re.fullmatch(r"\d{1,6}", value):
                rendered.append(f'value="{value}"')
            if attributes.get("class") in {"checked", "unchecked"}:
                rendered.append(f'class="{attributes["class"]}"')
        elif tag in {"table", "thead", "tbody", "tfoot", "tr", "td", "th", "colgroup", "col"}:
            for name in ("colspan", "rowspan"):
                value = attributes.get(name, "")
                if re.fullmatch(r"[1-9]\d{0,2}", value) and int(value) <= 100:
                    rendered.append(f'{name}="{value}"')
            for name in ("width", "height"):
                value = attributes.get(name, "").strip()
                if re.fullmatch(r"\d{1,4}(?:px|%)?", value, re.I) and int(re.match(r"\d+", value).group()) <= 2000:
                    rendered.append(f'{name}="{escape(value, quote=True)}"')
            align = attributes.get("align", "").lower()
            if align in {"left", "center", "right", "justify"}:
                rendered.append(f'align="{align}"')
            valign = attributes.get("valign", "").lower()
            if valign in {"top", "middle", "bottom", "baseline"}:
                rendered.append(f'valign="{valign}"')
            bgcolor = attributes.get("bgcolor", "")
            if bgcolor and QColor(bgcolor).isValid():
                rendered.append(f'bgcolor="{escape(bgcolor, quote=True)}"')
            for name in ("border", "cellpadding", "cellspacing"):
                value = attributes.get(name, "")
                if re.fullmatch(r"\d{1,3}", value) and int(value) <= 100:
                    rendered.append(f'{name}="{value}"')
        style = _safe_style(attributes.get("style", ""))
        if style:
            rendered.append(f'style="{escape(style, quote=True)}"')
        self.output.append(f"<{tag}{(' ' + ' '.join(rendered)) if rendered else ''}>")
        if tag not in VOID_TAGS:
            self.open_tags.append(tag)

    def handle_startendtag(self, tag, attrs):
        tag = tag.lower()
        if tag in DROP_CONTENT_TAGS:
            return
        self.handle_starttag(tag, attrs)
        if tag in self.open_tags and tag not in VOID_TAGS:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if self.drop_stack:
            if tag in self.drop_stack:
                index = len(self.drop_stack) - 1 - self.drop_stack[::-1].index(tag)
                del self.drop_stack[index:]
            return
        if tag not in ALLOWED_TAGS or tag in VOID_TAGS or tag not in self.open_tags:
            return
        index = len(self.open_tags) - 1 - self.open_tags[::-1].index(tag)
        while len(self.open_tags) > index:
            self.output.append(f"</{self.open_tags.pop()}>")

    def handle_data(self, data):
        if not self.drop_stack:
            self.output.append(escape(data))

    def handle_entityref(self, name):
        if not self.drop_stack:
            self.output.append(f"&amp;{escape(name)};")

    def handle_charref(self, name):
        if not self.drop_stack:
            self.output.append(f"&amp;#{escape(name)};")

    def handle_comment(self, data):
        return

    def get_html(self):
        while self.open_tags:
            self.output.append(f"</{self.open_tags.pop()}>")
        return "".join(self.output)


def sanitize_rich_html(value: str) -> str:
    """Sanitize imported, stored, AI-produced, or pasted rich HTML."""
    if not isinstance(value, str) or not value:
        return ""
    parser = _RichTextSanitizer()
    try:
        parser.feed(value)
        parser.close()
    except (ValueError, AssertionError):
        # Malformed markup should degrade to escaped text, never raw HTML.
        return escape(value)
    return parser.get_html()
