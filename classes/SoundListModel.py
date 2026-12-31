from typing import Dict, List, Optional, Set

from PySide6.QtCore import QAbstractListModel, QModelIndex, Qt

from classes.HotkeyConfig import HotkeyConfig, format_combo


class SoundListModel(QAbstractListModel):
    """The sounds on screen, with what their tiles need to show."""

    ComboRole = Qt.UserRole + 1
    FavoriteRole = Qt.UserRole + 2
    PlayingRole = Qt.UserRole + 3
    ProgressRole = Qt.UserRole + 4

    def __init__(self, hotkey_config: HotkeyConfig, parent=None):
        super().__init__(parent)
        self.hotkey_config = hotkey_config
        self._names: List[str] = []
        self._rows: Dict[str, int] = {}
        self._favorites: Set[str] = set()
        self._playing: Optional[str] = None
        self._progress = 0.0

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._names)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        name = self._names[index.row()]
        if role == Qt.DisplayRole:
            return name
        if role == self.ComboRole:
            return self.hotkey_config.get_hotkey_for_action(name)
        if role == self.FavoriteRole:
            return name in self._favorites
        if role == self.PlayingRole:
            return name == self._playing
        if role == self.ProgressRole:
            return self._progress if name == self._playing else 0.0
        if role == Qt.AccessibleTextRole:
            return self._describe(name)
        return None

    def _describe(self, name: str) -> str:
        details = [name]
        combo = self.hotkey_config.get_hotkey_for_action(name)
        if combo:
            details.append(f"key {format_combo(combo)}")
        if name in self._favorites:
            details.append("favorite")
        if name == self._playing:
            details.append("playing")
        return ", ".join(details)

    def names(self) -> List[str]:
        return self._names

    def index_of(self, name: Optional[str]) -> QModelIndex:
        row = self._rows.get(name)
        return QModelIndex() if row is None else self.index(row)

    def set_sounds(self, names: List[str], favorites: Set[str]) -> None:
        self._favorites = favorites
        if names == self._names:
            if names:
                self.dataChanged.emit(self.index(0), self.index(len(names) - 1))
            return
        self.beginResetModel()
        self._names = list(names)
        self._rows = {name: row for row, name in enumerate(names)}
        self.endResetModel()

    def set_playing(self, name: Optional[str], progress: float = 0.0) -> None:
        previous, self._playing, self._progress = self._playing, name, progress
        for changed in {previous, name}:
            index = self.index_of(changed)
            if index.isValid():
                self.dataChanged.emit(index, index)
