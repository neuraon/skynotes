import threading
from pathlib import Path
from typing import Generator, List, Dict, Any, Optional

try:
    from llama_cpp import Llama
    LLAMA_CPP_AVAILABLE = True
except ImportError:
    LLAMA_CPP_AVAILABLE = False
    Llama = None


class GGUFEngine:
    """Encapsulates offline local LLM loading and inference from .gguf files."""

    def __init__(self):
        self.model: Optional[Any] = None
        self.current_model_path: Optional[str] = None
        self.is_loading: bool = False
        self._lock = threading.Lock()

    @staticmethod
    def is_available() -> bool:
        """Returns True if llama-cpp-python is installed."""
        global Llama, LLAMA_CPP_AVAILABLE
        if Llama is None:
            try:
                from llama_cpp import Llama as _Llama
                Llama = _Llama
                LLAMA_CPP_AVAILABLE = True
            except Exception:
                LLAMA_CPP_AVAILABLE = False
        return LLAMA_CPP_AVAILABLE

    def load_model(
        self,
        model_path: str,
        n_ctx: int = 2048,
        n_threads: int = 4,
        n_gpu_layers: int = 0
    ) -> bool:
        """Loads a .gguf model file with specified context and hardware parameters."""
        global Llama, LLAMA_CPP_AVAILABLE
        if Llama is None:
            try:
                from llama_cpp import Llama as _Llama
                Llama = _Llama
                LLAMA_CPP_AVAILABLE = True
            except Exception as e:
                LLAMA_CPP_AVAILABLE = False
                raise RuntimeError(
                    f"llama-cpp-python is not installed or could not be loaded: {e}\n\n"
                    "On Windows, please install the pre-built wheel using:\n"
                    "pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu"
                )

        if not LLAMA_CPP_AVAILABLE or Llama is None:
            raise RuntimeError(
                "llama-cpp-python is not installed. On Windows, install pre-built wheels using:\n"
                "pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu"
            )

        path = Path(model_path)
        if not path.exists():
            raise FileNotFoundError(f"Model file not found: {model_path}")

        with self._lock:
            self._load_model_locked(path, n_ctx, n_threads, n_gpu_layers)
        return True

    def _load_model_locked(self, path: Path, n_ctx: int, n_threads: int, n_gpu_layers: int) -> None:
        # Unload existing model if any
        self.unload_model()

        self.is_loading = True
        try:
            print(f"[GGUFEngine] Loading model: {path.name} (ctx={n_ctx}, threads={n_threads}, gpu_layers={n_gpu_layers})")
            try:
                self.model = Llama(
                    model_path=str(path),
                    n_ctx=n_ctx,
                    n_threads=n_threads,
                    n_gpu_layers=n_gpu_layers,
                    verbose=False
                )
            except Exception as e:
                if n_gpu_layers > 0:
                    print(f"[GGUFEngine] GPU offload failed ({e}), retrying on CPU...")
                    self.model = Llama(
                        model_path=str(path),
                        n_ctx=n_ctx,
                        n_threads=n_threads,
                        n_gpu_layers=0,
                        verbose=False
                    )
                else:
                    raise e
            self.current_model_path = str(path)
        finally:
            self.is_loading = False

    def unload_model(self):
        """Releases the loaded model from memory."""
        if self.model is not None:
            del self.model
            self.model = None
            self.current_model_path = None

    def is_loaded(self) -> bool:
        """Checks if a model is currently loaded and ready."""
        return self.model is not None

    def get_model_name(self) -> str:
        """Returns the base filename of the active model."""
        if self.current_model_path:
            return Path(self.current_model_path).name
        return "No Model Loaded"

    def stream_chat(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 1024,
        temperature: float = 0.7,
        stop: Optional[List[str]] = None
    ) -> Generator[str, None, None]:
        """Streams response tokens from the offline GGUF model."""
        acquired = self._lock.acquire()
        try:
            if not self.is_loaded():
                raise RuntimeError("No GGUF model is loaded.")

            if stop is None:
                stop = ["</s>", "<|im_end|>", "<|endoftext|>"]

            try:
                stream = self.model.create_chat_completion(
                    messages=messages,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    stream=True,
                    stop=stop
                )
                for chunk in stream:
                    delta = chunk.get("choices", [{}])[0].get("delta", {})
                    content = delta.get("content", "")
                    if content:
                        yield content
            except Exception as e:
                print(f"[GGUFEngine] Chat completion error, trying fallback prompt: {e}")
                prompt = ""
                for m in messages:
                    prompt += f"{m.get('role', 'user').capitalize()}: {m.get('content', '')}\n"
                prompt += "Assistant: "

                stream = self.model(
                    prompt=prompt,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    stream=True,
                    stop=stop
                )
                for chunk in stream:
                    text = chunk.get("choices", [{}])[0].get("text", "")
                    if text:
                        yield text
        finally:
            if acquired:
                self._lock.release()


engine = GGUFEngine()
