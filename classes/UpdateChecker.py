import json
import re
import threading
from typing import Optional, Tuple
from PySide6.QtCore import QObject, Signal


class UpdateChecker(QObject):
    """Looks for a newer release in the background, so startup never waits for it."""

    RELEASES_URL = "https://api.github.com/repos/BanditRN/Soundbox/releases"
    TIMEOUT_SECONDS = 5

    update_found = Signal(str)

    def start(self, current_version: str) -> None:
        # A daemon thread, so closing the app doesn't wait for the network.
        threading.Thread(target=self._check, args=(current_version,), daemon=True).start()

    def _check(self, current_version: str) -> None:
        latest_version = self.get_newer_version(current_version)
        if latest_version:
            self.update_found.emit(latest_version)

    @classmethod
    def get_newer_version(cls, current_version: str) -> Optional[str]:
        """Return the latest release tag if it is newer, or None (also on failure)."""
        # Imported here because it is slow to load and only this thread needs it.
        from urllib.request import urlopen
        try:
            with urlopen(cls.RELEASES_URL, timeout=cls.TIMEOUT_SECONDS) as response:
                latest_version = json.load(response)[0]["tag_name"]
            if cls.parse_version(latest_version) > cls.parse_version(current_version):
                return latest_version
        except Exception:
            pass
        return None

    @staticmethod
    def parse_version(version: str) -> Tuple[int, ...]:
        match = re.match(r"v?(\d+(?:\.\d+)*)", version.strip(), re.IGNORECASE)
        if not match:
            return ()
        parts = [int(part) for part in match.group(1).split(".")]
        while parts and parts[-1] == 0:
            parts.pop()
        return tuple(parts)
