from typing import List, Dict
from PyQt6.QtCore import QThread, pyqtSignal
from app.ai.gguf_engine import engine


class ModelLoadWorker(QThread):
    """Background worker to load heavy .gguf models without freezing the GUI."""
    loaded = pyqtSignal(bool, str)  # success, message
    error = pyqtSignal(str)

    def __init__(self, model_path: str, n_ctx: int = 2048, n_threads: int = 4, n_gpu_layers: int = 0, parent=None):
        super().__init__(parent)
        self.model_path = model_path
        self.n_ctx = n_ctx
        self.n_threads = n_threads
        self.n_gpu_layers = n_gpu_layers

    def run(self):
        try:
            success = engine.load_model(
                self.model_path,
                n_ctx=self.n_ctx,
                n_threads=self.n_threads,
                n_gpu_layers=self.n_gpu_layers
            )
            self.loaded.emit(success, engine.get_model_name())
        except Exception as e:
            self.error.emit(str(e))


class AIInferenceWorker(QThread):
    """Background worker for streaming token generation from local GGUF model."""
    token_received = pyqtSignal(str)
    finished = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, messages: List[Dict[str, str]], max_tokens: int = 1024, temperature: float = 0.7, parent=None):
        super().__init__(parent)
        self.messages = messages
        self.max_tokens = max_tokens
        self.temperature = temperature
        self._is_cancelled = False

    def stop(self):
        self._is_cancelled = True

    def run(self):
        stream = None
        try:
            full_response = []
            stream = engine.stream_chat(
                self.messages,
                max_tokens=self.max_tokens,
                temperature=self.temperature
            )
            for token in stream:
                if self._is_cancelled:
                    break
                full_response.append(token)
                self.token_received.emit(token)

            self.finished.emit("".join(full_response))
        except Exception as e:
            self.error.emit(str(e))
        finally:
            if stream is not None:
                try:
                    stream.close()
                except Exception:
                    pass
