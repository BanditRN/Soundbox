import json
import os
from typing import Any, Dict
from PySide6.QtCore import QTimer
from classes.Config import Config


class SettingsManager:
    # Changes are saved together once they stop, so dragging the volume slider
    # writes the file once instead of at every step.
    SAVE_DELAY_MS = 500

    def __init__(self):
        self.settings = self._load_settings()
        self._save_timer = QTimer()
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(self.SAVE_DELAY_MS)
        self._save_timer.timeout.connect(self._save)
        if not os.path.exists(Config.SETTINGS_FILE):
            self._save()

    def _load_settings(self) -> Dict[str, Any]:
        try:
            with open(Config.SETTINGS_FILE, "r") as f:
                settings = json.load(f)
            if not isinstance(settings, dict):
                raise ValueError("settings.json does not contain an object")
            return {**Config.DEFAULT_SETTINGS, **settings}
        except FileNotFoundError:
            pass
        except ValueError:
            # Unreadable file: keep a copy and start again from the defaults.
            os.replace(Config.SETTINGS_FILE, Config.SETTINGS_FILE + ".bak")
        return Config.DEFAULT_SETTINGS.copy()

    def _save(self) -> None:
        with open(Config.SETTINGS_FILE, "w") as f:
            json.dump(self.settings, f, indent=4)

    def get(self, key: str, default=None):
        return self.settings.get(key, default)

    def set(self, key: str, value: Any) -> None:
        if self.settings.get(key) != value:
            self.settings[key] = value
            self._save_timer.start()

    def flush(self) -> None:
        """Write any pending change now. Call before the app closes."""
        if self._save_timer.isActive():
            self._save_timer.stop()
            self._save()
