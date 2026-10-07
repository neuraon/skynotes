import os
import sys
import subprocess
import shutil
import time
import urllib.error
import urllib.request
import http.client
import struct
import re
import hashlib
from enum import Enum
from pathlib import Path
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QFileDialog, QProgressBar, QMessageBox, QFrame,
    QApplication, QWidget, QStackedWidget, QScrollArea, QToolTip,
    QGraphicsDropShadowEffect, QSizePolicy
)
from PyQt6.QtCore import Qt, QSize, pyqtSignal, QThread, QTimer
from PyQt6.QtGui import QIcon, QColor
from app.config import config, CONFIG_DIR
from app.ai.gguf_engine import engine, LLAMA_CPP_AVAILABLE
from app.ai.worker import ModelLoadWorker
from app.ui.style import get_tokens
from app.ui.icons import get_fa_icon


# A small, curated list keeps the Recommended experience predictable. The
# downloaded quantization is fixed in each entry so people never need to pick it.
RECOMMENDED_MODELS = (
    {
        "id": "llama32-3b",
        "name": "Llama 3.2 3B",
        "description": "Fast general-purpose",
        "size": "About 2.0 GB",
        "filename": "Llama-3.2-3B-Instruct-Q4_K_M.gguf",
        "url": "https://huggingface.co/bartowski/Llama-3.2-3B-Instruct-GGUF/resolve/main/Llama-3.2-3B-Instruct-Q4_K_M.gguf",
    },
    {
        "id": "qwen3-4b",
        "name": "Qwen 3 4B",
        "description": "Strong general-purpose",
        "size": "About 2.5 GB",
        "filename": "Qwen3-4B-Q4_K_M.gguf",
        "url": "https://huggingface.co/bartowski/Qwen_Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf",
    },
    {
        "id": "gemma3-4b",
        "name": "Gemma 3 4B",
        "description": "Balanced and multilingual",
        "size": "About 2.5 GB",
        "filename": "google_gemma-3-4b-it-Q4_K_M.gguf",
        "url": "https://huggingface.co/bartowski/google_gemma-3-4b-it-GGUF/resolve/main/google_gemma-3-4b-it-Q4_K_M.gguf",
    },
)


class ModelFlowState(str, Enum):
    IDLE = "IDLE"
    DOWNLOADING = "DOWNLOADING"
    INSTALLING = "INSTALLING"
    VERIFYING = "VERIFYING"
    READY = "READY"
    DOWNLOAD_ERROR = "DOWNLOAD_ERROR"
    INSTALL_ERROR = "INSTALL_ERROR"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    RUNTIME_ERROR = "RUNTIME_ERROR"


class ModelDownloadWorker(QThread):
    """Resume a Hugging Face download into a hidden staging file, then install it."""

    state_changed = pyqtSignal(str)
    progress = pyqtSignal(int, int, int, float, int)
    completed = pyqtSignal(str)
    failed = pyqtSignal(str, str)

    def __init__(self, url: str, destination: Path, install_only=False, parent=None):
        super().__init__(parent)
        self.url = url
        self.destination = Path(destination)
        self.partial = self.destination.with_name(self.destination.name + ".download")
        self.install_only = install_only
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    @staticmethod
    def _validate_gguf(path: Path):
        size = path.stat().st_size
        if size < 24:
            raise ValueError("The file is too small to contain a GGUF header.")
        with path.open("rb") as model_file:
            def read_exact(count):
                if count < 0 or count > size - model_file.tell():
                    raise ValueError("The downloaded GGUF file is truncated or corrupted.")
                data = model_file.read(count)
                if len(data) != count:
                    raise ValueError("The downloaded GGUF file is truncated or corrupted.")
                return data

            def read_u32():
                return struct.unpack("<I", read_exact(4))[0]

            def read_u64():
                return struct.unpack("<Q", read_exact(8))[0]

            def read_string():
                length = read_u64()
                if length > 64 * 1024 * 1024:
                    raise ValueError("GGUF metadata contains an invalid string length.")
                try:
                    return read_exact(length).decode("utf-8")
                except UnicodeDecodeError as exc:
                    raise ValueError("GGUF metadata contains invalid UTF-8.") from exc

            if read_exact(4) != b"GGUF":
                raise ValueError("The downloaded file doesn't appear to be a valid GGUF model.")
            version = read_u32()
            tensor_count, metadata_count = read_u64(), read_u64()
            if version not in (2, 3) or tensor_count == 0 or metadata_count == 0:
                raise ValueError("The GGUF header or model metadata is incomplete or unsupported.")
            if metadata_count > 1_000_000 or tensor_count > 10_000_000:
                raise ValueError("The GGUF header contains unreasonable metadata counts.")

            scalar_formats = {
                0: "<B", 1: "<b", 2: "<H", 3: "<h", 4: "<I", 5: "<i",
                6: "<f", 7: "<?", 10: "<Q", 11: "<q", 12: "<d",
            }

            def read_value(value_type):
                if value_type == 8:
                    return read_string()
                if value_type == 9:
                    item_type = read_u32()
                    if item_type == 9:
                        raise ValueError("GGUF metadata contains an invalid nested array.")
                    count = read_u64()
                    if count > 10_000_000:
                        raise ValueError("GGUF metadata contains an unreasonable array length.")
                    for _ in range(count):
                        read_value(item_type)
                    return None
                fmt = scalar_formats.get(value_type)
                if fmt is None:
                    raise ValueError(f"GGUF metadata has unsupported value type {value_type}.")
                return struct.unpack(fmt, read_exact(struct.calcsize(fmt)))[0]

            architecture = None
            for _ in range(metadata_count):
                key = read_string()
                value_type = read_u32()
                value = read_value(value_type)
                if key == "general.architecture" and value_type == 8:
                    architecture = value
            if not architecture:
                raise ValueError("GGUF model metadata is missing general.architecture.")

            tensor_data_start = None
            offsets = []
            for _ in range(tensor_count):
                read_string()  # tensor name
                dimensions = read_u32()
                if dimensions == 0 or dimensions > 4:
                    raise ValueError("GGUF tensor metadata has an invalid dimension count.")
                for _ in range(dimensions):
                    if read_u64() == 0:
                        raise ValueError("GGUF tensor metadata has an empty dimension.")
                read_u32()  # tensor type
                offsets.append(read_u64())
            tensor_data_start = model_file.tell()
            if tensor_data_start >= size or any(offset >= size - tensor_data_start for offset in offsets):
                raise ValueError("GGUF tensor data is missing or incomplete.")

    def _download(self):
        self.state_changed.emit(ModelFlowState.DOWNLOADING.value)
        self.destination.parent.mkdir(parents=True, exist_ok=True)
        marker = self.partial.with_suffix(self.partial.suffix + ".url")
        url_fingerprint = hashlib.sha256(self.url.encode("utf-8")).hexdigest()
        if self.partial.exists():
            try:
                if not marker.exists() or marker.read_text(encoding="utf-8") != url_fingerprint:
                    self.partial.unlink()
            except OSError:
                self.partial.unlink(missing_ok=True)
        marker.write_text(url_fingerprint, encoding="utf-8")
        last_error = None
        for attempt in range(3):
            total = 0
            if self._cancelled:
                raise InterruptedError("Download cancelled.")
            downloaded = self.partial.stat().st_size if self.partial.exists() else 0
            headers = {"User-Agent": "Skynotes/1.0", "Accept-Encoding": "identity"}
            if downloaded:
                headers["Range"] = f"bytes={downloaded}-"
            request = urllib.request.Request(self.url, headers=headers)
            try:
                with urllib.request.urlopen(request, timeout=45) as response:
                    status = getattr(response, "status", 200)
                    if downloaded and status != 206:
                        downloaded = 0
                    if downloaded and status == 206:
                        match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+|\*)", response.headers.get("Content-Range", ""))
                        if not match or int(match.group(1)) != downloaded:
                            self.partial.unlink(missing_ok=True)
                            continue
                    content_length = int(response.headers.get("Content-Length", "0") or 0)
                    total = downloaded + content_length if content_length else 0
                    if total:
                        usage = shutil.disk_usage(self.destination.parent)
                        needed = max(0, total - downloaded)
                        if usage.free < needed:
                            raise OSError(f"INSUFFICIENT_STORAGE:{total}:{usage.free}")
                    mode = "ab" if downloaded and status == 206 else "wb"
                    bytes_done = downloaded
                    started = time.monotonic()
                    with self.partial.open(mode) as output:
                        while True:
                            if self._cancelled:
                                output.flush()
                                raise InterruptedError("Download paused. Start again to resume.")
                            chunk = response.read(1024 * 1024)
                            if not chunk:
                                break
                            output.write(chunk)
                            bytes_done += len(chunk)
                            elapsed = max(0.001, time.monotonic() - started)
                            speed = (bytes_done - downloaded) / elapsed
                            eta = int(max(0, total - bytes_done) / speed) if total and speed > 0 else 0
                            percent = min(100, int(bytes_done * 100 / total)) if total else 0
                            self.progress.emit(percent, bytes_done, total, speed, eta)
                    if total and bytes_done != total:
                        raise ConnectionError("The connection ended before the full model was downloaded.")
                    return
            except urllib.error.HTTPError as exc:
                if exc.code == 416 and self.partial.exists():
                    match = exc.headers.get("Content-Range", "").rsplit("/", 1)
                    if len(match) == 2 and match[1].isdigit() and int(match[1]) == self.partial.stat().st_size:
                        return
                    self.partial.unlink(missing_ok=True)
                    continue
                if exc.code == 404:
                    raise FileNotFoundError("The requested file could not be found on Hugging Face.") from exc
                if exc.code == 429:
                    raise PermissionError("RATE_LIMITED:Download temporarily limited. Please try again shortly.") from exc
                if 500 <= exc.code < 600:
                    last_error = exc
                else:
                    raise ValueError(f"Hugging Face rejected this download (HTTP {exc.code}).") from exc
            except (urllib.error.URLError, TimeoutError, ConnectionError, OSError, http.client.IncompleteRead) as exc:
                if isinstance(exc, OSError) and str(exc).startswith("INSUFFICIENT_STORAGE:"):
                    raise
                if isinstance(exc, OSError) and str(exc).startswith("RATE_LIMITED:"):
                    raise
                if isinstance(exc, PermissionError):
                    raise PermissionError(f"INSTALL_PERMISSION:{exc}") from exc
                if isinstance(exc, OSError) and exc.errno == 28:
                    usage = shutil.disk_usage(self.destination.parent)
                    raise OSError(f"INSUFFICIENT_STORAGE:{total}:{usage.free}") from exc
                last_error = exc
            if attempt < 2:
                for _ in range(2 ** attempt):
                    if self._cancelled:
                        raise InterruptedError("Download paused. Start again to resume.")
                    time.sleep(1)
        if isinstance(last_error, urllib.error.HTTPError) and 500 <= last_error.code < 600:
            raise RuntimeError("Download temporarily unavailable. Please try again.")
        raise ConnectionError(f"Download interrupted after retries: {last_error}")

    def run(self):
        try:
            if not self.install_only:
                self._download()
            self.state_changed.emit(ModelFlowState.INSTALLING.value)
            if not self.partial.exists():
                raise FileNotFoundError("The downloaded staging file is missing. Retry the download.")
            try:
                os.replace(self.partial, self.destination)
            except PermissionError as exc:
                raise PermissionError(f"INSTALL_PERMISSION:{exc}") from exc
            self.state_changed.emit(ModelFlowState.VERIFYING.value)
            self._validate_gguf(self.destination)
            self.partial.with_suffix(self.partial.suffix + ".url").unlink(missing_ok=True)
            self.completed.emit(str(self.destination))
        except FileNotFoundError as exc:
            self.failed.emit("INSTALL_ERROR" if self.install_only else "DOWNLOAD_ERROR", str(exc))
        except ValueError as exc:
            try:
                self.partial.unlink(missing_ok=True)
                self.partial.with_suffix(self.partial.suffix + ".url").unlink(missing_ok=True)
                self.destination.unlink(missing_ok=True)
            except OSError:
                pass
            self.failed.emit("VALIDATION_ERROR", str(exc))
        except PermissionError as exc:
            if str(exc).startswith("RATE_LIMITED:"):
                self.failed.emit("DOWNLOAD_ERROR", str(exc).partition(":")[2])
            elif str(exc).startswith("INSTALL_PERMISSION:"):
                code = "INSTALL_ERROR"
                self.failed.emit(code, "The application doesn't have permission to write to the model folder.")
            else:
                self.failed.emit("INSTALL_ERROR", str(exc))
        except Exception as exc:
            message = str(exc)
            if message.startswith("INSUFFICIENT_STORAGE:"):
                _, required, available = message.split(":", 2)
                available_gb = int(available) / (1024 ** 3)
                if int(required) > 0:
                    required_gb = int(required) / (1024 ** 3)
                    detail = f"Required: {required_gb:.1f} GB; available: {available_gb:.1f} GB."
                else:
                    detail = f"The disk filled during download; {available_gb:.1f} GB is available now."
                self.failed.emit("DOWNLOAD_ERROR", f"Not enough storage. {detail} Change the model folder or free disk space, then resume.")
            elif message.startswith("RATE_LIMITED:"):
                self.failed.emit("DOWNLOAD_ERROR", message.partition(":")[2])
            elif isinstance(exc, InterruptedError):
                self.failed.emit("DOWNLOAD_ERROR", "Download interrupted. The partial file is saved; start again to resume.")
            elif isinstance(exc, ConnectionError):
                self.failed.emit("DOWNLOAD_ERROR", "Download interrupted. Check your connection and try again; the partial file will resume.")
            elif "temporarily unavailable" in message.lower():
                self.failed.emit("DOWNLOAD_ERROR", "Download temporarily unavailable. Please try again.")
            else:
                self.failed.emit("DOWNLOAD_ERROR", f"Download temporarily unavailable: {message}")


class PipInstallWorker(QThread):
    """Background worker to install pre-built llama-cpp-python binary wheels without freezing the UI."""

    output_line = pyqtSignal(str)
    finished_result = pyqtSignal(bool, str)

    def __init__(self, use_gpu: bool = False, parent=None):
        super().__init__(parent)
        self.use_gpu = use_gpu

    def run(self):
        whl_url = (
            "https://abetlen.github.io/llama-cpp-python/whl/cu121"
            if self.use_gpu else
            "https://abetlen.github.io/llama-cpp-python/whl/cpu"
        )
        cmd = [sys.executable, "-m", "pip", "install", "llama-cpp-python", "--extra-index-url", whl_url]
        try:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            )
            for line in iter(process.stdout.readline, ""):
                if line:
                    self.output_line.emit(line.strip())
            process.stdout.close()
            ret = process.wait()
            if ret == 0:
                self.finished_result.emit(True, "Successfully installed llama-cpp-python!")
            else:
                self.finished_result.emit(False, f"Installation process exited with code {ret}")
        except Exception as e:
            self.finished_result.emit(False, str(e))


class ModelDialog(QDialog):
    """Configuration dialog to select and load local offline GGUF model files."""

    model_loaded = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Model Settings")
        self.setMinimumSize(520, 420)
        self.resize(560, 530)
        self.load_worker = None
        self.pip_worker = None
        self.download_worker = None
        self.flow_state = ModelFlowState.IDLE
        self.download_target = None
        self.pending_download_load = False
        self.current_model_id = None
        self.recommended_cards = {}
        self.recommended_mode = True
        self._init_ui()

    def _init_ui(self):
        theme = config.get("theme", "dark")
        tokens = get_tokens(theme)

        # Dialog base styling
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {tokens.bg_surface};
                color: {tokens.text_primary};
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 16)
        layout.setSpacing(14)

        # 1. Header (Title + Subtitle with 6px spacing)
        header_layout = QVBoxLayout()
        header_layout.setSpacing(6)

        lbl_title = QLabel("Model Settings")
        lbl_title.setStyleSheet(f"font-size: 17px; font-weight: 700; color: {tokens.text_primary}; background: transparent; border: none;")
        header_layout.addWidget(lbl_title)

        lbl_desc = QLabel("Choose a recommended model or use a GGUF file from your computer.")
        lbl_desc.setWordWrap(True)
        lbl_desc.setStyleSheet(f"color: {tokens.text_muted}; font-size: 12px; background: transparent; border: none;")
        header_layout.addWidget(lbl_desc)

        layout.addLayout(header_layout)

        # 2. Segmented Control directly below subtitle
        self.segmented_frame = QFrame()
        self.segmented_frame.setObjectName("modeSegmentedFrame")
        self.segmented_frame.setFixedHeight(32)
        self.segmented_frame.setStyleSheet(f"""
            QFrame#modeSegmentedFrame {{
                background-color: {tokens.bg_input};
                border: 1px solid {tokens.border_medium};
                border-radius: 6px;
            }}
        """)
        seg_layout = QHBoxLayout(self.segmented_frame)
        seg_layout.setContentsMargins(2, 2, 2, 2)
        seg_layout.setSpacing(2)

        self.btn_recommended_mode = QPushButton("Recommended")
        self.btn_advanced_mode = QPushButton("Advanced")
        for btn in (self.btn_recommended_mode, self.btn_advanced_mode):
            btn.setCheckable(True)
            btn.setFixedHeight(26)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)

        self.btn_recommended_mode.clicked.connect(lambda: self._set_mode(0))
        self.btn_advanced_mode.clicked.connect(lambda: self._set_mode(1))
        seg_layout.addWidget(self.btn_recommended_mode)
        seg_layout.addWidget(self.btn_advanced_mode)
        layout.addWidget(self.segmented_frame)

        # 3. Stacked widget for tabs
        self.mode_stack = QStackedWidget()

        # ==========================================
        # RECOMMENDED TAB PAGE
        # ==========================================
        recommended_page = QWidget()
        rec_page_layout = QVBoxLayout(recommended_page)
        rec_page_layout.setContentsMargins(0, 0, 0, 0)
        rec_page_layout.setSpacing(0)

        # Recommended parent card with subtle border + soft shadow
        self.rec_parent_card = QFrame()
        self.rec_parent_card.setObjectName("recommendedParentCard")
        self.rec_parent_card.setStyleSheet(f"""
            QFrame#recommendedParentCard {{
                background-color: {tokens.bg_surface_elevated};
                border: 1px solid {tokens.border_medium};
                border-radius: 8px;
            }}
        """)
        rec_shadow = QGraphicsDropShadowEffect(self.rec_parent_card)
        rec_shadow.setBlurRadius(16)
        rec_shadow.setXOffset(0)
        rec_shadow.setYOffset(4)
        rec_shadow.setColor(QColor(0, 0, 0, 64))  # 0 4px 16px rgba(0,0,0,0.25)
        self.rec_parent_card.setGraphicsEffect(rec_shadow)

        parent_card_layout = QVBoxLayout(self.rec_parent_card)
        parent_card_layout.setContentsMargins(16, 14, 16, 14)
        parent_card_layout.setSpacing(12)

        # Section Header
        sec_header = QVBoxLayout()
        sec_header.setSpacing(4)
        lbl_sec_title = QLabel("Recommended Models")
        lbl_sec_title.setStyleSheet(f"font-size: 13px; font-weight: 600; color: {tokens.text_primary}; background: transparent; border: none;")
        sec_header.addWidget(lbl_sec_title)

        lbl_sec_desc = QLabel("A few local models chosen for a balance of quality, speed, and resource use.")
        lbl_sec_desc.setStyleSheet(f"font-size: 11px; color: {tokens.text_muted}; background: transparent; border: none;")
        sec_header.addWidget(lbl_sec_desc)
        parent_card_layout.addLayout(sec_header)

        # Scrollable Model Cards List Area (Vertical scrolling ONLY when constrained)
        self.cards_scroll = QScrollArea()
        self.cards_scroll.setObjectName("cardsScrollArea")
        self.cards_scroll.setWidgetResizable(True)
        self.cards_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.cards_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.cards_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.cards_scroll.setStyleSheet("""
            QScrollArea { background: transparent; border: none; }
            QScrollBar:vertical {
                width: 6px;
                background: transparent;
                margin: 0px;
            }
            QScrollBar::handle:vertical {
                background: rgba(255, 255, 255, 0.15);
                border-radius: 3px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background: rgba(255, 255, 255, 0.25);
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: none;
                border: none;
                height: 0px;
            }
        """)
        self.cards_scroll.viewport().setStyleSheet("background: transparent;")

        cards_container = QWidget()
        cards_container.setStyleSheet("background: transparent;")
        cards_layout = QVBoxLayout(cards_container)
        cards_layout.setContentsMargins(0, 0, 0, 0)
        cards_layout.setSpacing(10)  # Card spacing: 8-10px

        for index, model in enumerate(RECOMMENDED_MODELS):
            card = QFrame()
            card.setObjectName("modelCard")
            card.setStyleSheet(f"""
                QFrame#modelCard {{
                    background-color: {tokens.bg_input};
                    border: 1px solid {tokens.border_medium};
                    border-radius: 8px;
                }}
                QFrame#modelCard:hover {{
                    border-color: {tokens.border_focus};
                    background-color: {tokens.bg_surface_hover};
                }}
            """)
            card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
            card.setMinimumHeight(70)

            # Lighter subtle shadow for cards
            card_shadow = QGraphicsDropShadowEffect(card)
            card_shadow.setBlurRadius(8)
            card_shadow.setXOffset(0)
            card_shadow.setYOffset(2)
            card_shadow.setColor(QColor(0, 0, 0, 30))
            card.setGraphicsEffect(card_shadow)

            card_layout = QHBoxLayout(card)
            card_layout.setContentsMargins(16, 12, 16, 12)  # Card internal padding: 14-16px
            card_layout.setSpacing(16)

            # Left side: model name, badge, description, progress
            info_layout = QVBoxLayout()
            info_layout.setSpacing(4)
            info_layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

            title_row = QHBoxLayout()
            title_row.setSpacing(8)
            lbl_name = QLabel(model["name"])
            lbl_name.setStyleSheet(f"font-weight: 600; font-size: 13px; color: {tokens.text_primary}; border: none; background: transparent;")
            title_row.addWidget(lbl_name)

            if index == 0:
                badge = QLabel("Recommended")
                badge.setStyleSheet(f"""
                    background-color: {tokens.bg_surface_selected};
                    color: {tokens.action_primary_border};
                    border: 1px solid {tokens.action_primary_border};
                    border-radius: 4px;
                    padding: 1px 6px;
                    font-size: 10px;
                    font-weight: 600;
                """)
                title_row.addWidget(badge)

            title_row.addStretch()
            info_layout.addLayout(title_row)

            lbl_meta = QLabel(f"{model['description']}  ·  {model['size']}")
            lbl_meta.setWordWrap(True)
            lbl_meta.setStyleSheet(f"color: {tokens.text_muted}; font-size: 11px; border: none; background: transparent;")
            info_layout.addWidget(lbl_meta)

            # Progress bar
            progress = QProgressBar()
            progress.setFixedHeight(4)
            progress.setTextVisible(False)
            progress.setStyleSheet(f"""
                QProgressBar {{
                    background-color: {tokens.bg_surface};
                    border: none;
                    border-radius: 2px;
                }}
                QProgressBar::chunk {{
                    background-color: {tokens.action_primary_bg};
                    border-radius: 2px;
                }}
            """)
            progress.hide()
            info_layout.addWidget(progress)

            # Status label
            status = QLabel("")
            status.setWordWrap(True)
            status.setStyleSheet(f"color: {tokens.text_muted}; font-size: 10px; border: none; background: transparent;")
            status.hide()
            info_layout.addWidget(status)

            card_layout.addLayout(info_layout, 1)

            # Right side: Download button (Fixed dimensions, aligned to right column)
            download = QPushButton("Download")
            download.setObjectName("primaryButton")
            download.setIcon(get_fa_icon("arrow_down", theme, 12, custom_color=tokens.action_primary_text))
            download.setIconSize(QSize(12, 12))
            download.setCursor(Qt.CursorShape.PointingHandCursor)
            download.setStyleSheet(f"""
                QPushButton#primaryButton {{
                    background-color: {tokens.action_primary_bg};
                    color: {tokens.action_primary_text};
                    border: 1px solid {tokens.action_primary_border};
                    border-radius: 6px;
                    font-size: 11px;
                    font-weight: 600;
                    padding: 0 8px;
                    min-width: 110px;
                    max-width: 110px;
                    min-height: 30px;
                    max-height: 30px;
                    text-align: center;
                }}
                QPushButton#primaryButton:hover {{
                    background-color: {tokens.action_primary_hover};
                }}
                QPushButton#primaryButton:pressed {{
                    background-color: {tokens.action_primary_pressed};
                }}
                QPushButton#primaryButton:disabled {{
                    background-color: {tokens.bg_disabled};
                    color: {tokens.text_disabled};
                    border-color: {tokens.border_disabled};
                }}
            """)
            download.clicked.connect(lambda checked=False, model_id=model["id"]: self._on_recommended_download(model_id))
            card_layout.addWidget(download, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

            cards_layout.addWidget(card)
            self.recommended_cards[model["id"]] = {
                "model": model, "button": download, "progress": progress, "status": status,
            }

        cards_layout.addStretch()
        self.cards_scroll.setWidget(cards_container)
        parent_card_layout.addWidget(self.cards_scroll, 1)

        rec_page_layout.addWidget(self.rec_parent_card, 1)
        self.mode_stack.addWidget(recommended_page)

        # ==========================================
        # ADVANCED TAB PAGE
        # ==========================================
        advanced_page = QWidget()
        adv_page_layout = QVBoxLayout(advanced_page)
        adv_page_layout.setContentsMargins(0, 0, 0, 0)
        adv_page_layout.setSpacing(12)

        # Advanced Scroll Area
        adv_scroll = QScrollArea()
        adv_scroll.setObjectName("advScrollArea")
        adv_scroll.setWidgetResizable(True)
        adv_scroll.setFrameShape(QFrame.Shape.NoFrame)
        adv_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        adv_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        adv_scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        adv_scroll.viewport().setStyleSheet("background: transparent;")

        adv_container = QWidget()
        adv_container_layout = QVBoxLayout(adv_container)
        adv_container_layout.setContentsMargins(0, 0, 0, 0)
        adv_container_layout.setSpacing(12)

        # Advanced Parent Card
        self.adv_parent_card = QFrame()
        self.adv_parent_card.setObjectName("advancedParentCard")
        self.adv_parent_card.setStyleSheet(f"""
            QFrame#advancedParentCard {{
                background-color: {tokens.bg_surface_elevated};
                border: 1px solid {tokens.border_medium};
                border-radius: 8px;
            }}
        """)
        adv_shadow = QGraphicsDropShadowEffect(self.adv_parent_card)
        adv_shadow.setBlurRadius(16)
        adv_shadow.setXOffset(0)
        adv_shadow.setYOffset(4)
        adv_shadow.setColor(QColor(0, 0, 0, 64))  # 0 4px 16px rgba(0,0,0,0.25)
        self.adv_parent_card.setGraphicsEffect(adv_shadow)

        adv_card_layout = QVBoxLayout(self.adv_parent_card)
        adv_card_layout.setContentsMargins(16, 14, 16, 14)
        adv_card_layout.setSpacing(12)

        adv_header = QVBoxLayout()
        adv_header.setSpacing(4)
        lbl_adv_title = QLabel("Use your own model")
        lbl_adv_title.setStyleSheet(f"font-size: 13px; font-weight: 600; color: {tokens.text_primary}; background: transparent; border: none;")
        adv_header.addWidget(lbl_adv_title)

        lbl_adv_desc = QLabel("Load a compatible .gguf model file from your computer.")
        lbl_adv_desc.setStyleSheet(f"font-size: 11px; color: {tokens.text_muted}; background: transparent; border: none;")
        adv_header.addWidget(lbl_adv_desc)
        adv_card_layout.addLayout(adv_header)

        # Choose GGUF File primary blue button
        self.btn_load = QPushButton("Choose GGUF File")
        self.btn_load.setObjectName("primaryButton")
        self.btn_load.setIcon(get_fa_icon("folder_open", theme, 13, custom_color=tokens.action_primary_text))
        self.btn_load.setIconSize(QSize(13, 13))
        self.btn_load.setFixedHeight(32)
        self.btn_load.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_load.setStyleSheet(f"""
            QPushButton#primaryButton {{
                background-color: {tokens.action_primary_bg};
                color: {tokens.action_primary_text};
                border: 1px solid {tokens.action_primary_border};
                border-radius: 6px;
                font-size: 12px;
                font-weight: 600;
                padding: 0 16px;
            }}
            QPushButton#primaryButton:hover {{
                background-color: {tokens.action_primary_hover};
            }}
            QPushButton#primaryButton:pressed {{
                background-color: {tokens.action_primary_pressed};
            }}
            QPushButton#primaryButton:disabled {{
                background-color: {tokens.bg_disabled};
                color: {tokens.text_disabled};
                border-color: {tokens.border_disabled};
            }}
        """)
        self.btn_load.clicked.connect(self._browse_model_file)
        adv_card_layout.addWidget(self.btn_load)

        # Selected GGUF filename/path underneath when a file is selected
        self.selected_file_card = QFrame()
        self.selected_file_card.setObjectName("selectedFileCard")
        self.selected_file_card.setStyleSheet(f"""
            QFrame#selectedFileCard {{
                background-color: {tokens.bg_input};
                border: 1px solid {tokens.border_medium};
                border-radius: 6px;
            }}
        """)
        sel_layout = QHBoxLayout(self.selected_file_card)
        sel_layout.setContentsMargins(12, 10, 12, 10)
        sel_layout.setSpacing(10)

        lbl_file_icon = QLabel()
        lbl_file_icon.setPixmap(get_fa_icon("file", theme, 14, custom_color=tokens.accent).pixmap(14, 14))
        lbl_file_icon.setStyleSheet("border: none; background: transparent;")
        sel_layout.addWidget(lbl_file_icon)

        file_info = QVBoxLayout()
        file_info.setSpacing(2)
        self.lbl_selected_filename = QLabel("")
        self.lbl_selected_filename.setStyleSheet(f"font-size: 12px; font-weight: 600; color: {tokens.text_primary}; border: none; background: transparent;")
        file_info.addWidget(self.lbl_selected_filename)

        self.lbl_selected_filepath = QLabel("")
        self.lbl_selected_filepath.setStyleSheet(f"font-size: 10px; color: {tokens.text_muted}; border: none; background: transparent;")
        self.lbl_selected_filepath.setWordWrap(True)
        file_info.addWidget(self.lbl_selected_filepath)

        sel_layout.addLayout(file_info, 1)
        adv_card_layout.addWidget(self.selected_file_card)

        adv_container_layout.addWidget(self.adv_parent_card)

        # Runtime dependency recovery card in Advanced tab
        self.warn_card = QFrame()
        self.warn_card.setObjectName("warnCard")
        self.warn_card.setStyleSheet(f"""
            QFrame#warnCard {{
                background-color: {tokens.danger_subtle};
                border: 1px solid {tokens.danger_border};
                border-radius: 8px;
                padding: 10px;
            }}
            QLabel {{
                background: transparent;
            }}
        """)
        warn_layout = QVBoxLayout(self.warn_card)
        warn_layout.setSpacing(6)

        warn_title = QLabel("<b>llama-cpp-python is not installed yet</b>")
        warn_title.setStyleSheet(f"color: {tokens.danger}; font-size: 12px; font-weight: bold;")
        warn_layout.addWidget(warn_title)

        warn_desc = QLabel("Installing the pre-compiled binary wheel avoids needing C++ compilers:")
        warn_desc.setWordWrap(True)
        warn_desc.setStyleSheet(f"color: {tokens.text_primary}; font-size: 11px;")
        warn_layout.addWidget(warn_desc)

        self.code_box = QLabel("<code>pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu</code>")
        self.code_box.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.code_box.setStyleSheet(f"""
            background-color: {tokens.bg_input};
            color: {tokens.text_primary};
            padding: 4px 8px;
            border-radius: 4px;
            border: 1px solid {tokens.border_medium};
            font-family: Consolas, monospace;
            font-size: 11px;
        """)
        warn_layout.addWidget(self.code_box)

        btn_warn_row = QHBoxLayout()
        btn_warn_row.setSpacing(6)

        self.btn_install_pip = QPushButton("Install CPU package")
        self.btn_install_pip.setObjectName("primaryButton")
        self.btn_install_pip.setIcon(get_fa_icon("gear", theme, 13, custom_color=tokens.action_primary_text))
        self.btn_install_pip.setIconSize(QSize(13, 13))
        self.btn_install_pip.setFixedHeight(28)
        self.btn_install_pip.setStyleSheet(f"""
            QPushButton#primaryButton {{
                background-color: {tokens.action_primary_bg};
                color: {tokens.action_primary_text};
                border: 1px solid {tokens.action_primary_border};
                border-radius: 6px;
                font-size: 11px;
                font-weight: 600;
                padding: 0 10px;
            }}
            QPushButton#primaryButton:hover {{
                background-color: {tokens.action_primary_hover};
            }}
        """)
        self.btn_install_pip.clicked.connect(self._run_pip_install)
        btn_warn_row.addWidget(self.btn_install_pip)

        self.btn_copy_cpu = QPushButton("Copy CPU cmd")
        self.btn_copy_cpu.setIcon(get_fa_icon("clipboard", theme, 12))
        self.btn_copy_cpu.setIconSize(QSize(12, 12))
        self.btn_copy_cpu.setFixedHeight(28)
        self.btn_copy_cpu.setStyleSheet(f"""
            QPushButton {{
                background-color: {tokens.action_secondary_bg};
                color: {tokens.action_secondary_text};
                border: 1px solid {tokens.action_secondary_border};
                border-radius: 6px;
                font-size: 11px;
                padding: 0 10px;
            }}
            QPushButton:hover {{
                background-color: {tokens.action_secondary_hover};
                color: {tokens.text_primary};
            }}
        """)
        self.btn_copy_cpu.clicked.connect(self._copy_cpu_cmd)
        btn_warn_row.addWidget(self.btn_copy_cpu)

        self.btn_copy_gpu = QPushButton("Copy CUDA cmd")
        self.btn_copy_gpu.setIcon(get_fa_icon("clipboard", theme, 12))
        self.btn_copy_gpu.setIconSize(QSize(12, 12))
        self.btn_copy_gpu.setFixedHeight(28)
        self.btn_copy_gpu.setStyleSheet(f"""
            QPushButton {{
                background-color: {tokens.action_secondary_bg};
                color: {tokens.action_secondary_text};
                border: 1px solid {tokens.action_secondary_border};
                border-radius: 6px;
                font-size: 11px;
                padding: 0 10px;
            }}
            QPushButton:hover {{
                background-color: {tokens.action_secondary_hover};
                color: {tokens.text_primary};
            }}
        """)
        self.btn_copy_gpu.clicked.connect(self._copy_gpu_cmd)
        btn_warn_row.addWidget(self.btn_copy_gpu)

        warn_layout.addLayout(btn_warn_row)

        if not LLAMA_CPP_AVAILABLE:
            adv_container_layout.addWidget(self.warn_card)
        else:
            self.warn_card.hide()

        adv_container_layout.addStretch()
        adv_scroll.setWidget(adv_container)
        adv_page_layout.addWidget(adv_scroll, 1)

        self.mode_stack.addWidget(advanced_page)

        # Place mode_stack into main dialog layout with stretch factor 1
        layout.addWidget(self.mode_stack, 1)

        # State / progress bar tracking widgets
        self.txt_model_path = QLineEdit(config.get("last_model_path", ""), self)
        self.txt_model_path.hide()
        self.txt_model_path.textChanged.connect(self._update_selected_file_display)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.hide()
        self.lbl_status = QLabel("")
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_status.hide()

        # 4. Dedicated Bottom Action Area (Separated by a 1px subtle divider)
        bottom_container = QWidget()
        bottom_layout = QVBoxLayout(bottom_container)
        bottom_layout.setContentsMargins(0, 4, 0, 0)
        bottom_layout.setSpacing(12)

        sep_bottom = QFrame()
        sep_bottom.setFixedHeight(1)
        sep_bottom.setStyleSheet(f"background-color: {tokens.border_medium}; border: none;")
        bottom_layout.addWidget(sep_bottom)

        bottom_row = QHBoxLayout()
        bottom_row.setContentsMargins(0, 0, 0, 0)
        bottom_row.addStretch()

        self.btn_cancel = QPushButton("Close")
        self.btn_cancel.setObjectName("secondaryButton")
        self.btn_cancel.setIcon(get_fa_icon("xmark", theme, 11, custom_color=tokens.text_secondary))
        self.btn_cancel.setIconSize(QSize(11, 11))
        self.btn_cancel.setFixedSize(88, 30)
        self.btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_cancel.setStyleSheet(f"""
            QPushButton#secondaryButton {{
                background-color: {tokens.action_secondary_bg};
                color: {tokens.action_secondary_text};
                border: 1px solid {tokens.action_secondary_border};
                border-radius: 6px;
                font-size: 12px;
                font-weight: 500;
                padding: 0 16px;
            }}
            QPushButton#secondaryButton:hover {{
                background-color: {tokens.action_secondary_hover};
                color: {tokens.text_primary};
                border-color: {tokens.border_focus};
            }}
            QPushButton#secondaryButton:pressed {{
                background-color: {tokens.action_secondary_pressed};
            }}
        """)
        self.btn_cancel.clicked.connect(self.reject)
        bottom_row.addWidget(self.btn_cancel)
        bottom_layout.addLayout(bottom_row)

        layout.addWidget(bottom_container)

        self._set_mode(0)
        self._update_selected_file_display()

    def _set_mode(self, index):
        self.recommended_mode = index == 0
        self.mode_stack.setCurrentIndex(index)
        tokens = get_tokens(config.get("theme", "dark"))
        is_rec = index == 0
        self.btn_recommended_mode.setChecked(is_rec)
        self.btn_advanced_mode.setChecked(not is_rec)

        active_style = f"""
            QPushButton {{
                background-color: {tokens.action_primary_bg};
                color: {tokens.action_primary_text};
                border: none;
                border-radius: 4px;
                font-size: 12px;
                font-weight: 600;
                padding: 0 16px;
            }}
        """
        inactive_style = f"""
            QPushButton {{
                background-color: transparent;
                color: {tokens.text_secondary};
                border: none;
                border-radius: 4px;
                font-size: 12px;
                font-weight: 500;
                padding: 0 16px;
            }}
            QPushButton:hover {{
                color: {tokens.text_primary};
                background-color: {tokens.bg_surface_hover};
            }}
        """
        self.btn_recommended_mode.setStyleSheet(active_style if is_rec else inactive_style)
        self.btn_advanced_mode.setStyleSheet(inactive_style if is_rec else active_style)

    def _update_selected_file_display(self):
        path_str = self.txt_model_path.text().strip()
        if path_str:
            p = Path(path_str)
            self.lbl_selected_filename.setText(p.name if p.name else path_str)
            self.lbl_selected_filepath.setText(path_str)
            self.selected_file_card.show()
        else:
            self.selected_file_card.hide()

    def _set_flow_state(self, state):
        try:
            self.flow_state = state if isinstance(state, ModelFlowState) else ModelFlowState(state)
        except ValueError:
            self.flow_state = ModelFlowState.IDLE
        active = self.flow_state in {
            ModelFlowState.DOWNLOADING, ModelFlowState.INSTALLING, ModelFlowState.VERIFYING,
        }
        loading = bool(self.load_worker and self.load_worker.isRunning())
        for model_id, card in self.recommended_cards.items():
            card["button"].setEnabled(not active and not loading)
        if self.current_model_id in self.recommended_cards:
            button = self.recommended_cards[self.current_model_id]["button"]
            button.setEnabled(not active and not loading)
            theme = config.get("theme", "dark")
            tokens = get_tokens(theme)
            if self.flow_state == ModelFlowState.DOWNLOADING:
                button.setText("Downloading…")
                button.setIcon(get_fa_icon("arrow_down", theme, 12, custom_color=tokens.action_primary_text))
            elif self.flow_state == ModelFlowState.INSTALLING:
                button.setText("Installing…")
                button.setIcon(get_fa_icon("gear", theme, 12, custom_color=tokens.action_primary_text))
            elif self.flow_state == ModelFlowState.VERIFYING:
                button.setText("Verifying…")
                button.setIcon(get_fa_icon("check", theme, 12, custom_color=tokens.action_primary_text))
            elif self.flow_state == ModelFlowState.READY:
                button.setText("Ready")
                button.setIcon(get_fa_icon("check", theme, 12, custom_color=tokens.action_primary_text))
            elif self.flow_state in {ModelFlowState.INSTALL_ERROR, ModelFlowState.RUNTIME_ERROR,
                                     ModelFlowState.VALIDATION_ERROR, ModelFlowState.DOWNLOAD_ERROR}:
                button.setText("Retry")
                button.setIcon(get_fa_icon("arrow_rotate_right", theme, 12, custom_color=tokens.action_primary_text))
            else:
                button.setText("Download")
                button.setIcon(get_fa_icon("arrow_down", theme, 12, custom_color=tokens.action_primary_text))
        self.btn_load.setEnabled(not active and not loading)

    def _on_recommended_download(self, model_id):
        if self.flow_state in {ModelFlowState.DOWNLOADING, ModelFlowState.INSTALLING, ModelFlowState.VERIFYING}:
            return
        self.current_model_id = model_id
        entry = self.recommended_cards[model_id]["model"]
        self.download_target = Path(config.get("model_directory", str(CONFIG_DIR / "models"))).expanduser() / entry["filename"]
        card = self.recommended_cards[model_id]
        card["progress"].show()
        card["status"].show()
        card["status"].setStyleSheet("")
        if self.flow_state == ModelFlowState.INSTALL_ERROR and self.download_target.with_name(self.download_target.name + ".download").exists():
            self.txt_model_path.setText(str(self.download_target))
            self._start_download_worker(entry["url"], self.download_target, install_only=True)
            return

        # Existing files go through the same GGUF and runtime verification path.
        if self.download_target.exists():
            try:
                ModelDownloadWorker._validate_gguf(self.download_target)
                self._set_card_status("Verifying model…")
                self.txt_model_path.setText(str(self.download_target))
                self._start_runtime_verification(self.download_target)
                return
            except (OSError, ValueError):
                try:
                    self.download_target.unlink()
                except OSError as exc:
                    self._set_flow_state(ModelFlowState.INSTALL_ERROR)
                    self._set_card_status("The saved model could not be replaced. Check that the file is not in use.", error=True)
                    return
        self.txt_model_path.setText(str(self.download_target))
        self._start_download_worker(entry["url"], self.download_target)

    def _set_card_status(self, message, error=False):
        if self.current_model_id not in self.recommended_cards:
            return
        status = self.recommended_cards[self.current_model_id]["status"]
        tokens = get_tokens(config.get("theme", "dark"))
        status.setText(message)
        status.setStyleSheet(f"color: {tokens.danger if error else tokens.text_muted}; font-size: 11px;")
        status.show()

    def _start_download_worker(self, url, target, install_only=False):
        self.download_target = Path(target)
        card = self.recommended_cards.get(self.current_model_id)
        if card:
            card["progress"].setRange(0, 100)
            card["progress"].setValue(0)
            card["progress"].show()
        self._set_flow_state(ModelFlowState.INSTALLING if install_only else ModelFlowState.DOWNLOADING)
        self.download_worker = ModelDownloadWorker(url, self.download_target, install_only, self)
        self.download_worker.state_changed.connect(self._on_download_state_changed)
        self.download_worker.progress.connect(self._on_download_progress)
        self.download_worker.completed.connect(self._on_download_installed)
        self.download_worker.failed.connect(self._on_download_failed)
        self.download_worker.start()

    def _on_download_state_changed(self, state):
        self._set_flow_state(state)
        if state == ModelFlowState.INSTALLING.value:
            self._set_card_status("Installing…")
            self.recommended_cards[self.current_model_id]["progress"].setRange(0, 0)
        elif state == ModelFlowState.VERIFYING.value:
            self._set_card_status("Verifying…")
            self.recommended_cards[self.current_model_id]["progress"].setRange(0, 0)

    def _on_download_progress(self, percent, downloaded, total, speed, eta):
        self._set_flow_state(ModelFlowState.DOWNLOADING)
        progress = self.recommended_cards[self.current_model_id]["progress"]
        progress.setRange(0, 100 if total else 0)
        if total:
            progress.setValue(percent)
        detail = f"{self._format_bytes(downloaded)} / {self._format_bytes(total)}" if total else f"{self._format_bytes(downloaded)} downloaded"
        self._set_card_status(f"Downloading…  {detail}  ·  {self._format_bytes(speed)}/s  ·  {self._format_eta(eta)} remaining")

    @staticmethod
    def _format_bytes(value):
        value = float(value or 0)
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if value < 1024 or unit == "TB":
                return f"{value:.1f} {unit}"
            value /= 1024

    @staticmethod
    def _format_eta(seconds):
        seconds = max(0, int(seconds or 0))
        minutes, seconds = divmod(seconds, 60)
        hours, minutes = divmod(minutes, 60)
        if hours:
            return f"{hours}h {minutes}m"
        if minutes:
            return f"{minutes}m {seconds}s"
        return f"{seconds}s"

    def _on_download_installed(self, path):
        self.recommended_cards[self.current_model_id]["progress"].setRange(0, 0)
        self._set_card_status("Verifying model…")
        self.txt_model_path.setText(str(path))
        self._start_runtime_verification(Path(path))

    def _start_runtime_verification(self, path):
        if not engine.is_available():
            self._set_flow_state(ModelFlowState.RUNTIME_ERROR)
            self._set_card_status("The model downloaded, but the local runtime is not available. Open Advanced to install it.", error=True)
            return
        self.pending_download_load = True
        self._pending_model_path = str(path)
        self._set_flow_state(ModelFlowState.VERIFYING)
        card = self.recommended_cards[self.current_model_id]
        card["progress"].show()
        card["progress"].setRange(0, 0)
        self._set_card_status("Verifying model…")
        self._start_model_load(str(path))

    def _on_download_failed(self, state, message):
        self._set_flow_state(state)
        card = self.recommended_cards.get(self.current_model_id)
        if card:
            card["progress"].hide()
            lower = (message or "").lower()
            if "not enough storage" in lower:
                friendly = "Not enough storage for this model. Free disk space, then choose Retry."
            elif state == ModelFlowState.VALIDATION_ERROR.value:
                friendly = "Model verification failed. The file could not be validated. Choose Retry to download it again."
            elif state == ModelFlowState.INSTALL_ERROR.value:
                friendly = "Installation failed. The model could not be saved. Choose Retry to continue."
            else:
                friendly = "Download failed. Check your connection and choose Retry."
            self._set_card_status(friendly, error=True)
        self._set_flow_state(state)


    def _copy_cpu_cmd(self):
        cmd = "pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu"
        QApplication.clipboard().setText(cmd)
        self.btn_copy_cpu.setText("Copied")
        self.btn_copy_cpu.setIcon(get_fa_icon("check", config.get("theme", "dark"), 14))
        QTimer.singleShot(1800, lambda: self._restore_copy_button(self.btn_copy_cpu, "Copy CPU command"))

    def _copy_gpu_cmd(self):
        cmd = "pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cu121"
        QApplication.clipboard().setText(cmd)
        self.btn_copy_gpu.setText("Copied")
        self.btn_copy_gpu.setIcon(get_fa_icon("check", config.get("theme", "dark"), 14))
        QTimer.singleShot(1800, lambda: self._restore_copy_button(self.btn_copy_gpu, "Copy CUDA command"))

    def _restore_copy_button(self, button, label):
        button.setText(label)
        button.setIcon(get_fa_icon("clipboard", config.get("theme", "dark"), 14))

    def _run_pip_install(self):
        self.btn_install_pip.setEnabled(False)
        self.btn_install_pip.setText("Installing CPU package…")
        self.progress_bar.setVisible(True)
        self.lbl_status.setText("Downloading and installing pre-built wheel in background...")
        self.pip_worker = PipInstallWorker(use_gpu=False, parent=self)
        self.pip_worker.output_line.connect(lambda line: self.lbl_status.setText(f"pip: {line[:55]}..."))
        self.pip_worker.finished_result.connect(self._on_pip_install_finished)
        self.pip_worker.start()

    def _on_pip_install_finished(self, success: bool, message: str):
        self.btn_install_pip.setEnabled(True)
        self.btn_install_pip.setText("Install CPU package")
        self.progress_bar.setVisible(False)
        if success:
            try:
                import llama_cpp
                from llama_cpp import Llama as _Llama
                import app.ai.gguf_engine as ge
                ge.Llama = _Llama
                ge.LLAMA_CPP_AVAILABLE = True
                global LLAMA_CPP_AVAILABLE
                LLAMA_CPP_AVAILABLE = True
                self.warn_card.setVisible(False)
                self.lbl_status.setText("llama-cpp-python installed successfully.")
                QMessageBox.information(
                    self, "Installation Complete",
                    "llama-cpp-python is now installed and active!\n"
                    "You can now select and load any .gguf model file."
                )
            except Exception:
                QMessageBox.warning(
                    self, "Restart Required",
                    "llama-cpp-python was installed successfully!\n"
                    "Please restart Skynotes to load the newly installed C++ bindings."
                )
        else:
            self.lbl_status.setText("Installation failed.")
            QMessageBox.critical(
                self, "Installation Failed",
                f"Could not install llama-cpp-python automatically:\n{message}\n\n"
                "Please run this command in your PowerShell / Command Prompt:\n\n"
                "pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu"
            )

    def _browse_model_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Choose GGUF File",
            str(Path(config.get("last_model_path", "")).parent) if config.get("last_model_path") else "",
            "GGUF Models (*.gguf)"
        )
        if file_path:
            self.txt_model_path.setText(file_path)
            self._start_loading_model()

    def _start_loading_model(self):
        path = self.txt_model_path.text().strip()
        if not path:
            QMessageBox.warning(self, "No File", "Please select a valid .gguf model file.")
            return
        if not Path(path).is_file():
            QMessageBox.critical(self, "File not found", "Choose an existing GGUF file from your computer.")
            return
        if Path(path).suffix.lower() != ".gguf":
            QMessageBox.warning(self, "Unsupported file", "Choose a compatible .gguf model file.")
            return
        if not engine.is_available():
            QMessageBox.critical(
                self, "Missing Dependency",
                "llama-cpp-python is required to run GGUF models.\n"
                "Please install the pre-built wheel using:\n\n"
                "pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu"
            )
            return
        self.pending_download_load = False
        self._pending_model_path = path
        self._start_model_load(path)

    def _start_model_load(self, path):
        self.progress_bar.setVisible(True)
        self.lbl_status.setText("Loading model…")
        self.lbl_status.show()
        self.btn_load.setEnabled(False)
        self.load_worker = ModelLoadWorker(
            model_path=path,
            n_ctx=config.get("n_ctx", 2048),
            n_threads=config.get("n_threads", max(1, (os.cpu_count() or 4) - 1)),
            n_gpu_layers=config.get("n_gpu_layers", 0),
            parent=self,
        )
        self.load_worker.loaded.connect(self._on_model_loaded)
        self.load_worker.error.connect(self._on_model_error)
        self.load_worker.start()

    def _on_model_loaded(self, success: bool, model_name: str):
        self.progress_bar.setVisible(False)
        self.btn_load.setEnabled(True)
        if not success:
            self._on_model_error("The runtime did not activate this model.")
            return
        selected_path = getattr(self, "_pending_model_path", self.txt_model_path.text().strip())
        config.set("last_model_path", selected_path)
        self.txt_model_path.setText(selected_path)
        self.lbl_status.setText(f"Loaded model: {model_name}")
        if self.pending_download_load:
            self._set_flow_state(ModelFlowState.READY)
            card = self.recommended_cards[self.current_model_id]
            card["progress"].hide()
            self._set_card_status("✓ Model ready to use")
            button = card["button"]
            QToolTip.showText(
                button.mapToGlobal(button.rect().bottomLeft()),
                f"Model ready\n{model_name} is installed and ready to use.",
                button, button.rect(), 3500
            )
            self.lbl_status.setVisible(False)
            self.progress_bar.hide()
            self.model_loaded.emit(model_name)
            self.pending_download_load = False
            return
        self.model_loaded.emit(model_name)
        QMessageBox.information(self, "Model ready", f"GGUF model '{model_name}' is ready to use.")
        self.accept()

    def _on_model_error(self, err: str):
        self.progress_bar.setVisible(False)
        self.btn_load.setEnabled(True)
        self.lbl_status.setText("Failed to load model.")
        if self.pending_download_load:
            self._set_flow_state(ModelFlowState.RUNTIME_ERROR)
            card = self.recommended_cards.get(self.current_model_id)
            if card:
                card["progress"].hide()
            self._set_card_status("Model verification failed. This model could not be loaded on this device. Choose another model.", error=True)
            self.pending_download_load = False
        else:
            QMessageBox.critical(self, "Model could not be loaded", "This GGUF file could not be loaded. Choose a compatible model file.")

    def reject(self):
        if self.download_worker and self.download_worker.isRunning():
            self.download_worker.cancel()
            self._set_card_status("Pausing download…")
            return
        if self.load_worker and self.load_worker.isRunning():
            self.lbl_status.setText("Wait for model verification to finish before closing.")
            return
        super().reject()

    def closeEvent(self, event):
        if self.download_worker and self.download_worker.isRunning():
            self.download_worker.cancel()
            self._set_card_status("Pausing download. Close again when it finishes.")
            event.ignore()
            return
        if self.load_worker and self.load_worker.isRunning():
            self.lbl_status.setText("Wait for model verification to finish before closing.")
            event.ignore()
            return
        event.accept()

    def showEvent(self, event):
        super().showEvent(event)
        self.center_on_window()

    def center_on_window(self):
        """Position the dialog exactly at the horizontal and vertical center of the application window."""
        win = self.parentWidget()
        if win:
            win = win.window()
            center = win.geometry().center()
            frame_w = self.frameGeometry().width() if self.frameGeometry().isValid() else self.width()
            frame_h = self.frameGeometry().height() if self.frameGeometry().isValid() else self.height()
            self.move(center.x() - frame_w // 2, center.y() - frame_h // 2)
