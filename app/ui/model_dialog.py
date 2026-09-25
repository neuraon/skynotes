import os
import sys
import subprocess
from pathlib import Path
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QFileDialog, QSpinBox, QDoubleSpinBox, QProgressBar, QMessageBox, QFrame,
    QApplication
)
from PyQt6.QtCore import Qt, pyqtSignal, QThread, QTimer
from app.config import config
from app.ai.gguf_engine import engine, LLAMA_CPP_AVAILABLE
from app.ai.worker import ModelLoadWorker
from app.ui.icons import get_fa_icon
from app.ui.style import get_tokens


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
        self.setWindowTitle("Offline GGUF Model Manager")
        self.setFixedWidth(540)
        self.load_worker = None
        self.pip_worker = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        theme = config.get("theme", "dark")
        tokens = get_tokens(theme)

        # Title / Description
        lbl_title = QLabel("Offline GGUF AI Engine")
        lbl_title.setStyleSheet(f"font-size: 16px; font-weight: bold; color: {tokens.accent};")
        layout.addWidget(lbl_title)

        lbl_desc = QLabel(
            "Skynotes runs 100% locally using GGUF model weights on your hardware. "
            "No internet, no API keys, and zero telemetry."
        )
        lbl_desc.setWordWrap(True)
        lbl_desc.setStyleSheet(f"color: {tokens.text_muted}; font-size: 12px;")
        layout.addWidget(lbl_desc)

        # Installation Notice if llama-cpp-python is missing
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

        self.btn_install_pip = QPushButton("Install Wheel Now (CPU)")
        self.btn_install_pip.setObjectName("primaryButton")
        self.btn_install_pip.setToolTip("Automatically run pip in the background to install the pre-compiled CPU wheel")
        self.btn_install_pip.clicked.connect(self._run_pip_install)
        btn_warn_row.addWidget(self.btn_install_pip)

        self.btn_copy_cpu = QPushButton("Copy CPU Cmd")
        self.btn_copy_cpu.setStyleSheet("font-size: 11px; padding: 6px 10px;")
        self.btn_copy_cpu.clicked.connect(self._copy_cpu_cmd)
        btn_warn_row.addWidget(self.btn_copy_cpu)

        self.btn_copy_gpu = QPushButton("Copy CUDA Cmd")
        self.btn_copy_gpu.setStyleSheet("font-size: 11px; padding: 6px 10px;")
        self.btn_copy_gpu.setToolTip("For NVIDIA RTX / GTX GPUs with CUDA 12.1+")
        self.btn_copy_gpu.clicked.connect(self._copy_gpu_cmd)
        btn_warn_row.addWidget(self.btn_copy_gpu)

        warn_layout.addLayout(btn_warn_row)

        if not LLAMA_CPP_AVAILABLE:
            layout.addWidget(self.warn_card)

        # Model File Selector
        lbl_file = QLabel("Model File (.gguf):")
        layout.addWidget(lbl_file)

        file_box = QHBoxLayout()
        self.txt_model_path = QLineEdit()
        self.txt_model_path.setText(config.get("last_model_path", ""))
        self.txt_model_path.setPlaceholderText("Select any .gguf file from your computer...")
        file_box.addWidget(self.txt_model_path)

        btn_browse = QPushButton("Browse...")
        btn_browse.clicked.connect(self._browse_model_file)
        file_box.addWidget(btn_browse)
        layout.addLayout(file_box)

        # Hardware & Generation Parameters
        param_grid = QVBoxLayout()

        # Context Size
        row_ctx = QHBoxLayout()
        row_ctx.addWidget(QLabel("Context Size (n_ctx):"))
        self.spin_ctx = QSpinBox()
        self.spin_ctx.setRange(512, 65536)
        self.spin_ctx.setSingleStep(512)
        self.spin_ctx.setValue(config.get("n_ctx", 2048))
        row_ctx.addWidget(self.spin_ctx)
        param_grid.addLayout(row_ctx)

        # CPU Threads
        row_thr = QHBoxLayout()
        row_thr.addWidget(QLabel("CPU Threads:"))
        self.spin_threads = QSpinBox()
        cpu_max = os.cpu_count() or 4
        self.spin_threads.setRange(1, cpu_max * 2)
        self.spin_threads.setValue(config.get("n_threads", max(1, cpu_max - 1)))
        row_thr.addWidget(self.spin_threads)
        param_grid.addLayout(row_thr)

        # GPU Offload Layers
        row_gpu = QHBoxLayout()
        row_gpu.addWidget(QLabel("GPU Offload Layers (0 = CPU only):"))
        self.spin_gpu = QSpinBox()
        self.spin_gpu.setRange(0, 100)
        self.spin_gpu.setValue(config.get("n_gpu_layers", 0))
        row_gpu.addWidget(self.spin_gpu)
        param_grid.addLayout(row_gpu)

        # Temperature
        row_temp = QHBoxLayout()
        row_temp.addWidget(QLabel("Temperature:"))
        self.spin_temp = QDoubleSpinBox()
        self.spin_temp.setRange(0.0, 2.0)
        self.spin_temp.setSingleStep(0.05)
        self.spin_temp.setValue(config.get("temperature", 0.7))
        row_temp.addWidget(self.spin_temp)
        param_grid.addLayout(row_temp)

        layout.addLayout(param_grid)

        # Loading Progress Bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        self.lbl_status = QLabel("")
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.lbl_status)

        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_cancel = QPushButton("Close")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        self.btn_load = QPushButton("Load Model")
        self.btn_load.setObjectName("primaryButton")
        self.btn_load.clicked.connect(self._start_loading_model)
        btn_layout.addWidget(self.btn_load)

        layout.addLayout(btn_layout)

    def _copy_cpu_cmd(self):
        cmd = "pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu"
        QApplication.clipboard().setText(cmd)
        self.btn_copy_cpu.setText("✓ Copied CPU!")
        QTimer.singleShot(2500, lambda: self.btn_copy_cpu.setText("📋 Copy CPU Cmd"))

    def _copy_gpu_cmd(self):
        cmd = "pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cu121"
        QApplication.clipboard().setText(cmd)
        self.btn_copy_gpu.setText("✓ Copied CUDA!")
        QTimer.singleShot(2500, lambda: self.btn_copy_gpu.setText("🚀 Copy CUDA Cmd"))

    def _run_pip_install(self):
        self.btn_install_pip.setEnabled(False)
        self.btn_install_pip.setText("⏳ Installing...")
        self.progress_bar.setVisible(True)
        self.lbl_status.setText("Downloading and installing pre-built wheel in background...")
        self.pip_worker = PipInstallWorker(use_gpu=False, parent=self)
        self.pip_worker.output_line.connect(lambda line: self.lbl_status.setText(f"pip: {line[:55]}..."))
        self.pip_worker.finished_result.connect(self._on_pip_install_finished)
        self.pip_worker.start()

    def _on_pip_install_finished(self, success: bool, message: str):
        self.btn_install_pip.setEnabled(True)
        self.btn_install_pip.setText("⚡ Install Wheel Now (CPU)")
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
                self.lbl_status.setText("✓ llama-cpp-python installed successfully!")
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
            "Select GGUF Model File",
            "",
            "GGUF Models (*.gguf);;All Files (*.*)"
        )
        if file_path:
            self.txt_model_path.setText(file_path)

    def _start_loading_model(self):
        path = self.txt_model_path.text().strip()
        if not path:
            QMessageBox.warning(self, "No File", "Please select a valid .gguf model file.")
            return

        if not Path(path).exists():
            QMessageBox.critical(self, "Not Found", f"The file '{path}' does not exist.")
            return

        import app.ai.gguf_engine as ge
        if not ge.engine.is_available():
            QMessageBox.critical(
                self, "Missing Dependency",
                "llama-cpp-python is required to run GGUF models.\n"
                "Please install the pre-built wheel using:\n\n"
                "pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu"
            )
            return

        # Save config
        config.set("last_model_path", path)
        config.set("n_ctx", self.spin_ctx.value())
        config.set("n_threads", self.spin_threads.value())
        config.set("n_gpu_layers", self.spin_gpu.value())
        config.set("temperature", self.spin_temp.value())

        # Start background load
        self.progress_bar.setVisible(True)
        self.lbl_status.setText("Loading model into memory...")
        self.btn_load.setEnabled(False)

        self.load_worker = ModelLoadWorker(
            model_path=path,
            n_ctx=self.spin_ctx.value(),
            n_threads=self.spin_threads.value(),
            n_gpu_layers=self.spin_gpu.value()
        )
        self.load_worker.loaded.connect(self._on_model_loaded)
        self.load_worker.error.connect(self._on_model_error)
        self.load_worker.start()

    def _on_model_loaded(self, success: bool, model_name: str):
        self.progress_bar.setVisible(False)
        self.btn_load.setEnabled(True)
        if success:
            self.lbl_status.setText(f"✓ Loaded: {model_name}")
            self.model_loaded.emit(model_name)
            QMessageBox.information(self, "Success", f"GGUF Model '{model_name}' loaded successfully!")
            self.accept()

    def _on_model_error(self, err: str):
        self.progress_bar.setVisible(False)
        self.btn_load.setEnabled(True)
        self.lbl_status.setText("Failed to load model.")
        QMessageBox.critical(self, "Loading Error", f"Failed to load GGUF model:\n{err}")
