"""On-demand public web search with bounded, untrusted source extraction."""
from __future__ import annotations

import ipaddress
import re
import socket
from urllib.parse import urlsplit

import requests
from bs4 import BeautifulSoup
from PyQt6.QtCore import QThread, pyqtSignal

from app.core.rich_text_security import safe_link_url

_EXPLICIT = re.compile(r"\b(search|look\s+up|find|research)\s+(?:the\s+)?(?:web|internet|online)\b|\bsearch\s+for\b", re.I)
_FRESH = re.compile(r"\b(latest|current|currently|today|this\s+week|this\s+month|this\s+year|recent|breaking|new\s+(?:version|features?|release|in)|official\s+(?:docs?|documentation)|current\s+features)\b", re.I)
_EDIT = re.compile(r"\b(polish|rewrite|rephrase|humanize|proofread|grammar|shorten|expand|summari[sz]e\s+(?:my|this)\s+(?:document|note|text)|continue\s+writing)\b", re.I)
_DOCUMENT_CONTEXT = re.compile(r"\b(this|my|the)\s+(?:document|note|paragraph|sentence|selection|text)\b|\bin the (?:document|note|paragraph|sentence)\b", re.I)


def requires_web_search(prompt: str) -> bool:
    """Conservative routing. Explicit web intent always wins over edit-like words."""
    if _EXPLICIT.search(prompt or ""):
        return True
    if _DOCUMENT_CONTEXT.search(prompt or ""):
        return False
    return bool(_FRESH.search(prompt or "") and not _EDIT.search(prompt or ""))


def _public_http_url(value: str) -> str | None:
    url = safe_link_url(value)
    if not url:
        return None
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return None
    host = parsed.hostname.rstrip(".").lower()
    if host in {"localhost", "localhost.localdomain"} or host.endswith((".localhost", ".local", ".internal")):
        return None
    try:
        addresses = {ipaddress.ip_address(host)}
    except ValueError:
        try:
            addresses = {ipaddress.ip_address(item[4][0]) for item in socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)}
        except (OSError, ValueError):
            return None
    if not addresses or any(not address.is_global for address in addresses):
        return None
    return url


class WebSearchWorker(QThread):
    status = pyqtSignal(str)
    succeeded = pyqtSignal(list)
    failed = pyqtSignal()
    cancelled = pyqtSignal()

    def __init__(self, query: str, parent=None):
        super().__init__(parent)
        query = re.sub(r"^\s*(?:please\s+)?(?:search\s+(?:the\s+)?(?:web|internet|online)\s+for|research\s+(?:the\s+)?(?:web|internet|online)\s+for|look\s+up|find)\s*[:,]?\s*", "", query or "", flags=re.I)
        self.query = " ".join(query.split())[:500]
        self._cancelled = False

    def stop(self):
        self._cancelled = True

    def run(self):
        try:
            try:
                from ddgs import DDGS
            except ImportError:
                from duckduckgo_search import DDGS

            self.status.emit("Searching the web...")
            raw = list(DDGS(timeout=8).text(self.query, max_results=5, backend="duckduckgo"))
            if self._cancelled:
                self.cancelled.emit()
                return
            candidates = []
            seen = set()
            for item in raw:
                url = _public_http_url(str(item.get("href", "")))
                if not url or url in seen:
                    continue
                seen.add(url)
                candidates.append({"title": str(item.get("title") or "Source")[:240], "url": url, "snippet": str(item.get("body") or "")[:600]})
                if len(candidates) == 3:
                    break
            if not candidates:
                self.failed.emit()
                return
            self.status.emit("Reading sources...")
            session = requests.Session()
            session.headers.update({
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
            })
            sources = []
            for item in candidates:
                if self._cancelled:
                    self.cancelled.emit()
                    return
                try:
                    response = session.get(item["url"], timeout=(4, 7), allow_redirects=True, stream=True)
                    if response.status_code not in range(200, 300) or "html" not in response.headers.get("Content-Type", "").lower():
                        response.close()
                        continue
                    chunks = []
                    total = 0
                    for chunk in response.iter_content(16384):
                        total += len(chunk)
                        if total > 1_000_000:
                            break
                        chunks.append(chunk)
                    response.close()
                    soup = BeautifulSoup(b"".join(chunks), "html.parser")
                    for node in soup.select("script,style,nav,footer,header,aside,form,svg,noscript,iframe,button"):
                        node.decompose()
                    root = soup.find("main") or soup.find("article") or soup.body or soup
                    content = "\n".join(line.strip() for line in root.stripped_strings if line.strip())
                    content = re.sub(r"\n{3,}", "\n\n", content)[:1200]
                    if len(content) < 60 and item.get("snippet"):
                        content = item["snippet"]
                    if content:
                        item["content"] = content
                        item["title"] = (soup.title.get_text(" ", strip=True) if soup.title else item["title"])[:240]
                        sources.append(item)
                except (requests.RequestException, ValueError, UnicodeError):
                    # If page fetching failed, fall back to candidate snippet
                    snippet = item.get("snippet", "").strip()
                    if snippet:
                        item["content"] = snippet
                        sources.append(item)
                    continue

            # Fallback to search snippets if full page extraction failed
            if not sources and candidates:
                for item in candidates:
                    snippet = item.get("snippet", "").strip()
                    if snippet:
                        item["content"] = snippet
                        sources.append(item)

            if sources:
                if self._cancelled:
                    self.cancelled.emit()
                else:
                    self.succeeded.emit(sources)
            else:
                self.failed.emit()
        except Exception:
            (self.cancelled if self._cancelled else self.failed).emit()
