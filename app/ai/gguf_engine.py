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
            self.active_n_ctx = n_ctx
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

    def get_n_ctx(self) -> int:
        """Returns the active context window size in tokens."""
        if self.model is not None and hasattr(self.model, "n_ctx"):
            try:
                return self.model.n_ctx()
            except Exception:
                pass
        return getattr(self, "active_n_ctx", 2048)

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

            n_ctx = self.get_n_ctx()

            # Estimate prompt tokens and clamp max_tokens to prevent context window overflow
            try:
                raw_text = "".join(m.get("content", "") for m in messages)
                prompt_tokens = len(self.model.tokenize(raw_text.encode("utf-8", errors="ignore"))) + len(messages) * 16
            except Exception:
                raw_text = "".join(m.get("content", "") for m in messages)
                prompt_tokens = len(raw_text) // 3

            if prompt_tokens + max_tokens > n_ctx:
                available = n_ctx - prompt_tokens - 16
                if available >= 64:
                    max_tokens = available
                elif prompt_tokens >= n_ctx - 64:
                    excess_chars = (prompt_tokens - (n_ctx - 256)) * 4
                    for m in reversed(messages):
                        if m.get("role") == "user" and len(m.get("content", "")) > excess_chars:
                            m["content"] = m["content"][:-excess_chars] + "\n[Context trimmed to fit model window]"
                            break
                    max_tokens = max(64, min(max_tokens, 256))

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

                fallback_max = max(64, min(max_tokens, n_ctx - 128))
                stream = self.model(
                    prompt=prompt,
                    max_tokens=fallback_max,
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
