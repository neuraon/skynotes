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
    QApplication, QWidget, QStackedWidget, QScrollArea, QToolTip
)
from PyQt6.QtCore import Qt, QSize, pyqtSignal, QThread, QTimer
from PyQt6.QtGui import QIcon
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
        self.setMinimumSize(480, 430)
        self.resize(540, 520)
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
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 14)
        layout.setSpacing(9)

        theme = config.get("theme", "dark")
        tokens = get_tokens(theme)

        lbl_title = QLabel("Model Settings")
        lbl_title.setStyleSheet(f"font-size: 16px; font-weight: bold; color: {tokens.accent};")
        layout.addWidget(lbl_title)

        lbl_desc = QLabel("Choose a recommended model or use a GGUF file from your computer.")
        lbl_desc.setWordWrap(True)
        lbl_desc.setStyleSheet(f"color: {tokens.text_muted}; font-size: 12px;")
        layout.addWidget(lbl_desc)

        # Keep the existing runtime dependency recovery action available in Advanced.
        self.warn_card = QFrame()
        self.warn_card.setObjectName("warnCard")
        self.warn_card.setStyleSheet(f"""
            QFrame#warnCard {{
                background-color: {tokens.danger_subtle};
                border: 1.5px solid {tokens.danger};
                border-radius: 8px;
                padding: 12px;
            }}
            QLabel {{
                background: transparent;
            }}
        """)
        warn_layout = QVBoxLayout(self.warn_card)
        warn_layout.setSpacing(8)

        warn_title = QLabel("<b>llama-cpp-python is not installed yet</b>")
        warn_title.setStyleSheet(f"color: {tokens.danger}; font-size: 13px; font-weight: bold;")
        warn_layout.addWidget(warn_title)

        warn_desc = QLabel(
            "On Windows, installing the official pre-compiled binary wheel avoids "
            "needing Visual Studio C++ compilers or CMake:"
        )
        warn_desc.setWordWrap(True)
        warn_desc.setStyleSheet(f"color: {tokens.text_primary}; font-size: 11px;")
        warn_layout.addWidget(warn_desc)

        # Code snippet display
        self.code_box = QLabel(
            "<code>pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu</code>"
        )
        self.code_box.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.code_box.setStyleSheet(f"""
            background-color: {tokens.bg_input};
            color: {tokens.text_primary};
            padding: 6px 10px;
            border-radius: 4px;
            border: 1px solid {tokens.border_medium};
            font-family: Consolas, monospace;
            font-size: 11px;
        """)
        warn_layout.addWidget(self.code_box)

        # Quick Action Buttons
        btn_warn_row = QHBoxLayout()
        btn_warn_row.setSpacing(6)

        self.btn_install_pip = QPushButton("Install CPU package")
        self.btn_install_pip.setObjectName("primaryButton")
        self.btn_install_pip.setIcon(get_fa_icon("gear", theme, 15, custom_color=tokens.action_primary_text))
        self.btn_install_pip.setIconSize(QSize(15, 15))
        self.btn_install_pip.setToolTip("Automatically run pip in the background to install the pre-compiled CPU wheel")
        self.btn_install_pip.clicked.connect(self._run_pip_install)
        btn_warn_row.addWidget(self.btn_install_pip)

        self.btn_copy_cpu = QPushButton("Copy CPU command")
        self.btn_copy_cpu.setIcon(get_fa_icon("clipboard", theme, 14))
        self.btn_copy_cpu.setIconSize(QSize(14, 14))
        self.btn_copy_cpu.setStyleSheet("font-size: 12px; padding: 5px 10px;")
        self.btn_copy_cpu.clicked.connect(self._copy_cpu_cmd)
        btn_warn_row.addWidget(self.btn_copy_cpu)

        self.btn_copy_gpu = QPushButton("Copy CUDA command")
        self.btn_copy_gpu.setIcon(get_fa_icon("clipboard", theme, 14))
        self.btn_copy_gpu.setIconSize(QSize(14, 14))
        self.btn_copy_gpu.setStyleSheet("font-size: 12px; padding: 5px 10px;")
        self.btn_copy_gpu.setToolTip("For NVIDIA RTX / GTX GPUs with CUDA 12.1+")
        self.btn_copy_gpu.clicked.connect(self._copy_gpu_cmd)
        btn_warn_row.addWidget(self.btn_copy_gpu)

        warn_layout.addLayout(btn_warn_row)

        self.mode_buttons = QHBoxLayout()
        self.mode_buttons.setSpacing(6)
        self.btn_recommended_mode = QPushButton("Recommended")
        self.btn_advanced_mode = QPushButton("Advanced")
        for button in (self.btn_recommended_mode, self.btn_advanced_mode):
            button.setCheckable(True)
            button.setFixedHeight(28)
        self.mode_group = QWidget()
        mode_layout = QHBoxLayout(self.mode_group)
        mode_layout.setContentsMargins(0, 0, 0, 0)
        mode_layout.setSpacing(6)
        mode_layout.addWidget(self.btn_recommended_mode)
        mode_layout.addWidget(self.btn_advanced_mode)
        layout.addWidget(self.mode_group)

        self.mode_stack = QStackedWidget()
        recommended_page = QWidget()
        recommended_layout = QVBoxLayout(recommended_page)
        recommended_layout.setContentsMargins(0, 2, 0, 0)
        helper = QLabel("A few local models chosen for a balance of quality, speed, and resource use.")
        helper.setWordWrap(True)
        helper.setStyleSheet(f"color: {tokens.text_muted}; font-size: 10px;")
        recommended_layout.addWidget(helper)

        for index, model in enumerate(RECOMMENDED_MODELS):
            card = QFrame()
            card.setObjectName("recommendedModelCard")
            card.setStyleSheet(
                f"QFrame#recommendedModelCard {{ background: {tokens.bg_input}; "
                f"border: 1px solid {tokens.border_medium}; border-radius: 9px; }}"
                f"QFrame#recommendedModelCard:hover {{ border-color: {tokens.border_focus}; "
                f"background: {tokens.bg_surface_elevated}; }}"
            )
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(10, 6, 10, 6)
            card_layout.setSpacing(3)
            heading_row = QHBoxLayout()
            heading = QLabel(f"{index + 1}.  {model['name']}")
            heading.setStyleSheet("font-weight: 600; font-size: 12px; border: none; background: transparent;")
            heading_row.addWidget(heading)
            if index == 0:
                badge = QLabel("Recommended")
                badge.setStyleSheet(f"color: {tokens.accent}; font-size: 10px; font-weight: 600; border: none; background: transparent;")
                heading_row.addWidget(badge)
            heading_row.addStretch()
            download = QPushButton("Download")
            download.setObjectName("primaryButton")
            download.setIcon(get_fa_icon("arrow_down", theme, 13, custom_color=tokens.action_primary_text))
            download.setIconSize(QSize(13, 13))
            download.setMinimumWidth(94)
            download.setStyleSheet(
                f"QPushButton#primaryButton {{ min-height: 18px; max-height: 18px; "
                f"padding: 1px 8px; font-size: 10px; border-radius: 7px; "
                f"background: {tokens.action_primary_bg}; color: {tokens.action_primary_text}; "
                f"border: 1px solid {tokens.action_primary_border}; font-weight: 600; }}"
                f"QPushButton#primaryButton:hover {{ background: {tokens.action_primary_hover}; }}"
                f"QPushButton#primaryButton:pressed {{ background: {tokens.action_primary_pressed}; }}"
            )
            download.setFixedHeight(20)
            download.clicked.connect(lambda checked=False, model_id=model["id"]: self._on_recommended_download(model_id))
            heading_row.addWidget(download)
            card_layout.addLayout(heading_row)
            description = QLabel(f"{model['description']}  ·  {model['size']}")
            description.setStyleSheet(f"color: {tokens.text_muted}; font-size: 10px; border: none; background: transparent;")
            card_layout.addWidget(description)
            progress = QProgressBar()
            progress.setRange(0, 100)
            progress.setValue(0)
            progress.setTextVisible(False)
            progress.setMaximumHeight(5)
            progress.hide()
            card_layout.addWidget(progress)
            status = QLabel("")
            status.setWordWrap(True)
            status.setStyleSheet(f"color: {tokens.text_muted}; font-size: 10px; border: none; background: transparent;")
            status.hide()
            card_layout.addWidget(status)
            recommended_layout.addWidget(card)
            self.recommended_cards[model["id"]] = {
                "model": model, "button": download, "progress": progress, "status": status,
            }
        self.mode_stack.addWidget(recommended_page)

        advanced_page = QWidget()
        advanced_layout = QVBoxLayout(advanced_page)
        advanced_layout.setContentsMargins(0, 2, 0, 0)
        advanced_heading = QLabel("Advanced")
        advanced_heading.setStyleSheet("font-size: 14px; font-weight: 600;")
        advanced_layout.addWidget(advanced_heading)
        advanced_layout.addWidget(QLabel("Use your own model"))
        self.btn_load = QPushButton("Choose GGUF File")
        self.btn_load.setObjectName("primaryButton")
        self.btn_load.setIcon(get_fa_icon("folder_open", theme, 15, custom_color=tokens.action_primary_text))
        self.btn_load.setIconSize(QSize(15, 15))
        self.btn_load.clicked.connect(self._browse_model_file)
        advanced_layout.addWidget(self.btn_load)
        local_helper = QLabel("Choose a compatible model from your computer.")
        local_helper.setWordWrap(True)
        local_helper.setStyleSheet(f"color: {tokens.text_muted}; font-size: 11px;")
        advanced_layout.addWidget(local_helper)
        if not LLAMA_CPP_AVAILABLE:
            advanced_layout.addSpacing(8)
            advanced_layout.addWidget(self.warn_card)
        self.mode_stack.addWidget(advanced_page)
        self.mode_scroll = QScrollArea()
        self.mode_scroll.setObjectName("modelSettingsScrollArea")
        self.mode_scroll.setWidgetResizable(True)
        self.mode_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.mode_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.mode_scroll.setWidget(self.mode_stack)
        layout.addWidget(self.mode_scroll, 1)

        # Keep these existing path/progress fields as the bridge into the
        # established loading worker and persistence flow; the path stays hidden.
        self.txt_model_path = QLineEdit(config.get("last_model_path", ""), self)
        self.txt_model_path.hide()
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.hide()
        self.lbl_status = QLabel("")
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_status.hide()
        self.btn_cancel = QPushButton("Close")
        self.btn_cancel.setObjectName("secondaryButton")
        self.btn_cancel.setIcon(get_fa_icon("xmark", theme, 12))
        self.btn_cancel.setIconSize(QSize(13, 13))
        self.btn_cancel.setStyleSheet(
            f"QPushButton#secondaryButton {{ min-height: 20px; max-height: 20px; "
            f"padding: 1px 9px; font-size: 10px; border-radius: 7px; "
            f"background: {tokens.action_secondary_bg}; color: {tokens.action_secondary_text}; "
            f"border: 1px solid {tokens.action_secondary_border}; }}"
        )
        self.btn_cancel.setFixedHeight(22)
        self.btn_cancel.clicked.connect(self.reject)
        close_row = QHBoxLayout()
        close_row.addStretch()
        close_row.addWidget(self.btn_cancel)
        layout.addLayout(close_row)
        self.btn_recommended_mode.setCheckable(True)
        self.btn_advanced_mode.setCheckable(True)
        self.btn_recommended_mode.setChecked(True)
        self.btn_advanced_mode.setChecked(False)
        self.btn_recommended_mode.clicked.connect(lambda: self._set_mode(0))
        self.btn_advanced_mode.clicked.connect(lambda: self._set_mode(1))
        self._set_mode(0)

    def _set_mode(self, index):
        self.recommended_mode = index == 0
        self.mode_stack.setCurrentIndex(index)
        self.btn_recommended_mode.setChecked(self.recommended_mode)
        self.btn_advanced_mode.setChecked(not self.recommended_mode)
        self.btn_recommended_mode.setText("Recommended")
        self.btn_advanced_mode.setText("Advanced")
        tokens = get_tokens(config.get("theme", "dark"))
        active_style = f"background: {tokens.accent_subtle}; color: {tokens.text_primary}; border: 1px solid {tokens.accent_border}; border-radius: 8px; padding: 2px 12px; min-height: 22px; max-height: 22px; font-weight: 600;"
        idle_style = f"background: {tokens.bg_surface}; color: {tokens.text_secondary}; border: 1px solid {tokens.border_medium}; border-radius: 8px; padding: 2px 12px; min-height: 22px; max-height: 22px;"
        self.btn_recommended_mode.setStyleSheet(active_style if self.recommended_mode else idle_style)
        self.btn_advanced_mode.setStyleSheet(idle_style if self.recommended_mode else active_style)
        self.btn_recommended_mode.setFixedHeight(22)
        self.btn_advanced_mode.setFixedHeight(22)
        self.btn_recommended_mode.setIcon(get_fa_icon("check", config.get("theme", "dark"), 13) if self.recommended_mode else QIcon())
        self.btn_advanced_mode.setIcon(get_fa_icon("check", config.get("theme", "dark"), 13) if not self.recommended_mode else QIcon())
        self.btn_recommended_mode.setIconSize(QSize(13, 13))
        self.btn_advanced_mode.setIconSize(QSize(13, 13))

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
            if self.flow_state == ModelFlowState.DOWNLOADING:
                button.setText("Downloading…")
            elif self.flow_state == ModelFlowState.INSTALLING:
                button.setText("Installing…")
            elif self.flow_state == ModelFlowState.VERIFYING:
                button.setText("Verifying…")
            elif self.flow_state == ModelFlowState.READY:
                button.setText("Ready")
            elif self.flow_state in {ModelFlowState.INSTALL_ERROR, ModelFlowState.RUNTIME_ERROR,
                                     ModelFlowState.VALIDATION_ERROR, ModelFlowState.DOWNLOAD_ERROR}:
                button.setText("Retry")
            else:
                button.setText("Download")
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
