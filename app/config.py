import json
import os
from pathlib import Path

DEFAULT_CONFIG = {
    "theme": "dark",
    "last_model_path": "",
    "model_directory": str(Path.home() / ".skynotes" / "models"),
    "n_ctx": 2048,
    "n_threads": max(1, (os.cpu_count() or 4) - 1),
    "n_gpu_layers": 0,
    "temperature": 0.7,
    "ai_writing_style": "match_document",
    "ai_response_length": "balanced",
    "restore_model_on_startup": False,
    "auto_save_interval": 5000,  # 5 seconds (milliseconds)
    "show_canvas_dots": False,  # Clean solid desk background by default
    "word_suggestions": True,
    "default_font_family": "Segoe UI",
    "default_font_size": 12,
}

CONFIG_DIR = Path.home() / ".skynotes"
CONFIG_FILE = CONFIG_DIR / "config.json"


class ConfigManager:
    """Manages persistent application settings."""

    def __init__(self):
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        self.data = dict(DEFAULT_CONFIG)
        self.load()

    def load(self):
        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    self.data.update(loaded)
            except Exception as e:
                print(f"[ConfigManager] Error loading config: {e}")

    def save(self):
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=4)
        except Exception as e:
            print(f"[ConfigManager] Error saving config: {e}")

    def get(self, key, default=None):
        return self.data.get(key, default if default is not None else DEFAULT_CONFIG.get(key))

    def set(self, key, value):
        self.data[key] = value
        self.save()


config = ConfigManager()
